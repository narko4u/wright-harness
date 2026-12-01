import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from solution import *  # noqa: F401,F403
from solution import binomial_Coeff  # noqa: F401



class TestCase(unittest.TestCase):
    def test_cases(self):
        assert binomial_Coeff(3) == 15
        assert binomial_Coeff(4) == 56
        assert binomial_Coeff(1) == 1


if __name__ == "__main__":
    unittest.main()

