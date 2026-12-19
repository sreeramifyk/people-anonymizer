"""
Image Utility Functions

Common image processing and I/O utilities.

Usage:
    from image_utils import load_image, save_image, resize_keep_aspect
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Tuple, Optional


def load_image(image_path: str) -> Optional[np.ndarray]:
    """
    Load image from file.

    Args:
        image_path: Path to image file

    Returns:
        Image array (BGR) or None if failed
    """
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not load image from {image_path}")
    return img


def save_image(image: np.ndarray, output_path: str, quality: int = 95) -> bool:
    """
    Save image to file.

    Args:
        image: Image array
        output_path: Output file path
        quality: JPEG quality (1-100)

    Returns:
        True if successful
    """
    try:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        if output_path.lower().endswith('.jpg') or output_path.lower().endswith('.jpeg'):
            cv2.imwrite(output_path, image, [cv2.IMWRITE_JPEG_QUALITY, quality])
        elif output_path.lower().endswith('.png'):
            cv2.imwrite(output_path, image, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        else:
            cv2.imwrite(output_path, image)

        return True
    except Exception as e:
        print(f"Error saving image: {e}")
        return False


def resize_keep_aspect(
    image: np.ndarray,
    target_size: Tuple[int, int],
    pad_color: Tuple[int, int, int] = (0, 0, 0)
) -> np.ndarray:
    """
    Resize image keeping aspect ratio with padding.

    Args:
        image: Input image
        target_size: Target size (width, height)
        pad_color: Padding color (BGR)

    Returns:
        Resized and padded image
    """
    target_w, target_h = target_size
    h, w = image.shape[:2]

    # Calculate scaling factor
    scale = min(target_w / w, target_h / h)
    new_w = int(w * scale)
    new_h = int(h * scale)

    # Resize
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

    # Create padded image
    padded = np.full((target_h, target_w, 3), pad_color, dtype=np.uint8)

    # Calculate padding
    pad_x = (target_w - new_w) // 2
    pad_y = (target_h - new_h) // 2

    # Place resized image in center
    padded[pad_y:pad_y + new_h, pad_x:pad_x + new_w] = resized

    return padded


def crop_region(
    image: np.ndarray,
    bbox: Tuple[int, int, int, int],
    padding: float = 0.0
) -> np.ndarray:
    """
    Crop region from image with optional padding.

    Args:
        image: Input image
        bbox: Bounding box (x1, y1, x2, y2)
        padding: Padding around bbox (fraction, e.g., 0.1 = 10%)

    Returns:
        Cropped region
    """
    h, w = image.shape[:2]
    x1, y1, x2, y2 = bbox

    if padding > 0:
        pad_x = int((x2 - x1) * padding / 2)
        pad_y = int((y2 - y1) * padding / 2)
        x1 = max(0, x1 - pad_x)
        y1 = max(0, y1 - pad_y)
        x2 = min(w, x2 + pad_x)
        y2 = min(h, y2 + pad_y)

    return image[y1:y2, x1:x2]


def normalize_image(image: np.ndarray, mean: list = None, std: list = None) -> np.ndarray:
    """
    Normalize image to zero mean and unit variance.

    Args:
        image: Input image (0-255)
        mean: Mean values for each channel (default ImageNet)
        std: Std values for each channel (default ImageNet)

    Returns:
        Normalized image
    """
    if mean is None:
        mean = [0.485, 0.456, 0.406]  # ImageNet mean
    if std is None:
        std = [0.229, 0.224, 0.225]  # ImageNet std

    img = image.astype(np.float32) / 255.0
    img = (img - mean) / std

    return img


def denormalize_image(image: np.ndarray, mean: list = None, std: list = None) -> np.ndarray:
    """
    Denormalize image back to 0-255 range.

    Args:
        image: Normalized image
        mean: Mean values used for normalization
        std: Std values used for normalization

    Returns:
        Denormalized image (0-255)
    """
    if mean is None:
        mean = [0.485, 0.456, 0.406]
    if std is None:
        std = [0.229, 0.224, 0.225]

    img = image * std + mean
    img = (img * 255).clip(0, 255).astype(np.uint8)

    return img


def create_thumbnail(image: np.ndarray, max_size: int = 256) -> np.ndarray:
    """
    Create thumbnail of image.

    Args:
        image: Input image
        max_size: Maximum dimension size

    Returns:
        Thumbnail image
    """
    h, w = image.shape[:2]
    scale = max_size / max(h, w)

    if scale < 1:
        new_w = int(w * scale)
        new_h = int(h * scale)
        return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    else:
        return image.copy()


def stack_images_horizontal(images: list, spacing: int = 10) -> np.ndarray:
    """
    Stack images horizontally with spacing.

    Args:
        images: List of images
        spacing: Spacing between images (pixels)

    Returns:
        Stacked image
    """
    # Make all images same height
    max_h = max(img.shape[0] for img in images)
    resized = []

    for img in images:
        if img.shape[0] != max_h:
            scale = max_h / img.shape[0]
            new_w = int(img.shape[1] * scale)
            resized.append(cv2.resize(img, (new_w, max_h)))
        else:
            resized.append(img)

    # Add spacing
    if spacing > 0:
        spacer = np.ones((max_h, spacing, 3), dtype=np.uint8) * 255
        stacked = []
        for i, img in enumerate(resized):
            stacked.append(img)
            if i < len(resized) - 1:
                stacked.append(spacer)
        return np.hstack(stacked)
    else:
        return np.hstack(resized)


def stack_images_vertical(images: list, spacing: int = 10) -> np.ndarray:
    """
    Stack images vertically with spacing.

    Args:
        images: List of images
        spacing: Spacing between images (pixels)

    Returns:
        Stacked image
    """
    # Make all images same width
    max_w = max(img.shape[1] for img in images)
    resized = []

    for img in images:
        if img.shape[1] != max_w:
            scale = max_w / img.shape[1]
            new_h = int(img.shape[0] * scale)
            resized.append(cv2.resize(img, (max_w, new_h)))
        else:
            resized.append(img)

    # Add spacing
    if spacing > 0:
        spacer = np.ones((spacing, max_w, 3), dtype=np.uint8) * 255
        stacked = []
        for i, img in enumerate(resized):
            stacked.append(img)
            if i < len(resized) - 1:
                stacked.append(spacer)
        return np.vstack(stacked)
    else:
        return np.vstack(resized)


if __name__ == '__main__':
    # Example usage
    print("Image utilities loaded successfully")
