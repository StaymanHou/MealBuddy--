"""
Pytest configuration and shared fixtures.

This file is automatically loaded by pytest and provides:
1. Python path setup for importing meal_buddy modules
2. Shared fixtures for testing (future expansion)

IMPORTANT: This file is only loaded by pytest, NOT by unittest.TestLoader.
Test runner scripts (run_tests.py) that use unittest still need sys.path.insert.

When running tests via pytest, this eliminates the need for sys.path.insert()
boilerplate in individual test files.

Usage:
    # Via pytest (loads conftest.py automatically)
    pytest meal_buddy/tests/

    # Via unittest (uses sys.path in run_tests.py)
    python meal_buddy/tests/run_tests.py
"""
import sys
import os

# Add src directory to Python path for meal_buddy imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
