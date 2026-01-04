"""
Face Tracker Module
Uses MediaPipe Face Landmarker to track head position, rotation, and scale.
"""

import cv2
import mediapipe as mp
import numpy as np
import math
import os
import logging
from typing import Dict, List, Tuple, Optional, Any
from config_loader import get_config

logger = logging.getLogger(__name__)


class FaceTracker:
    """Tracks face landmarks and calculates head pose using MediaPipe."""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize MediaPipe Face Landmarker.

        Args:
            config_path: Optional path to config file
        """
        self.config = get_config(config_path)
        face_config = self.config.get_section('face_tracking')

        # Get the model path
        model_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "models",
            "face_landmarker.task"
        )

        # Check if model exists
        if not os.path.exists(model_path):
            error_msg = f"Face landmarker model not found at {model_path}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        try:
            # Create FaceLandmarker
            base_options = mp.tasks.BaseOptions(model_asset_path=model_path)
            options = mp.tasks.vision.FaceLandmarkerOptions(
                base_options=base_options,
                running_mode=mp.tasks.vision.RunningMode.VIDEO,
                num_faces=face_config.get('max_faces', 1),
                min_face_detection_confidence=face_config.get('min_face_detection_confidence', 0.5),
                min_face_presence_confidence=face_config.get('min_face_presence_confidence', 0.5),
                min_tracking_confidence=face_config.get('min_tracking_confidence', 0.5)
            )
            self.landmarker = mp.tasks.vision.FaceLandmarker.create_from_options(options)
            logger.info("Face landmarker initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize face landmarker: {e}")
            raise

        # Frame counter for VIDEO mode
        self.frame_timestamp_ms = 0

        # Critical landmarks for crown positioning
        self.FOREHEAD_CENTER = 10
        self.LEFT_TEMPLE = 109
        self.RIGHT_TEMPLE = 338
        self.CHIN = 152
        self.NOSE_TIP = 1

        # Configuration values
        self.crown_offset_ratio = face_config.get('crown_offset_ratio', 0.12)
        self.reference_face_width = face_config.get('reference_face_width', 150.0)
        self.min_scale = face_config.get('min_scale', 0.3)
        self.max_scale = face_config.get('max_scale', 3.0)
        self.max_faces = face_config.get('max_faces', 1)

    def process_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Process a frame and detect face landmarks.

        Args:
            frame: BGR image from webcam

        Returns:
            dict: {
                'detected': bool,
                'faces': List of face data dicts, each with:
                    'position': (x, y) in pixels,
                    'rotation': angle in degrees,
                    'scale': scale factor,
                    'landmarks': MediaPipe landmarks object
            }
        """
        try:
            # Convert BGR to RGB for MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Create MediaPipe Image
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

            # Increment timestamp (assuming ~30 FPS)
            target_fps = self.config.get('performance.target_fps', 30)
            self.frame_timestamp_ms += int(1000 / target_fps)

            # Detect landmarks
            results = self.landmarker.detect_for_video(mp_image, self.frame_timestamp_ms)

            if not results.face_landmarks or len(results.face_landmarks) == 0:
                return {'detected': False, 'faces': []}

            # Process all detected faces (up to max_faces)
            faces_data: List[Dict[str, Any]] = []
            h, w = frame.shape[:2]

            for i, face_landmarks in enumerate(results.face_landmarks[:self.max_faces]):
                try:
                    position = self._calculate_crown_position(face_landmarks, w, h)
                    rotation = self._calculate_head_rotation(face_landmarks)
                    scale = self._calculate_scale(face_landmarks, w, h)

                    faces_data.append({
                        'position': position,
                        'rotation': rotation,
                        'scale': scale,
                        'landmarks': face_landmarks
                    })
                except Exception as e:
                    logger.warning(f"Error processing face {i}: {e}")
                    continue

            return {
                'detected': len(faces_data) > 0,
                'faces': faces_data
            }

        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            return {'detected': False, 'faces': []}

    def _calculate_crown_position(self, landmarks: List, frame_width: int, frame_height: int) -> Tuple[int, int]:
        """
        Calculate the position where the crown should be placed.

        Args:
            landmarks: MediaPipe face landmarks (list of landmarks)
            frame_width: Width of the frame
            frame_height: Height of the frame

        Returns:
            tuple: (x, y) position in pixels
        """
        # Get key landmarks
        forehead_center = landmarks[self.FOREHEAD_CENTER]
        left_temple = landmarks[self.LEFT_TEMPLE]
        right_temple = landmarks[self.RIGHT_TEMPLE]
        chin = landmarks[self.CHIN]

        # Calculate horizontal position (centered between temples)
        crown_x = (left_temple.x + right_temple.x) / 2
        crown_x_px = int(crown_x * frame_width)

        # Calculate vertical position (above forehead)
        # First, calculate face height
        face_height = abs(forehead_center.y - chin.y)

        # Position crown above forehead using configurable offset
        crown_offset = face_height * self.crown_offset_ratio
        crown_y = forehead_center.y - crown_offset
        crown_y_px = int(crown_y * frame_height)

        return (crown_x_px, crown_y_px)

    def _calculate_head_rotation(self, landmarks: List) -> float:
        """
        Calculate head tilt/rotation angle.

        Args:
            landmarks: MediaPipe face landmarks (list of landmarks)

        Returns:
            float: Rotation angle in degrees
        """
        # Get temple landmarks
        left_temple = landmarks[self.LEFT_TEMPLE]
        right_temple = landmarks[self.RIGHT_TEMPLE]

        # Calculate angle from horizontal
        dx = right_temple.x - left_temple.x
        dy = right_temple.y - left_temple.y

        angle_rad = math.atan2(dy, dx)
        angle_deg = math.degrees(angle_rad)

        return angle_deg

    def _calculate_scale(self, landmarks: List, frame_width: int, frame_height: int) -> float:
        """
        Calculate scale factor based on face size.

        Args:
            landmarks: MediaPipe face landmarks (list of landmarks)
            frame_width: Width of the frame
            frame_height: Height of the frame

        Returns:
            float: Scale factor
        """
        # Get temple landmarks
        left_temple = landmarks[self.LEFT_TEMPLE]
        right_temple = landmarks[self.RIGHT_TEMPLE]

        # Calculate face width in pixels
        face_width_norm = math.sqrt(
            (right_temple.x - left_temple.x) ** 2 +
            (right_temple.y - left_temple.y) ** 2
        )
        face_width_px = face_width_norm * frame_width

        # Calculate scale factor using configurable reference width
        scale = face_width_px / self.reference_face_width

        # Clamp scale to reasonable range
        scale = max(self.min_scale, min(scale, self.max_scale))

        return scale

    def _calculate_head_pitch(self, landmarks: List) -> float:
        """
        Calculate head pitch angle (up/down tilt).

        Args:
            landmarks: MediaPipe face landmarks (list of landmarks)

        Returns:
            float: Pitch angle in degrees (positive = head up, negative = head down)
        """
        # Get key landmarks for pitch calculation
        forehead_center = landmarks[self.FOREHEAD_CENTER]
        nose_tip = landmarks[self.NOSE_TIP]
        chin = landmarks[self.CHIN]

        # Calculate vertical distances
        # If forehead is higher relative to nose, head is tilted up
        # If chin is lower relative to nose, head is tilted down
        forehead_to_nose = abs(forehead_center.y - nose_tip.y)
        nose_to_chin = abs(nose_tip.y - chin.y)

        # Calculate pitch based on ratio
        if forehead_to_nose + nose_to_chin > 0:
            ratio = forehead_to_nose / (forehead_to_nose + nose_to_chin)
            # Normal ratio is around 0.4-0.5, deviation indicates pitch
            pitch_ratio = (ratio - 0.45) * 2  # Scale to -1 to 1 range
            pitch_deg = pitch_ratio * 30  # Convert to degrees (max ~30 degrees)
        else:
            pitch_deg = 0.0

        return pitch_deg

    def get_face_width(self, landmarks: List, frame_width: int) -> float:
        """
        Calculate face width in pixels.

        Args:
            landmarks: MediaPipe face landmarks (list of landmarks)
            frame_width: Width of the frame

        Returns:
            float: Face width in pixels
        """
        left_temple = landmarks[self.LEFT_TEMPLE]
        right_temple = landmarks[self.RIGHT_TEMPLE]

        face_width_norm = math.sqrt(
            (right_temple.x - left_temple.x) ** 2 +
            (right_temple.y - left_temple.y) ** 2
        )

        return face_width_norm * frame_width

    def release(self) -> None:
        """Release MediaPipe resources."""
        try:
            self.landmarker.close()
            logger.info("Face tracker released successfully")
        except Exception as e:
            logger.error(f"Error releasing face tracker: {e}")


if __name__ == "__main__":
    # Test the face tracker
    print("Testing face tracker...")
    tracker = FaceTracker()

    # Open webcam
    cap = cv2.VideoCapture(0)

    print("Press 'q' to quit")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break

        # Flip for mirror effect
        frame = cv2.flip(frame, 1)

        # Process frame
        result = tracker.process_frame(frame)

        if result['detected']:
            # Draw position indicator
            pos = result['position']
            cv2.circle(frame, pos, 10, (0, 255, 0), -1)

            # Display info
            info_text = f"Pos: {pos}, Rot: {result['rotation']:.1f}°, Scale: {result['scale']:.2f}"
            cv2.putText(frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # Display frame
        cv2.imshow('Face Tracker Test', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    tracker.release()
    cv2.destroyAllWindows()
    print("Test complete")
