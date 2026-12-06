"""JSON 文件读写：load/dump 操作文件，loads/dumps 操作字符串。"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def save_user(user: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(user, file, ensure_ascii=False, indent=2)


def load_user(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


if __name__ == "__main__":
    try:
        user = load_user(BASE_DIR / "data/user.json")
        save_user(user, BASE_DIR / "output/user.json")
        print(json.loads(json.dumps(user, ensure_ascii=False)))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        print("读取用户数据失败：", error)
