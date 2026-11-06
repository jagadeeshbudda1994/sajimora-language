import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

from math import sqrt as root
__all__ = ["root", "exposed"]

def exposed(value: float) -> float:
    return root(value)

def after():
    return 2
