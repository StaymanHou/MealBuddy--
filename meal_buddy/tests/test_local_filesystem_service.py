"""
Unit tests for LocalFileSystemService.
"""

import pytest
import json
import os
import tempfile
import shutil
from pathlib import Path

from meal_buddy.storage.local_filesystem_service import LocalFileSystemService
from meal_buddy.storage.default_schemas import get_default_data


@pytest.fixture
def local_service():
    """Set up test fixtures with a temporary directory."""
    # Create a temporary directory for tests
    test_dir = tempfile.mkdtemp(prefix='mealbuddy_test_')
    service = LocalFileSystemService(base_path=test_dir)

    yield service

    # Clean up: Remove the temporary directory and all its contents
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir)


def test_initialization(local_service):
    """Test service initialization."""
    assert local_service is not None
    assert os.path.exists(str(local_service.base_path))


def test_initialization_with_auto_path():
    """Test service initialization with automatic path generation."""
    service = LocalFileSystemService()
    assert service is not None
    assert service.base_path.exists()
    # Clean up
    service.cleanup()


def test_get_or_create_folder_new(local_service):
    """Test creating a new folder."""
    folder_path = local_service.get_or_create_folder('test_folder')

    assert os.path.exists(folder_path)
    assert os.path.isdir(folder_path)
    assert 'test_folder' in folder_path


def test_get_or_create_folder_existing(local_service):
    """Test getting an existing folder."""
    # Create folder first
    folder_path1 = local_service.get_or_create_folder('existing_folder')

    # Get it again
    folder_path2 = local_service.get_or_create_folder('existing_folder')

    assert folder_path1 == folder_path2
    assert os.path.exists(folder_path2)


def test_get_or_create_folder_with_parent(local_service):
    """Test creating folder with parent."""
    parent_path = local_service.get_or_create_folder('parent_folder')
    child_path = local_service.get_or_create_folder('child_folder', parent_id=parent_path)

    assert os.path.exists(child_path)
    assert 'parent_folder' in child_path
    assert 'child_folder' in child_path


def test_get_or_create_folder_nested_hierarchy(local_service):
    """Test creating deeply nested folder hierarchy."""
    parent = local_service.get_or_create_folder('level1')
    child1 = local_service.get_or_create_folder('level2', parent_id=parent)
    child2 = local_service.get_or_create_folder('level3', parent_id=child1)

    assert os.path.exists(child2)
    assert 'level1' in child2
    assert 'level2' in child2
    assert 'level3' in child2


def test_save_json_new_file(local_service):
    """Test saving a new JSON file."""
    test_data = {"key": "value", "count": 42, "nested": {"data": "here"}}
    file_path = "test_folder/test.json"

    result = local_service.save_json(file_path, test_data)

    assert result is True
    # Verify file exists
    full_path = local_service._resolve_file_path(file_path)
    assert full_path.exists()


def test_save_json_creates_parent_folders(local_service):
    """Test that save_json creates parent folders automatically."""
    test_data = {"test": "data"}
    file_path = "folder1/folder2/folder3/test.json"

    result = local_service.save_json(file_path, test_data)

    assert result is True
    full_path = local_service._resolve_file_path(file_path)
    assert full_path.exists()
    assert full_path.parent.exists()


def test_load_json_existing_file(local_service):
    """Test loading an existing JSON file."""
    test_data = {"key": "value", "count": 42, "list": [1, 2, 3]}
    file_path = "test_folder/test.json"

    # Save first
    local_service.save_json(file_path, test_data)

    # Load it back
    loaded_data = local_service.load_json(file_path)

    assert loaded_data == test_data
    assert loaded_data["key"] == "value"
    assert loaded_data["count"] == 42
    assert loaded_data["list"] == [1, 2, 3]


def test_load_json_nonexistent_file_returns_default(local_service):
    """Test loading a non-existent file returns default data."""
    file_path = "nonexistent/family_profile.json"

    result = local_service.load_json(file_path)

    # Should return default profile structure
    assert 'chat_id' in result
    assert 'family_members' in result
    assert 'shared_dietary_habits' in result


def test_load_json_with_unicode(local_service):
    """Test loading and saving JSON with Unicode characters (Chinese)."""
    test_data = {
        "name": "张三",
        "dish": "宫保鸡丁",
        "ingredients": ["鸡肉", "花生米", "辣椒"]
    }
    file_path = "test_folder/unicode_test.json"

    # Save
    local_service.save_json(file_path, test_data)

    # Load
    loaded_data = local_service.load_json(file_path)

    assert loaded_data == test_data
    assert loaded_data["name"] == "张三"
    assert loaded_data["dish"] == "宫保鸡丁"


