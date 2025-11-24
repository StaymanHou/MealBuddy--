"""
Unit tests for GoogleDriveService.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json
import io

from meal_buddy.storage.google_drive_service import GoogleDriveService
from meal_buddy.storage.default_schemas import get_default_data


@pytest.fixture
def google_drive_setup():
    """Set up test fixtures."""
    # Mock the credentials and service
    with patch('meal_buddy.storage.google_drive_service.Credentials') as mock_creds, \
         patch('meal_buddy.storage.google_drive_service.build') as mock_build:

        mock_creds.from_authorized_user_file.return_value = Mock()
        mock_build.return_value = Mock()

        service = GoogleDriveService('mock/path/token.json')
        mock_drive_service = service.service

        yield service, mock_drive_service


def test_initialization(google_drive_setup):
    """Test service initialization."""
    service, _ = google_drive_setup
    assert service is not None
    assert service.credentials_path == 'mock/path/token.json'
    assert isinstance(service._folder_cache, dict)


def test_get_or_create_folder_existing(google_drive_setup):
    """Test getting an existing folder."""
    service, mock_drive_service = google_drive_setup
    # Mock the API response for existing folder
    mock_drive_service.files().list().execute.return_value = {
        'files': [{'id': 'folder_123', 'name': 'test_folder'}]
    }

    folder_id = service.get_or_create_folder('test_folder')

    assert folder_id == 'folder_123'
    assert 'root:test_folder' in service._folder_cache


def test_get_or_create_folder_new(google_drive_setup):
    """Test creating a new folder."""
    service, mock_drive_service = google_drive_setup
    # Mock API responses
    mock_drive_service.files().list().execute.return_value = {
        'files': []  # Folder doesn't exist
    }
    mock_drive_service.files().create().execute.return_value = {
        'id': 'new_folder_456'
    }

    folder_id = service.get_or_create_folder('new_folder')

    assert folder_id == 'new_folder_456'
    assert 'root:new_folder' in service._folder_cache


def test_get_or_create_folder_with_parent(google_drive_setup):
    """Test creating folder with parent."""
    service, mock_drive_service = google_drive_setup
    # Mock API responses
    mock_drive_service.files().list().execute.return_value = {
        'files': []
    }
    mock_drive_service.files().create().execute.return_value = {
        'id': 'child_folder_789'
    }

    folder_id = service.get_or_create_folder('child', parent_id='parent_123')

    assert folder_id == 'child_folder_789'
    assert 'parent_123:child' in service._folder_cache


def test_save_json_new_file(google_drive_setup):
    """Test saving a new JSON file."""
    service, mock_drive_service = google_drive_setup
    test_data = {"key": "value", "count": 10}

    # Mock folder creation
    mock_drive_service.files().list().execute.return_value = {
        'files': [{'id': 'folder_123'}]
    }

    # Mock file doesn't exist
    with patch.object(service, '_get_file_id', return_value=None):
        # Mock file creation
        mock_drive_service.files().create().execute.return_value = {
            'id': 'new_file_123'
        }

        result = service.save_json('test_folder/test.json', test_data)

        assert result is True


def test_save_json_update_existing(google_drive_setup):
    """Test updating an existing JSON file."""
    service, mock_drive_service = google_drive_setup
    test_data = {"key": "updated_value"}

    # Mock file exists
    with patch.object(service, '_get_file_id', return_value='existing_file_123'):
        with patch.object(service, '_ensure_parent_folder', return_value='folder_123'):
            mock_drive_service.files().update().execute.return_value = {}

            result = service.save_json('test_folder/test.json', test_data)

            assert result is True


def test_get_default_data_family_profile():
    """Test getting default family profile data."""
    result = get_default_data('test/family_profile.json')

    assert 'chat_id' in result
    assert 'family_members' in result
    assert 'shared_dietary_habits' in result
    assert 'cooking_preferences' in result


def test_get_default_data_meal_plans():
    """Test getting default meal plans data."""
    result = get_default_data('test/meal_plans.json')

    assert 'current_week' in result
    assert 'history' in result


def test_get_default_data_conversation_history():
    """Test getting default conversation history data."""
    result = get_default_data('test/conversation_history.json')

    assert 'interactions' in result
    assert 'metadata' in result


def test_get_default_data_cooking_feedback():
    """Test getting default cooking feedback data."""
    result = get_default_data('test/cooking_feedback.json')

    assert 'recipes_completed' in result
    assert 'optimization_notes' in result
    assert 'stats' in result


def test_delete_file_existing(google_drive_setup):
    """Test deleting an existing file."""
    service, mock_drive_service = google_drive_setup
    with patch.object(service, '_get_file_id', return_value='file_to_delete'):
        mock_drive_service.files().delete().execute.return_value = {}

        result = service.delete_file('test_folder/test.json')

        assert result is True


def test_delete_file_nonexistent(google_drive_setup):
    """Test deleting a non-existent file."""
    service, _ = google_drive_setup
    with patch.object(service, '_get_file_id', return_value=None):
        result = service.delete_file('test_folder/nonexistent.json')

        assert result is False


def test_list_files_in_folder(google_drive_setup):
    """Test listing files in a folder."""
    service, mock_drive_service = google_drive_setup
    # Mock folder exists
    mock_drive_service.files().list().execute.side_effect = [
        {'files': [{'id': 'folder_123'}]},  # Folder lookup
        {'files': [  # Files in folder
            {'id': 'file1', 'name': 'file1.json', 'mimeType': 'application/json'},
            {'id': 'file2', 'name': 'file2.json', 'mimeType': 'application/json'}
        ]}
    ]

    files = service.list_files_in_folder('test_folder')

    assert len(files) == 2
    assert 'file1.json' in files
    assert 'file2.json' in files
