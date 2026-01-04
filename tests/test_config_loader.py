"""
Unit tests for config loader module.
"""

import unittest
import sys
import os
import tempfile
import yaml

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from config_loader import ConfigLoader


class TestConfigLoader(unittest.TestCase):
    """Test cases for config loader."""

    def test_default_config(self):
        """Test default configuration loading."""
        loader = ConfigLoader()
        
        # Test that default values are loaded
        crown_width = loader.get('crown.width')
        self.assertIsNotNone(crown_width)
        self.assertEqual(crown_width, 500)

    def test_get_value(self):
        """Test getting configuration values."""
        loader = ConfigLoader()
        
        width = loader.get('crown.width')
        self.assertEqual(width, 500)
        
        # Test non-existent key
        value = loader.get('nonexistent.key', 'default')
        self.assertEqual(value, 'default')

    def test_get_section(self):
        """Test getting configuration section."""
        loader = ConfigLoader()
        
        crown_section = loader.get_section('crown')
        self.assertIsInstance(crown_section, dict)
        self.assertIn('width', crown_section)

    def test_custom_config_file(self):
        """Test loading custom config file."""
        # Create temporary config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config_data = {
                'crown': {
                    'width': 800,
                    'height': 400
                }
            }
            yaml.dump(config_data, f)
            temp_path = f.name
        
        try:
            loader = ConfigLoader(config_path=temp_path)
            width = loader.get('crown.width')
            self.assertEqual(width, 800)
        finally:
            os.unlink(temp_path)

    def test_nested_path(self):
        """Test getting nested configuration values."""
        loader = ConfigLoader()
        
        # Test nested path
        value = loader.get('face_tracking.min_face_detection_confidence')
        self.assertIsNotNone(value)
        self.assertIsInstance(value, (int, float))


if __name__ == '__main__':
    unittest.main()

