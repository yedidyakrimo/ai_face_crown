"""
Configuration Loader Module
Loads and manages application configuration from YAML file.
"""

import yaml
import os
from typing import Dict, Any, Optional
import logging


class ConfigLoader:
    """Manages application configuration."""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration loader.

        Args:
            config_path: Path to config file. If None, uses default location.
        """
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "config.yaml"
            )

        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self._load_config()

    def _load_config(self) -> None:
        """Load configuration from YAML file."""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self.config = yaml.safe_load(f) or {}
            else:
                logging.warning(f"Config file not found at {self.config_path}, using defaults")
                self.config = self._get_default_config()
        except Exception as e:
            logging.error(f"Error loading config: {e}, using defaults")
            self.config = self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            'crown': {
                'width': 500,
                'height': 300,
                'num_peaks': 5
            },
            'face_tracking': {
                'min_face_detection_confidence': 0.5,
                'min_face_presence_confidence': 0.5,
                'min_tracking_confidence': 0.5,
                'max_faces': 1,
                'crown_offset_ratio': 0.12,
                'reference_face_width': 150.0,
                'min_scale': 0.3,
                'max_scale': 3.0
            },
            'smoothing': {
                'enabled': True,
                'alpha': 0.7,
                'min_rotation_threshold': 0.5
            },
            'performance': {
                'enable_caching': True,
                'cache_size': 50,
                'target_fps': 30,
                'frame_skip': 0
            },
            'video': {
                'camera_index': 0,
                'mirror_effect': True,
                'show_fps': True,
                'show_debug_info': False
            },
            'recording': {
                'codec': 'mp4v',
                'default_fps': 30.0
            },
            'logging': {
                'level': 'INFO',
                'file': 'logs/crown_overlay.log',
                'console': True
            }
        }

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-separated path.

        Args:
            key_path: Dot-separated path (e.g., 'crown.width')
            default: Default value if not found

        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        value = self.config

        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default

    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get entire configuration section.

        Args:
            section: Section name

        Returns:
            Dictionary with section values or empty dict
        """
        return self.config.get(section, {})


# Global config instance
_config_instance: Optional[ConfigLoader] = None


def get_config(config_path: Optional[str] = None) -> ConfigLoader:
    """
    Get global configuration instance.

    Args:
        config_path: Optional path to config file

    Returns:
        ConfigLoader instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigLoader(config_path)
    return _config_instance

