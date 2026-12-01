import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solution import *  # noqa: F401,F403

assert text_lowercase_underscore('hello_world') is True
assert text_lowercase_underscore('hello__world') is False
assert text_lowercase_underscore('') is False
assert text_lowercase_underscore(None) is False
assert text_lowercase_underscore(-7) is False
assert text_lowercase_underscore(('a' * 50000) + '_' + ('a' * 50000)) is True
