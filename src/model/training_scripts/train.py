"""
Training Script for People Anonymizer Models

Trains YOLOv8n models for person and face detection.
Supports CPU and GPU training with configurable hyperparameters.

Usage:
    # Train person detector
    python train.py --model person --data data/coco/person_dataset.yaml --epochs 50

    # Train face detector
    python train.py --model face --data data/widerface/face_dataset.yaml --epochs 30

    # Resume training
    python train.py --model person --resume runs/detect/person_train/weights/last.pt
"""

import argparse
import os
import yaml
from pathlib import Path
from typing import Dict, Optional

import torch
from ultralytics import YOLO


# Default training configurations
DEFAULT_PERSON_CONFIG = {
    "epochs": 50,
    "imgsz": 640,
    "batch": 32,
    "patience": 10,
    "device": 0,  # GPU device, 'cpu' for CPU training
    "workers": 4,
    "optimizer": "SGD",
    "lr0": 0.01,
    "lrf": 0.01,
    "momentum": 0.937,
    "weight_decay": 0.0005,
    "warmup_epochs": 3.0,
    "warmup_momentum": 0.8,
    "warmup_bias_lr": 0.1,
    "box": 7.5,
    "cls": 0.5,
    "dfl": 1.5,
    "hsv_h": 0.015,
    "hsv_s": 0.7,
    "hsv_v": 0.4,
    "degrees": 0.0,
    "translate": 0.1,
    "scale": 0.5,
    "shear": 0.0,
    "perspective": 0.0,
    "flipud": 0.0,
    "fliplr": 0.5,
    "mosaic": 1.0,
    "mixup": 0.0,
    "copy_paste": 0.0,
}

DEFAULT_FACE_CONFIG = {
    "epochs": 30,
    "imgsz": 640,
    "batch": 32,
    "patience": 8,
    "device": 0,
    "workers": 4,
    "optimizer": "SGD",
    "lr0": 0.01,
    "lrf": 0.01,
    "momentum": 0.937,
    "weight_decay": 0.0005,
    "warmup_epochs": 3.0,
    "hsv_h": 0.015,
    "hsv_s": 0.7,
    "hsv_v": 0.4,
    "degrees": 10.0,
    "translate": 0.1,
    "scale": 0.5,
    "fliplr": 0.5,
    "mosaic": 1.0,
}


def load_custom_config(config_path: str) -> Dict:
    """
    Load custom training configuration from YAML file.

    Args:
        config_path: Path to YAML configuration file

    Returns:
        Dictionary of configuration parameters
    """
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    return config


def train_model(
    model_type: str,
    data_yaml: str,
    config: Dict,
    resume: Optional[str] = None,
    pretrained: str = "yolov8n.pt",
    project: str = "runs/detect",
    name: Optional[str] = None,
    exist_ok: bool = False,
    save_period: int = -1,
    cache: bool = True,
    verbose: bool = True,
) -> YOLO:
    """
    Train YOLOv8 model for person or face detection.

    Args:
        model_type: Type of model ('person' or 'face')
        data_yaml: Path to dataset YAML file
        config: Training configuration dictionary
        resume: Path to checkpoint to resume from
        pretrained: Path to pretrained weights (default: yolov8n.pt)
        project: Project directory name
        name: Experiment name
        exist_ok: Whether to overwrite existing project
        save_period: Save checkpoint every n epochs (-1 to disable)
        cache: Cache images for faster training
        verbose: Verbose output

    Returns:
        Trained YOLO model
    """
    print(f"\n{'='*60}")
    print(f"Training {model_type.upper()} Detection Model")
    print(f"{'='*60}\n")

    # Initialize model
    if resume:
        print(f"Resuming training from: {resume}")
        model = YOLO(resume)
    else:
        print(f"Starting training from pretrained: {pretrained}")
        model = YOLO(pretrained)

    # Set experiment name
    if name is None:
        name = f"{model_type}_train"

    # Print configuration
    print("\nTraining Configuration:")
    print(f"  Dataset: {data_yaml}")
    print(f"  Epochs: {config['epochs']}")
    print(f"  Batch size: {config['batch']}")
    print(f"  Image size: {config['imgsz']}")
    print(f"  Device: {config['device']}")
    print(f"  Optimizer: {config['optimizer']}")
    print(f"  Learning rate: {config['lr0']}")
    print(f"  Patience: {config['patience']}")
    print(f"  Cache: {cache}\n")

    # Check device availability
    if isinstance(config["device"], int) and not torch.cuda.is_available():
        print("Warning: CUDA not available, switching to CPU")
        config["device"] = "cpu"

    # Train model
    results = model.train(
        data=data_yaml,
        epochs=config["epochs"],
        imgsz=config["imgsz"],
        batch=config["batch"],
        device=config["device"],
        workers=config["workers"],
        optimizer=config["optimizer"],
        lr0=config["lr0"],
        lrf=config["lrf"],
        momentum=config.get("momentum", 0.937),
        weight_decay=config.get("weight_decay", 0.0005),
        warmup_epochs=config.get("warmup_epochs", 3.0),
        warmup_momentum=config.get("warmup_momentum", 0.8),
        warmup_bias_lr=config.get("warmup_bias_lr", 0.1),
        box=config.get("box", 7.5),
        cls=config.get("cls", 0.5),
        dfl=config.get("dfl", 1.5),
        hsv_h=config.get("hsv_h", 0.015),
        hsv_s=config.get("hsv_s", 0.7),
        hsv_v=config.get("hsv_v", 0.4),
        degrees=config.get("degrees", 0.0),
        translate=config.get("translate", 0.1),
        scale=config.get("scale", 0.5),
        shear=config.get("shear", 0.0),
        perspective=config.get("perspective", 0.0),
        flipud=config.get("flipud", 0.0),
        fliplr=config.get("fliplr", 0.5),
        mosaic=config.get("mosaic", 1.0),
        mixup=config.get("mixup", 0.0),
        copy_paste=config.get("copy_paste", 0.0),
        project=project,
        name=name,
        exist_ok=exist_ok,
        patience=config["patience"],
        save=True,
        save_period=save_period,
        cache=cache,
        verbose=verbose,
        plots=True,
    )

    print(f"\n{'='*60}")
    print("Training Complete!")
    print(f"{'='*60}\n")

    # Print results
    print("Final Metrics:")
    print(f"  mAP50: {results.results_dict.get('metrics/mAP50(B)', 'N/A'):.4f}")
    print(f"  mAP50-95: {results.results_dict.get('metrics/mAP50-95(B)', 'N/A'):.4f}")
    print(f"\nBest model saved to: {model.trainer.best}")
    print(f"Last model saved to: {model.trainer.last}\n")

    return model


