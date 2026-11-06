import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

def flatten(groups):
    for group in groups:
        yield from group
    yield 0

def after():
    return 2
