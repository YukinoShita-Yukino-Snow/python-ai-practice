# 汉字谜盒

FastAPI + SQLite + 原生 HTML/CSS/JavaScript 的汉字字谜游戏。支持 DeepSeek 出题、三档难度、递进提示、揭晓解析、答题统计，以及会话创建、切换、删除和刷新恢复。页面沿用深色三栏布局，支持浅色主题与手机侧栏。

## 启动

在仓库根目录 `python-pytest-review` 中执行：

```powershell
.\.venv\Scripts\python.exe -m pip install -r projects/Ch_character_secret_box/requirements.txt
.\.venv\Scripts\python.exe projects/Ch_character_secret_box/main.py
```

访问 **http://127.0.0.1:8000/**。接口文档为 **http://127.0.0.1:8000/docs**。

也可以运行：

```powershell
& .\projects\Ch_character_secret_box\run.ps1
# 更换端口、开启开发自动重载
& .\projects\Ch_character_secret_box\run.ps1 -Port 8001 -Reload
```

`main.py` 的静态资源和数据路径均基于文件位置解析，从其他工作目录启动也能正常运行。已有服务占用端口时，请停止你之前启动的进程，或更换端口；无需同时运行两个实例。

## DeepSeek 配置

后端直接读取启动进程继承的系统环境变量，**不会自动加载 `.env` 文件**：

