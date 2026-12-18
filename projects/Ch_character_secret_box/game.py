"""模型负责出题及理解自然语言；判题、计分和会话状态由服务端控制。"""
import json
import logging
import os
import random
import re
import time
import unicodedata
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from pydantic_core import PydanticCustomError

logger = logging.getLogger(__name__)
Difficulty = Literal['easy', 'normal', 'hard']


class Riddle(BaseModel):
    # 只保存已声明字段；模型附带 type/title 等元数据不影响有效题目。
    model_config = ConfigDict(extra='ignore', str_strip_whitespace=True)
    question: str = Field(min_length=2, max_length=120)
    answer: str = Field(pattern=r'^[\u3400-\u9fff]$')
    hints: list[str] = Field(min_length=2, max_length=3)
    explanation: str = Field(min_length=4, max_length=400)
    difficulty: Difficulty

    @model_validator(mode='after')
    def check_hints(self):
        if any(not hint.strip() or len(hint) > 150 for hint in self.hints):
            raise PydanticCustomError('hint_length', '提示长度无效')
        if any(self.answer in text for text in [self.question, *self.hints]):
            raise PydanticCustomError('answer_leak', '谜面或提示直接包含了谜底')
        return self


class AIResponseError(ValueError):
    """只使用程序定义的原因，不携带完整响应或认证信息。"""


class ConversationReply(BaseModel):
    model_config = ConfigDict(extra='ignore', str_strip_whitespace=True)
    intent: Literal['guess', 'hint', 'reveal', 'next', 'discuss']
    answer: str | None = None
    reply: str = Field(default='', max_length=1200)

    @model_validator(mode='after')
    def check_intent(self):
        if self.intent == 'guess' and not re.fullmatch(r'[\u3400-\u9fff]', self.answer or ''):
            raise ValueError('猜测必须是单个汉字')
        if self.intent == 'discuss' and not self.reply:
            raise ValueError('讨论回复不能为空')
        return self


def validation_summary(error):
    fields = set(Riddle.model_fields)
    details = []
    for item in error.errors(include_input=False, include_context=False, include_url=False)[:4]:
        location = item['loc']
        field = location[0] if location and location[0] in fields else 'riddle'
        details.append(f"{field}:{item['type']}")
    return ', '.join(details)


