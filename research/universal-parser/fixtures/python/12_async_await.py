import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

async def fetch_value(load):
    value = await load()
    return value

def after():
    return 2
