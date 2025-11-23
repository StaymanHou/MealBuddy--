#!/usr/bin/env python
"""
Test runner for MealBuddy unit tests.

Run all unit tests for Stage 1 implementation.
"""

import unittest
import sys
import os

def run_tests():
    """Run all unit tests."""
    # Discover and run all tests
    loader = unittest.TestLoader()
    start_dir = os.path.dirname(__file__)
    suite = loader.discover(start_dir, pattern='test_*.py')

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Return exit code based on results
    return 0 if result.wasSuccessful() else 1

if __name__ == '__main__':
    sys.exit(run_tests())
