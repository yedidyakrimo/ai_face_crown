"""
Crown Generator Module
Programmatically generates a golden crown graphic with peaks and jewels.
Enhanced with gradients, glow effects, and realistic 3D appearance.
"""

from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import logging
from typing import Tuple, Optional
from config_loader import get_config

logger = logging.getLogger(__name__)


def _create_gradient_mask(width: int, height: int, direction: str = 'vertical') -> np.ndarray:
    """
    Create a gradient mask for smooth color transitions.
    
    Args:
        width: Width of the mask
        height: Height of the mask
        direction: 'vertical' or 'horizontal'
    
    Returns:
        numpy array with values 0-1
    """
    if direction == 'vertical':
        gradient = np.linspace(0, 1, height)
        mask = np.tile(gradient, (width, 1)).T
    else:
        gradient = np.linspace(0, 1, width)
        mask = np.tile(gradient, (height, 1))
    return mask


def _apply_gradient_rectangle(draw: ImageDraw.Draw, coords: Tuple[int, int, int, int],
                             color_start: Tuple[int, int, int], color_end: Tuple[int, int, int],
                             direction: str = 'vertical') -> None:
    """
    Draw a rectangle with gradient fill.
    
    Args:
        draw: ImageDraw object
        coords: (x1, y1, x2, y2) coordinates
        color_start: Starting color (R, G, B)
        color_end: Ending color (R, G, B)
        direction: 'vertical' or 'horizontal'
    """
    x1, y1, x2, y2 = coords
    width = x2 - x1
    height = y2 - y1
    
    # Create temporary image for gradient
    temp_img = Image.new('RGB', (width, height))
    temp_draw = ImageDraw.Draw(temp_img)
    
    if direction == 'vertical':
        for y in range(height):
            ratio = y / height if height > 0 else 0
            r = int(color_start[0] * (1 - ratio) + color_end[0] * ratio)
            g = int(color_start[1] * (1 - ratio) + color_end[1] * ratio)
            b = int(color_start[2] * (1 - ratio) + color_end[2] * ratio)
            temp_draw.line([(0, y), (width, y)], fill=(r, g, b))
    else:
        for x in range(width):
            ratio = x / width if width > 0 else 0
            r = int(color_start[0] * (1 - ratio) + color_end[0] * ratio)
            g = int(color_start[1] * (1 - ratio) + color_end[1] * ratio)
            b = int(color_start[2] * (1 - ratio) + color_end[2] * ratio)
            temp_draw.line([(x, 0), (x, height)], fill=(r, g, b))
    
    # Paste onto main image
    crown = draw._image
    crown.paste(temp_img, (x1, y1))


