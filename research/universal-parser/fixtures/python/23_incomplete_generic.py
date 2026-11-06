import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

from typing import Generic, TypeVar
T = TypeVar("T")

class Broken(Generic[T):
    pass

def after():
    return 2
