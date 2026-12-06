"""条件判断、match、遍历和 range。直接运行本文件查看结果。"""

def score_level(score: int) -> str:
    if not 0 <= score <= 100:
        raise ValueError("分数必须在 0 到 100 之间")
    if score >= 90:
        return "优秀"
    if score >= 60:
        return "及格"
    return "待提高"


def day_label(day: int) -> str:
    match day:
        case 1:
            return "周一"
        case 2:
            return "周二"
        case _:
            return "其他日期"


if __name__ == "__main__":
    print(score_level(85), day_label(1))
    # range 包含起点，不包含终点；第三个参数是步长。
    print(list(range(1, 10, 2)))
    print("1 到 99 的奇数和：", sum(range(1, 100, 2)))
    for character in "Python":
        print(character)
