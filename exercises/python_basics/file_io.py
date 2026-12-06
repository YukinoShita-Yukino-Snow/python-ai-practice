"""with、UTF-8 和 pathlib；路径相对本文件，不依赖终端当前目录。"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def copy_text(source: Path, destination: Path) -> str:
    with source.open("r", encoding="utf-8") as file:
        text = file.read()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as file:
        file.write(text)
    return text


if __name__ == "__main__":
    try:
        print(copy_text(BASE_DIR / "data/sample.txt", BASE_DIR / "output/copied.txt"))
    except (OSError, UnicodeError) as error:
        print("文件操作失败：", error)
