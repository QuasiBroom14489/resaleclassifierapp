"""Resale grader built on Zane's vendored CSE 20312 data structures (vendor/resale_grader)."""

import os
import sys

try:  # in the browser, resale_grader sits next to grader/ on the path already
    import resale_grader  # noqa: F401
except ImportError:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor"))
