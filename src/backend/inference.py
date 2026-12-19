"""
Inference Engine for People Anonymizer

Handles:
- Model loading (ONNX, TorchScript, PyTorch)
- Person detection
- Face detection
- Anonymization (blur, pixelate, silhouette)
- CPU-optimized inference

Usage:
    engine = InferenceEngine()
    detections, anonymized_frame = engine.process_frame(frame)
"""
import sys
import cv2
import numpy as np
np.float = float
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
from pathlib import Path
import time
from config import settings
from yolox.tracker.byte_tracker import BYTETracker
from types import SimpleNamespace

try:
    import onnxruntime as ort
except ImportError:
    ort = None

try:
    import torch
except ImportError:
    torch = None


@dataclass
class Detection:
    """Detection result container."""
    bbox: Tuple[int, int, int, int]  # x1, y1, x2, y2
    confidence: float
    class_id: int
    class_name: str


class ModelLoader:
    """Loads models in various formats."""

    @staticmethod
    def load_onnx(model_path: str, num_threads: int ):
        """
        Load ONNX model with CPU optimization.

        Args:
            model_path: Path to ONNX model
            num_threads: Number of CPU threads

        Returns:
            ONNX Runtime inference session
        """
        if ort is None:
            raise ImportError("onnxruntime not installed. Install with: pip install onnxruntime")

        session_options = ort.SessionOptions()
        session_options.intra_op_num_threads = num_threads
        session_options.inter_op_num_threads = num_threads
        session_options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        session_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

        session = ort.InferenceSession(
            model_path,
            sess_options=session_options,
            providers=['CPUExecutionProvider']
        )

        return session

    @staticmethod
    def load_torchscript(model_path: str):
        """
        Load TorchScript model.

        Args:
            model_path: Path to TorchScript model

        Returns:
            TorchScript model
        """
        if torch is None:
            raise ImportError("torch not installed")

        model = torch.jit.load(model_path)
        model.eval()
        torch.set_num_threads(settings.NUM_THREADS)

        return model

    @staticmethod
    def load_pytorch(model_path: str):
        """
        Load PyTorch model.

        Args:
            model_path: Path to PyTorch model

        Returns:
            PyTorch model
        """
        if torch is None:
            raise ImportError("torch not installed")

        from ultralytics import YOLO

        model = YOLO(model_path)
        return model

def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interW = max(0, xB - xA)
    interH = max(0, yB - yA)
    interArea = interW * interH

    areaA = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    areaB = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])

    union = areaA + areaB - interArea
    return interArea / union if union > 0 else 0


