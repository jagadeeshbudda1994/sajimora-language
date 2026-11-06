import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

def count_up(values):
    total = 0
    for value in values:
        if value < 0:
            continue
        total += value
    else:
        total += 1
    while total < 4:
        total += 1
    return total

def after():
    return 2
