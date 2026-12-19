"""
Alert Module for Zone Intrusion Detection

Handles:
- Zone definition and management
- Person-in-zone detection
- Alert scheduling and cooldown
- Email notifications via SMTP

Usage:
    alert_manager = AlertManager()
    await alert_manager.check_zones(detections, zones)
"""

"""
Alert Module for Zone Intrusion Detection

Handles:
- Zone definition and management
- Person-in-zone detection
- Alert scheduling and cooldown
- Email notifications via SMTP

Usage:
    alert_manager = AlertManager()
    await alert_manager.check_zones(detections, zones)
"""

import asyncio
import aiosmtplib
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dataclasses import dataclass
import cv2
import numpy as np

from config import settings


@dataclass
class Zone:
    """Zone definition."""

    id: str
    name: str
    polygon: List[Tuple[int, int]]  # List of (x, y) points
    enabled: bool = True
    alert_cooldown: int = 60  # seconds


class ZoneChecker:
    """Checks if detections are within defined zones."""

    @staticmethod
    def point_in_polygon(
        point: Tuple[int, int], polygon: List[Tuple[int, int]]
    ) -> bool:
        x, y = point
        n = len(polygon)
        inside = False

        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y

        return inside

    @staticmethod
    def bbox_center(bbox: Tuple[int, int, int, int]) -> Tuple[int, int]:
        x1, y1, x2, y2 = bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    @classmethod
    def is_detection_in_zone(cls, bbox: Tuple[int, int, int, int], zone: Zone) -> bool:
        center = cls.bbox_center(bbox)
        return cls.point_in_polygon(center, zone.polygon)

    @classmethod
    def count_detections_in_zone(cls, detections: List[Dict], zone: Zone) -> int:
        count = 0
        for detection in detections:
            bbox = detection.get("bbox")
            if bbox and cls.is_detection_in_zone(bbox, zone):
                count += 1
        return count


class EmailSender:
    """Sends email alerts via SMTP."""

    @staticmethod
    def _validate_smtp_config() -> Tuple[bool, str]:
        """
        Validate SMTP configuration before attempting to send.

        Returns:
            Tuple of (is_valid, error_message)
        """
        missing = []
        if not settings.SMTP_HOST:
            missing.append("SMTP_HOST")
        if not settings.SMTP_USER:
            missing.append("SMTP_USER")
        if not settings.SMTP_PASSWORD:
            missing.append("SMTP_PASSWORD")
        if not settings.EMAIL_FROM:
            missing.append("EMAIL_FROM")
        if not settings.ALERT_EMAIL:
            missing.append("ALERT_EMAIL")

        if missing:
            return False, f"Missing SMTP config: {', '.join(missing)}. Check your .env file."
        return True, ""

    @staticmethod
    async def send_email(
        subject: str,
        body: str,
        to_email: str,
        html: bool = False,
    ) -> Tuple[bool, Optional[str]]:
        """
        Send email alert.

        Args:
            subject: Email subject
            body: Email body
            to_email: Recipient email
            html: Whether body is HTML

        Returns:
            Tuple of (success, error_message)
        """
        # Validate config before wasting a TCP connection
        valid, err = EmailSender._validate_smtp_config()
        if not valid:
            print(f"✗ Email config error: {err}")
            return False, err

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = settings.EMAIL_FROM
            msg["To"] = to_email

            if html:
                msg.attach(MIMEText(body, "html"))
            else:
                msg.attach(MIMEText(body, "plain"))

            # FIX: Port 465 = direct SSL (use_tls=True)
            #      Port 587 = STARTTLS upgrade (start_tls=True)
            # The original code used use_tls=True on port 587 — WRONG.
            if settings.SMTP_PORT == 465:
                await aiosmtplib.send(
                    msg,
                    hostname=settings.SMTP_HOST,
                    port=settings.SMTP_PORT,
                    username=settings.SMTP_USER,
                    password=settings.SMTP_PASSWORD,
                    use_tls=True,
                )
            else:
                # Default: port 587 with STARTTLS
                await aiosmtplib.send(
                    msg,
                    hostname=settings.SMTP_HOST,
                    port=settings.SMTP_PORT,
                    username=settings.SMTP_USER,
                    password=settings.SMTP_PASSWORD,
                    start_tls=True,
                )

            print(f"✓ Email sent to {to_email}")
            return True, None

        except aiosmtplib.SMTPAuthenticationError as e:
            error_msg = f"SMTP Authentication failed. Check SMTP_USER/SMTP_PASSWORD: {str(e)}"
            print(f"✗ {error_msg}")
            return False, error_msg

        except aiosmtplib.SMTPConnectError as e:
            error_msg = f"Cannot connect to SMTP server {settings.SMTP_HOST}:{settings.SMTP_PORT}: {str(e)}"
            print(f"✗ {error_msg}")
            return False, error_msg

        except Exception as e:
            error_msg = f"Failed to send email: {type(e).__name__}: {str(e)}"
            print(f"✗ {error_msg}")
            return False, error_msg


