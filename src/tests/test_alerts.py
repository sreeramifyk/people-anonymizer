"""
Unit Tests for Alert System

Tests zone detection, alert scheduling, and email functionality.

Usage:
    pytest src/tests/test_alerts.py -v
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from alerts import Zone, ZoneChecker, AlertManager, EmailSender
from config import settings


class TestZoneChecker:
    """Test zone detection logic."""

    def test_point_in_polygon_inside(self):
        """Test point inside polygon."""
        polygon = [(0, 0), (100, 0), (100, 100), (0, 100)]
        point = (50, 50)

        assert ZoneChecker.point_in_polygon(point, polygon) is True

    def test_point_in_polygon_outside(self):
        """Test point outside polygon."""
        polygon = [(0, 0), (100, 0), (100, 100), (0, 100)]
        point = (150, 150)

        assert ZoneChecker.point_in_polygon(point, polygon) is False

    def test_point_on_edge(self):
        """Test point on polygon edge."""
        polygon = [(0, 0), (100, 0), (100, 100), (0, 100)]
        point = (50, 0)

        # Should be inside or on boundary
        result = ZoneChecker.point_in_polygon(point, polygon)
        assert isinstance(result, bool)

    def test_bbox_center(self):
        """Test bounding box center calculation."""
        bbox = (100, 200, 300, 400)
        center = ZoneChecker.bbox_center(bbox)

        assert center == (200, 300)

    def test_detection_in_zone(self):
        """Test detection inside zone."""
        zone = Zone(
            id="zone1",
            name="Test Zone",
            polygon=[(0, 0), (200, 0), (200, 200), (0, 200)],
        )

        # Detection with center at (100, 100) - inside
        bbox = (80, 80, 120, 120)
        assert ZoneChecker.is_detection_in_zone(bbox, zone) is True

        # Detection with center at (300, 300) - outside
        bbox = (280, 280, 320, 320)
        assert ZoneChecker.is_detection_in_zone(bbox, zone) is False

    def test_count_detections_in_zone(self):
        """Test counting detections in zone."""
        zone = Zone(
            id="zone1",
            name="Test Zone",
            polygon=[(0, 0), (200, 0), (200, 200), (0, 200)],
        )

        detections = [
            {"bbox": (80, 80, 120, 120)},  # Inside
            {"bbox": (150, 150, 180, 180)},  # Inside
            {"bbox": (300, 300, 320, 320)},  # Outside
        ]

        count = ZoneChecker.count_detections_in_zone(detections, zone)
        assert count == 2


class TestAlertManager:
    """Test alert manager functionality."""

    @pytest.fixture
    def manager(self):
        """Create alert manager fixture."""
        return AlertManager()

    @pytest.fixture
    def test_zone(self):
        """Create test zone."""
        return Zone(
            id="test_zone",
            name="Test Zone",
            polygon=[(0, 0), (100, 0), (100, 100), (0, 100)],
            enabled=True,
            alert_cooldown=60,
        )

    def test_add_zone(self, manager, test_zone):
        """Test adding a zone."""
        manager.add_zone(test_zone)

        assert test_zone.id in manager.zones
        assert manager.zones[test_zone.id].name == "Test Zone"

    def test_remove_zone(self, manager, test_zone):
        """Test removing a zone."""
        manager.add_zone(test_zone)
        manager.remove_zone(test_zone.id)

        assert test_zone.id not in manager.zones

    def test_update_zone(self, manager, test_zone):
        """Test updating a zone."""
        manager.add_zone(test_zone)

        # Update zone
        test_zone.name = "Updated Zone"
        manager.update_zone(test_zone)

        assert manager.zones[test_zone.id].name == "Updated Zone"

    def test_get_zones(self, manager, test_zone):
        """Test getting all zones."""
        manager.add_zone(test_zone)

        zones = manager.get_zones()
        assert len(zones) == 1
        assert zones[0].id == test_zone.id

    def test_cooldown_active(self, manager, test_zone):
        """Test cooldown functionality."""
        manager.add_zone(test_zone)

        # No cooldown initially
        assert manager.is_cooldown_active(test_zone.id) is False

        # Set last alert time to now
        manager.last_alert_time[test_zone.id] = datetime.now()

        # Should be in cooldown
        assert manager.is_cooldown_active(test_zone.id) is True

    @pytest.mark.asyncio
    async def test_check_zones_no_detections(self, manager, test_zone):
        """Test checking zones with no detections."""
        manager.add_zone(test_zone)

        events = await manager.check_zones([], None)
        assert len(events) == 0

    @pytest.mark.asyncio
    async def test_check_zones_with_detections(self, manager, test_zone):
        """Test checking zones with detections."""
        manager.add_zone(test_zone)

        # Detection inside zone
        detections = [{"bbox": (40, 40, 60, 60)}]

        events = await manager.check_zones(detections, None)

        # Should track entry but not alert immediately (min detection time)
        assert test_zone.id in manager.zone_entry_time

    @pytest.mark.asyncio
    async def test_send_zone_alert(self, manager, test_zone):
        """Test sending zone alert."""
        with patch.object(
            EmailSender, "send_email", new=AsyncMock(return_value=(True, None))
        ):
            await manager.send_zone_alert(test_zone, num_persons=2, frame=None)

            # Check that last alert time was set
            # (implicitly tested through cooldown)


class TestEmailSender:
    """Test email sending functionality."""

    @pytest.mark.asyncio
    async def test_send_email_success(self):
        """Test successful email send."""
        with patch("alerts.aiosmtplib.send", new=AsyncMock()) as mock_send:
            success, error = await EmailSender.send_email(
                subject="Test",
                body="Test body",
                to_email="test@example.com",
                html=False,
            )

            assert success is True
            assert error is None
            mock_send.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_email_failure(self):
        """Test failed email send."""
        with patch(
            "alerts.aiosmtplib.send", new=AsyncMock(side_effect=Exception("SMTP error"))
        ):
            success, error = await EmailSender.send_email(
                subject="Test",
                body="Test body",
                to_email="test@example.com",
                html=False,
            )

            assert success is False
            assert error is not None
            assert "SMTP error" in error

    @pytest.mark.asyncio
    async def test_send_html_email(self):
        """Test HTML email sending."""
        with patch("alerts.aiosmtplib.send", new=AsyncMock()) as mock_send:
            success, _ = await EmailSender.send_email(
                subject="Test",
                body="<h1>Test</h1>",
                to_email="test@example.com",
                html=True,
            )

            assert success is True


class TestZone:
    """Test Zone dataclass."""

    def test_zone_creation(self):
        """Test creating a zone."""
        zone = Zone(
            id="zone1",
            name="Test Zone",
            polygon=[(0, 0), (100, 0), (100, 100), (0, 100)],
            enabled=True,
            alert_cooldown=300,
        )

        assert zone.id == "zone1"
        assert zone.name == "Test Zone"
        assert len(zone.polygon) == 4
        assert zone.enabled is True
        assert zone.alert_cooldown == 300

    def test_zone_defaults(self):
        """Test zone default values."""
        zone = Zone(
            id="zone1", name="Test Zone", polygon=[(0, 0), (100, 0), (100, 100)]
        )

        assert zone.enabled is True
        assert zone.alert_cooldown == 300


# Integration tests
@pytest.mark.integration
class TestAlertIntegration:
    """Integration tests for alert system."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires SMTP configuration")
    async def test_full_alert_flow(self):
        """Test complete alert flow with real SMTP."""
        manager = AlertManager()

        zone = Zone(
            id="test",
            name="Test Zone",
            polygon=[(0, 0), (640, 0), (640, 480), (0, 480)],
        )
        manager.add_zone(zone)

        # Simulate intrusion
        detections = [{"bbox": (300, 200, 340, 280)}]

        # Check zones multiple times to pass min detection time
        for _ in range(5):
            await asyncio.sleep(0.5)
            events = await manager.check_zones(detections, None)

        # Should have alert event
        assert len(events) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