class RiddleProvider:
    def __init__(self):
        self.key = os.getenv('DEEPSEEK_API_KEY', '').strip()
        self.model = os.getenv('DEEPSEEK_MODEL', 'deepseek-flash').strip() or 'deepseek-flash'
        self.base_url = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com').strip().rstrip('/')
        self.enabled = bool(self.key) and os.getenv('HANZI_AI_ENABLED', '1') != '0'
        try:
            self.timeout = max(1, min(45, float(os.getenv('HANZI_AI_TIMEOUT', '20'))))
        except ValueError:
            self.timeout = 20
        self.bank = [Riddle.model_validate(item).model_dump() for item in json.loads(
            Path(__file__).with_name('riddles.json').read_text(encoding='utf-8'))]

    def generate(self, difficulty, used):
        warning = None
        if self.enabled:
            try:
                riddle = self._generate_ai(difficulty, used)
                return {**riddle, 'source': 'deepseek'}, None
            except httpx.HTTPStatusError as error:
                status = error.response.status_code
                warning = f'DeepSeek 返回 HTTP {status}，本题已切换经典题库。'
                logger.warning('DeepSeek HTTP status %s; using local riddle', status)
            except httpx.TimeoutException as error:
                warning = 'DeepSeek 请求超时，本题已切换经典题库。'
                logger.warning('DeepSeek timeout (%s, limit=%ss); using local riddle', type(error).__name__, self.timeout)
            except httpx.HTTPError as error:
                warning = 'DeepSeek 网络连接失败，本题已切换经典题库。'
                logger.warning('DeepSeek network error (%s); using local riddle', type(error).__name__)
            except ValidationError as error:
                warning = 'DeepSeek 返回的字谜未通过格式或泄底校验，本题已切换经典题库。'
                logger.warning('DeepSeek riddle validation failed (%s); using local riddle', validation_summary(error))
            except AIResponseError as error:
                warning = f'DeepSeek {error}，本题已切换经典题库。'
                logger.warning('DeepSeek response rejected (%s); using local riddle', error)
            except (ValueError, KeyError, IndexError, TypeError) as error:
                warning = 'DeepSeek 响应结构无效，本题已切换经典题库。'
                logger.warning('DeepSeek invalid response (%s); using local riddle', type(error).__name__)
        candidates = [r for r in self.bank if r['difficulty'] == difficulty]
        available = [r for r in candidates if r['question'] not in used]
        # 本难度题库耗尽后重新开始一轮，优先避免紧接着重复上一题。
        if not available:
            available = [r for r in candidates if not used or r['question'] != used[-1]] or candidates
        return {**random.choice(available), 'source': 'local'}, warning

    def _generate_ai(self, difficulty, used):
        prompt = (
            '你是严谨的中文汉字字谜出题老师。请出一道有明确唯一单字谜底的经典字谜。'
            '不要编造不成立的拆字。只输出 JSON 对象，字段为 question（谜面，不带谜底）、'
            'answer（一个简体汉字）、hints（由浅到深的两条提示）、explanation（字形原理）、'
            'difficulty（easy/normal/hard）。谜面和提示都不得直接包含谜底汉字。'
            'JSON 只需上述五个字段，不要添加 type 等元数据。'
            '保持简短：谜面不超过60字，每条提示不超过60字，解析不超过120字。'
            f'本次出题目标难度为 {difficulty}，请按此要求出题，不要自行更改 difficulty 标签。'
        )
        content = self._request_json([
            {'role': 'system', 'content': prompt},
            {'role': 'user', 'content': json.dumps({'difficulty': difficulty, 'exclude': used[-30:]}, ensure_ascii=False)},
        ])
        riddle = Riddle.model_validate_json(content).model_dump()
        if riddle['question'] in used:
            raise AIResponseError('返回了重复题目')
        if riddle['difficulty'] != difficulty:
            # 难度是用户选择的出题目标，不依赖模型是否正确回写这个标签。
            logger.info('DeepSeek difficulty label differs from requested target; keeping requested difficulty')
            riddle['difficulty'] = difficulty
        return riddle

    def converse(self, state, text):
        if not self.enabled:
            return None
        riddle = state['riddle']
        context = {
            'current_question': riddle['question'] if riddle else None,
            'solved': state['solved'],
            'revealed_answer': riddle['answer'] if riddle and state['solved'] else None,
            'revealed_explanation': riddle['explanation'] if riddle and state['solved'] else None,
            'visible_history': state['messages'][-12:],
            'user_message': text,
        }
        prompt = (
            '你是汉字谜盒的对话助手。理解用户正在猜字、分析字形、追问解析，还是主动提出另一道字谜。'
            '只输出 JSON：intent 为 guess/hint/reveal/next/discuss，answer 为猜测的单个汉字或 null，'
            'reply 为讨论回复文本（不超过300字）。猜测、提示、揭晓、换题由服务器处理，勿自行判题计分。'
            '用户明确给出整体谜底（如“我觉得应该是心吧”）时选择 guess；'
            '“下面是心”“这个字上面有什么”这类部件观察选择 discuss，不擅自当作最终答案。'
            '想要提示用 hint；明确要当前题答案用 reveal；要求你再出一题用 next。'
            '用户提出自己的谜面问“是什么”，选择 discuss 并尽力解答，不自动切换当前挑战。'
            '已揭晓后仍可以讨论解析、纠错和解答新谜面，不要用“已经揭晓”阻止交流。'
            '讨论时根据可见上下文具体回应，不照搬操作说明。未揭晓时不要给出当前谜底。'
            '对不确定的谜面说明可能的解释或请用户补充，不编造确定答案。'
            '用户对字形或谜面提出质疑时认真核对，不盲目附和。仅服务汉字和字谜相关话题。'
        )
        try:
            content = self._request_json([
                {'role': 'system', 'content': prompt},
                {'role': 'user', 'content': json.dumps(context, ensure_ascii=False)},
            ])
            return ConversationReply.model_validate_json(content)
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as error:
            logger.warning('DeepSeek conversation unavailable (%s); keeping current game state', type(error).__name__)
            return None

    def _request_json(self, messages):
        payload = {
            'model': self.model,
            'messages': messages,
            'response_format': {'type': 'json_object'},
            # DeepSeek 默认开启思考；短字谜使用非思考模式，避免预算耗在推理上。
            'thinking': {'type': 'disabled'},
            'max_tokens': 2048,
        }
        deadline = time.monotonic() + self.timeout
        with httpx.Client(timeout=self.timeout, follow_redirects=False) as client:
            # 截断时完整重生成一次，不把半截 JSON 当题目，也不把推理内容当答案。
            for budget in (2048, 4096):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise httpx.ReadTimeout('DeepSeek generation time budget exhausted')
                payload['max_tokens'] = budget
                response = client.post(f'{self.base_url}/chat/completions',
                                       headers={'Authorization': f'Bearer {self.key}'},
                                       json=payload, timeout=remaining)
                response.raise_for_status()
                choice = response.json()['choices'][0]
                if not isinstance(choice, dict):
                    raise AIResponseError('响应结构无效')
                if choice.get('finish_reason') == 'length':
                    if budget == 2048:
                        logger.info('DeepSeek output truncated at %s tokens; retrying once with 4096 tokens', budget)
                        continue
                    raise AIResponseError('生成内容被截断（已重试一次）')
                content = choice['message']['content']
                if not isinstance(content, str):
                    raise AIResponseError('未返回文本内容')
                if not content.strip():
                    raise AIResponseError('返回了空内容')
                break
        return content


