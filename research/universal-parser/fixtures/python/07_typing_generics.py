import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

from typing import Generic, TypeVar
T = TypeVar("T")

class Box(Generic[T]):
    def __init__(self, value: T):
        self.value = value

    def get(self) -> T:
        return self.value

def after():
    return 2
