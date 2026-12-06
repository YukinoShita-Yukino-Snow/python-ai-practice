"""元组、组包、解包及扩展解包。"""

if __name__ == "__main__":
    values = (5, 4, 3, 1, 1)
    print(values[0], values.count(1), values.index(1))
    print(type((5,)), type((5)))  # 单元素元组必须有逗号。
    first, second, third, fourth = (5, 7, 9, 1)
    print(first, second, third, fourth)
    start, *middle, end = (5, 7, 9, 1)
    print(start, middle, end)
    head, *tail = (5, 7, 9, 1)
    *prefix, last = (5, 7, 9, 1)
    print(head, tail, prefix, last)
    left, right = 10, 20
    left, right = right, left
    print(left, right)
    # 元组不能替换元素，但其中包含的列表等可变对象仍可修改。
