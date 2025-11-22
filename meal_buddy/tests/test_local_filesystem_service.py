"""
Unit tests for LocalFileSystemService.
"""

import unittest
import json
import os
import sys
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from meal_buddy.storage.local_filesystem_service import LocalFileSystemService


class TestLocalFileSystemService(unittest.TestCase):
    """Test cases for LocalFileSystemService class."""

    def setUp(self):
        """Set up test fixtures with a temporary directory."""
        # Create a temporary directory for tests
        self.test_dir = tempfile.mkdtemp(prefix='mealbuddy_test_')
        self.service = LocalFileSystemService(base_path=self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        # Remove the temporary directory and all its contents
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_initialization(self):
        """Test service initialization."""
        self.assertIsNotNone(self.service)
        self.assertTrue(os.path.exists(self.test_dir))
        self.assertEqual(str(self.service.base_path), self.test_dir)

    def test_initialization_with_auto_path(self):
        """Test service initialization with automatic path generation."""
        service = LocalFileSystemService()
        self.assertIsNotNone(service)
        self.assertTrue(service.base_path.exists())
        # Clean up
        service.cleanup()

    def test_get_or_create_folder_new(self):
        """Test creating a new folder."""
        folder_path = self.service.get_or_create_folder('test_folder')

        self.assertTrue(os.path.exists(folder_path))
        self.assertTrue(os.path.isdir(folder_path))
        self.assertIn('test_folder', folder_path)

    def test_get_or_create_folder_existing(self):
        """Test getting an existing folder."""
        # Create folder first
        folder_path1 = self.service.get_or_create_folder('existing_folder')

        # Get it again
        folder_path2 = self.service.get_or_create_folder('existing_folder')

        self.assertEqual(folder_path1, folder_path2)
        self.assertTrue(os.path.exists(folder_path2))

    def test_get_or_create_folder_with_parent(self):
        """Test creating folder with parent."""
        parent_path = self.service.get_or_create_folder('parent_folder')
        child_path = self.service.get_or_create_folder('child_folder', parent_id=parent_path)

        self.assertTrue(os.path.exists(child_path))
        self.assertIn('parent_folder', child_path)
        self.assertIn('child_folder', child_path)

    def test_get_or_create_folder_nested_hierarchy(self):
        """Test creating deeply nested folder hierarchy."""
        parent = self.service.get_or_create_folder('level1')
        child1 = self.service.get_or_create_folder('level2', parent_id=parent)
        child2 = self.service.get_or_create_folder('level3', parent_id=child1)

        self.assertTrue(os.path.exists(child2))
        self.assertIn('level1', child2)
        self.assertIn('level2', child2)
        self.assertIn('level3', child2)

    def test_save_json_new_file(self):
        """Test saving a new JSON file."""
        test_data = {"key": "value", "count": 42, "nested": {"data": "here"}}
        file_path = "test_folder/test.json"

        result = self.service.save_json(file_path, test_data)

        self.assertTrue(result)
        # Verify file exists
        full_path = self.service._resolve_file_path(file_path)
        self.assertTrue(full_path.exists())

    def test_save_json_creates_parent_folders(self):
        """Test that save_json creates parent folders automatically."""
        test_data = {"test": "data"}
        file_path = "folder1/folder2/folder3/test.json"

        result = self.service.save_json(file_path, test_data)

        self.assertTrue(result)
        full_path = self.service._resolve_file_path(file_path)
        self.assertTrue(full_path.exists())
        self.assertTrue(full_path.parent.exists())

    def test_load_json_existing_file(self):
        """Test loading an existing JSON file."""
        test_data = {"key": "value", "count": 42, "list": [1, 2, 3]}
        file_path = "test_folder/test.json"

        # Save first
        self.service.save_json(file_path, test_data)

        # Load it back
        loaded_data = self.service.load_json(file_path)

        self.assertEqual(loaded_data, test_data)
        self.assertEqual(loaded_data["key"], "value")
        self.assertEqual(loaded_data["count"], 42)
        self.assertEqual(loaded_data["list"], [1, 2, 3])

    def test_load_json_nonexistent_file_returns_default(self):
        """Test loading a non-existent file returns default data."""
        file_path = "nonexistent/family_profile.json"

        result = self.service.load_json(file_path)

        # Should return default profile structure
        self.assertIn('chat_id', result)
        self.assertIn('family_members', result)
        self.assertIn('shared_dietary_habits', result)

    def test_load_json_with_unicode(self):
        """Test loading and saving JSON with Unicode characters (Chinese)."""
        test_data = {
            "name": "张三",
            "dish": "宫保鸡丁",
            "ingredients": ["鸡肉", "花生米", "辣椒"]
        }
        file_path = "test_folder/unicode_test.json"

        # Save
        self.service.save_json(file_path, test_data)

        # Load
        loaded_data = self.service.load_json(file_path)

        self.assertEqual(loaded_data, test_data)
        self.assertEqual(loaded_data["name"], "张三")
        self.assertEqual(loaded_data["dish"], "宫保鸡丁")

    def test_save_json_update_existing(self):
        """Test updating an existing JSON file."""
        file_path = "test_folder/update_test.json"

        # Save initial data
        initial_data = {"version": 1, "name": "initial"}
        self.service.save_json(file_path, initial_data)

        # Update with new data
        updated_data = {"version": 2, "name": "updated"}
        result = self.service.save_json(file_path, updated_data)

        self.assertTrue(result)

        # Load and verify
        loaded_data = self.service.load_json(file_path)
        self.assertEqual(loaded_data["version"], 2)
        self.assertEqual(loaded_data["name"], "updated")

    def test_delete_file_existing(self):
        """Test deleting an existing file."""
        file_path = "test_folder/to_delete.json"
        test_data = {"test": "data"}

        # Create the file first
        self.service.save_json(file_path, test_data)
        full_path = self.service._resolve_file_path(file_path)
        self.assertTrue(full_path.exists())

        # Delete it
        result = self.service.delete_file(file_path)

        self.assertTrue(result)
        self.assertFalse(full_path.exists())

    def test_delete_file_nonexistent(self):
        """Test deleting a non-existent file."""
        file_path = "test_folder/nonexistent.json"

        result = self.service.delete_file(file_path)

        self.assertFalse(result)

    def test_list_files_in_folder_with_files(self):
        """Test listing files in a folder with multiple files."""
        folder_path = "test_folder"

        # Create multiple files
        self.service.save_json(f"{folder_path}/file1.json", {"id": 1})
        self.service.save_json(f"{folder_path}/file2.json", {"id": 2})
        self.service.save_json(f"{folder_path}/file3.json", {"id": 3})

        # List files
        files = self.service.list_files_in_folder(folder_path)

        self.assertEqual(len(files), 3)
        self.assertIn('file1.json', files)
        self.assertIn('file2.json', files)
        self.assertIn('file3.json', files)

    def test_list_files_in_folder_empty(self):
        """Test listing files in an empty folder."""
        folder_path = "empty_folder"
        self.service.get_or_create_folder(folder_path)

        files = self.service.list_files_in_folder(folder_path)

        self.assertEqual(len(files), 0)
        self.assertEqual(files, [])

    def test_list_files_in_folder_nonexistent(self):
        """Test listing files in a non-existent folder."""
        files = self.service.list_files_in_folder("nonexistent_folder")

        self.assertEqual(files, [])

    def test_get_default_data_family_profile(self):
        """Test getting default family profile data."""
        result = self.service._get_default_data('test/family_profile.json')

        self.assertIn('chat_id', result)
        self.assertIn('family_members', result)
        self.assertIn('shared_dietary_habits', result)
        self.assertIn('cooking_preferences', result)
        self.assertIn('nutrition_needs', result)
        self.assertIn('ingredient_inventory', result)

    def test_get_default_data_meal_plans(self):
        """Test getting default meal plans data."""
        result = self.service._get_default_data('test/meal_plans.json')

        self.assertIn('current_week', result)
        self.assertIn('history', result)
        self.assertEqual(result['history'], [])

    def test_get_default_data_conversation_history(self):
        """Test getting default conversation history data."""
        result = self.service._get_default_data('test/conversation_history.json')

        self.assertIn('interactions', result)
        self.assertIn('metadata', result)
        self.assertEqual(result['interactions'], [])
        self.assertIn('total_messages', result['metadata'])

    def test_get_default_data_cooking_feedback(self):
        """Test getting default cooking feedback data."""
        result = self.service._get_default_data('test/cooking_feedback.json')

        self.assertIn('recipes_completed', result)
        self.assertIn('optimization_notes', result)
        self.assertIn('stats', result)
        self.assertEqual(result['stats']['total_dishes_cooked'], 0)

    def test_cleanup_method(self):
        """Test the cleanup method removes all test data."""
        # Create some files
        self.service.save_json('folder1/test1.json', {"data": 1})
        self.service.save_json('folder2/test2.json', {"data": 2})

        # Verify they exist
        self.assertTrue(self.service.base_path.exists())

        # Cleanup
        self.service.cleanup()

        # Verify removed
        self.assertFalse(self.service.base_path.exists())

    def test_data_persistence_across_operations(self):
        """Test that data persists correctly across multiple save/load operations."""
        file_path = "persistence_test/data.json"

        # Initial save
        data_v1 = {"version": 1, "items": ["a", "b"]}
        self.service.save_json(file_path, data_v1)

        # Load and verify
        loaded_v1 = self.service.load_json(file_path)
        self.assertEqual(loaded_v1, data_v1)

        # Update
        data_v2 = {"version": 2, "items": ["a", "b", "c"], "new_field": "value"}
        self.service.save_json(file_path, data_v2)

        # Load and verify update
        loaded_v2 = self.service.load_json(file_path)
        self.assertEqual(loaded_v2, data_v2)
        self.assertEqual(len(loaded_v2["items"]), 3)
        self.assertIn("new_field", loaded_v2)

    def test_complex_nested_data_structures(self):
        """Test handling of complex nested data structures."""
        complex_data = {
            "family_members": {
                "user_123": {
                    "name": "张三",
                    "preferences": {
                        "allergies": ["花生", "海鲜"],
                        "likes": ["川菜", "粤菜"],
                        "cooking_level": {
                            "skill": "intermediate",
                            "experience_years": 5
                        }
                    }
                }
            },
            "meal_plan": {
                "week_1": {
                    "monday": {
                        "breakfast": ["豆浆", "油条"],
                        "lunch": ["宫保鸡丁", "米饭"],
                        "dinner": ["番茄炒蛋", "白菜汤"]
                    }
                }
            }
        }

        file_path = "complex/nested_data.json"
        self.service.save_json(file_path, complex_data)
        loaded_data = self.service.load_json(file_path)

        self.assertEqual(loaded_data, complex_data)
        self.assertEqual(loaded_data["family_members"]["user_123"]["name"], "张三")
        self.assertEqual(len(loaded_data["family_members"]["user_123"]["preferences"]["allergies"]), 2)


if __name__ == '__main__':
    unittest.main()
