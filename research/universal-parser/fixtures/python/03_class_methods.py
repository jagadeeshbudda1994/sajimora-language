import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

class Counter:
    def __init__(self, value: int = 0):
        self.value = value

    @property
    def doubled(self) -> int:
        return self.value * 2

def after():
    return 2
