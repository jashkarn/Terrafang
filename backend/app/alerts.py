"""
Alert System for Wildlife Detection — Gmail Email Alerts (FREE)
================================================================
Sends email alerts via Gmail SMTP when threats are detected.
No paid service needed — just a Gmail account with App Password.

Setup:
  1. Enable 2-Factor Authentication on your Gmail account
  2. Go to https://myaccount.google.com/apppasswords
  3. Generate an App Password for "Mail"
  4. Set EMAIL_SENDER and EMAIL_PASSWORD in your .env file
"""

import smtplib
import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field
import os

from .config import settings


@dataclass
class AlertRecord:
    """Record of a sent alert."""
    id: str = ""
    species: str = ""
    threat_level: str = ""
    timestamp: str = ""
    recipients: list = field(default_factory=list)
    channel: str = ""
    status: str = "pending"  # pending, sent, failed
    message: str = ""


# Alert cooldown tracking to prevent spam
_alert_cooldowns: dict = {}
COOLDOWN_SECONDS = settings.ALERT_COOLDOWN_SECONDS


class AlertSystem:
    """
    Email-based alert system using Gmail SMTP.
    Completely free, unlimited alerts, instant delivery.
    """

    def __init__(self):
        self._enabled = False
        self._alert_history: list = []
        self._init_email()

    def _init_email(self):
        """Check if email credentials are configured."""
        if settings.EMAIL_ENABLED and settings.EMAIL_SENDER and settings.EMAIL_PASSWORD:
            # Test connection on init
            try:
                server = smtplib.SMTP(settings.EMAIL_SMTP_HOST, settings.EMAIL_SMTP_PORT, timeout=5)
                server.ehlo()
                server.starttls()
                server.login(settings.EMAIL_SENDER, settings.EMAIL_PASSWORD)
                server.quit()
                self._enabled = True
                print(f"[ALERTS] Gmail SMTP connected ({settings.EMAIL_SENDER})")
                print(f"[ALERTS] Recipients: {settings.EMAIL_RECIPIENTS}")
            except Exception as e:
                print(f"[ALERTS] Gmail connection failed: {e}")
                print("[ALERTS] Check EMAIL_SENDER and EMAIL_PASSWORD in .env")
                self._enabled = False
        else:
            print("[ALERTS] Email not configured — alerts will be simulated (logged only)")
            print("[ALERTS] To enable: set EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECIPIENTS in .env")
            self._enabled = False

    def _check_cooldown(self, species: str) -> bool:
        """Check if we're still in cooldown period for this species."""
        if species in _alert_cooldowns:
            elapsed = (datetime.now() - _alert_cooldowns[species]).total_seconds()
            if elapsed < COOLDOWN_SECONDS:
                return False  # Still in cooldown
        return True  # OK to send

    def _update_cooldown(self, species: str):
        """Update the cooldown timer for a species."""
        _alert_cooldowns[species] = datetime.now()

    def _get_threat_emoji(self, threat_level: str) -> str:
        """Get emoji for threat level."""
        return {
            "critical": "🚨",
            "high": "⚠️",
            "medium": "🔶",
            "low": "ℹ️",
        }.get(threat_level, "📢")

    def _get_species_emoji(self, species: str) -> str:
        """Get emoji for species type."""
        emoji_map = {
            "fire": "🔥", "smoke": "💨",
            "elephant": "🐘", "tiger": "🐯", "lion": "🦁",
            "bear": "🐻", "leopard": "🐆", "wolf": "🐺",
            "snake": "🐍", "crocodile": "🐊", "rhino": "🦏",
            "poacher": "🚷", "vehicle": "🚗", "human": "🚶",
        }
        return emoji_map.get(species, "🦁")

    def _get_quick_advice(self, species: str) -> str:
        """Get quick safety advice for a species."""
        advice_map = {
            "fire": "Evacuate area immediately. Contact fire department. Move upwind.",
            "smoke": "Possible fire nearby. Investigate source. Prepare to evacuate.",
            "bear": "Stay indoors. Do NOT run. Make loud noises if encountered.",
            "elephant": "Move to high ground immediately. Avoid open fields.",
            "tiger": "Stay indoors. Do NOT approach. Alert forest department.",
            "lion": "Do NOT run. Back away slowly. Maintain eye contact.",
            "leopard": "Stay indoors. Keep children and pets inside. Secure livestock.",
            "wolf": "Stay in groups. Make loud noises. Do not turn your back.",
            "snake": "Do not approach. Keep distance. Wear boots if moving outside.",
            "crocodile": "Stay away from water bodies. Maintain 15m distance minimum.",
            "poacher": "Do NOT confront. Contact authorities immediately. Document if safe.",
            "vehicle": "Possible unauthorized access. Monitor and report.",
        }
        return advice_map.get(species, "Stay calm and move to safety. Contact authorities.")

    def _format_email_subject(self, species: str, threat_level: str) -> str:
        """Format email subject line."""
        emoji = self._get_threat_emoji(threat_level)
        return f"{emoji} WILDLIFE ALERT: {species.upper()} detected [{threat_level.upper()}]"

    def _format_email_body(self, species: str, threat_level: str, confidence: float, timestamp: float, fire_prediction=None) -> str:
        """Format a detailed HTML email body with optional fire spread prediction."""
        emoji = self._get_species_emoji(species)
        threat_emoji = self._get_threat_emoji(threat_level)
        advice = self._get_quick_advice(species)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # GPS info
        gps_text = "Not configured"
        if settings.GPS_LATITUDE and settings.GPS_LONGITUDE:
            gps_text = f"{settings.GPS_LATITUDE}, {settings.GPS_LONGITUDE}"
            maps_link = f"https://maps.google.com/?q={settings.GPS_LATITUDE},{settings.GPS_LONGITUDE}"
            gps_text += f' (<a href="{maps_link}">View on Map</a>)'

        # Threat color
        colors = {"critical": "#dc3545", "high": "#fd7e14", "medium": "#ffc107", "low": "#28a745"}
        color = colors.get(threat_level, "#6c757d")

        # Fire prediction section
        fire_html = ""
        if fire_prediction:
            risk_colors = {"extreme": "#dc3545", "high": "#fd7e14", "moderate": "#ffc107", "low": "#28a745"}
            risk_color = risk_colors.get(fire_prediction.risk_level, "#6c757d")
            weather = fire_prediction.weather

            fire_html = f"""
    <div style="background: #1a1a2e; padding: 20px; border: 2px solid {risk_color}; border-top: none;">
        <h3 style="color: {risk_color}; margin: 0 0 15px 0;">🔥 FIRE SPREAD PREDICTION</h3>

        <table style="width: 100%; border-collapse: collapse; color: #e0e0e0;">
            <tr>
                <td style="padding: 6px 0; font-weight: bold; color: #aaa;">Wind:</td>
                <td style="padding: 6px 0;">{weather.wind_speed} km/h from {weather.wind_direction_name}</td>
            </tr>
            <tr>
                <td style="padding: 6px 0; font-weight: bold; color: #aaa;">Humidity:</td>
                <td style="padding: 6px 0;">{weather.humidity}% {'(DRY - high risk)' if weather.humidity < 40 else ''}</td>
            </tr>
            <tr>
                <td style="padding: 6px 0; font-weight: bold; color: #aaa;">Temperature:</td>
                <td style="padding: 6px 0;">{weather.temperature}°C</td>
            </tr>
            <tr>
                <td style="padding: 6px 0; font-weight: bold; color: #aaa;">Spread Direction:</td>
                <td style="padding: 6px 0; font-weight: bold; color: white;">{fire_prediction.spread_direction}</td>
            </tr>
            <tr>
                <td style="padding: 6px 0; font-weight: bold; color: #aaa;">Spread Speed:</td>
                <td style="padding: 6px 0; font-weight: bold; color: white;">~{fire_prediction.spread_rate_kmh} km/h</td>
            </tr>
        </table>

        <div style="margin-top: 15px; padding: 12px; background: #2d2d44; border-radius: 6px;">
            <p style="margin: 0 0 8px 0; color: #aaa; font-size: 12px; text-transform: uppercase;">Estimated Fire Radius</p>
            <table style="width: 100%; color: #e0e0e0;">
                <tr>
                    <td style="padding: 4px 0;">30 minutes:</td>
                    <td style="padding: 4px 0; font-weight: bold;">{fire_prediction.radius_30min_km} km</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0;">60 minutes:</td>
                    <td style="padding: 4px 0; font-weight: bold;">{fire_prediction.radius_60min_km} km</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0;">2 hours:</td>
                    <td style="padding: 4px 0; font-weight: bold;">{fire_prediction.radius_120min_km} km</td>
                </tr>
            </table>
        </div>

        <div style="margin-top: 15px; padding: 10px; background: {risk_color}; border-radius: 6px; text-align: center;">
            <span style="color: white; font-weight: bold; font-size: 16px;">
                RISK: {fire_prediction.risk_level.upper()} ({fire_prediction.risk_score}/100)
            </span>
        </div>
    </div>

    <div style="background: #fff3cd; padding: 15px; border: 1px solid #ffc107; border-top: none;">
        <strong>⚡ Recommended Action:</strong><br>
        {fire_prediction.recommended_action}
    </div>
"""
        else:
            fire_html = f"""
    <div style="background: #fff3cd; padding: 15px; border: 1px solid #ffc107; border-top: none;">
        <strong>⚡ Recommended Action:</strong><br>
        {advice}
    </div>
"""

        html = f"""
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
    <div style="background: {color}; color: white; padding: 20px; border-radius: 8px 8px 0 0;">
        <h1 style="margin: 0; font-size: 24px;">{threat_emoji} Wildlife Detection Alert</h1>
        <p style="margin: 5px 0 0 0; opacity: 0.9;">Threat Level: {threat_level.upper()}</p>
    </div>

    <div style="background: #f8f9fa; padding: 20px; border: 1px solid #dee2e6;">
        <table style="width: 100%; border-collapse: collapse;">
            <tr>
                <td style="padding: 8px 0; font-weight: bold;">Species:</td>
                <td style="padding: 8px 0;">{emoji} {species.upper()}</td>
            </tr>
            <tr>
                <td style="padding: 8px 0; font-weight: bold;">Confidence:</td>
                <td style="padding: 8px 0;">{confidence:.0%}</td>
            </tr>
            <tr>
                <td style="padding: 8px 0; font-weight: bold;">Detected at:</td>
                <td style="padding: 8px 0;">{now}</td>
            </tr>
            <tr>
                <td style="padding: 8px 0; font-weight: bold;">Video timestamp:</td>
                <td style="padding: 8px 0;">{timestamp:.1f}s</td>
            </tr>
            <tr>
                <td style="padding: 8px 0; font-weight: bold;">Location:</td>
                <td style="padding: 8px 0;">{gps_text}</td>
            </tr>
        </table>
    </div>

    {fire_html}

    <div style="background: #e9ecef; padding: 10px; text-align: center; border-radius: 0 0 8px 8px; font-size: 12px; color: #6c757d;">
        Terrafang | Automated Alert
    </div>
</div>
"""
        return html

    def _format_plain_message(self, species: str, threat_level: str, confidence: float, timestamp: float) -> str:
        """Format plain text message (for logging/display)."""
        emoji = self._get_species_emoji(species)
        now = datetime.now().strftime("%H:%M:%S")
        return f"{emoji} [{threat_level.upper()}] {species.upper()} detected ({confidence:.0%}) at {now}"

    async def send_email_alert(self, subject: str, html_body: str, image_path: str = None) -> bool:
        """Send email alert via Gmail SMTP with optional detection image attached."""
        if not self._enabled:
            print(f"[ALERTS] Email (simulated): {subject}")
            return True

        recipients = [r.strip() for r in settings.EMAIL_RECIPIENTS.split(",") if r.strip()]
        if not recipients:
            print("[ALERTS] No EMAIL_RECIPIENTS configured")
            return False

        try:
            # Run SMTP in thread to avoid blocking async loop
            def _send():
                msg = MIMEMultipart("mixed")
                msg["Subject"] = subject
                msg["From"] = settings.EMAIL_SENDER
                msg["To"] = ", ".join(recipients)

                # HTML body part
                html_part = MIMEMultipart("alternative")
                html_part.attach(MIMEText(html_body, "html"))
                msg.attach(html_part)

                # Attach detection image if available
                if image_path and os.path.exists(image_path):
                    with open(image_path, "rb") as img_file:
                        img_data = img_file.read()
                    img_attachment = MIMEImage(img_data, name=os.path.basename(image_path))
                    img_attachment.add_header(
                        "Content-Disposition", "attachment",
                        filename=os.path.basename(image_path)
                    )
                    msg.attach(img_attachment)

                server = smtplib.SMTP(settings.EMAIL_SMTP_HOST, settings.EMAIL_SMTP_PORT, timeout=10)
                server.ehlo()
                server.starttls()
                server.login(settings.EMAIL_SENDER, settings.EMAIL_PASSWORD)
                server.sendmail(settings.EMAIL_SENDER, recipients, msg.as_string())
                server.quit()

            await asyncio.to_thread(_send)
            img_status = " + image" if image_path and os.path.exists(image_path) else ""
            print(f"[ALERTS] Email sent to {', '.join(recipients)}: {subject}{img_status}")
            return True

        except Exception as e:
            print(f"[ALERTS] Email failed: {e}")
            return False

    async def dispatch_alert(
        self,
        species: str,
        threat_level: str,
        confidence: float,
        timestamp: float = 0.0,
        image_path: str = None,
        channels: list = None,
    ) -> Optional[AlertRecord]:
        """
        Dispatch alert via Gmail email with detection image attached.
        For fire/smoke: includes predictive fire spread analysis.
        Respects cooldown period to prevent alert spam.
        """
        # Check cooldown
        if not self._check_cooldown(species):
            return None

        # Only alert for medium+ threats
        if threat_level == "low":
            return None

        # === Fire/Smoke Prediction ===
        fire_prediction = None
        if species in ("fire", "smoke"):
            try:
                from .fire_prediction import predict_fire_spread
                fire_prediction = await predict_fire_spread()
            except Exception as e:
                print(f"[ALERTS] Fire prediction failed (non-critical): {e}")

        # Format messages
        subject = self._format_email_subject(species, threat_level)
        if fire_prediction:
            subject = f"🔥 FIRE ALERT + SPREAD PREDICTION [{fire_prediction.risk_level.upper()} RISK]"
        html_body = self._format_email_body(species, threat_level, confidence, timestamp, fire_prediction)
        plain_msg = self._format_plain_message(species, threat_level, confidence, timestamp)

        # Get recipients
        recipients = [r.strip() for r in settings.EMAIL_RECIPIENTS.split(",") if r.strip()]

        record = AlertRecord(
            species=species,
            threat_level=threat_level,
            timestamp=datetime.now().isoformat(),
            recipients=recipients,
            channel="email",
            message=plain_msg,
        )

        # Send email with image attachment
        success = await self.send_email_alert(subject, html_body, image_path=image_path)

        if success:
            record.status = "sent"
            self._update_cooldown(species)
        else:
            record.status = "failed"

        self._alert_history.append(record)
        return record

    def get_alert_history(self) -> list:
        """Return recent alert history."""
        return self._alert_history[-50:]

    def clear_cooldowns(self):
        """Clear all cooldowns (for testing)."""
        _alert_cooldowns.clear()

    @property
    def is_enabled(self) -> bool:
        """Check if alert system is properly configured."""
        return self._enabled


# Singleton instance
alert_system = AlertSystem()
