# Mini Test Runner 学习记录


把 Python、JSON、pytest 和 subprocess 串起来的测试执行器练习。

## 文件结构

- `src/calculator.py`：加、减、乘、除示例；当前减法函数仍返回加法结果。
- `tests/test_calculator.py`：4 条算术测试，以及包含 `sleep(5)` 的测试。
- `src/test_runner.py`：执行 pytest、捕获输出、计时、处理超时和启动错误、写入 JSON。
- `reports/latest.json`：已有失败报告，记录 1 failed、4 passed，减法期望 2、实际得到 8。
- `requirement.txt`：当前依赖文件名，安装命令应使用这个实际名称。

`calculator.py` 中减法实现旁的 “Fixed” 注释与当前行为不符；阅读结果应以代码和测试输出为准，本次仅整理记录，未修改该实现。

## 安装与运行

从仓库根目录的 PowerShell 执行：

```powershell
.\.venv\Scripts\python.exe -m pip install -r projects/coding-agent-lab/requirement.txt
.\.venv\Scripts\python.exe projects/coding-agent-lab/src/test_runner.py --project-dir projects/coding-agent-lab --timeout 20 --output projects/coding-agent-lab/reports/failed.json
.\.venv\Scripts\python.exe projects/coding-agent-lab/src/test_runner.py --project-dir projects/coding-agent-lab --timeout 1 --output projects/coding-agent-lab/reports/timeout.json
```

`--project-dir` 是被测项目目录；`--output` 相对启动命令的工作目录，运行会覆盖同名报告。现有超时测试会睡眠 5 秒，正常跑完需要更长的超时预算。

## 报告字段

| 字段 | 当前含义 |
| --- | --- |
| `success` | pytest 正常返回且退出码为 0 |
| `exit_code` | 子进程返回码；超时或无法启动时为 null |
| `stdout` / `stderr` | 捕获的输出；超时结果中的 bytes 会转换为字符串 |
| `timed_out` | 是否触发 `TimeoutExpired` |
| `duration_ms` | 本次执行的实际耗时 |

报告文件成功写入不等于测试成功。当前命令行入口没有把被测测试的失败状态作为自身退出码传出，因此应检查报告中的字段，而不能只看运行脚本的退出码。

## 已有证据与本次复核


2026.12.18 复核时，原测试得到 1 failed、4 passed。另在临时目录分别构造通过、断言失败和休眠超时三个场景，调用现有 `run_tests()` / `save_report()` 并回读 JSON，得到：

| 场景 | success | exit_code | timed_out |
| --- | --- | --- | --- |
| 通过 | true | 0 | false |
| 断言失败 | false | 1 | false |
| 超时 | false | null | true |

复核没有改动原源码或覆盖 `latest.json`，临时验证不作为当周已经留存的历史报告。




