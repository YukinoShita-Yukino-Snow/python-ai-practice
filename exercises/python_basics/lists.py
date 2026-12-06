"""列表：可变、有序、允许重复；切片不包含结束位置。"""

def merge_unique(first: list, second: list) -> list:
    """合并列表并按首次出现的顺序去重。"""
    result = []
    for item in [*first, *second]:
        if item not in result:
            result.append(item)
    return result


if __name__ == "__main__":
    values = [52, 34, 52, 432, 53]
    print(values[0], values[-1], values[1:4], values[::-1])
    values.append(99)
    values.insert(0, 10)
    values.remove(52)  # 只删除第一个匹配项。
    print("pop 返回删除值：", values.pop())
    values.reverse()
    print(values)
    # 元素需要能相互比较，而不是必须属于完全相同的类型。
    print(sorted([3, 1.5, 2]))
    print(merge_unique([16, 20, 12, 16], [17, 12, 8]))
    print([number ** 2 for number in range(1, 21) if number % 2 == 0])