class AlertManager:
    """Manages zone intrusion alerts."""

    def __init__(self):
        self.zones: Dict[str, Zone] = {}
        self.last_alert_time: Dict[str, datetime] = {}
        self.zone_entry_time: Dict[str, datetime] = {}

        # Warn loudly at startup if email is misconfigured
        valid, err = EmailSender._validate_smtp_config()
        if not valid:
            print(f"⚠️  AlertManager WARNING: {err}")
            print("   Zone intrusion alerts will NOT be sent until this is fixed.")

    def add_zone(self, zone: Zone):
        self.zones[zone.id] = zone
        print(f"✓ Added zone: {zone.name} (ID: {zone.id})")

    def remove_zone(self, zone_id: str):
        if zone_id in self.zones:
            del self.zones[zone_id]
            if zone_id in self.last_alert_time:
                del self.last_alert_time[zone_id]
            if zone_id in self.zone_entry_time:
                del self.zone_entry_time[zone_id]
            print(f"✓ Removed zone: {zone_id}")

    def update_zone(self, zone: Zone):
        self.zones[zone.id] = zone
        print(f"✓ Updated zone: {zone.name}")

    def get_zones(self) -> List[Zone]:
        return list(self.zones.values())

    def is_cooldown_active(self, zone_id: str) -> bool:
        if zone_id not in self.last_alert_time:
            return False

        zone = self.zones.get(zone_id)
        if not zone:
            return False

        elapsed = (datetime.now() - self.last_alert_time[zone_id]).total_seconds()
        return elapsed < zone.alert_cooldown

    async def check_zones(
        self, detections: List[Dict], frame: Optional[np.ndarray] = None
    ) -> List[Dict]:
        """
        Check all zones for intrusions and send alerts.

        Returns:
            List of zone intrusion events
        """
        if not settings.ENABLE_ZONE_DETECTION or not settings.ENABLE_ALERTS:
            return []

        events = []

        for zone in self.zones.values():
            if not zone.enabled:
                continue

            num_persons = ZoneChecker.count_detections_in_zone(detections, zone)

            if num_persons > 0:
                if zone.id not in self.zone_entry_time:
                    self.zone_entry_time[zone.id] = datetime.now()

                time_in_zone = (
                    datetime.now() - self.zone_entry_time[zone.id]
                ).total_seconds()

                # FIX: Track whether alert was sent for THIS specific event
                alert_sent_this_event = False

                if time_in_zone >= settings.ZONE_MIN_DETECTION_TIME:
                    if (
                        not self.is_cooldown_active(zone.id)
                        and settings.is_alert_time()
                    ):
                        success, _ = await self.send_zone_alert(zone, num_persons, frame)
                        if success:
                            self.last_alert_time[zone.id] = datetime.now()
                            alert_sent_this_event = True

                    events.append(
                        {
                            "zone_id": zone.id,
                            "zone_name": zone.name,
                            "num_persons": num_persons,
                            "time_in_zone": time_in_zone,
                            "alert_sent": alert_sent_this_event,  # FIX: accurate flag
                        }
                    )
            else:
                if zone.id in self.zone_entry_time:
                    del self.zone_entry_time[zone.id]

        return events

    async def send_zone_alert(
        self, zone: Zone, num_persons: int, frame: Optional[np.ndarray] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Send zone intrusion alert email.

        Returns:
            Tuple of (success, error_message)
        """
        subject = f"Zone Intrusion Alert: {zone.name}"

        body = f"""
        <html>
        <body>
            <h2>Zone Intrusion Detected</h2>
            <p><strong>Zone:</strong> {zone.name}</p>
            <p><strong>Number of persons:</strong> {num_persons}</p>
            <p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p><strong>System:</strong> {settings.APP_NAME}</p>
            <hr>
            <p><em>This is an automated alert from your security system.</em></p>
        </body>
        </html>
        """

        success, error = await EmailSender.send_email(
            subject=subject,
            body=body,
            to_email=settings.ALERT_EMAIL,
            html=True,
        )

        if success:
            print(f"✓ Alert sent for zone: {zone.name}")
        else:
            print(f"✗ Failed to send alert for zone: {zone.name} - {error}")

        # FIX: return result so check_zones can accurately track alert_sent
        return success, error

    def draw_zones(
        self, frame: np.ndarray, color=(0, 255, 255), thickness=2
    ) -> np.ndarray:
        output = frame.copy()

        for zone in self.zones.values():
            if not zone.enabled:
                continue

            pts = np.array(zone.polygon, np.int32)
            pts = pts.reshape((-1, 1, 2))

            cv2.polylines(output, [pts], True, color, thickness)

            if len(zone.polygon) > 0:
                x, y = zone.polygon[0]
                cv2.putText(
                    output,
                    zone.name,
                    (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    color,
                    2,
                )

        return output


# Global alert manager instance
_alert_manager = None


def get_alert_manager() -> AlertManager:
    """Get or create global alert manager."""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager