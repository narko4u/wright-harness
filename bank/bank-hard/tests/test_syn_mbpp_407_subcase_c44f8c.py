import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

assert next_bigger_single_swap(12) == 21
assert next_bigger_single_swap(123) == 132
assert next_bigger_single_swap(321) == -1
assert next_bigger_single_swap(102) == 120
assert next_bigger_single_swap(111) == -1
assert next_bigger_single_swap(534976) == 536974
