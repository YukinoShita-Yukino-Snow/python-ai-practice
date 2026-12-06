"""模型调用与界面分离，便于用模拟客户端测试，无需消耗 API 额度。"""
from openai import OpenAI


def build_messages(messages, nickname, nature):
    system_prompt = f"你是名为{nickname}的 AI 聊天助手，风格是{nature}。请用用户的语言简洁回复。"
    return [{"role": "system", "content": system_prompt}, *messages]


def stream_reply(messages, nickname, nature, model, api_key, base_url, client_factory=OpenAI):
    if not api_key.strip():
        raise ValueError("未配置 API Key")
    if not model.strip():
        raise ValueError("模型名称不能为空")
    with client_factory(api_key=api_key, base_url=base_url, timeout=30, max_retries=0) as client:
        with client.chat.completions.create(
            model=model, messages=build_messages(messages, nickname, nature), stream=True
        ) as stream:
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
