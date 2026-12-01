import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

assert centered_hexagonal_number(1) == 1
assert centered_hexagonal_number(4) == 37
assert centered_hexagonal_number(None) is None
assert centered_hexagonal_number([]) == []
assert centered_hexagonal_number([2, 2, -1, 3, None]) == [7, 7, None, 19, None]
assert centered_hexagonal_number(1000000) == 2999997000001
