"""
Model Export Script for CPU Inference

Exports trained YOLOv8 models to various formats optimized for CPU:
- ONNX (with optimization and simplification)
- TorchScript
- TensorFlow Lite (optional)
- Quantized INT8 models

Usage:
    # Export to ONNX
    python export.py --model models/person_yolov8n.pt --format onnx

    # Export and quantize
    python export.py --model models/person_yolov8n.pt --format torchscript --quantize

    # Export to multiple formats
    python export.py --model models/face_yolov8n.pt --format onnx torchscript --quantize
"""

import argparse
import os
import time
from pathlib import Path
from typing import List, Optional

import torch
import numpy as np
from ultralytics import YOLO


def export_onnx(
    model: YOLO,
    output_path: str,
    imgsz: int = 640,
    dynamic: bool = False,
    simplify: bool = True,
    opset: int = 12,
) -> str:
    """
    Export model to ONNX format.

    Args:
        model: YOLO model to export
        output_path: Output file path
        imgsz: Input image size
        dynamic: Enable dynamic input shapes
        simplify: Simplify ONNX model
        opset: ONNX opset version

    Returns:
        Path to exported model
    """
    print(f"\n{'='*60}")
    print("Exporting to ONNX format")
    print(f"{'='*60}\n")

    export_path = model.export(
        format="onnx",
        imgsz=imgsz,
        dynamic=dynamic,
        simplify=simplify,
        opset=opset,
    )

    # Rename if custom output path provided
    if output_path and export_path != output_path:
        os.rename(export_path, output_path)
        export_path = output_path

    print(f"✓ ONNX model saved to: {export_path}")
    print(f"  File size: {os.path.getsize(export_path) / 1024 / 1024:.2f} MB\n")

    return export_path


def export_torchscript(
    model: YOLO,
    output_path: str,
    imgsz: int = 640,
    optimize: bool = True,
) -> str:
    """
    Export model to TorchScript format.

    Args:
        model: YOLO model to export
        output_path: Output file path
        imgsz: Input image size
        optimize: Apply TorchScript optimizations

    Returns:
        Path to exported model
    """
    print(f"\n{'='*60}")
    print("Exporting to TorchScript format")
    print(f"{'='*60}\n")

    export_path = model.export(
        format="torchscript",
        imgsz=imgsz,
        optimize=optimize,
    )

    if output_path and export_path != output_path:
        os.rename(export_path, output_path)
        export_path = output_path

    print(f"✓ TorchScript model saved to: {export_path}")
    print(f"  File size: {os.path.getsize(export_path) / 1024 / 1024:.2f} MB\n")

    return export_path


def export_tflite(
    model: YOLO,
    output_path: str,
    imgsz: int = 640,
    int8: bool = False,
) -> str:
    """
    Export model to TensorFlow Lite format.

    Args:
        model: YOLO model to export
        output_path: Output file path
        imgsz: Input image size
        int8: Use INT8 quantization

    Returns:
        Path to exported model
    """
    print(f"\n{'='*60}")
    print("Exporting to TensorFlow Lite format")
    print(f"{'='*60}\n")

    try:
        export_path = model.export(
            format="tflite",
            imgsz=imgsz,
            int8=int8,
        )

        if output_path and export_path != output_path:
            os.rename(export_path, output_path)
            export_path = output_path

        print(f"✓ TFLite model saved to: {export_path}")
        print(f"  File size: {os.path.getsize(export_path) / 1024 / 1024:.2f} MB\n")

        return export_path
    except Exception as e:
        print(f"✗ TFLite export failed: {e}")
        print("  Install TensorFlow: pip install tensorflow\n")
        return None


def quantize_torchscript(
    model_path: str,
    output_path: str,
    backend: str = "fbgemm",  # 'fbgemm' for x86, 'qnnpack' for ARM
) -> str:
    """
    Apply dynamic INT8 quantization to TorchScript model.

    Args:
        model_path: Path to TorchScript model
        output_path: Output path for quantized model
        backend: Quantization backend ('fbgemm' or 'qnnpack')

    Returns:
        Path to quantized model
    """
    print(f"\n{'='*60}")
    print("Applying INT8 Dynamic Quantization")
    print(f"{'='*60}\n")

    # Load TorchScript model
    model = torch.jit.load(model_path)
    model.eval()

    # Set quantization backend
    torch.backends.quantized.engine = backend
    print(f"Using backend: {backend}")

    # Apply dynamic quantization
    # Targets linear and conv layers
    quantized_model = torch.quantization.quantize_dynamic(
        model, {torch.nn.Linear, torch.nn.Conv2d}, dtype=torch.qint8
    )

    # Save quantized model
    torch.jit.save(quantized_model, output_path)

    # Compare sizes
    orig_size = os.path.getsize(model_path) / 1024 / 1024
    quant_size = os.path.getsize(output_path) / 1024 / 1024
    reduction = (1 - quant_size / orig_size) * 100

    print(f"✓ Quantized model saved to: {output_path}")
    print(f"  Original size: {orig_size:.2f} MB")
    print(f"  Quantized size: {quant_size:.2f} MB")
    print(f"  Size reduction: {reduction:.1f}%\n")

    return output_path


