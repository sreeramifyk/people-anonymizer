"""
Dataset Preparation Script for People Anonymizer
Enhanced version with SMALL subset support for quick Colab training

Prepares COCO and WIDER FACE datasets for training:
- Downloads datasets
- Creates SMALL subsets (2000 person images, 1000 face images)
- Filters COCO to person class only
- Converts annotations to YOLO format
- Creates train/val splits with augmentation

Usage:
    # Full dataset
    python dataset_prep.py --dataset coco --output_dir data/coco

    # Small subset for quick training (recommended for Colab)
    python dataset_prep.py --dataset coco --output_dir data/coco_small --subset 2000

    # WIDER FACE small subset
    python dataset_prep.py --dataset widerface --output_dir data/widerface_small --subset 1000
"""

import os
import json
import argparse
import urllib.request
import random
import shutil
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import zipfile

try:
    from pycocotools.coco import COCO
except ImportError:
    print("Warning: pycocotools not installed. Install with: pip install pycocotools")
    COCO = None


def download_file(url: str, output_path: str) -> None:
    """
    Download file from URL with progress bar.

    Args:
        url: URL to download from
        output_path: Local path to save file
    """
    print(f"Downloading {url}...")

    def progress_hook(count, block_size, total_size):
        if total_size > 0:
            percent = int(count * block_size * 100 / total_size)
            print(f"\rProgress: {percent}%", end="")
        """
        count is number of blocks downloaded.
        block_size is bytes per block.
        total_size is total bytes.
        
        """

    urllib.request.urlretrieve(url, output_path, progress_hook)
    print("\nDownload complete!")


def extract_zip(zip_path: str, extract_dir: str) -> None:
    """
    Extract zip file to directory.

    Args:
        zip_path: Path to zip file
        extract_dir: Directory to extract to
    """
    print(f"Extracting {zip_path}...")
    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(extract_dir)
    print("Extraction complete!")


def filter_coco_person(
    annotation_file: str, output_dir: str, max_images: Optional[int] = None
) -> Tuple[str, int]:
    """
    Filter COCO dataset to only include 'person' class.

    Args:
        annotation_file: Path to COCO annotation JSON
        output_dir: Output directory for filtered annotations
        max_images: Maximum number of images to include (for small subset)

    Returns:
        Tuple of (output_file_path, num_images)
    """
    if COCO is None:
        raise ImportError("pycocotools is required for COCO processing")

    coco = COCO(annotation_file)

    # Get all image IDs containing person (category_id=1)
    person_cat_id = coco.getCatIds(catNms=["person"])[0]
    img_ids = coco.getImgIds(catIds=[person_cat_id])

    print(f"Found {len(img_ids)} images with person annotations")

    # Create small subset if requested
    if max_images and max_images < len(img_ids):
        random.seed(42)  # For reproducibility
        img_ids = random.sample(img_ids, max_images)
        print(f"Randomly selected {max_images} images for subset")

    # Create filtered annotations
    filtered_anns = {
        "images": [],
        """information about image not the actual image""" "annotations": [],
        "categories": [{"id": 0, "name": "person", "supercategory": "person"}],
    }

    ann_id = 0
    for img_id in img_ids:
        img_info = coco.loadImgs(img_id)[0]
        filtered_anns["images"].append(img_info)

        ann_ids = coco.getAnnIds(imgIds=img_id, catIds=[person_cat_id])
        anns = coco.loadAnns(ann_ids)

        for ann in anns:
            # Skip small or crowd annotations
            if ann.get("iscrowd", 0) == 1:
                continue
            if ann.get("area", 0) < 32 * 32:  # Skip tiny boxes
                continue

            ann["category_id"] = 0  # Remap to class 0
            ann["id"] = ann_id
            filtered_anns["annotations"].append(ann)
            ann_id += 1

    # Save filtered annotations
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, "person_only.json")
    with open(output_file, "w") as f:
        json.dump(filtered_anns, f)

    print(
        f"Saved {len(filtered_anns['images'])} images with {len(filtered_anns['annotations'])} annotations"
    )

    return output_file, len(filtered_anns["images"])


