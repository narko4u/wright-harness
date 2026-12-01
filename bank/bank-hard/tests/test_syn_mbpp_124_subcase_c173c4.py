import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

assert argument_from_parts(1.0, 0.0) == 0.0
assert abs(argument_from_parts(0.0, 1.0) - 1.5707963267948966) < 1e-12
assert abs(argument_from_parts(-1.0, 0.0) - 3.141592653589793) < 1e-12
assert abs(argument_from_parts(-1.0, -1.0) - 3.9269908169872414) < 1e-12
assert abs(argument_from_parts(1.0, -1.0) - 5.497787143782138) < 1e-12
assert argument_from_parts(0.0, 0.0) == 0.0
