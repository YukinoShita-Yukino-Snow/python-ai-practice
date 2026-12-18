from src.calculator import add, sub, mul, div

def test_add():
    assert add(1, 2) == 3

def test_sub():
    assert sub(5, 3) == 2

def test_mul():
    assert mul(4, 3) == 12

def test_div():
    assert div(10, 2) == 5

import time

def test_timeout():
    time.sleep(5)
    assert True