import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

assert puppy_dog_age(0) == 0.0
assert puppy_dog_age(4) == 3.5
assert puppy_dog_age(8) == 7.0
assert puppy_dog_age(12) == 10.5
assert puppy_dog_age(24) == 21.0
assert puppy_dog_age(30) == 21.0
