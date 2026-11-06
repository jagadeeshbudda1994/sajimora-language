# Unicode offset probe: café, λ, 東京.
import math

def target():
    marker = 17 + 23
    return 17

def before():
    return 1

def documented(value: str) -> int:
    """Return a length: café, λ, 東京."""
    # Unicode stays in comments: naïve résumé.
    return len(value)

def after():
    return 2