def benchmark_model(
    model_path: str, format: str, num_runs: int = 50, imgsz: int = 640
) -> dict:
    """
    Benchmark model inference speed on CPU.

    Args:
        model_path: Path to model
        format: Model format (onnx, torchscript, tflite)
        num_runs: Number of inference runs
        imgsz: Input image size

    Returns:
        Dictionary with benchmark results
    """
    print(f"\n{'='*60}")
    print(f"Benchmarking {format.upper()} Model on CPU")
    print(f"{'='*60}\n")

    # Load model based on format
    if format == "onnx":
        import onnxruntime as ort

        session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        input_name = session.get_inputs()[0].name

        def inference(img):
            return session.run(None, {input_name: img})

    elif format == "torchscript":
        model = torch.jit.load(model_path)
        model.eval()

        def inference(img):
            with torch.no_grad():
                return model(torch.from_numpy(img))

    elif format == "tflite":
        import tensorflow as tf

        interpreter = tf.lite.Interpreter(model_path=model_path)
        interpreter.allocate_tensors()
        input_details = interpreter.get_input_details()
        output_details = interpreter.get_output_details()

        def inference(img):
            interpreter.set_tensor(input_details[0]["index"], img.astype(np.float32))
            interpreter.invoke()
            return interpreter.get_tensor(output_details[0]["index"])

    else:
        raise ValueError(f"Unsupported format: {format}")

    # Create dummy input
    dummy_img = np.random.randn(1, 3, imgsz, imgsz).astype(np.float32)

    # Warmup
    print("Warming up...")
    for _ in range(5):
        _ = inference(dummy_img)

    # Benchmark
    print(f"Running {num_runs} inferences...")
    times = []
    for i in range(num_runs):
        start = time.time()
        _ = inference(dummy_img)
        times.append(time.time() - start)

        if (i + 1) % 10 == 0:
            print(f"  Progress: {i + 1}/{num_runs}")

    # Calculate statistics
    times = np.array(times) * 1000  # Convert to ms
    avg_time = np.mean(times)
    std_time = np.std(times)
    min_time = np.min(times)
    max_time = np.max(times)
    fps = 1000 / avg_time

    print(f"\nBenchmark Results:")
    print(f"  Average time: {avg_time:.2f} ± {std_time:.2f} ms")
    print(f"  Min time: {min_time:.2f} ms")
    print(f"  Max time: {max_time:.2f} ms")
    print(f"  FPS: {fps:.2f}\n")

    return {
        "avg_time_ms": avg_time,
        "std_time_ms": std_time,
        "min_time_ms": min_time,
        "max_time_ms": max_time,
        "fps": fps,
    }


def main():
    """Main export entry point."""
    parser = argparse.ArgumentParser(
        description="Export YOLOv8 models for CPU inference"
    )

    # Required arguments
    parser.add_argument(
        "--model", type=str, required=True, help="Path to trained PyTorch model (.pt)"
    )
    parser.add_argument(
        "--format",
        type=str,
        nargs="+",
        default=["onnx"],
        choices=["onnx", "torchscript", "tflite"],
        help="Export format(s)",
    )

    # Optional arguments
    parser.add_argument(
        "--output-dir",
        type=str,
        default="models",
        help="Output directory for exported models",
    )
    parser.add_argument("--imgsz", type=int, default=640, help="Input image size")
    parser.add_argument(
        "--quantize",
        action="store_true",
        help="Apply INT8 quantization (TorchScript only)",
    )
    parser.add_argument(
        "--dynamic", action="store_true", help="Enable dynamic input shapes (ONNX only)"
    )
    parser.add_argument("--opset", type=int, default=12, help="ONNX opset version")
    parser.add_argument(
        "--benchmark", action="store_true", help="Benchmark exported models"
    )
    parser.add_argument(
        "--benchmark-runs", type=int, default=50, help="Number of benchmark runs"
    )

    args = parser.parse_args()

    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)

    # Load model
    print(f"Loading model: {args.model}")
    model = YOLO(args.model)

    # Get model name
    model_name = Path(args.model).stem

    # Export to requested formats
    exported_models = {}

    for fmt in args.format:
        output_path = os.path.join(args.output_dir, f"{model_name}.{fmt}")

        if fmt == "onnx":
            path = export_onnx(
                model,
                output_path,
                imgsz=args.imgsz,
                dynamic=args.dynamic,
                simplify=True,
                opset=args.opset,
            )
            exported_models["onnx"] = path

        elif fmt == "torchscript":
            path = export_torchscript(
                model,
                output_path,
                imgsz=args.imgsz,
                optimize=True,
            )
            exported_models["torchscript"] = path

            # Quantize if requested
            if args.quantize:
                quant_path = os.path.join(
                    args.output_dir, f"{model_name}_int8.torchscript"
                )
                quant_path = quantize_torchscript(path, quant_path)
                exported_models["torchscript_int8"] = quant_path

        elif fmt == "tflite":
            path = export_tflite(
                model,
                output_path,
                imgsz=args.imgsz,
                int8=args.quantize,
            )
            if path:
                exported_models["tflite"] = path

    # Benchmark if requested
    if args.benchmark:
        for fmt, path in exported_models.items():
            if path and os.path.exists(path):
                format_type = fmt.split("_")[0]  # Remove _int8 suffix
                try:
                    benchmark_model(
                        path,
                        format_type,
                        num_runs=args.benchmark_runs,
                        imgsz=args.imgsz,
                    )
                except Exception as e:
                    print(f"Benchmark failed for {fmt}: {e}\n")

    # Summary
    print(f"\n{'='*60}")
    print("Export Summary")
    print(f"{'='*60}\n")
    print(f"Input model: {args.model}")
    print(f"Output directory: {args.output_dir}\n")
    print("Exported models:")
    for fmt, path in exported_models.items():
        if path and os.path.exists(path):
            size = os.path.getsize(path) / 1024 / 1024
            print(f"  ✓ {fmt}: {path} ({size:.2f} MB)")
        else:
            print(f"  ✗ {fmt}: Export failed")
    print()


if __name__ == "__main__":
    main()