class InferenceEngine:
    """Main inference engine for detection and anonymization."""

    def __init__(self):
        """Initialize inference engine and load models."""
        self.person_model = None
        self.face_model = None
        self.frame_count = 0
        self.last_faces = []
        self.last_persons = []
        self.last_tracked_persons = []
        self.frame_skip = 4
        self.frame_id = 0
        tracker_args = SimpleNamespace(
        track_thresh=0.4,
        track_buffer=30,
        match_thresh=0.8,
        aspect_ratio_thresh=1.6,
        min_box_area=10,
        mot20=False
    )
        self.tracker = BYTETracker(tracker_args, frame_rate=30)
        self.load_models()

    def load_models(self):
        """Load person and face detection models."""
        print("Loading models...")

        # Load person detection model
        person_path = settings.get_model_path("person")
        if person_path.exists():
            if settings.PERSON_MODEL_FORMAT == "onnx":
                self.person_model = ModelLoader.load_onnx(
                    str(person_path),
                    num_threads=settings.NUM_THREADS
                )
            elif settings.PERSON_MODEL_FORMAT == "torchscript":
                self.person_model = ModelLoader.load_torchscript(str(person_path))
            elif settings.PERSON_MODEL_FORMAT == "pytorch":
                self.person_model = ModelLoader.load_pytorch(str(person_path))
            print(f"✓ Loaded person model: {person_path}")
        else:
            print(f"⚠ Person model not found: {person_path}")

        # Load face detection model
        face_path = settings.get_model_path("face")
        if face_path.exists():
            if settings.FACE_MODEL_FORMAT == "onnx":
                self.face_model = ModelLoader.load_onnx(
                    str(face_path),
                    num_threads=settings.NUM_THREADS
                )
            elif settings.FACE_MODEL_FORMAT == "torchscript":
                self.face_model = ModelLoader.load_torchscript(str(face_path))
            elif settings.FACE_MODEL_FORMAT == "pytorch":
                self.face_model = ModelLoader.load_pytorch(str(face_path))
            print(f"✓ Loaded face model: {face_path}")
        else:
            print(f"⚠ Face model not found: {face_path}")

    def preprocess_frame(self, frame: np.ndarray, target_size: Tuple[int, int]) -> np.ndarray:
        """
        Preprocess frame for model input.

        Args:
            frame: Input frame (BGR)
            target_size: Target size (width, height)

        Returns:
            Preprocessed frame
        """
        # Resize
        resized = cv2.resize(frame, target_size)

        # Convert BGR to RGB
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)

        # Normalize to [0, 1]
        normalized = rgb.astype(np.float32) / 255.0

        # Transpose to CHW format
        transposed = np.transpose(normalized, (2, 0, 1))

        # Add batch dimension
        batched = np.expand_dims(transposed, axis=0)

        return batched
    
    def convert_to_tracker_input(self, detections):

        tracker_input = []

        for det in detections:

            x1, y1, x2, y2 = det.bbox
            score = det.confidence

            tracker_input.append([x1, y1, x2, y2, score])

        if len(tracker_input) == 0:
            return np.empty((0,5))

        return np.array(tracker_input)
    
    def postprocess_detections(
        self,
        outputs: np.ndarray,
        original_shape: Tuple[int, int],
        input_shape: Tuple[int, int],
        confidence_threshold: float,
        class_name: str = "person"
    ) -> List[Detection]:

        outputs = outputs[0]          # (5, N)
        boxes = outputs[:4, :]        # x, y, w, h
        scores = outputs[4, :]

        h_orig, w_orig = original_shape
        w_in, h_in = input_shape

        # Guard: if frame has zero dimension, return nothing
        if w_orig == 0 or h_orig == 0:
            return []

        # letterbox params
        r = min(w_in / w_orig, h_in / h_orig)
        if r == 0:
            return []
        new_w = int(w_orig * r)
        new_h = int(h_orig * r)
        pad_x = (w_in - new_w) / 2
        pad_y = (h_in - new_h) / 2

        # 🔑 detect output type
        normalized = boxes.max() <= 1.5

        boxes_xywh = []
        confidences = []

        for i in range(scores.shape[0]):
            conf = float(scores[i])
            if conf < confidence_threshold:
                continue

            x, y, w, h = boxes[:, i]

            # normalize only if needed
            if normalized:
                x *= w_in
                y *= h_in
                w *= w_in
                h *= h_in

            # center → xyxy (input space)
            x1 = x - w / 2
            y1 = y - h / 2
            x2 = x + w / 2
            y2 = y + h / 2

            # undo letterbox
            x1 -= pad_x
            x2 -= pad_x
            y1 -= pad_y
            y2 -= pad_y

            # scale back
            x1 /= r
            y1 /= r
            x2 /= r
            y2 /= r

            # clamp
            x1 = max(0, min(int(x1), w_orig - 1))
            y1 = max(0, min(int(y1), h_orig - 1))
            x2 = max(0, min(int(x2), w_orig - 1))
            y2 = max(0, min(int(y2), h_orig - 1))

            if x2 <= x1 or y2 <= y1:
                continue

            boxes_xywh.append([x1, y1, x2 - x1, y2 - y1])
            confidences.append(conf)

        indices = cv2.dnn.NMSBoxes(
            boxes_xywh,
            confidences,
            confidence_threshold,
            0.45
        )

        detections = []
        if len(indices) > 0:
            for idx in indices.flatten():
                x, y, w, h = boxes_xywh[idx]
                detections.append(
                    Detection(
                        bbox=(x, y, x + w, y + h),
                        confidence=confidences[idx],
                        class_id=0,
                        class_name=class_name,
                    )
                )

        return detections[:settings.MAX_DETECTIONS]



    def detect_persons(self, frame: np.ndarray) -> List[Detection]:
        """
        Detect persons in frame.

        Args:
            frame: Input frame (BGR)

        Returns:
            List of person detections
        """
        if self.person_model is None:
            return []

        # Preprocess
        input_tensor = self.preprocess_frame(frame, settings.INPUT_SIZE)

        # Inference
        if isinstance(self.person_model, ort.InferenceSession):
            input_name = self.person_model.get_inputs()[0].name
            outputs = self.person_model.run(None, {input_name: input_tensor})[0]
            
        else:
            # PyTorch/TorchScript
            with torch.no_grad():
                outputs = self.person_model(torch.from_numpy(input_tensor))
                outputs = outputs.numpy()
                

        # Postprocess
        detections = self.postprocess_detections(
            outputs,
            frame.shape[:2],
            settings.INPUT_SIZE,
            settings.DETECTION_CONFIDENCE,
            class_name="person"
        )
        
        return detections[:settings.MAX_DETECTIONS]

    def detect_faces(self, frame: np.ndarray) -> List[Detection]:
        """
        Detect faces in frame.

        Args:
            frame: Input frame (BGR)

        Returns:
            List of face detections
        """
        if self.face_model is None:
            return []

        # Preprocess
        input_tensor = self.preprocess_frame(frame, settings.INPUT_SIZE)

        # Inference
        if isinstance(self.face_model, ort.InferenceSession):
            input_name = self.face_model.get_inputs()[0].name
            outputs = self.face_model.run(None, {input_name: input_tensor})[0]
        else:
            with torch.no_grad():
                outputs = self.face_model(torch.from_numpy(input_tensor))
                outputs = outputs.numpy()

        # Postprocess
        detections = self.postprocess_detections(
            outputs,
            frame.shape[:2],
            settings.INPUT_SIZE,
            settings.FACE_CONFIDENCE,
            class_name="face"
        )

        return detections

    def anonymize_region(
        self,
        frame: np.ndarray,
        bbox: Tuple[int, int, int, int],
        mode: str = None,
        padding: float = 0.0
    ) -> np.ndarray:
        """
        Anonymize a region in the frame.

        Args:
            frame: Input frame
            bbox: Bounding box (x1, y1, x2, y2)
            mode: Anonymization mode (blur, pixelate, silhouette)
            padding: Padding around bbox (fraction)

        Returns:
            Frame with anonymized region
        """
        if mode is None:
            mode = settings.ANONYMIZATION_MODE

        x1, y1, x2, y2 = bbox
        h, w = frame.shape[:2]

        # Add padding
        if padding > 0:
            pad_x = int((x2 - x1) * padding / 2)
            pad_y = int((y2 - y1) * padding / 2)
            x1 = max(0, x1 - pad_x)
            y1 = max(0, y1 - pad_y)
            x2 = min(w, x2 + pad_x)
            y2 = min(h, y2 + pad_y)

        # Extract region
        region = frame[y1:y2, x1:x2]

        if region.size == 0:
            return frame

        # Apply anonymization
        if mode == "blur":
            # Gaussian blur
            ksize = settings.BLUR_KERNEL_SIZE
            anonymized = cv2.GaussianBlur(region, (ksize, ksize), 0)

        elif mode == "pixelate":
            # Pixelation
            blocks = settings.PIXELATE_BLOCKS
            h_region, w_region = region.shape[:2]

            # Resize down then up
            small = cv2.resize(region, (blocks, blocks), interpolation=cv2.INTER_LINEAR)
            anonymized = cv2.resize(small, (w_region, h_region), interpolation=cv2.INTER_NEAREST)

        elif mode == "silhouette":
            # Black silhouette
            anonymized = np.zeros_like(region)

        else:
            # No anonymization
            anonymized = region

        # Replace region in frame
        frame[y1:y2, x1:x2] = anonymized

        return frame

    def process_frame(
        self,
        frame: np.ndarray,
        anonymize: bool = True
    ) -> Tuple[Dict, np.ndarray]:
        """
        Process frame: detect persons/faces and anonymize.

        Args:
            frame: Input frame (BGR)
            anonymize: Whether to anonymize detections

        Returns:
            Tuple of (detection_results, anonymized_frame)
        """
        
        self.frame_count += 1

        start_time = time.time()
       
    # ---- DETECT ONLY EVERY N FRAMES ----
        if self.frame_count % self.frame_skip == 0 or len(self.last_persons) == 0:

            person_detections = self.detect_persons(frame)
            self.frame_id += 1

            tracker_input = self.convert_to_tracker_input(person_detections)

            tracks = self.tracker.update(
                tracker_input,
                (frame.shape[0], frame.shape[1]),
                (frame.shape[0], frame.shape[1])
            )
            if tracks is None:
                tracks = []
            tracked_persons = self.get_tracked_boxes(tracks) if tracks is not None else []
            face_detections = self.detect_faces(frame)

            # store detections
            self.last_persons = person_detections
            self.last_faces = face_detections
            self.last_tracked_persons = tracked_persons
            skipped = False

        else:
            # reuse previous detections
            person_detections = self.last_persons
            face_detections = self.last_faces
            tracked_persons = self.last_tracked_persons
            skipped = True

        detection_time = time.time() - start_time

        # Create output frame
        output_frame = frame.copy()

        # ---- FACE PRIORITY ANONYMIZATION ----
        if anonymize:

            # 1. Always anonymize faces first
            for face in face_detections:
                output_frame = self.anonymize_region(
                    output_frame,
                    face.bbox,
                    padding=settings.FACE_PADDING
                )

            # 2. Anonymize bodies only if they DON'T overlap a face
            if settings.BODY_ANONYMIZE:
                for person in tracked_persons:
                    skip = False
                    for face in face_detections:
                        if iou(person, face.bbox) > 0.3:
                            skip = True
                            break

                    if not skip:
                        output_frame = self.anonymize_region(
                            output_frame,
                            person,
                            padding=0.0
                        )


        # Prepare results
        results = {
            "persons": [
                {
                    "bbox": d.bbox,
                    "confidence": d.confidence,
                    "class": d.class_name
                }
                for d in person_detections
            ],
            "faces": [
                {
                    "bbox": d.bbox,
                    "confidence": d.confidence,
                    "class": d.class_name
                }
                for d in face_detections
            ],
            "detection_time_ms": detection_time * 1000,
            "fps" : 1.0 / max(detection_time, 1e-5),
            "skipped": False
        }
        #FIX skipped bug
        results["skipped"] = skipped

        #DRAW BOUNDING BOXES HERE
        output_frame = self.draw_detections(
            output_frame,
            results,
            draw_boxes=True,
            draw_labels=True
        )
        return results, output_frame
    
    def reset_tracking(self):
        self.last_persons = []
        self.last_faces = []
        self.last_tracked_persons = []
        self.frame_count = 0

    def get_tracked_boxes(self, tracks):

        boxes = []

        for track in tracks:

            if not track.is_activated:
                continue

            x1, y1, x2, y2 = track.tlbr

            boxes.append((int(x1), int(y1), int(x2), int(y2)))

        return boxes
   
    
    def draw_detections(
        self,
        frame: np.ndarray,
        detections: Dict,
        draw_boxes: bool = True,
        draw_labels: bool = True
    ) -> np.ndarray:
        """
        Draw detection boxes and labels on frame.

        Args:
            frame: Input frame
            detections: Detection results dictionary
            draw_boxes: Whether to draw bounding boxes
            draw_labels: Whether to draw labels

        Returns:
            Frame with drawn detections
        """
        output = frame.copy()

        # Draw person detections
        for person in detections.get("persons", []):
            x1, y1, x2, y2 = person["bbox"]
            conf = person["confidence"]

            if draw_boxes:
                cv2.rectangle(output, (x1, y1), (x2, y2), (0, 255, 0), 2)

            if draw_labels:
                label = f"Person {conf:.2f}"
                cv2.putText(
                    output, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2
                )

        # Draw face detections
        for face in detections.get("faces", []):
            x1, y1, x2, y2 = face["bbox"]
            conf = face["confidence"]

            if draw_boxes:
                cv2.rectangle(output, (x1, y1), (x2, y2), (255, 0, 0), 2)

            if draw_labels:
                label = f"Face {conf:.2f}"
                cv2.putText(
                    output, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2
                )

        return output


# Global inference engine instance
_inference_engine = None


def get_inference_engine() -> InferenceEngine:
    """
    Get or create global inference engine.

    Returns:
        InferenceEngine instance
    """
    global _inference_engine
    if _inference_engine is None:
        _inference_engine = InferenceEngine()
    return _inference_engine