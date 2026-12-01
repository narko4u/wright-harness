import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from solution import *  # noqa: F401,F403
from solution import rev  # noqa: F401



class TestCase(unittest.TestCase):
    def test_cases(self):
        assert rev(70) == False
        assert rev(23) == False
        assert rev(73) == True


if __name__ == "__main__":
    unittest.main()

