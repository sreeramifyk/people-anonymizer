"""
Unit Tests for Inference Engine

Tests detection, anonymization, and preprocessing functions.

Usage:
    pytest src/tests/test_inference.py -v
"""

import pytest
import numpy as np
import cv2
from unittest.mock import Mock, patch

# Add parent directory to path for imports
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from inference import InferenceEngine, Detection, ModelLoader
from config import settings


class TestInferenceEngine:
    """Test suite for InferenceEngine."""

    @pytest.fixture
    def engine(self):
        """Create inference engine fixture."""
        with patch.object(ModelLoader, "load_onnx", return_value=Mock()):
            engine = InferenceEngine()
            return engine

    @pytest.fixture
    def sample_frame(self):
        """Create sample frame for testing."""
        return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

    def test_preprocess_frame(self, engine, sample_frame):
        """Test frame preprocessing."""
        processed = engine.preprocess_frame(sample_frame, (640, 480))

        # Check shape: (1, 3, 480, 640)
        assert processed.shape == (1, 3, 480, 640)

        # Check dtype
        assert processed.dtype == np.float32

        # Check normalization (values in [0, 1])
        assert 0 <= processed.min() <= processed.max() <= 1

    def test_anonymize_region_blur(self, engine, sample_frame):
        """Test blur anonymization."""
        bbox = (100, 100, 200, 200)
        result = engine.anonymize_region(sample_frame, bbox, mode="blur")

        # Check that frame is modified
        assert not np.array_equal(result, sample_frame)

        # Check that only region is modified
        assert np.array_equal(result[0:99, :], sample_frame[0:99, :])

    def test_anonymize_region_pixelate(self, engine, sample_frame):
        """Test pixelate anonymization."""
        bbox = (100, 100, 200, 200)
        result = engine.anonymize_region(sample_frame, bbox, mode="pixelate")

        assert not np.array_equal(result, sample_frame)

    def test_anonymize_region_silhouette(self, engine, sample_frame):
        """Test silhouette anonymization."""
        bbox = (100, 100, 200, 200)
        result = engine.anonymize_region(sample_frame, bbox, mode="silhouette")

        # Check that region is blacked out
        region = result[100:200, 100:200]
        assert np.all(region == 0)

    def test_process_frame_structure(self, engine, sample_frame):
        """Test that process_frame returns correct structure."""
        with patch.object(engine, "detect_persons", return_value=[]):
            with patch.object(engine, "detect_faces", return_value=[]):
                detections, output_frame = engine.process_frame(sample_frame)

                # Check return structure
                assert isinstance(detections, dict)
                assert "persons" in detections
                assert "faces" in detections
                assert "detection_time_ms" in detections
                assert isinstance(output_frame, np.ndarray)

    def test_detection_object(self):
        """Test Detection dataclass."""
        detection = Detection(
            bbox=(10, 20, 100, 200), confidence=0.95, class_id=0, class_name="person"
        )

        assert detection.bbox == (10, 20, 100, 200)
        assert detection.confidence == 0.95
        assert detection.class_name == "person"

    def test_postprocess_detections(self, engine):
        """Test detection postprocessing."""
        # Create dummy outputs (simplified YOLO format)
        outputs = np.array(
            [
                [
                    [100, 100, 200, 200, 0.9, 0],  # x1, y1, x2, y2, conf, class
                    [300, 300, 400, 400, 0.8, 0],
                    [50, 50, 100, 100, 0.3, 0],  # Low confidence
                ]
            ]
        )

        detections = engine.postprocess_detections(
            outputs,
            original_shape=(480, 640),
            input_shape=(640, 480),
            confidence_threshold=0.5,
            class_name="person",
        )

        # Should filter out low confidence detection
        assert len(detections) <= 2

        # Check detection properties
        for det in detections:
            assert isinstance(det, Detection)
            assert det.confidence >= 0.5
            assert det.class_name == "person"
            # Check bbox is within bounds
            x1, y1, x2, y2 = det.bbox
            assert 0 <= x1 < x2 <= 640
            assert 0 <= y1 < y2 <= 480


class TestAnonymization:
    """Test anonymization functions."""

    def test_blur_anonymization(self):
        """Test blur anonymization produces different output."""
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        region = frame[100:200, 100:200].copy()

        # Apply blur
        ksize = 51
        blurred = cv2.GaussianBlur(region, (ksize, ksize), 0)

        # Check that blur changed the region
        assert not np.array_equal(region, blurred)

    def test_pixelate_anonymization(self):
        """Test pixelation effect."""
        region = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)

        # Pixelate
        blocks = 10
        small = cv2.resize(region, (blocks, blocks))
        pixelated = cv2.resize(small, (100, 100), interpolation=cv2.INTER_NEAREST)

        # Check pixelation worked
        assert not np.array_equal(region, pixelated)

    def test_silhouette_anonymization(self):
        """Test silhouette (black region)."""
        region = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        silhouette = np.zeros_like(region)

        # Check all zeros
        assert np.all(silhouette == 0)


class TestModelLoader:
    """Test model loading functions."""

    @patch("inference.ort")
    def test_load_onnx(self, mock_ort):
        """Test ONNX model loading."""
        mock_session = Mock()
        mock_ort.InferenceSession.return_value = mock_session

        session = ModelLoader.load_onnx("dummy_model.onnx", num_threads=4)

        assert session is not None
        mock_ort.InferenceSession.assert_called_once()

    @patch("inference.torch")
    def test_load_torchscript(self, mock_torch):
        """Test TorchScript model loading."""
        mock_model = Mock()
        mock_torch.jit.load.return_value = mock_model

        model = ModelLoader.load_torchscript("dummy_model.torchscript")

        assert model is not None
        mock_torch.jit.load.assert_called_once()


# Integration tests
@pytest.mark.integration
class TestInferenceIntegration:
    """Integration tests (require actual models)."""

    @pytest.mark.skip(reason="Requires trained model")
    def test_full_inference_pipeline(self):
        """Test complete inference pipeline with real model."""
        engine = InferenceEngine()

        # Create test image with person
        frame = cv2.imread("tools/sample_images/test_person.jpg")
        assert frame is not None

        # Run inference
        detections, output_frame = engine.process_frame(frame, anonymize=True)

        # Check results
        assert isinstance(detections, dict)
        assert len(detections["persons"]) > 0
        assert output_frame.shape == frame.shape


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
