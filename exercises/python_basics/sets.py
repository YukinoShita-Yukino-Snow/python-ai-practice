"""集合去重、交并差；set.pop() 删除任意元素，不保证随机。"""

if __name__ == "__main__":
    values = {1, 3, 2, 1, 2}
    print(values, type(values), type({}), type(set()))
    values.add(4)
    values.remove(1)
    values.discard(99)  # 不存在也不会报错，与 remove 不同。
    other = {3, 5}
    print("差集：", values - other)
    print("并集：", values | other)
    print("交集：", values & other)
    print("删除任意元素：", values.pop())
    values.clear()
    print(values)