def test_save_json_update_existing(local_service):
    """Test updating an existing JSON file."""
    file_path = "test_folder/update_test.json"

    # Save initial data
    initial_data = {"version": 1, "name": "initial"}
    local_service.save_json(file_path, initial_data)

    # Update with new data
    updated_data = {"version": 2, "name": "updated"}
    result = local_service.save_json(file_path, updated_data)

    assert result is True

    # Load and verify
    loaded_data = local_service.load_json(file_path)
    assert loaded_data["version"] == 2
    assert loaded_data["name"] == "updated"


def test_delete_file_existing(local_service):
    """Test deleting an existing file."""
    file_path = "test_folder/to_delete.json"
    test_data = {"test": "data"}

    # Create the file first
    local_service.save_json(file_path, test_data)
    full_path = local_service._resolve_file_path(file_path)
    assert full_path.exists()

    # Delete it
    result = local_service.delete_file(file_path)

    assert result is True
    assert not full_path.exists()


def test_delete_file_nonexistent(local_service):
    """Test deleting a non-existent file."""
    file_path = "test_folder/nonexistent.json"

    result = local_service.delete_file(file_path)

    assert result is False


def test_list_files_in_folder_with_files(local_service):
    """Test listing files in a folder with multiple files."""
    folder_path = "test_folder"

    # Create multiple files
    local_service.save_json(f"{folder_path}/file1.json", {"id": 1})
    local_service.save_json(f"{folder_path}/file2.json", {"id": 2})
    local_service.save_json(f"{folder_path}/file3.json", {"id": 3})

    # List files
    files = local_service.list_files_in_folder(folder_path)

    assert len(files) == 3
    assert 'file1.json' in files
    assert 'file2.json' in files
    assert 'file3.json' in files


def test_list_files_in_folder_empty(local_service):
    """Test listing files in an empty folder."""
    folder_path = "empty_folder"
    local_service.get_or_create_folder(folder_path)

    files = local_service.list_files_in_folder(folder_path)

    assert len(files) == 0
    assert files == []


def test_list_files_in_folder_nonexistent(local_service):
    """Test listing files in a non-existent folder."""
    files = local_service.list_files_in_folder("nonexistent_folder")

    assert files == []


def test_get_default_data_family_profile():
    """Test getting default family profile data."""
    result = get_default_data('test/family_profile.json')

    assert 'chat_id' in result
    assert 'family_members' in result
    assert 'shared_dietary_habits' in result
    assert 'cooking_preferences' in result
    assert 'nutrition_needs' in result
    assert 'ingredient_inventory' in result


def test_get_default_data_meal_plans():
    """Test getting default meal plans data."""
    result = get_default_data('test/meal_plans.json')

    assert 'current_week' in result
    assert 'history' in result
    assert result['history'] == []


def test_get_default_data_conversation_history():
    """Test getting default conversation history data."""
    result = get_default_data('test/conversation_history.json')

    assert 'interactions' in result
    assert 'metadata' in result
    assert result['interactions'] == []
    assert 'total_messages' in result['metadata']


def test_get_default_data_cooking_feedback():
    """Test getting default cooking feedback data."""
    result = get_default_data('test/cooking_feedback.json')

    assert 'recipes_completed' in result
    assert 'optimization_notes' in result
    assert 'stats' in result
    assert result['stats']['total_dishes_cooked'] == 0


def test_cleanup_method(local_service):
    """Test the cleanup method removes all test data."""
    # Create some files
    local_service.save_json('folder1/test1.json', {"data": 1})
    local_service.save_json('folder2/test2.json', {"data": 2})

    # Verify they exist
    assert local_service.base_path.exists()

    # Cleanup
    local_service.cleanup()

    # Verify removed
    assert not local_service.base_path.exists()


def test_data_persistence_across_operations(local_service):
    """Test that data persists correctly across multiple save/load operations."""
    file_path = "persistence_test/data.json"

    # Initial save
    data_v1 = {"version": 1, "items": ["a", "b"]}
    local_service.save_json(file_path, data_v1)

    # Load and verify
    loaded_v1 = local_service.load_json(file_path)
    assert loaded_v1 == data_v1

    # Update
    data_v2 = {"version": 2, "items": ["a", "b", "c"], "new_field": "value"}
    local_service.save_json(file_path, data_v2)

    # Load and verify update
    loaded_v2 = local_service.load_json(file_path)
    assert loaded_v2 == data_v2
    assert len(loaded_v2["items"]) == 3
    assert "new_field" in loaded_v2


def test_complex_nested_data_structures(local_service):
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
    local_service.save_json(file_path, complex_data)
    loaded_data = local_service.load_json(file_path)

    assert loaded_data == complex_data
    assert loaded_data["family_members"]["user_123"]["name"] == "张三"
    assert len(loaded_data["family_members"]["user_123"]["preferences"]["allergies"]) == 2
