"""
Unit tests for smoothing filter module.
"""

import unittest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from smoothing_filter import SmoothingFilter


class TestSmoothingFilter(unittest.TestCase):
    """Test cases for smoothing filter."""

    def test_initial_state(self):
        """Test initial filter state."""
        filter_obj = SmoothingFilter(alpha=0.7)
        
        self.assertIsNone(filter_obj.position)
        self.assertIsNone(filter_obj.rotation)
        self.assertIsNone(filter_obj.scale)

    def test_position_smoothing(self):
        """Test position smoothing."""
        filter_obj = SmoothingFilter(alpha=0.7)
        
        # First update should set value directly
        pos1 = filter_obj.update_position((100, 200))
        self.assertEqual(pos1, (100, 200))
        
        # Second update should smooth
        pos2 = filter_obj.update_position((110, 210))
        self.assertNotEqual(pos2, (110, 210))  # Should be smoothed
        self.assertAlmostEqual(pos2[0], 103.0, places=1)  # 0.7*100 + 0.3*110

    def test_rotation_smoothing(self):
        """Test rotation smoothing."""
        filter_obj = SmoothingFilter(alpha=0.7)
        
        # First update
        rot1 = filter_obj.update_rotation(45.0)
        self.assertEqual(rot1, 45.0)
        
        # Second update
        rot2 = filter_obj.update_rotation(50.0)
        self.assertNotEqual(rot2, 50.0)  # Should be smoothed

    def test_scale_smoothing(self):
        """Test scale smoothing."""
        filter_obj = SmoothingFilter(alpha=0.7)
        
        # First update
        scale1 = filter_obj.update_scale(1.0)
        self.assertEqual(scale1, 1.0)
        
        # Second update
        scale2 = filter_obj.update_scale(1.5)
        self.assertNotEqual(scale2, 1.5)  # Should be smoothed
        self.assertGreater(scale2, 1.0)
        self.assertLess(scale2, 1.5)

    def test_reset(self):
        """Test filter reset."""
        filter_obj = SmoothingFilter(alpha=0.7)
        
        filter_obj.update_position((100, 200))
        filter_obj.update_rotation(45.0)
        filter_obj.update_scale(1.5)
        
        filter_obj.reset()
        
        self.assertIsNone(filter_obj.position)
        self.assertIsNone(filter_obj.rotation)
        self.assertIsNone(filter_obj.scale)

    def test_alpha_clamping(self):
        """Test that alpha is clamped to 0-1."""
        filter_obj1 = SmoothingFilter(alpha=-0.5)  # Should be clamped to 0
        filter_obj2 = SmoothingFilter(alpha=1.5)   # Should be clamped to 1
        
        self.assertEqual(filter_obj1.alpha, 0.0)
        self.assertEqual(filter_obj2.alpha, 1.0)


if __name__ == '__main__':
    unittest.main()

