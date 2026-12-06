# AI Partner

Streamlit 多轮聊天练习。当前功能是对话与会话管理，尚未实现工具调用、规划或自主执行。

## 启动

在仓库根目录的 PowerShell 中执行：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DEEPSEEK_API_KEY = "你的 API Key"
$env:DEEPSEEK_MODEL = "你的账号支持的模型名称"
.\.venv\Scripts\python.exe -m streamlit run projects/ai_partner/app.py
```

## 文件与功能

- `app.py`：页面、流式消息和会话切换。
- `chat.py`：提示词与模型请求；跳过没有正文的流式数据块。
- `storage.py`：校验会话数据、生成独立编号、原子保存 JSON。
- `data/sessions/`：首次保存时创建，与启动目录无关。

支持新建、切换和删除会话。缺少 Key 时仍可打开页面；请求失败不写入半截对话。修改昵称与风格后会在下次发送或切换时保存。