def validate_model(model_path: str, data_yaml: str, imgsz: int = 640) -> Dict:
    """
    Validate trained model on validation set.

    Args:
        model_path: Path to trained model
        data_yaml: Path to dataset YAML
        imgsz: Image size for validation

    Returns:
        Dictionary of validation metrics
    """
    print(f"\nValidating model: {model_path}")

    model = YOLO(model_path)
    metrics = model.val(data=data_yaml, imgsz=imgsz, plots=True)

    print("\nValidation Metrics:")
    print(f"  mAP50: {metrics.box.map50:.4f}")
    print(f"  mAP50-95: {metrics.box.map:.4f}")
    print(f"  Precision: {metrics.box.mp:.4f}")
    print(f"  Recall: {metrics.box.mr:.4f}")

    return {
        "map50": metrics.box.map50,
        "map50_95": metrics.box.map,
        "precision": metrics.box.mp,
        "recall": metrics.box.mr,
    }


def main():
    """Main training entry point."""
    parser = argparse.ArgumentParser(
        description="Train YOLOv8 models for People Anonymizer"
    )

    # Required arguments
    parser.add_argument(
        "--model",
        type=str,
        required=True,
        choices=["person", "face"],
        help="Model type to train",
    )
    parser.add_argument(
        "--data", type=str, required=True, help="Path to dataset YAML file"
    )

    # Optional arguments
    parser.add_argument(
        "--config", type=str, help="Path to custom training config YAML"
    )
    parser.add_argument("--epochs", type=int, help="Number of training epochs")
    parser.add_argument("--batch", type=int, help="Batch size")
    parser.add_argument("--imgsz", type=int, help="Image size")
    parser.add_argument("--device", type=str, help="Training device (0, 1, cpu)")
    parser.add_argument("--resume", type=str, help="Resume training from checkpoint")
    parser.add_argument(
        "--pretrained", type=str, default="yolov8n.pt", help="Pretrained weights path"
    )
    parser.add_argument(
        "--project", type=str, default="runs/detect", help="Project directory"
    )
    parser.add_argument("--name", type=str, help="Experiment name")
    parser.add_argument("--no-cache", action="store_true", help="Disable image caching")
    parser.add_argument(
        "--validate", action="store_true", help="Run validation after training"
    )

    args = parser.parse_args()

    # Load configuration
    if args.config:
        config = load_custom_config(args.config)
    else:
        config = (
            DEFAULT_PERSON_CONFIG.copy()
            if args.model == "person"
            else DEFAULT_FACE_CONFIG.copy()
        )

    # Override config with command-line arguments
    if args.epochs:
        config["epochs"] = args.epochs
    if args.batch:
        config["batch"] = args.batch
    if args.imgsz:
        config["imgsz"] = args.imgsz
    if args.device:
        config["device"] = args.device if args.device == "cpu" else int(args.device)

    # Train model
    model = train_model(
        model_type=args.model,
        data_yaml=args.data,
        config=config,
        resume=args.resume,
        pretrained=args.pretrained,
        project=args.project,
        name=args.name,
        cache=not args.no_cache,
    )

    # Validate if requested
    if args.validate:
        best_model_path = os.path.join(
            args.project, args.name or f"{args.model}_train", "weights/best.pt"
        )
        validate_model(best_model_path, args.data, config["imgsz"])


if __name__ == "__main__":
    main()
