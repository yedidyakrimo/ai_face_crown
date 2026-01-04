"""
Smoothing Filter Module
Implements exponential moving average filter for smooth tracking.
"""

from typing import Tuple, Optional
import numpy as np


class SmoothingFilter:
    """Exponential moving average filter for smooth tracking."""

    def __init__(self, alpha: float = 0.7):
        """
        Initialize smoothing filter.

        Args:
            alpha: Smoothing factor (0-1). Higher = more smoothing, lower = more responsive.
        """
        self.alpha = max(0.0, min(1.0, alpha))
        self.position: Optional[Tuple[float, float]] = None
        self.rotation: Optional[float] = None
        self.scale: Optional[float] = None

    def update_position(self, position: Tuple[float, float]) -> Tuple[float, float]:
        """
        Update and smooth position.

        Args:
            position: New position (x, y)

        Returns:
            Smoothed position (x, y)
        """
        if self.position is None:
            self.position = position
        else:
            x = self.alpha * self.position[0] + (1 - self.alpha) * position[0]
            y = self.alpha * self.position[1] + (1 - self.alpha) * position[1]
            self.position = (x, y)

        return self.position

    def update_rotation(self, rotation: float) -> float:
        """
        Update and smooth rotation angle.

        Args:
            rotation: New rotation angle in degrees

        Returns:
            Smoothed rotation angle
        """
        if self.rotation is None:
            self.rotation = rotation
        else:
            # Handle angle wrapping (e.g., -179 to 179)
            diff = rotation - self.rotation
            if diff > 180:
                diff -= 360
            elif diff < -180:
                diff += 360

            self.rotation = self.rotation + (1 - self.alpha) * diff

        return self.rotation

    def update_scale(self, scale: float) -> float:
        """
        Update and smooth scale factor.

        Args:
            scale: New scale factor

        Returns:
            Smoothed scale factor
        """
        if self.scale is None:
            self.scale = scale
        else:
            self.scale = self.alpha * self.scale + (1 - self.alpha) * scale

        return self.scale

    def reset(self) -> None:
        """Reset all filter values."""
        self.position = None
        self.rotation = None
        self.scale = None

