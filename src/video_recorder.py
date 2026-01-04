"""
Video Recorder Module
Handles video recording and screenshot capture with timestamped filenames.
"""

import cv2
import os
import logging
from datetime import datetime
from typing import Optional
import numpy as np
from config_loader import get_config

logger = logging.getLogger(__name__)


class VideoRecorder:
    """Manages video recording and screenshot saving."""

    def __init__(self, output_dir: str = "output", config_path: Optional[str] = None):
        """
        Initialize the video recorder.

        Args:
            output_dir: Base directory for output files
            config_path: Optional path to config file
        """
        self.config = get_config(config_path)
        recording_config = self.config.get_section('recording')

        self.output_dir = output_dir
        self.screenshots_dir = os.path.join(output_dir, "screenshots")
        self.videos_dir = os.path.join(output_dir, "videos")

        # Ensure output directories exist
        try:
            os.makedirs(self.screenshots_dir, exist_ok=True)
            os.makedirs(self.videos_dir, exist_ok=True)
            logger.info(f"Output directories created: {output_dir}")
        except Exception as e:
            logger.error(f"Error creating output directories: {e}")
            raise

        self.video_writer: Optional[cv2.VideoWriter] = None
        self.is_recording = False
        self.current_video_path: Optional[str] = None
        self.codec = recording_config.get('codec', 'mp4v')

    def start_recording(self, frame_width: int, frame_height: int, fps: float = 30.0) -> bool:
        """
        Start recording video.

        Args:
            frame_width: Width of the video frames
            frame_height: Height of the video frames
            fps: Frames per second

        Returns:
            bool: True if recording started successfully
        """
        if self.is_recording:
            logger.warning("Already recording!")
            return False

        try:
            # Generate timestamped filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"crown_video_{timestamp}.mp4"
            self.current_video_path = os.path.join(self.videos_dir, filename)

            # Define codec and create VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*self.codec)

            self.video_writer = cv2.VideoWriter(
                self.current_video_path,
                fourcc,
                fps,
                (frame_width, frame_height)
            )

            if not self.video_writer.isOpened():
                logger.error("Failed to open video writer")
                # Try fallback codec
                if self.codec != 'XVID':
                    logger.info("Trying fallback codec XVID")
                    fourcc = cv2.VideoWriter_fourcc(*'XVID')
                    self.video_writer = cv2.VideoWriter(
                        self.current_video_path,
                        fourcc,
                        fps,
                        (frame_width, frame_height)
                    )
                    if not self.video_writer.isOpened():
                        logger.error("Failed to open video writer with fallback codec")
                        self.video_writer = None
                        return False

            self.is_recording = True
            logger.info(f"Recording started: {filename}")
            return True
        except Exception as e:
            logger.error(f"Error starting recording: {e}")
            self.video_writer = None
            return False

    def write_frame(self, frame: np.ndarray) -> None:
        """
        Write a frame to the video file.

        Args:
            frame: BGR image frame to write
        """
        if self.is_recording and self.video_writer is not None:
            try:
                self.video_writer.write(frame)
            except Exception as e:
                logger.error(f"Error writing frame to video: {e}")

    def stop_recording(self) -> Optional[str]:
        """
        Stop recording and save the video file.

        Returns:
            str: Path to the saved video file, or None if not recording
        """
        if not self.is_recording:
            return None

        try:
            if self.video_writer is not None:
                self.video_writer.release()
                self.video_writer = None

            self.is_recording = False
            saved_path = self.current_video_path
            self.current_video_path = None

            logger.info(f"Recording stopped: {saved_path}")
            return saved_path
        except Exception as e:
            logger.error(f"Error stopping recording: {e}")
            return None

    def save_screenshot(self, frame: np.ndarray) -> str:
        """
        Save a screenshot of the current frame.

        Args:
            frame: BGR image frame to save

        Returns:
            str: Path to the saved screenshot
        """
        try:
            # Generate timestamped filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"crown_screenshot_{timestamp}.png"
            filepath = os.path.join(self.screenshots_dir, filename)

            # Save the frame
            success = cv2.imwrite(filepath, frame)
            if success:
                logger.info(f"Screenshot saved: {filename}")
            else:
                logger.error(f"Failed to save screenshot: {filename}")

            return filepath
        except Exception as e:
            logger.error(f"Error saving screenshot: {e}")
            raise

    def is_recording_active(self) -> bool:
        """
        Check if currently recording.

        Returns:
            bool: True if recording is active
        """
        return self.is_recording

    def cleanup(self) -> None:
        """Clean up resources."""
        if self.is_recording:
            self.stop_recording()


if __name__ == "__main__":
    # Test the video recorder
    print("Testing video recorder...")

    recorder = VideoRecorder("../output")

    # Open webcam
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Failed to open webcam")
        exit()

    # Get video properties
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    print(f"Webcam: {frame_width}x{frame_height} @ {fps} FPS")
    print("\nControls:")
    print("  r - Start/Stop recording")
    print("  s - Save screenshot")
    print("  q - Quit")

    recording = False

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Flip for mirror effect
        frame = cv2.flip(frame, 1)

        # Add recording indicator
        if recorder.is_recording_active():
            cv2.circle(frame, (30, 30), 15, (0, 0, 255), -1)
            cv2.putText(frame, "REC", (60, 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            recorder.write_frame(frame)

        # Display instructions
        cv2.putText(frame, "Press: R=Record, S=Screenshot, Q=Quit", (10, frame_height - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.imshow('Video Recorder Test', frame)

        # Handle keyboard input
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key == ord('r'):
            if not recorder.is_recording_active():
                recorder.start_recording(frame_width, frame_height, fps)
            else:
                recorder.stop_recording()
        elif key == ord('s'):
            recorder.save_screenshot(frame)

    # Cleanup
    cap.release()
    recorder.cleanup()
    cv2.destroyAllWindows()

    print("Test complete")
