import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

squares = [value * value for value in range(6) if value % 2 == 0]
lookup = {key: key + 1 for key in range(3)}
unique = {value for value in squares}

def after():
    return 2
