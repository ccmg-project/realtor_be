"""Email delivery helpers for password reset flows."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage

from app.core.config import settings


class MailService:
    def __init__(self, smtp_host: str | None = None, smtp_port: int | None = None):
        self.smtp_host = smtp_host or settings.mail_host
        self.smtp_port = smtp_port or settings.mail_port

    def send_reset_password_email(self, to_email: str, reset_link: str) -> None:
        if not settings.mail_user or not settings.mail_password:
            raise RuntimeError("Mail credentials are not configured")

        message = EmailMessage()
        message["Subject"] = "Reset your Realtor AI password"
        message["From"] = settings.mail_user
        message["To"] = to_email
        message.set_content(
            f"We received a request to reset your password.\n\n"
            f"Use this link to reset your password: {reset_link}\n\n"
            f"If you did not request this, you can ignore this email."
        )

        with smtplib.SMTP(self.smtp_host, self.smtp_port) as smtp:
            smtp.starttls()
            smtp.login(settings.mail_user, settings.mail_password)
            smtp.send_message(message)
