# Python 与 pytest 复习

保存 Python 练习、测试与 Streamlit 聊天项目。科研周报仍在独立的 `lujing` 仓库中。

## 目录

- `exercises/python_basics/`：控制流、字符串、容器、函数、类、文件及 JSON。
- `exercises/llm_basics/chat_completion.py`：非流式模型调用练习。
- `exercises/streamlit_basics/app.py`：文本、表格和输入控件练习。
- `projects/ai_partner/`：多轮聊天、流式回复、本地会话管理。
- `tests/`：基础函数、文件读写、会话存储及应用回归测试。
- `notes/`：自己的学习问题与记录。

练习数据使用匿名标识，不包含真实姓名。新版本按主题放入上述目录，聊天项目入口为 `projects/ai_partner/app.py`。原 `exercises/temp/` 与 `proj/` 中的代码已迁移到新目录；旧源文件已在备份与验证后清理。

## 安装与运行

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe exercises/python_basics/functions.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run projects/ai_partner/app.py
```

已有 `.venv` 时直接复用。API 配置与项目说明见 [AI Partner](projects/ai_partner/README.md)。Python 基础脚本不需要模型 Key；生成的练习输出写入各自的 `output/`，不进入版本管理。

复习时先独立修改一个例子，再运行测试观察结果。代码整理和测试通过不代表已完成对应科研实验或研究课题。

未安装 pytest 时，也可使用标准库运行现有测试：`python -m unittest discover -s tests -v`。
