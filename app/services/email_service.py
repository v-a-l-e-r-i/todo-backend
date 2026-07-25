# Place at: app/services/email_service.py (replaces the SMTP version)
#
# Uses Resend's HTTPS API instead of raw SMTP — Railway blocks outbound SMTP
# on Free/Trial/Hobby plans, but plain HTTPS (this) always works.
# Sign up free at https://resend.com, grab an API key from the dashboard.

import httpx

from app.core.config import settings

RESEND_API_URL = "https://api.resend.com/emails"


def send_share_email(*, to_email: str, project_name: str, share_link: str) -> None:
    subject = f'"{project_name}" was shared with you'
    html = (
        f'<p>You\'ve been given a link to view the <strong>{project_name}</strong> '
        f"task list and follow its progress.</p>"
        f'<p><a href="{share_link}">{share_link}</a></p>'
        f"<p>This link doesn't require an account and works for "
        f"{settings.SHARE_TOKEN_EXPIRE_DAYS} days.</p>"
    )

    response = httpx.post(
        RESEND_API_URL,
        headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
        json={
            # "onboarding@resend.dev" works out of the box with no domain setup,
            # but only delivers to the email you signed up to Resend with.
            # Once you verify your own domain in Resend, switch this to
            # something like "Ledger <share@yourdomain.com>".
            "from": settings.RESEND_FROM,
            "to": [to_email],
            "subject": subject,
            "html": html,
        },
        timeout=10,
    )
    response.raise_for_status()
