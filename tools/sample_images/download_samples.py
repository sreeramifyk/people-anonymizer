"""
Download Sample Images for Testing

Downloads sample images from COCO and WIDER FACE datasets for testing.

Usage:
    python download_samples.py --output sample_images/
"""

import argparse
import os
import urllib.request
from pathlib import Path


# Sample image URLs (publicly available test images)
SAMPLE_URLS = {
    # COCO person images
    'person_1.jpg': 'http://images.cocodataset.org/val2017/000000039769.jpg',
    'person_2.jpg': 'http://images.cocodataset.org/val2017/000000397133.jpg',
    'person_3.jpg': 'http://images.cocodataset.org/val2017/000000037777.jpg',

    # Additional test images (placeholder - replace with actual URLs)
    'crowd.jpg': 'http://images.cocodataset.org/val2017/000000252219.jpg',
    'office.jpg': 'http://images.cocodataset.org/val2017/000000308391.jpg',
}


def download_image(url: str, output_path: str) -> bool:
    """
    Download image from URL.

    Args:
        url: Image URL
        output_path: Local file path

    Returns:
        True if successful
    """
    try:
        print(f"Downloading {os.path.basename(output_path)}...")
        urllib.request.urlretrieve(url, output_path)
        print(f"  ✓ Saved to {output_path}")
        return True
    except Exception as e:
        print(f"  ✗ Failed: {e}")
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Download sample images")
    parser.add_argument(
        '--output',
        type=str,
        default='sample_images',
        help='Output directory'
    )
    args = parser.parse_args()

    # Create output directory
    os.makedirs(args.output, exist_ok=True)

    print(f"Downloading {len(SAMPLE_URLS)} sample images...")
    print(f"Output directory: {args.output}\n")

    success_count = 0
    for filename, url in SAMPLE_URLS.items():
        output_path = os.path.join(args.output, filename)

        if os.path.exists(output_path):
            print(f"Skipping {filename} (already exists)")
            success_count += 1
            continue

        if download_image(url, output_path):
            success_count += 1

    print(f"\nDownloaded {success_count}/{len(SAMPLE_URLS)} images successfully")


if __name__ == '__main__':
    main()
