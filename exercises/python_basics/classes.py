"""构造方法、实例属性、实例方法和 __str__。"""

class Car:
    def __init__(self, name: str, color: str):
        self.name = name
        self.color = color

    def running(self):
        return "车辆正在行驶"

    def travel_distance(self, speed: float, hours: float) -> float:
        if speed < 0 or hours < 0:
            raise ValueError("速度和时间不能为负数")
        return speed * hours

    def __str__(self):
        return f"{self.color} {self.name}"


class Apple:
    def __init__(self, name: str, color: str):
        self.name = name
        self.color = color

    def __str__(self):
        return f"{self.name} {self.color}"


if __name__ == "__main__":
    car = Car("BMW", "红色")
    print(car, car.__dict__, car.running(), car.travel_distance(5, 5))
    apple = Apple("Apple", "绿色")
    print(apple, apple.__dict__)
