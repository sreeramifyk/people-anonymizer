"""
Visualization Utilities

Functions for drawing detections, zones, and creating visualizations.

Usage:
    from visualization import draw_detections, create_comparison_grid
"""

import cv2
import numpy as np
from typing import List, Tuple, Dict


def draw_bbox(
    image: np.ndarray,
    bbox: Tuple[int, int, int, int],
    label: str = "",
    color: Tuple[int, int, int] = (0, 255, 0),
    thickness: int = 2
) -> np.ndarray:
    """
    Draw bounding box with label on image.

    Args:
        image: Input image
        bbox: Bounding box (x1, y1, x2, y2)
        label: Label text
        color: Box color (BGR)
        thickness: Line thickness

    Returns:
        Image with drawn bbox
    """
    img = image.copy()
    x1, y1, x2, y2 = bbox

    # Draw rectangle
    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)

    # Draw label
    if label:
        # Get text size for background
        (text_width, text_height), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
        )

        # Draw background
        cv2.rectangle(
            img,
            (x1, y1 - text_height - baseline - 5),
            (x1 + text_width, y1),
            color,
            -1
        )

        # Draw text
        cv2.putText(
            img,
            label,
            (x1, y1 - baseline - 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1
        )

    return img


def draw_detections(
    image: np.ndarray,
    detections: Dict,
    show_confidence: bool = True
) -> np.ndarray:
    """
    Draw all detections on image.

    Args:
        image: Input image
        detections: Detection dictionary with 'persons' and 'faces'
        show_confidence: Whether to show confidence scores

    Returns:
        Image with drawn detections
    """
    img = image.copy()

    # Draw person detections
    for person in detections.get('persons', []):
        bbox = person['bbox']
        conf = person['confidence']
        label = f"Person {conf:.2f}" if show_confidence else "Person"
        img = draw_bbox(img, bbox, label, color=(0, 255, 0))

    # Draw face detections
    for face in detections.get('faces', []):
        bbox = face['bbox']
        conf = face['confidence']
        label = f"Face {conf:.2f}" if show_confidence else "Face"
        img = draw_bbox(img, bbox, label, color=(255, 0, 0))

    return img


def draw_polygon(
    image: np.ndarray,
    polygon: List[Tuple[int, int]],
    label: str = "",
    color: Tuple[int, int, int] = (0, 255, 255),
    thickness: int = 2,
    filled: bool = False,
    alpha: float = 0.3
) -> np.ndarray:
    """
    Draw polygon (zone) on image.

    Args:
        image: Input image
        polygon: List of (x, y) points
        label: Zone label
        color: Line/fill color (BGR)
        thickness: Line thickness
        filled: Whether to fill polygon
        alpha: Fill transparency (0-1)

    Returns:
        Image with drawn polygon
    """
    img = image.copy()
    pts = np.array(polygon, np.int32).reshape((-1, 1, 2))

    if filled:
        # Create overlay for transparency
        overlay = img.copy()
        cv2.fillPoly(overlay, [pts], color)
        img = cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0)

    # Draw polygon outline
    cv2.polylines(img, [pts], True, color, thickness)

    # Draw label
    if label and len(polygon) > 0:
        x, y = polygon[0]
        cv2.putText(
            img,
            label,
            (x, y - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )

    return img


def create_comparison_grid(
    images: List[np.ndarray],
    labels: List[str],
    grid_size: Tuple[int, int] = None
) -> np.ndarray:
    """
    Create comparison grid of images.

    Args:
        images: List of images
        labels: List of labels for each image
        grid_size: Grid size (rows, cols). Auto-calculated if None.

    Returns:
        Grid image
    """
    n_images = len(images)

    if grid_size is None:
        # Auto-calculate grid size
        cols = int(np.ceil(np.sqrt(n_images)))
        rows = int(np.ceil(n_images / cols))
    else:
        rows, cols = grid_size

    # Get max dimensions
    max_h = max(img.shape[0] for img in images)
    max_w = max(img.shape[1] for img in images)

    # Resize all images to same size
    resized = []
    for img in images:
        if img.shape[:2] != (max_h, max_w):
            resized.append(cv2.resize(img, (max_w, max_h)))
        else:
            resized.append(img.copy())

    # Add labels
    labeled = []
    for img, label in zip(resized, labels):
        img_labeled = img.copy()
        cv2.putText(
            img_labeled,
            label,
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (255, 255, 255),
            2
        )
        labeled.append(img_labeled)

    # Fill empty cells
    while len(labeled) < rows * cols:
        labeled.append(np.zeros_like(labeled[0]))

    # Create grid
    grid_rows = []
    for i in range(rows):
        row_images = labeled[i * cols:(i + 1) * cols]
        grid_rows.append(np.hstack(row_images))

    grid = np.vstack(grid_rows)

    return grid


def add_info_overlay(
    image: np.ndarray,
    info_text: Dict[str, str],
    position: str = 'top-left',
    background_alpha: float = 0.7
) -> np.ndarray:
    """
    Add information overlay to image.

    Args:
        image: Input image
        info_text: Dictionary of label:value pairs
        position: Overlay position ('top-left', 'top-right', 'bottom-left', 'bottom-right')
        background_alpha: Background transparency

    Returns:
        Image with overlay
    """
    img = image.copy()
    h, w = img.shape[:2]

    # Format text
    lines = [f"{k}: {v}" for k, v in info_text.items()]
    max_width = max(cv2.getTextSize(line, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)[0][0] for line in lines)

    # Calculate overlay size
    padding = 10
    line_height = 25
    overlay_h = len(lines) * line_height + 2 * padding
    overlay_w = max_width + 2 * padding

    # Determine position
    if position == 'top-left':
        x, y = padding, padding
    elif position == 'top-right':
        x, y = w - overlay_w - padding, padding
    elif position == 'bottom-left':
        x, y = padding, h - overlay_h - padding
    else:  # bottom-right
        x, y = w - overlay_w - padding, h - overlay_h - padding

    # Draw background
    overlay = img.copy()
    cv2.rectangle(
        overlay,
        (x, y),
        (x + overlay_w, y + overlay_h),
        (0, 0, 0),
        -1
    )
    img = cv2.addWeighted(overlay, background_alpha, img, 1 - background_alpha, 0)

    # Draw text
    for i, line in enumerate(lines):
        text_y = y + padding + (i + 1) * line_height - 5
        cv2.putText(
            img,
            line,
            (x + padding, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1
        )

    return img


def create_heatmap(
    detections_history: List[List[Tuple[int, int]]],
    image_shape: Tuple[int, int],
    sigma: float = 20.0
) -> np.ndarray:
    """
    Create detection heatmap from historical detections.

    Args:
        detections_history: List of detection center points per frame
        image_shape: Image shape (height, width)
        sigma: Gaussian blur sigma

    Returns:
        Heatmap image (BGR)
    """
    h, w = image_shape
    heatmap = np.zeros((h, w), dtype=np.float32)

    # Accumulate detections
    for frame_detections in detections_history:
        for x, y in frame_detections:
            if 0 <= x < w and 0 <= y < h:
                heatmap[y, x] += 1

    # Normalize
    if heatmap.max() > 0:
        heatmap = heatmap / heatmap.max()

    # Apply Gaussian blur
    heatmap = cv2.GaussianBlur(heatmap, (0, 0), sigma)

    # Convert to color
    heatmap_uint8 = (heatmap * 255).astype(np.uint8)
    heatmap_color = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)

    return heatmap_color


if __name__ == '__main__':
    # Example usage
    print("Visualization utilities loaded successfully")
