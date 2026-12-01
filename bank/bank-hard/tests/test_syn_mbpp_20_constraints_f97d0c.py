import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

assert is_woodall(None) is False
assert is_woodall([]) is False
assert is_woodall([1, 1]) is False
assert is_woodall(-1) is False
assert is_woodall(20 * 2**20 - 1) is True
assert is_woodall(2) is False
