# Place at: app/services/email_service.py
#
# Minimal SMTP sender (stdlib only, no extra dependency). Uses STARTTLS, which is
# what Gmail and most providers expect on port 587.

import smtplib
from email.mime.text import MIMEText

from app.core.config import settings


def send_share_email(*, to_email: str, project_name: str, share_link: str) -> None:
    subject = f'"{project_name}" was shared with you'
    body = (
        f'You\'ve been given a link to view the "{project_name}" task list and '
        f"follow its progress.\n\n"
        f"Open it here:\n{share_link}\n\n"
        f"This link doesn't require an account and works for {settings.SHARE_TOKEN_EXPIRE_DAYS} days."
    )

    message = MIMEText(body, "plain", "utf-8")
    message["Subject"] = subject
    message["From"] = settings.SMTP_FROM or settings.SMTP_USERNAME
    message["To"] = to_email

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
        if settings.SMTP_USE_TLS:
            server.starttls()
        if settings.SMTP_USERNAME:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(message)
