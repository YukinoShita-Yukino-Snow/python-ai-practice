# Python 与 JSON：任务统计

学习周次：2026.12.7-2026.12.13。

## 已有实现

`test.py` 读取 `data.json`，遍历任务，累计成功数量、总步骤数和任务数，计算平均步骤数，并写入 `result.txt`。

当前数据共 3 个任务，其中 2 个成功，总步骤数 34，平均步骤数约 11.33。已有 `result.txt` 与这些数值一致。当前输出是文本文件，不是 JSON 统计报告。

## 运行

在仓库根目录的 PowerShell 中执行：

```powershell
Push-Location exercises/python_basics/file_op
..\..\..\.venv\Scripts\python.exe test.py
Pop-Location
```

脚本使用相对路径，因此需要从本目录运行；运行会覆盖 `result.txt`。

## 复习要点与后续补充

- `json.load()` 将文件中的 JSON 转成 Python 对象，再遍历列表和访问字典字段。
- 平均值的分母是任务数，不能把失败任务的步骤忽略。
- 当前尚未处理空任务列表、文件缺失、JSON 格式错误和字段缺失；这些应作为后续练习，不能记为已经完成。
- 可继续练习用 `with` 关闭文件，以及用 `json.dump()` 输出结构化统计结果。
