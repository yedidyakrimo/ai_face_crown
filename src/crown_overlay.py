"""
Crown Overlay Module
Handles crown transformation (rotation, scaling) and alpha blending onto video frames.
"""

import cv2
import numpy as np
import logging
from typing import Tuple, Optional, Dict
from PIL import Image
from collections import OrderedDict
from config_loader import get_config

logger = logging.getLogger(__name__)


class CrownOverlay:
    """Manages crown transformation and overlay on video frames."""

    def __init__(self, crown_image_pil: Image.Image, config_path: Optional[str] = None):
        """
        Initialize the crown overlay system.

        Args:
            crown_image_pil: PIL Image object of the crown (RGBA)
            config_path: Optional path to config file
        """
        self.config = get_config(config_path)
        perf_config = self.config.get_section('performance')
        smoothing_config = self.config.get_section('smoothing')

        # Convert PIL image to OpenCV format (BGRA)
        self.original_crown = self._pil_to_opencv(crown_image_pil)
        self.original_height, self.original_width = self.original_crown.shape[:2]

        # Caching for transformations
        self.enable_caching = perf_config.get('enable_caching', True)
        self.cache_size = perf_config.get('cache_size', 50)
        self.cache: OrderedDict = OrderedDict()
        self.min_rotation_threshold = smoothing_config.get('min_rotation_threshold', 0.5)

        logger.info(f"Crown overlay initialized (caching: {self.enable_caching})")

    def _pil_to_opencv(self, pil_image: Image.Image) -> np.ndarray:
        """
        Convert PIL Image to OpenCV format.

        Args:
            pil_image: PIL Image (RGBA)

        Returns:
            np.ndarray: OpenCV image (BGRA)
        """
        try:
            # Convert to numpy array
            crown_array = np.array(pil_image)

            # Convert RGBA to BGRA
            if crown_array.shape[2] == 4:
                crown_bgra = crown_array[:, :, [2, 1, 0, 3]]
            else:
                # If no alpha channel, add one
                b, g, r = crown_array[:, :, 0], crown_array[:, :, 1], crown_array[:, :, 2]
                alpha = np.ones(b.shape, dtype=b.dtype) * 255
                crown_bgra = np.dstack([b, g, r, alpha])

            return crown_bgra.astype(np.uint8)
        except Exception as e:
            logger.error(f"Error converting PIL to OpenCV: {e}")
            raise

    def transform_crown(self, rotation: float = 0.0, scale: float = 1.0, 
                       pitch: float = 0.0, face_width: float = 0.0) -> np.ndarray:
        """
        Apply rotation, scaling, and perspective transformation to the crown with caching.

        Args:
            rotation: Rotation angle in degrees (yaw - left/right tilt)
            scale: Scale factor
            pitch: Pitch angle in degrees (up/down tilt) for perspective
            face_width: Face width in pixels for perspective calculation

        Returns:
            np.ndarray: Transformed crown image (BGRA)
        """
        # Check cache first
        if self.enable_caching:
            cache_key = (round(rotation, 1), round(scale, 2), round(pitch, 1))
            if cache_key in self.cache:
                # Move to end (most recently used)
                self.cache.move_to_end(cache_key)
                return self.cache[cache_key]

        # Start with original crown
        crown = self.original_crown.copy()

        # Apply scaling first
        if scale != 1.0:
            new_width = int(self.original_width * scale)
            new_height = int(self.original_height * scale)
            crown = cv2.resize(crown, (new_width, new_height),
                             interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR)

        # Apply perspective transformation if pitch is significant
        if abs(pitch) > 2.0:
            crown = self._apply_perspective(crown, pitch, face_width)

        # Apply rotation if needed
        if abs(rotation) > self.min_rotation_threshold:
            crown = self._rotate_image(crown, rotation)

        # Cache the result
        if self.enable_caching:
            cache_key = (round(rotation, 1), round(scale, 2), round(pitch, 1))
            self.cache[cache_key] = crown.copy()
            # Limit cache size
            if len(self.cache) > self.cache_size:
                self.cache.popitem(last=False)  # Remove oldest

        return crown

    def _apply_perspective(self, image: np.ndarray, pitch: float, face_width: float) -> np.ndarray:
        """
        Apply perspective transformation based on pitch angle.
        
        Args:
            image: Input image (BGRA)
            pitch: Pitch angle in degrees
            face_width: Face width for scaling perspective effect
            
        Returns:
            Transformed image
        """
        try:
            h, w = image.shape[:2]
            
            # Convert pitch to perspective factor
            # Positive pitch (head up) = top wider, negative (head down) = bottom wider
            pitch_rad = np.radians(pitch)
            perspective_factor = np.tan(pitch_rad) * 0.1  # Scale factor for perspective
            
            # Define source points (corners of image)
            src_points = np.float32([
                [0, 0],           # Top-left
                [w, 0],           # Top-right
                [w, h],           # Bottom-right
                [0, h]            # Bottom-left
            ])
            
            # Define destination points with perspective
            # Adjust top or bottom based on pitch
            if pitch > 0:  # Head up - top wider
                dst_points = np.float32([
                    [-w * perspective_factor, 0],
                    [w * (1 + perspective_factor), 0],
                    [w, h],
                    [0, h]
                ])
            else:  # Head down - bottom wider
                dst_points = np.float32([
                    [0, 0],
                    [w, 0],
                    [w * (1 - perspective_factor), h],
                    [w * perspective_factor, h]
                ])
            
            # Get perspective transformation matrix
            matrix = cv2.getPerspectiveTransform(src_points, dst_points)
            
            # Calculate new dimensions
            new_w = int(w * (1 + abs(perspective_factor)))
            new_h = h
            
            # Apply perspective transformation
            transformed = cv2.warpPerspective(
                image,
                matrix,
                (new_w, new_h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0, 0)
            )
            
            return transformed
        except Exception as e:
            logger.error(f"Error applying perspective: {e}")
            return image

    def _rotate_image(self, image: np.ndarray, angle: float) -> np.ndarray:
        """
        Rotate image around its center with proper bounding box expansion.

        Args:
            image: Input image (BGRA)
            angle: Rotation angle in degrees

        Returns:
            np.ndarray: Rotated image
        """
        try:
            h, w = image.shape[:2]
            center = (w // 2, h // 2)

            # Get rotation matrix
            rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)

            # Calculate new bounding box dimensions to prevent clipping
            cos = abs(rotation_matrix[0, 0])
            sin = abs(rotation_matrix[0, 1])

            new_width = int((h * sin) + (w * cos))
            new_height = int((h * cos) + (w * sin))

            # Adjust the rotation matrix to account for translation
            rotation_matrix[0, 2] += (new_width / 2) - center[0]
            rotation_matrix[1, 2] += (new_height / 2) - center[1]

            # Perform rotation with transparent border
            rotated = cv2.warpAffine(
                image,
                rotation_matrix,
                (new_width, new_height),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0, 0)
            )

            return rotated
        except Exception as e:
            logger.error(f"Error rotating image: {e}")
            return image

    def overlay_crown(self, frame: np.ndarray, crown: np.ndarray, position: Tuple[int, int],
                     add_shadow: bool = True, shadow_offset: int = 5) -> np.ndarray:
        """
        Overlay the crown on the frame using alpha blending with optional shadow.

        Args:
            frame: Background image (BGR)
            crown: Crown image (BGRA with alpha channel)
            position: (x, y) position to place crown center
            add_shadow: Whether to add shadow on the face
            shadow_offset: Vertical offset for shadow

        Returns:
            np.ndarray: Frame with crown overlaid
        """
        try:
            # Get crown dimensions
            crown_h, crown_w = crown.shape[:2]
            frame_h, frame_w = frame.shape[:2]

            # Calculate top-left corner position (position is center of crown)
            x = position[0] - crown_w // 2
            y = position[1] - crown_h // 2

            # Add shadow on face if enabled
            if add_shadow:
                frame = self._add_face_shadow(frame, position, crown_w, shadow_offset)

            # Calculate the region of interest bounds
            # Handle cases where crown extends beyond frame
            x1 = max(0, x)
            y1 = max(0, y)
            x2 = min(frame_w, x + crown_w)
            y2 = min(frame_h, y + crown_h)

            # Calculate corresponding region in crown image
            crown_x1 = max(0, -x)
            crown_y1 = max(0, -y)
            crown_x2 = crown_x1 + (x2 - x1)
            crown_y2 = crown_y1 + (y2 - y1)

            # Check if there's any overlap
            if x2 <= x1 or y2 <= y1:
                return frame  # No overlap, return original frame

            # Extract the region of interest from the frame
            roi = frame[y1:y2, x1:x2]

            # Extract the corresponding region from the crown
            crown_roi = crown[crown_y1:crown_y2, crown_x1:crown_x2]

            # Ensure shapes match (they should, but just in case)
            if roi.shape[:2] != crown_roi.shape[:2]:
                return frame

            # Alpha blending with soft edges
            # Extract alpha channel and normalize to 0-1
            alpha = crown_roi[:, :, 3] / 255.0
            alpha = alpha[:, :, np.newaxis]  # Add channel dimension

            # Blend the images
            blended = (alpha * crown_roi[:, :, :3] + (1 - alpha) * roi).astype(np.uint8)

            # Place the blended region back into the frame
            frame[y1:y2, x1:x2] = blended

            return frame
        except Exception as e:
            logger.error(f"Error overlaying crown: {e}")
            return frame

    def _add_face_shadow(self, frame: np.ndarray, crown_position: Tuple[int, int],
                        crown_width: int, shadow_offset: int) -> np.ndarray:
        """
        Add a shadow from the crown onto the face.
        
        Args:
            frame: Background image (BGR)
            crown_position: (x, y) position of crown center
            crown_width: Width of the crown
            shadow_offset: Vertical offset for shadow
            
        Returns:
            Frame with shadow added
        """
        try:
            # Create shadow ellipse
            shadow_x, shadow_y = crown_position
            shadow_y += shadow_offset  # Move shadow down
            
            # Shadow dimensions (wider and flatter than crown)
            shadow_width = int(crown_width * 0.9)
            shadow_height = int(crown_width * 0.15)
            
            # Create shadow mask
            shadow_mask = np.zeros((frame.shape[0], frame.shape[1]), dtype=np.float32)
            
            # Draw ellipse for shadow
            cv2.ellipse(
                shadow_mask,
                (shadow_x, shadow_y),
                (shadow_width // 2, shadow_height // 2),
                0, 0, 360,
                1.0, -1
            )
            
            # Apply Gaussian blur for soft shadow
            shadow_mask = cv2.GaussianBlur(shadow_mask, (21, 21), 0)
            
            # Darken the area under shadow
            shadow_intensity = 0.3  # How dark the shadow is
            for c in range(3):  # For each color channel
                frame[:, :, c] = np.clip(
                    frame[:, :, c] * (1 - shadow_mask * shadow_intensity),
                    0, 255
                ).astype(np.uint8)
            
            return frame
        except Exception as e:
            logger.error(f"Error adding face shadow: {e}")
            return frame


if __name__ == "__main__":
    # Test the crown overlay
    from crown_generator import generate_crown_image
    import time

    print("Testing crown overlay...")

    # Generate crown
    crown_pil = generate_crown_image(500, 300)
    overlay = CrownOverlay(crown_pil)

    # Open webcam
    cap = cv2.VideoCapture(0)

    print("Press 'q' to quit")
    print("Watch the crown rotate and scale!")

    angle = 0
    scale = 1.0
    scale_direction = 0.01

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Flip for mirror effect
        frame = cv2.flip(frame, 1)

        # Animate rotation and scale
        angle = (angle + 1) % 360
        scale += scale_direction
        if scale >= 1.5 or scale <= 0.5:
            scale_direction *= -1

        # Transform crown
        transformed_crown = overlay.transform_crown(rotation=angle, scale=scale)

        # Overlay at center of frame
        h, w = frame.shape[:2]
        position = (w // 2, h // 3)
        frame = overlay.overlay_crown(frame, transformed_crown, position)

        # Display info
        info_text = f"Rotation: {angle}°, Scale: {scale:.2f}"
        cv2.putText(frame, info_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.imshow('Crown Overlay Test', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Test complete")
