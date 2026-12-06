# Python 复习 & streamlit agent project

保存 Python 练习、测试与 Streamlit 聊天项目。

## 目录

- `exercises/python_basics/`：控制流、字符串、容器、函数、类、文件及 JSON。
- `exercises/llm_basics/chat_completion.py`：非流式模型调用练习。
- `exercises/streamlit_basics/app.py`：文本、表格和输入控件练习。
- `projects/ai_partner/`：多轮聊天、流式回复、本地会话管理。
- `tests/`：基础函数、文件读写、会话存储及应用回归测试。
- `notes/`：学习问题与记录。

## 安装与运行

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe exercises/python_basics/functions.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run projects/ai_partner/app.py
```