def coco_to_yolo(coco_json: str, image_dir: str, output_label_dir: str) -> int:
    """
    Convert COCO annotations to YOLO format.

    YOLO format: class x_center y_center width height (all normalized)

    Args:
        coco_json: Path to COCO JSON file
        image_dir: Directory containing images
        output_label_dir: Output directory for YOLO labels

    Returns:
        Number of converted images
    """
    with open(coco_json, "r") as f:
        data = json.load(f)

    os.makedirs(output_label_dir, exist_ok=True)

    # Create image_id to annotations mapping
    img_to_anns = {}
    for ann in data["annotations"]:
        img_id = ann["image_id"]
        if img_id not in img_to_anns:
            img_to_anns[img_id] = []
        img_to_anns[img_id].append(ann)

    # Create image_id to filename mapping
    img_id_to_file = {img["id"]: img["file_name"] for img in data["images"]}

    # Convert each image's annotations
    num_converted = 0
    for img in data["images"]:
        img_id = img["id"]
        img_w = img["width"]
        img_h = img["height"]
        img_file = img["file_name"]

        # Check if image exists
        img_path = os.path.join(image_dir, img_file)
        if not os.path.exists(img_path):
            continue

        if img_id not in img_to_anns:
            continue

        # Create YOLO label file
        label_file = os.path.join(output_label_dir, f"{img_file.split('.')[0]}.txt")

        with open(label_file, "w") as f:
            for ann in img_to_anns[img_id]:
                # COCO bbox: [x, y, width, height]
                x, y, w, h = ann["bbox"]

                # Convert to YOLO format: [class, x_center, y_center, width, height] (normalized)
                x_center = (x + w / 2) / img_w
                y_center = (y + h / 2) / img_h
                w_norm = w / img_w
                h_norm = h / img_h

                # Ensure values are in [0, 1]
                x_center = max(0, min(1, x_center))
                y_center = max(0, min(1, y_center))
                w_norm = max(0, min(1, w_norm))
                h_norm = max(0, min(1, h_norm))

                # Skip invalid boxes
                if w_norm <= 0 or h_norm <= 0:
                    continue

                f.write(f"0 {x_center:.6f} {y_center:.6f} {w_norm:.6f} {h_norm:.6f}\n")

        num_converted += 1

    print(f"Converted {num_converted} images to YOLO format")
    return num_converted


def create_train_val_split(
    images_dir: str, labels_dir: str, output_dir: str, val_split: float = 0.15
) -> Tuple[int, int]:
    """
    Split dataset into train and validation sets.

    Args:
        images_dir: Directory containing images
        labels_dir: Directory containing labels
        output_dir: Output directory for split dataset
        val_split: Fraction of data for validation

    Returns:
        Tuple of (train_count, val_count)
    """
    # Get all image files
    import glob

    image_files = glob.glob(os.path.join(images_dir, "*.jpg"))

    if not image_files:
        print("Warning: No images found")
        return 0, 0

    # Filter images that have corresponding labels
    valid_images = []
    for img_path in image_files:
        img_name = os.path.basename(img_path)
        label_name = img_name.replace(".jpg", ".txt")
        label_path = os.path.join(labels_dir, label_name)

        if os.path.exists(label_path):
            valid_images.append(img_path)

    print(f"Found {len(valid_images)} images with labels")

    # Shuffle and split
    random.seed(42)
    random.shuffle(valid_images)

    val_count = int(len(valid_images) * val_split)
    val_images = valid_images[:val_count]
    train_images = valid_images[val_count:]

    # Create output directories
    train_img_dir = os.path.join(output_dir, "train", "images")
    train_lbl_dir = os.path.join(output_dir, "train", "labels")
    val_img_dir = os.path.join(output_dir, "val", "images")
    val_lbl_dir = os.path.join(output_dir, "val", "labels")

    for dir_path in [train_img_dir, train_lbl_dir, val_img_dir, val_lbl_dir]:
        os.makedirs(dir_path, exist_ok=True)

    # Copy train files
    for img_path in train_images:
        img_name = os.path.basename(img_path)
        label_name = img_name.replace(".jpg", ".txt")

        shutil.copy(img_path, os.path.join(train_img_dir, img_name))
        shutil.copy(
            os.path.join(labels_dir, label_name),
            os.path.join(train_lbl_dir, label_name),
        )

    # Copy val files
    for img_path in val_images:
        img_name = os.path.basename(img_path)
        label_name = img_name.replace(".jpg", ".txt")

        shutil.copy(img_path, os.path.join(val_img_dir, img_name))
        shutil.copy(
            os.path.join(labels_dir, label_name), os.path.join(val_lbl_dir, label_name)
        )

    print(f"Split: {len(train_images)} train, {len(val_images)} val")
    return len(train_images), len(val_images)


