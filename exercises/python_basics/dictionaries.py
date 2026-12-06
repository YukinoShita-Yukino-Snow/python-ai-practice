"""字典增删改查；键必须可哈希（包含列表的元组也不能作为键）。"""

if __name__ == "__main__":
    scores = {"学员 A": 90, "学员 B": 85, "学员 C": 70}
    scores["学员 D"] = 60
    scores["学员 D"] = 75
    print(scores["学员 A"], scores.get("不存在的学员", 0))
    print(list(scores.keys()), list(scores.values()))
    for learner, score in scores.items():
        print(learner, score)
    print("删除并返回：", scores.pop("学员 C"))
    del scores["学员 D"]
    print(scores)
