"""
Unit tests for crown generator module.
"""

import unittest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from crown_generator import generate_crown_image, crown_to_opencv
from PIL import Image
import numpy as np


class TestCrownGenerator(unittest.TestCase):
    """Test cases for crown generator."""

    def test_generate_crown_image(self):
        """Test crown image generation."""
        crown = generate_crown_image(width=500, height=300)
        
        self.assertIsInstance(crown, Image.Image)
        self.assertEqual(crown.size, (500, 300))
        self.assertEqual(crown.mode, 'RGBA')

    def test_generate_crown_custom_size(self):
        """Test crown generation with custom size."""
        crown = generate_crown_image(width=800, height=400)
        
        self.assertEqual(crown.size, (800, 400))

    def test_crown_to_opencv(self):
        """Test conversion to OpenCV format."""
        crown = generate_crown_image(500, 300)
        crown_cv = crown_to_opencv(crown)
        
        self.assertIsInstance(crown_cv, np.ndarray)
        self.assertEqual(len(crown_cv.shape), 3)
        self.assertEqual(crown_cv.shape[2], 4)  # BGRA

    def test_crown_has_transparency(self):
        """Test that crown has transparency."""
        crown = generate_crown_image(500, 300)
        crown_array = np.array(crown)
        
        # Check that there are transparent pixels
        alpha_channel = crown_array[:, :, 3]
        has_transparency = np.any(alpha_channel < 255)
        self.assertTrue(has_transparency)


if __name__ == '__main__':
    unittest.main()

