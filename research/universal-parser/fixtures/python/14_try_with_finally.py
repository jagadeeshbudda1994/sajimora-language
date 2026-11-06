import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

def read_text(path):
    try:
        with open(path, encoding="utf-8") as stream:
            return stream.read()
    except OSError as error:
        return str(error)
    finally:
        finished = True

def after():
    return 2
