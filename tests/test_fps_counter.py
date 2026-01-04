"""
Unit tests for FPS counter module.
"""

import unittest
import sys
import os
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from fps_counter import FPSCounter


class TestFPSCounter(unittest.TestCase):
    """Test cases for FPS counter."""

    def test_initial_state(self):
        """Test initial FPS counter state."""
        counter = FPSCounter()
        
        self.assertEqual(counter.current_fps, 0.0)
        self.assertEqual(len(counter.frame_times), 0)

    def test_fps_update(self):
        """Test FPS calculation."""
        counter = FPSCounter(window_size=5)
        
        # Simulate frames
        for _ in range(5):
            counter.update()
            time.sleep(0.01)  # Small delay
        
        fps = counter.get_fps()
        self.assertGreater(fps, 0.0)
        self.assertLess(fps, 200.0)  # Should be reasonable

    def test_reset(self):
        """Test FPS counter reset."""
        counter = FPSCounter()
        
        counter.update()
        counter.update()
        
        counter.reset()
        
        self.assertEqual(counter.current_fps, 0.0)
        self.assertEqual(len(counter.frame_times), 0)
        self.assertIsNone(counter.last_time)

    def test_window_size(self):
        """Test that window size is respected."""
        counter = FPSCounter(window_size=3)
        
        # Add more frames than window size
        for _ in range(10):
            counter.update()
        
        # Should only keep last 3
        self.assertLessEqual(len(counter.frame_times), 3)


if __name__ == '__main__':
    unittest.main()

