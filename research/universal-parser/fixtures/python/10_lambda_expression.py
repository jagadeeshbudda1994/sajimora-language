import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

key = lambda pair: (pair[1], pair[0])
ordered = sorted([(2, 1), (1, 2)], key=key)

def after():
    return 2
