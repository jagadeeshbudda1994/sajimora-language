import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

def combine(left: int, /, right: int = 2, *rest: int,
            scale: int = 1, **options: int) -> int:
    return (left + right + sum(rest)) * scale

def after():
    return 2
