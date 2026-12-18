import subprocess
import sys
import time
import locale
import json
from pathlib import Path
import argparse

def normalize_output(output):
    if output is None:
        return ""

    if isinstance(output, bytes):
        return output.decode(
            locale.getpreferredencoding(False),
            errors="replace"
        )

    return output


def run_tests(project_dir: str, timeout: int = 20) -> dict:
    start_time = time.perf_counter()

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        report = {
            "success": result.returncode == 0,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "timed_out": False
        }

    except subprocess.TimeoutExpired as e:
        report = {
            "success": False,
            "exit_code": None,
            "stdout": normalize_output(e.stdout),
            "stderr": normalize_output(e.stderr),
            "timed_out": True
        }

    except OSError as e:
        report = {
            "success": False,
            "exit_code": None,
            "stdout": "",
            "stderr": f"Test run failed: {e}",
            "timed_out": False
        }

    report["duration_ms"] = int(
        (time.perf_counter() - start_time) * 1000
    )

    return report

def save_report(report: dict, report_path: str) -> None:
    # TODO 1：将 report_path 转换为 Path 对象
    path = Path(report_path)

    # TODO 2：确保文件的父目录存在
    path.parent.mkdir(parents=True, exist_ok=True)


    # TODO 3：使用 with open() 打开文件
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run pytest and generate a JSON report."
    )

    parser.add_argument(
        "--project-dir",
        type=str,
        default="."
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=20
    )

    parser.add_argument(
        "--output",
        type=str,
        default="reports/latest.json"
    )

    args = parser.parse_args()

    report = run_tests(
        args.project_dir,
        timeout=args.timeout
    )

    save_report(report, args.output)

    print(f"测试报告已保存至：{args.output}")