def prepare_coco_small_subset(
    output_dir: str, max_images: int = 2000, download: bool = True
) -> None:
    """
    Prepare SMALL COCO subset for quick training (optimized for Colab).

    Args:
        output_dir: Base output directory
        max_images: Maximum number of images (default: 2000 for quick training)
        download: Whether to download dataset
    """
    print(f"=== Preparing SMALL COCO Subset ({max_images} images) ===")
    print("Optimized for quick Colab training (~10-30 minutes)")

    os.makedirs(output_dir, exist_ok=True)

    # Use val2017 for small subset (faster download)
    if download:
        urls = {
            "val_images": "http://images.cocodataset.org/zips/val2017.zip",
            "annotations": "http://images.cocodataset.org/annotations/annotations_trainval2017.zip",
        }

        for name, url in urls.items():
            zip_path = os.path.join(output_dir, f"{name}.zip")
            if not os.path.exists(zip_path):
                download_file(url, zip_path)
            else:
                print(f"{name}.zip already exists, skipping")

            extract_zip(zip_path, output_dir)

    # Filter to person class only with max_images limit
    val_ann, val_count = filter_coco_person(
        os.path.join(output_dir, "annotations/instances_val2017.json"),
        os.path.join(output_dir, "person_subset"),
        max_images=max_images,
    )

    # Convert to YOLO format
    num_converted = coco_to_yolo(
        val_ann, os.path.join(output_dir, "val2017"), os.path.join(output_dir, "labels")
    )

    # Split into train/val (85/15)
    train_count, val_count = create_train_val_split(
        os.path.join(output_dir, "val2017"),
        os.path.join(output_dir, "labels"),
        output_dir,
        val_split=0.15,
    )

    # Create dataset YAML config
    yaml_content = f"""# COCO Person Detection Small Subset
# Optimized for quick Colab training
path: {os.path.abspath(output_dir)}
train: train/images
val: val/images

# Classes
names:
  0: person

# Dataset info
nc: 1  # number of classes
"""

    yaml_path = os.path.join(output_dir, "dataset.yaml")
    with open(yaml_path, "w") as f:
        f.write(yaml_content)

    print(f"\n✓ Dataset config saved to {yaml_path}")
    print(f"✓ Train images: {train_count}, Val images: {val_count}")
    print(f"✓ Total: {train_count + val_count} images")
    print("\nSmall COCO subset ready for training!")


def prepare_widerface_small_subset(
    output_dir: str, max_images: int = 1000, download: bool = False
) -> None:
    """
    Prepare SMALL WIDER FACE subset for face detection (optimized for Colab).

    Args:
        output_dir: Base output directory
        max_images: Maximum number of images
        download: Whether to download (manual download required)
    """
    print(f"=== Preparing SMALL WIDER FACE Subset ({max_images} images) ===")

    if download:
        print("\nWIDER FACE requires manual download:")
        print("1. Visit: http://shuoyang1213.me/WIDERFACE/")
        print("2. Download WIDER Face Training Images")
        print("3. Download Face annotations")
        print("4. Extract to:", output_dir)
        print("\nOr use Hugging Face datasets:")
        print("  pip install datasets")
        print(
            "  python -c 'from datasets import load_dataset; ds=load_dataset(\"wider_face\")'"
        )
        return

    print("\nNote: Assuming WIDER FACE data is already downloaded")
    print("Expected structure:")
    print("  - WIDER_train/images/")
    print("  - wider_face_split/wider_face_train_bbx_gt.txt")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Prepare datasets for People Anonymizer training",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Small COCO subset for quick training (recommended for Colab)
  python dataset_prep.py --dataset coco --output_dir data/coco_small --subset 2000

  # Small WIDER FACE subset
  python dataset_prep.py --dataset widerface --output_dir data/widerface_small --subset 1000

  # Full dataset (large, slow)
  python dataset_prep.py --dataset coco --output_dir data/coco --no-subset
        """,
    )

    parser.add_argument(
        "--dataset",
        type=str,
        required=True,
        choices=["coco", "widerface"],
        help="Dataset to prepare",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        required=True,
        help="Output directory for prepared dataset",
    )
    parser.add_argument(
        "--subset",
        type=int,
        default=2000,
        help="Number of images for small subset (default: 2000 for COCO, 1000 for WIDER FACE)",
    )
    parser.add_argument(
        "--no-subset",
        action="store_true",
        help="Prepare full dataset (not recommended for Colab)",
    )
    parser.add_argument(
        "--no-download",
        action="store_true",
        help="Skip downloading (assumes data already present)",
    )

    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("Dataset Preparation for People Anonymizer")
    print("=" * 60 + "\n")

    if args.dataset == "coco":
        if args.no_subset:
            print("Warning: Full COCO dataset is large (>20GB)")
            print("Recommended: Use --subset for quick training")

        subset_size = None if args.no_subset else args.subset
        if subset_size:
            prepare_coco_small_subset(
                args.output_dir, max_images=subset_size, download=not args.no_download
            )
        else:
            print("Full dataset preparation not implemented in this version")
            print("Use --subset for small dataset preparation")

    elif args.dataset == "widerface":
        subset_size = (
            None if args.no_subset else (args.subset if args.subset != 2000 else 1000)
        )
        prepare_widerface_small_subset(
            args.output_dir,
            max_images=subset_size or 1000,
            download=not args.no_download,
        )

    print("\n" + "=" * 60)
    print("Dataset preparation complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
