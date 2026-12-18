import pytest

from calculator import final_price


def test_normal_discount():
    assert final_price(100, 20) == 80


def test_no_discount():
    assert final_price(100, 0) == 100


def test_excess_discount():
    assert final_price(100, 150) == 0



def test_negative_total():
    with pytest.raises(ValueError):
        final_price(-100, 20)