def _draw_gradient_jewel(draw: ImageDraw.Draw, center: Tuple[int, int], radius: int,
                        base_color: Tuple[int, int, int], highlight_color: Tuple[int, int, int]) -> None:
    """
    Draw a jewel with radial gradient and highlights.
    
    Args:
        draw: ImageDraw object
        center: (x, y) center position
        radius: Radius of the jewel
        base_color: Base color (R, G, B)
        highlight_color: Highlight color (R, G, B)
    """
    cx, cy = center
    
    # Create temporary image for jewel
    size = radius * 2 + 10
    jewel_img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    jewel_draw = ImageDraw.Draw(jewel_img)
    
    # Draw radial gradient
    for r in range(radius, 0, -1):
        ratio = r / radius if radius > 0 else 0
        r_val = int(base_color[0] * (1 - ratio) + highlight_color[0] * ratio)
        g_val = int(base_color[1] * (1 - ratio) + highlight_color[1] * ratio)
        b_val = int(base_color[2] * (1 - ratio) + highlight_color[2] * ratio)
        jewel_draw.ellipse(
            [(size//2 - r, size//2 - r), (size//2 + r, size//2 + r)],
            fill=(r_val, g_val, b_val, 255)
        )
    
    # Add bright highlight at top-left
    highlight_radius = radius // 3
    highlight_pos = (size//2 - radius//3, size//2 - radius//3)
    jewel_draw.ellipse(
        [(highlight_pos[0] - highlight_radius, highlight_pos[1] - highlight_radius),
         (highlight_pos[0] + highlight_radius, highlight_pos[1] + highlight_radius)],
        fill=(255, 255, 255, 200)
    )
    
    # Paste onto main image
    crown = draw._image
    paste_x = cx - size // 2
    paste_y = cy - size // 2
    crown.paste(jewel_img, (paste_x, paste_y), jewel_img)


def _add_glow_effect(crown: Image.Image, glow_intensity: int = 3) -> Image.Image:
    """
    Add a glow effect around the crown.
    
    Args:
        crown: Crown image
        glow_intensity: Intensity of the glow (blur radius)
    
    Returns:
        Crown image with glow effect
    """
    # Create glow by blurring the alpha channel
    alpha = crown.split()[3]
    blurred_alpha = alpha.filter(ImageFilter.GaussianBlur(radius=glow_intensity))
    
    # Create glow image
    glow = Image.new('RGBA', crown.size, (255, 215, 0, 0))
    glow.putalpha(blurred_alpha)
    
    # Composite glow with original
    result = Image.alpha_composite(glow, crown)
    return result


def generate_crown_image(width: int = 500, height: int = 300) -> Image.Image:
    """
    Generate a golden crown graphic programmatically with enhanced visual effects.

    Args:
        width: Width of the crown image in pixels
        height: Height of the crown image in pixels

    Returns:
        PIL.Image: RGBA image of the crown
    """
    try:
        config = get_config()
        crown_config = config.get_section('crown')

        # Use config values if provided, otherwise use function parameters
        width = crown_config.get('width', width)
        height = crown_config.get('height', height)
        num_peaks = crown_config.get('num_peaks', 5)
        enable_glow = crown_config.get('enable_glow', True)

        # Create transparent RGBA image
        crown = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(crown)

        # Enhanced color scheme with gradients
        gold_base = (255, 215, 0, 255)
        gold_light = (255, 235, 120, 255)
        gold_highlight = (255, 250, 180, 255)
        gold_shadow = (180, 150, 0, 255)
        gold_dark = (150, 120, 0, 255)
        
        ruby_red = (220, 20, 60, 255)
        ruby_light = (255, 50, 90, 255)
        ruby_dark = (180, 10, 40, 255)
        
        sapphire_blue = (15, 82, 186, 255)
        sapphire_light = (50, 120, 255, 255)
        sapphire_dark = (10, 50, 150, 255)

        # Crown dimensions
        base_height = height // 3
        base_y = height - base_height
        peak_width = width // (num_peaks * 2)
        peak_height = height - base_height

        # Draw base band with gradient
        shadow_offset = 8
        
        # Shadow layer
        draw.rectangle(
            [(0, base_y + shadow_offset), (width, height)],
            fill=gold_dark
        )
        
        # Main base band with gradient
        _apply_gradient_rectangle(
            draw,
            (0, base_y, width, height),
            gold_shadow,
            gold_base,
            'vertical'
        )
        
        # Highlight on top of base band
        _apply_gradient_rectangle(
            draw,
            (0, base_y, width, base_y + 20),
            gold_highlight,
            gold_light,
            'vertical'
        )

        # Draw peaks with gradients
        for i in range(num_peaks):
            peak_x = (i * 2 + 1) * peak_width

            # Peak triangle points
            peak_points = [
                (peak_x - peak_width, base_y),
                (peak_x, base_y - peak_height),
                (peak_x + peak_width, base_y)
            ]

            # Draw peak shadow
            shadow_points = [
                (peak_points[0][0] + shadow_offset, peak_points[0][1]),
                (peak_points[1][0] + shadow_offset, peak_points[1][1] + shadow_offset),
                (peak_points[2][0] + shadow_offset, peak_points[2][1])
            ]
            draw.polygon(shadow_points, fill=gold_dark)

            # Draw main peak with gradient effect (simulated with multiple layers)
            # Left side (darker)
            left_points = [
                peak_points[0],
                peak_points[1],
                (peak_x, base_y)
            ]
            draw.polygon(left_points, fill=gold_shadow)
            
            # Right side (lighter)
            right_points = [
                peak_points[1],
                peak_points[2],
                (peak_x, base_y)
            ]
            draw.polygon(right_points, fill=gold_base)
            
            # Center highlight
            center_points = [
                (peak_x - peak_width // 3, base_y),
                peak_points[1],
                (peak_x + peak_width // 3, base_y)
            ]
            draw.polygon(center_points, fill=gold_light)

        # Draw border outline for definition
        draw.rectangle(
            [(0, base_y), (width - 1, height - 1)],
            outline=gold_dark,
            width=3
        )

        # Draw peak outlines
        for i in range(num_peaks):
            peak_x = (i * 2 + 1) * peak_width
            peak_points = [
                (peak_x - peak_width, base_y),
                (peak_x, base_y - peak_height),
                (peak_x + peak_width, base_y)
            ]
            draw.line(
                [peak_points[0], peak_points[1], peak_points[2]],
                fill=gold_dark,
                width=2
            )

        # Add enhanced jewels at peak tips
        jewel_radius = 15

        for i in range(num_peaks):
            peak_x = (i * 2 + 1) * peak_width
            peak_y = base_y - peak_height

            # Draw jewel shadow
            draw.ellipse(
                [
                    (peak_x - jewel_radius + shadow_offset, peak_y - jewel_radius + shadow_offset),
                    (peak_x + jewel_radius + shadow_offset, peak_y + jewel_radius + shadow_offset)
                ],
                fill=(0, 0, 0, 120)
            )

            # Draw jewel with gradient
            if i % 2 == 0:  # Ruby
                _draw_gradient_jewel(
                    draw,
                    (peak_x, peak_y),
                    jewel_radius,
                    ruby_dark,
                    ruby_light
                )
            else:  # Sapphire
                _draw_gradient_jewel(
                    draw,
                    (peak_x, peak_y),
                    jewel_radius,
                    sapphire_dark,
                    sapphire_light
                )

        # Add decorative circles on base band with gradients
        circle_radius = 12
        num_circles = num_peaks * 2 - 1

        for i in range(num_circles):
            circle_x = (i + 1) * width // (num_circles + 1)
            circle_y = base_y + base_height // 2

            # Alternate between ruby and sapphire
            if i % 2 == 0:
                circle_base = ruby_dark
                circle_highlight = ruby_light
            else:
                circle_base = sapphire_dark
                circle_highlight = sapphire_light

            # Draw decorative circle with gradient
            _draw_gradient_jewel(
                draw,
                (circle_x, circle_y),
                circle_radius,
                circle_base,
                circle_highlight
            )

        # Add glow effect if enabled
        if enable_glow:
            crown = _add_glow_effect(crown, glow_intensity=3)

        logger.debug(f"Crown generated: {width}x{height}, {num_peaks} peaks, glow={enable_glow}")
        return crown
    except Exception as e:
        logger.error(f"Error generating crown: {e}")
        raise
