"""
Pytest configuration and shared fixtures.

This file is automatically loaded by pytest and provides:
1. Python path setup for importing meal_buddy modules
2. Shared fixtures for testing (future expansion)

The path configuration eliminates the need for sys.path.insert()
boilerplate in individual test files.
"""
import sys
import os

# Add src directory to Python path for meal_buddy imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
