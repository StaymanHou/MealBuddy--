"""
Test runner for integration tests.

This script sets up the Python path correctly and runs all integration tests.
"""

import sys
import os
import unittest

# Add src to path
# Note: conftest.py is only loaded by pytest, not unittest.TestLoader
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

# Now we can run tests
if __name__ == '__main__':
    # Discover and run all tests in this directory
    loader = unittest.TestLoader()
    start_dir = os.path.dirname(__file__)
    suite = loader.discover(start_dir, pattern='test_*.py')

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Exit with appropriate code
    sys.exit(0 if result.wasSuccessful() else 1)
