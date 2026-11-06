import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

def passthrough(function):
    return function

@passthrough
def decorated(value: int) -> int:
    return value + 1

def after():
    return 2