| 变量 | 默认值 / 用途 |
| --- | --- |
| `DEEPSEEK_API_KEY` | 本机已有密钥，不填写到前端 |
| `DEEPSEEK_MODEL` | `deepseek-flash` |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com`；也支持以 `/v1` 结尾的兼容地址 |
| `HANZI_AI_ENABLED` | `1`；设为 `0` 强制使用经典题库 |
| `HANZI_AI_TIMEOUT` | `20` 秒，范围 1–45 秒 |
| `HANZI_DB_PATH` | 默认 `sessions/hanzi.sqlite3`，可指定其他绝对路径 |
| `PORT` | `8000`，直接执行 `main.py` 时使用 |

如果修改了 Windows 系统环境变量，需要重新打开终端或重启 IDE，让 Python 进程读取新值。也可在当前 PowerShell 中临时设置模型：

```powershell
$env:DEEPSEEK_MODEL = 'deepseek-flash'
```

DeepSeek 使用 [Chat Completions API](https://api-docs.deepseek.com/api/create-chat-completion/) 和 [JSON Output](https://api-docs.deepseek.com/guides/json_mode/)。模型返回谜面、单字谜底、提示和解析；后端验证格式与直接泄底问题，按已保存的谜底进行判题。AI 内容仍可能有知识或字形错误，当前未实现独立的语义质量审核。

新建游戏和下一题会调用模型出题；明确格式的答案和快捷提示由本地规则处理。自然语言讨论、难以直接识别的表达，以及用户主动提出的字谜会调用 DeepSeek 理解和回复。没有密钥时自动使用 16 道经典题库。超时、鉴权或模型错误、重复题目、格式无效时，本题回退到题库，并在页面显示提示。页面的「DeepSeek 已配置」只代表检测到配置；「DeepSeek 出题」表示当前题目实际来自模型。经典题库按难度在一轮内不重复，耗尽后重新开始一轮，不能无限生成新题。

## 使用

1. 选择简单、标准或挑战难度，点击「新建游戏」。
2. 回答 `必`、`必字`、`我猜是必` 或 `答案是必`，按 Enter 发送；Shift + Enter 换行。
3. 点击「提示」获取逐步线索，或点击「揭晓答案」查看谜底及解析。
4. 点击「下一题」继续。难度选择只作用于新建会话。
5. 左侧记录可切换、删除；删除会同时移除服务端记录。

## 存储和请求恢复

- 会话和统计保存在 SQLite，服务重启后仍存在；不再把对话保存在浏览器 localStorage。原前端演示记录不会自动导入。
- 每个浏览器通过 HttpOnly Cookie 隔离自己的会话；localStorage 只保存当前会话编号和主题。使用相同浏览器 Cookie 和服务地址，可重新读取记录。清除 Cookie、改用其他浏览器或从 `127.0.0.1` 改为 `localhost` 后，会显示另一份记录。
- 此项目面向个人本地运行，默认监听 `127.0.0.1`，浏览器身份不是完整账号登录系统。其他设备共享、账号认证和 HTTPS 部署需另行配置。
- 创建游戏和聊天都使用 UUID 请求编号去重；网络失败可重试，已提交的同一条消息不会重复记录或重复计分。未完成请求暂存在当前标签页 sessionStorage 中，刷新后自动恢复。
- 多个标签页同时操作同一会话时，版本检查会拒绝覆盖旧记录。关闭错误提示后会重新读取会话，可检查最新记录再发送。
- 单段会话最多 500 轮用户消息，达到后请新建游戏。SQLite 文件含谜底和对话，不通过静态目录公开。
- 之前的 `sessions/*.json` 文件保持原样，新版本不自动读取或迁移未完成的旧格式。

## 接口

所有请求与页面同源，使用浏览器 Cookie。前端不发送历史记录或谜底，后端以数据库记录为准。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/health` | 服务状态及模型配置状态，不返回密钥 |
| GET | `/api/sessions` | 当前浏览器的会话摘要 |
| POST | `/api/sessions` | 创建并返回第一题 |
| GET | `/api/sessions/{id}` | 读取对话和统计 |
| DELETE | `/api/sessions/{id}` | 删除会话，成功返回 204 |
| POST | `/api/chat` | 发送答案、提示或下一题指令 |

创建：

```json
{"request_id":"客户端生成的 UUID", "difficulty":"normal"}
```

聊天：

```json
{
  "session_id":"创建接口返回的会话 UUID",
  "request_id":"本条消息的 UUID，重试保持不变",
  "message":"提示",
  "revision":0
}
```

创建和读取返回 `{"session": {...}}`；聊天返回 `{"reply": "...", "session": {...}}`。每次成功聊天后，使用响应中的最新 `session.revision`。未揭晓的谜底、后续提示及内部状态不会出现在公开会话数据中。错误使用实际 HTTP 状态码和 `detail`：422 参数无效，404 不存在或不属于当前浏览器，409 请求冲突或版本过期，503 存储不可用。

## 测试

在仓库根目录执行：

```powershell
.\.venv\Scripts\python.exe -m pip install -r projects/Ch_character_secret_box/requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest projects/Ch_character_secret_box/tests -q
```

测试使用临时数据库、模拟 AI 响应，不调用真实 DeepSeek，也不使用真实会话数据。覆盖静态资源路径、答题和统计、会话隔离及重启恢复、重试去重、并发冲突、DeepSeek JSON 请求和故障回退。

## 文件

- `main.py`：应用工厂、接口及浏览器身份。
- `game.py` / `riddles.json`：DeepSeek 适配、经典题库与判题逻辑。
- `storage.py`：SQLite、请求去重及版本检查。
- `static/`：页面、样式、前后端交互与非敏感配置。
- `tests/`：无需真实密钥的自动化测试。
- `.env.example`：环境变量说明模板，不能直接当作 Python 配置加载。

## 出题预算与截断恢复

短字谜请求显式使用 DeepSeek 非思考模式（`thinking.type=disabled`），初始输出预算为 2048 tokens。如果接口返回 `finish_reason=length`，在剩余出题等待时间内使用 4096 tokens 最多重新生成一次；仍失败才回退经典题库。不会将截断 JSON 或 `reasoning_content` 当作谜题，也不会重复提交聊天记录和统计。具体模式控制见 [DeepSeek 官方说明](https://api-docs.deepseek.com/api/create-chat-completion/)。

难度标签以用户选择为准，提示词要求模型按该档出题。模型回写其他有效难度标签时，服务端保留用户的选择，不因此丢弃整道题；这不代表服务端已独立验证了题目的实际难度。题目重复、字段无效和直接泄底仍会触发题库回退。

## 自然语言互动

可以说“我觉得应该是心吧”来猜答案，也可以说“下面是心”“这个字的上半部分是什么意思”来分析字形。部件观察不会自动当作完整答案计分。揭晓后仍可追问“为什么是心而不是思”，也可以输入新的谜面（例如“孤舟横卧水波平是什么？”）让助手解答；这类讨论不会自动更换当前挑战或增加答对次数。

模型只返回结构化的意图、猜测或讨论文本；判题、揭晓、换题和统计仍由服务器执行。未揭晓题目的内部谜底与解析不放入对话请求；如模型在讨论回复中直接写出当前谜底，服务器会改用已有提示。对话请求会发送当前谜面、最近12条可见消息和本次输入；已揭晓时附带已公开的谜底与解析。AI 对新谜面和字形的理解仍可能出错，可以继续质疑和追问。

无密钥时明确告知自然语言对话不可用；AI 暂时失败时保留当前题目和成绩，并提示稍后重问。当前轮失败说明也会作为聊天记录保存。原有会话兼容，无需清除记录。
