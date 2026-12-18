def final_price(total: int, discount: int) -> int:
    if total < 0 or discount < 0:
        raise ValueError("金额不能为负数")

    return total - discount