def new_state(difficulty):
    return {'difficulty': difficulty, 'messages': [], 'riddle': None, 'solved': False,
            'hint_count': 0, 'used': [], 'warning': None,
            'stats': {'asked': 0, 'correct': 0, 'attempts': 0, 'revealed': 0, 'hints': 0}}


def next_question(state, provider):
    riddle, warning = provider.generate(state['difficulty'], state['used'])
    state.update(riddle=riddle, solved=False, hint_count=0, warning=warning)
    state['used'].append(riddle['question'])
    state['stats']['asked'] += 1
    return f"谜面：{riddle['question']}（打一字）"


def normalize(text):
    text = unicodedata.normalize('NFKC', text)
    return re.sub(r'[\s，。！？!?、,.：:“”「」\"\'《》]', '', text)


def answer_from(text):
    match = re.fullmatch(r'(?:我猜(?:是)?|我觉得(?:应该)?是|答案(?:应该)?是|谜底是|是不是|是)?([\u3400-\u9fff])(?:字)?(?:吧|吗|对吗)?', text)
    return match.group(1) if match else None


def respond(state, text, provider):
    value = normalize(text)
    riddle = state['riddle']
    # “来”“好”既能是指令，也可能是谜底；未解答时优先识别正确答案。
    if riddle and not state['solved'] and answer_from(value) == riddle['answer']:
        return judge_guess(state, answer_from(value))
    if value in {'来', '再来', '继续', '好', '好的', '开始', '开始游戏', '下一题', '来一题', '新题目', '换一题', '再来一题', '我要新题目'}:
        return next_question(state, provider)
    if not riddle:
        return next_question(state, provider)
    answer = answer_from(value)
    if state['solved'] and (answer is not None or value in {'答案', '看答案', '查看答案', '揭晓', '揭晓答案', '不知道', '放弃', '不会', '告诉我答案', '提示', '给个提示', '给我提示', '线索', '帮助', '帮帮我'}):
        return '这一题已经揭晓啦，点击「下一题」继续挑战吧！'
    # 先识别答案格式，避免“答案是必”被误认为请求揭晓答案。
    if answer is not None:
        return judge_guess(state, answer)
    elif value in {'答案', '看答案', '查看答案', '揭晓', '揭晓答案', '不知道', '放弃', '不会', '告诉我答案'}:
        state['solved'] = True
        state['stats']['revealed'] += 1
        return f"谜底是“{riddle['answer']}”。\n{riddle['explanation']}\n点击「下一题」，继续挑战吧！"
    elif value in {'提示', '给个提示', '给我提示', '线索', '帮助', '帮帮我'}:
        prefix = '给你一点提示：'
    else:
        plan = provider.converse(state, text)
        if plan is None:
            if not provider.enabled:
                return '当前未启用 AI 对话。你可以直接猜一个汉字，或使用提示、揭晓答案和下一题；自由讨论需要配置 DeepSeek。'
            return '这次没能连接 AI 来理解你的话，当前题目和成绩没有改变。请稍后再问一次；也可以直接输入你猜的汉字。'
        if plan.intent == 'guess':
            if state['solved']:
                return f"这题的谜底是“{riddle['answer']}”。{riddle['explanation']}\n也可以继续讨论你的想法。"
            return judge_guess(state, plan.answer)
        if plan.intent in {'hint', 'reveal', 'next'}:
            return respond(state, {'hint': '提示', 'reveal': '查看答案', 'next': '下一题'}[plan.intent], provider)
        if not state['solved'] and riddle['answer'] in plan.reply:
            # 自由讨论不允许无意间提前揭晓；尚未揭晓的答案也不发送给模型。
            return '我们可以从字形继续分析。' + riddle['hints'][min(state['hint_count'], len(riddle['hints']) - 1)]
        return plan.reply
    index = min(state['hint_count'], len(riddle['hints']) - 1)
    state['hint_count'] += 1
    state['stats']['hints'] += 1
    return prefix + riddle['hints'][index]


def judge_guess(state, answer):
    """模型仅提取猜测，服务器独立判断；不把“来/好”等猜测再次当换题指令。"""
    riddle = state['riddle']
    state['stats']['attempts'] += 1
    if answer == riddle['answer']:
        state['solved'] = True
        state['stats']['correct'] += 1
        return f"太棒了！答对了，就是“{answer}”字！\n{riddle['explanation']}\n要不要再来一题？"
    index = min(state['hint_count'], len(riddle['hints']) - 1)
    state['hint_count'] += 1
    state['stats']['hints'] += 1
    return '还差一点点，再想想～\n' + riddle['hints'][index]
