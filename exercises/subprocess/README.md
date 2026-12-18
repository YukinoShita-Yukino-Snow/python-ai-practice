# subprocess 学习记录

学习周次：2026.12.7-2026.12.13。

## 当前练习

`temp.py` 用 `subprocess.run()` 执行 `git --version`，启用 `capture_output=True` 和 `text=True`，查看 `args`、`returncode`、`stdout`、`stderr`。

在仓库根目录运行：

```powershell
.\.venv\Scripts\python.exe exercises/subprocess/temp.py
```

## 与测试执行器的联系

本文件验证的是执行外部命令与捕获输出；真正调用 pytest、指定 `cwd`、记录耗时、处理超时并保存 JSON 的实现在 [Mini Test Runner](../../projects/coding-agent-lab/README.md)。

- `stdout` 和 `stderr` 是不同输出通道，不能把 stderr 非空直接等同于测试失败。
- 返回码的含义由被调用程序决定，pytest 断言失败与测试未正常执行需要分别检查。
- `subprocess.run(..., timeout=...)` 超时会抛出 `TimeoutExpired`，而不是正常返回结果；这与断言失败的返回码不同。
