import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from solution import *  # noqa: F401,F403
from solution import is_Power_Of_Two  # noqa: F401



class TestCase(unittest.TestCase):
    def test_cases(self):
        assert is_Power_Of_Two(13,9) == True
        assert is_Power_Of_Two(15,8) == False
        assert is_Power_Of_Two(2,4) == False
        assert is_Power_Of_Two(2, 3) == True
        assert is_Power_Of_Two(5, 1) == True
        assert is_Power_Of_Two(1, 5) == True


if __name__ == "__main__":
    unittest.main()

