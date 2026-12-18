import pytest
from calc import divide
def test_assert_demo():
    result = {"name": "Alice", "age": 30}
    assert result["age"] == 31

def test_raises():
    with pytest.raises(ValueError, match="divide by zero"):
        divide(1, 0)