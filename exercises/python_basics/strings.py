"""字符串不可变，演示索引、切片和常用方法。"""

if __name__ == "__main__":
    text = "Python"
    print(text[0], text[-1], text[1:-1], text[::-1])
    for character in text:
        print(character)
    sentence = "Hello-world-Hello-python"
    print(sentence.find("o"), sentence.rfind("o"), sentence.find("missing"))
    print(sentence.count("Hello"), sentence.upper(), sentence.lower())
    print(sentence.split("-"), "  Python  ".strip())
    print(sentence.replace("Hello", "Hi"), sentence.startswith("Hello"))
    print("原字符串保持不变：", sentence)
