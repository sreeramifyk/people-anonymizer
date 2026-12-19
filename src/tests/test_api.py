"""
API Tests for People Anonymizer Backend

Tests FastAPI endpoints using TestClient.

Usage:
    pytest src/tests/test_api.py -v
"""

import pytest
import base64
import json
from pathlib import Path
import sys
import numpy as np
import cv2

from fastapi.testclient import TestClient
from app import app

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))



@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def sample_image():
    """Create sample test image."""
    # Create a simple 640x480 test image
    img = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    return img


@pytest.fixture
def sample_image_base64(sample_image):
    """Encode sample image as base64."""
    _, buffer = cv2.imencode(".jpg", sample_image)
    img_base64 = base64.b64encode(buffer).decode("utf-8")
    return img_base64


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_check(self, client):
        """Test /health endpoint."""
        response = client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data


class TestRootEndpoint:
    """Test root endpoint."""

    def test_root(self, client):
        """Test / endpoint."""
        response = client.get("/")
        assert response.status_code == 200

        data = response.json()
        assert "app" in data
        assert "version" in data
        assert "docs" in data


class TestPredictEndpoint:
    """Test image prediction endpoint."""

    def test_predict_with_file(self, client, sample_image):
        """Test /predict with file upload."""
        # Encode image as bytes
        _, buffer = cv2.imencode(".jpg", sample_image)
        img_bytes = buffer.tobytes()

        response = client.post(
            "/predict",
            files={"file": ("test.jpg", img_bytes, "image/jpeg")},
            data={"anonymize": "true"},
        )

        assert response.status_code == 200

        data = response.json()
        assert "detections" in data
        assert "image" in data
        assert "timestamp" in data

    def test_predict_invalid_file(self, client):
        """Test /predict with invalid file."""
        response = client.post(
            "/predict", files={"file": ("test.txt", b"not an image", "text/plain")}
        )

        assert response.status_code == 400 or response.status_code == 500


class TestZoneEndpoints:
    """Test zone management endpoints."""

    def test_get_zones_empty(self, client):
        """Test GET /zones when no zones exist."""
        response = client.get("/zones")
        assert response.status_code == 200

        data = response.json()
        assert "zones" in data
        assert isinstance(data["zones"], list)

    def test_create_zone(self, client):
        """Test POST /zones to create zone."""
        zone_data = {
            "id": "test_zone_1",
            "name": "Test Zone",
            "polygon": [[100, 100], [200, 100], [200, 200], [100, 200]],
            "enabled": True,
            "alert_cooldown": 300,
        }

        response = client.post("/zones", json=zone_data)
        assert response.status_code == 200

        data = response.json()
        assert "message" in data
        assert data["zone_id"] == "test_zone_1"

    def test_get_zones_after_create(self, client):
        """Test GET /zones after creating zone."""
        # Create a zone first
        zone_data = {
            "id": "test_zone_2",
            "name": "Test Zone 2",
            "polygon": [[50, 50], [150, 50], [150, 150], [50, 150]],
            "enabled": True,
            "alert_cooldown": 300,
        }
        client.post("/zones", json=zone_data)

        # Get zones
        response = client.get("/zones")
        assert response.status_code == 200

        data = response.json()
        assert len(data["zones"]) > 0

    def test_delete_zone(self, client):
        """Test DELETE /zones/{zone_id}."""
        # Create a zone first
        zone_data = {
            "id": "test_zone_delete",
            "name": "Zone to Delete",
            "polygon": [[10, 10], [50, 10], [50, 50], [10, 50]],
            "enabled": True,
            "alert_cooldown": 300,
        }
        client.post("/zones", json=zone_data)

        # Delete it
        response = client.delete("/zones/test_zone_delete")
        assert response.status_code == 200

        data = response.json()
        assert "message" in data


class TestSettingsEndpoints:
    """Test settings management endpoints."""

    def test_get_settings(self, client):
        """Test GET /settings."""
        response = client.get("/settings")
        assert response.status_code == 200

        data = response.json()
        assert "detection_confidence" in data
        assert "face_confidence" in data
        assert "anonymization_mode" in data

    def test_update_settings(self, client):
        """Test POST /settings."""
        new_settings = {
            "detection_confidence": 0.6,
            "anonymization_mode": "pixelate",
            "enable_alerts": False,
        }

        response = client.post("/settings", json=new_settings)
        assert response.status_code == 200

        data = response.json()
        assert "message" in data
        assert "updated_fields" in data


class TestStatisticsEndpoint:
    """Test statistics endpoint."""

    def test_get_statistics(self, client):
        """Test GET /statistics."""
        response = client.get("/statistics?since_hours=24")
        assert response.status_code == 200

        data = response.json()
        assert "period_start" in data
        assert "period_end" in data
        assert "total_detection_events" in data


class TestMaintenanceEndpoint:
    """Test maintenance endpoints."""

    def test_cleanup(self, client):
        """Test POST /maintenance/cleanup."""
        response = client.post("/maintenance/cleanup?retention_days=7")
        assert response.status_code == 200

        data = response.json()
        assert "message" in data


# Integration tests (require models)
@pytest.mark.integration
class TestInferenceIntegration:
    """Integration tests requiring actual models."""

    @pytest.mark.skip(reason="Requires trained models")
    def test_predict_with_person_detection(self, client):
        """Test prediction with actual person in image."""
        # Load test image with person
        test_img_path = "tools/sample_images/person_1.jpg"

        if not Path(test_img_path).exists():
            pytest.skip("Test image not found")

        with open(test_img_path, "rb") as f:
            img_bytes = f.read()

        response = client.post(
            "/predict",
            files={"file": ("person.jpg", img_bytes, "image/jpeg")},
            data={"anonymize": "true", "draw_detections": "false"},
        )

        assert response.status_code == 200

        data = response.json()
        assert "detections" in data
        assert "persons" in data["detections"]
        assert len(data["detections"]["persons"]) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
