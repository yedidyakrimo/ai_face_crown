"""
AI Crown Overlay - Main Application
Real-time crown overlay on webcam feed using MediaPipe face tracking.
"""

import cv2
import sys
import os
import logging
from typing import Optional
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crown_generator import generate_crown_image
from face_tracker import FaceTracker
from crown_overlay import CrownOverlay
from video_recorder import VideoRecorder
from config_loader import get_config, ConfigLoader
from smoothing_filter import SmoothingFilter
from fps_counter import FPSCounter


def setup_logging(config: ConfigLoader) -> None:
    """
    Setup logging configuration.

    Args:
        config: Configuration loader instance
    """
    log_config = config.get_section('logging')
    log_level = getattr(logging, log_config.get('level', 'INFO').upper(), logging.INFO)
    log_file = log_config.get('file', 'logs/crown_overlay.log')
    console_log = log_config.get('console', True)

    # Create logs directory if needed
    if log_file:
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)

    # Configure logging
    handlers = []
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding='utf-8'))
    if console_log:
        handlers.append(logging.StreamHandler())

    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers
    )


def main() -> None:
    """Main application entry point."""
    # Load configuration
    config = get_config()
    
    # Setup logging
    setup_logging(config)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info("AI Crown Overlay Application")
    logger.info("=" * 60)
    logger.info("Initializing components...")

    # Get configuration sections
    video_config = config.get_section('video')
    smoothing_config = config.get_section('smoothing')
    perf_config = config.get_section('performance')

    # Initialize components
    face_tracker: Optional[FaceTracker] = None
    crown_overlay: Optional[CrownOverlay] = None
    video_recorder: Optional[VideoRecorder] = None
    smoothing_filters: list = []

    try:
        # Generate crown image
        logger.info("  - Generating crown graphic...")
        crown_pil = generate_crown_image()

        # Initialize face tracker
        logger.info("  - Loading MediaPipe Face Mesh...")
        face_tracker = FaceTracker()
        max_faces = config.get('face_tracking.max_faces', 1)

        # Initialize smoothing filters for each face
        if smoothing_config.get('enabled', True):
            alpha = smoothing_config.get('alpha', 0.7)
            smoothing_filters = [SmoothingFilter(alpha) for _ in range(max_faces)]
            logger.info(f"  - Smoothing enabled (alpha={alpha})")

        # Initialize crown overlay system
        logger.info("  - Initializing crown overlay...")
        crown_overlay = CrownOverlay(crown_pil)

        # Initialize video recorder
        logger.info("  - Setting up video recorder...")
        output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
        video_recorder = VideoRecorder(output_dir)

    except Exception as e:
        logger.error(f"Error initializing components: {e}", exc_info=True)
        return

    # Open webcam
    camera_index = video_config.get('camera_index', 0)
    logger.info(f"  - Opening webcam (index {camera_index})...")
    cap = cv2.VideoCapture(camera_index)

    if not cap.isOpened():
        error_msg = f"Could not open webcam at index {camera_index}!"
        logger.error(error_msg)
        logger.error("Please check that your webcam is connected and not in use by another application.")
        return

    # Get video properties
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or config.get('recording.default_fps', 30.0)

    logger.info(f"Webcam: {frame_width}x{frame_height} @ {fps:.1f} FPS")
    logger.info("=" * 60)
    logger.info("CONTROLS:")
    logger.info("  Q - Quit application")
    logger.info("  S - Save screenshot")
    logger.info("  R - Start/Stop recording")
    logger.info("=" * 60)
    logger.info("Starting crown overlay... Look at the camera!")

    # Initialize FPS counter
    fps_counter = FPSCounter()
    show_fps = video_config.get('show_fps', True)
    show_debug = video_config.get('show_debug_info', False)
    mirror_effect = video_config.get('mirror_effect', True)
    frame_skip = perf_config.get('frame_skip', 0)
    frame_count = 0

    # Main processing loop
    try:
        while True:
            # Capture frame
            ret, frame = cap.read()
            if not ret:
                logger.error("Failed to grab frame")
                break

            # Frame skipping for performance
            if frame_skip > 0 and frame_count % (frame_skip + 1) != 0:
                frame_count += 1
                continue
            frame_count += 1

            # Flip frame horizontally for mirror effect
            if mirror_effect:
                frame = cv2.flip(frame, 1)

            # Update FPS counter
            current_fps = fps_counter.update()

            # Process frame to detect faces
            face_data = face_tracker.process_frame(frame)

            # Process all detected faces
            if face_data['detected'] and len(face_data['faces']) > 0:
                for i, face in enumerate(face_data['faces']):
                    # Apply smoothing if enabled
                    if i < len(smoothing_filters):
                        smooth_filter = smoothing_filters[i]
                        position = smooth_filter.update_position(face['position'])
                        rotation = smooth_filter.update_rotation(face['rotation'])
                        scale = smooth_filter.update_scale(face['scale'])
                        pitch = face.get('pitch', 0.0)  # Pitch doesn't need smoothing
                        face_width = face.get('face_width', 0.0)
                    else:
                        position = face['position']
                        rotation = face['rotation']
                        scale = face['scale']
                        pitch = face.get('pitch', 0.0)
                        face_width = face.get('face_width', 0.0)

                    # Transform crown based on head pose (with perspective)
                    transformed_crown = crown_overlay.transform_crown(
                        rotation=rotation,
                        scale=scale,
                        pitch=pitch,
                        face_width=face_width
                    )

                    # Overlay crown on frame with shadow
                    frame = crown_overlay.overlay_crown(
                        frame,
                        transformed_crown,
                        (int(position[0]), int(position[1])),
                        add_shadow=True,
                        shadow_offset=8
                    )

            # Reset smoothing filters if no faces detected
            if not face_data['detected']:
                for smooth_filter in smoothing_filters:
                    smooth_filter.reset()

            # Add recording indicator
            if video_recorder.is_recording_active():
                # Red recording dot
                cv2.circle(frame, (30, 30), 12, (0, 0, 255), -1)
                cv2.circle(frame, (30, 30), 12, (255, 255, 255), 2)
                cv2.putText(frame, "REC", (50, 38),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

                # Write frame to video
                video_recorder.write_frame(frame)

            # Add FPS display
            if show_fps:
                fps_text = f"FPS: {current_fps:.1f}"
                cv2.putText(frame, fps_text, (frame_width - 120, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            # Add status text at bottom
            num_faces = len(face_data['faces']) if face_data['detected'] else 0
            status_text = f"Faces detected: {num_faces}" if face_data['detected'] else "No face detected"
            color = (0, 255, 0) if face_data['detected'] else (0, 0, 255)
            cv2.putText(frame, status_text, (10, frame_height - 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # Add debug info if enabled
            if show_debug and face_data['detected'] and len(face_data['faces']) > 0:
                face = face_data['faces'][0]
                debug_text = f"Rot: {face['rotation']:.1f}° | Scale: {face['scale']:.2f}"
                cv2.putText(frame, debug_text, (10, frame_height - 80),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            # Add controls reminder
            controls_text = "Q: Quit | S: Screenshot | R: Record"
            cv2.putText(frame, controls_text, (10, frame_height - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            # Display the frame
            cv2.imshow('AI Crown Overlay', frame)

            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q') or key == ord('Q'):
                logger.info("Quitting...")
                break
            elif key == ord('s') or key == ord('S'):
                filepath = video_recorder.save_screenshot(frame)
                logger.info(f"Screenshot saved to: {filepath}")
            elif key == ord('r') or key == ord('R'):
                if not video_recorder.is_recording_active():
                    success = video_recorder.start_recording(frame_width, frame_height, fps)
                    if success:
                        logger.info("Recording started!")
                else:
                    video_path = video_recorder.stop_recording()
                    logger.info(f"Recording saved to: {video_path}")

    except KeyboardInterrupt:
        logger.info("Interrupted by user")

    except Exception as e:
        logger.error(f"Error during processing: {e}", exc_info=True)

    finally:
        # Cleanup
        logger.info("Cleaning up...")
        if cap:
            cap.release()
        if video_recorder:
            video_recorder.cleanup()
        if face_tracker:
            face_tracker.release()
        cv2.destroyAllWindows()
        logger.info("Done!")


if __name__ == "__main__":
    main()
