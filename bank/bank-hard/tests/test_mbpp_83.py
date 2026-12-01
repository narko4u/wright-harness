import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from solution import *  # noqa: F401,F403
from solution import get_Char  # noqa: F401



class TestCase(unittest.TestCase):
    def test_cases(self):
        assert get_Char("abc") == "f"
        assert get_Char("gfg") == "t"
        assert get_Char("ab") == "c"


if __name__ == "__main__":
    unittest.main()

