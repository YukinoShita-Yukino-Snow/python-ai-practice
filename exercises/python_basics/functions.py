"""函数、*args、**kwargs 及把函数作为参数。"""

def calc_data(*values: float, **options) -> tuple:
    """返回最小值、最大值、平均值。digits 控制平均值小数位。"""
    if not values:
        raise ValueError("至少传入一个数值")
    unknown = options.keys() - {"digits", "show"}
    if unknown:
        raise TypeError("未知选项：" + ", ".join(sorted(unknown)))
    digits = options.get("digits", 1)
    if not isinstance(digits, int) or digits < 0:
        raise ValueError("digits 必须是非负整数")
    result = min(values), max(values), round(sum(values) / len(values), digits)
    if options.get("show", False):
        print(result)
    return result


def add(left, right):
    return left + right


def subtract(left, right):
    return left - right


def multiply(left, right):
    return left * right


def divide(left, right):
    if right == 0:
        raise ValueError("除数不能为零")
    return left / right


def calculate(left, right, operation):
    return operation(left, right)


if __name__ == "__main__":
    print(calc_data(2, 7, 9, 10, 45, digits=3))
    print(calculate(5, 2, multiply))
    print(calculate(5, 2, divide))
