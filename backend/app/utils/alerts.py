import httpx
import structlog

from app.config import settings

logger = structlog.get_logger()


def send_alert(message: str, level: str = "warning") -> None:
    """Send an alert via configured channels (Slack and/or email)."""
    if settings.slack_webhook_url:
        _send_slack_alert(message, level)

    if settings.alert_email:
        logger.info("email_alert_would_send", to=settings.alert_email, message=message)


def _send_slack_alert(message: str, level: str) -> None:
    emoji = {"error": ":red_circle:", "warning": ":warning:", "info": ":information_source:"}.get(level, ":memo:")

    payload = {
        "text": f"{emoji} *Altum RegTracker Alert*\n{message}",
    }

    try:
        with httpx.Client(timeout=10) as client:
            response = client.post(settings.slack_webhook_url, json=payload)
            response.raise_for_status()
            logger.info("slack_alert_sent")
    except Exception as e:
        logger.error("slack_alert_failed", error=str(e))
