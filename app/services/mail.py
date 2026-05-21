"""Email delivery helpers for password reset flows."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from html import escape

from app.core.config import settings
from app.core.logger import logger


class MailService:
    def __init__(self, smtp_host: str | None = None, smtp_port: int | None = None):
        self.smtp_host = smtp_host or settings.mail_host
        self.smtp_port = smtp_port or settings.mail_port

    def send_reset_password_email(self, to_email: str, reset_link: str, *, expires_minutes: int) -> None:
        if not settings.mail_user or not settings.mail_password:
            logger.error("[MailService] Mail credentials are not configured in settings")
            raise RuntimeError("Mail credentials are not configured")

        expires_hours = expires_minutes / 60
        expires_short_label = f"{expires_minutes} phút" if expires_minutes < 60 else f"{expires_hours:.1f} giờ"

        logger.info("[MailService] Preparing reset password email to %s", to_email)
        subject = "Đặt lại mật khẩu Realtor AI"
        text_body = (
            "Xin chào,\n\n"
            "Chúng tôi đã nhận được yêu cầu đặt lại mật khẩu cho tài khoản của bạn.\n"
            f"Đường dẫn đặt lại mật khẩu sẽ hết hạn sau {expires_short_label}.\n\n"
            f"Mở liên kết sau để đặt lại mật khẩu: {reset_link}\n\n"
            "Nếu bạn không yêu cầu thao tác này, bạn có thể bỏ qua email này."
        )
        html_body = f"""
        <html>
          <body style="margin:0; padding:0; background:#f6f8fc; font-family:Arial,Helvetica,sans-serif; color:#1f2937;">
            <div style="max-width:640px; margin:0 auto; padding:32px 16px;">
              <div style="background:#ffffff; border-radius:16px; overflow:hidden; box-shadow:0 10px 30px rgba(15,23,42,0.08); border:1px solid #e5e7eb;">
                <div style="background:linear-gradient(135deg,#2563eb 0%,#7c3aed 100%); padding:32px; color:#fff;">
                  <div style="font-size:14px; opacity:0.9; margin-bottom:8px;">Realtor AI Copilot</div>
                  <h1 style="margin:0; font-size:28px; line-height:1.2;">Đặt lại mật khẩu</h1>
                  <p style="margin:12px 0 0; font-size:15px; line-height:1.6; opacity:0.95;">Chúng tôi đã nhận được yêu cầu đặt lại mật khẩu cho tài khoản của bạn.</p>
                </div>

                <div style="padding:32px;">
                  <p style="margin:0 0 16px; font-size:15px; line-height:1.7;">Liên kết đặt lại mật khẩu bên dưới sẽ hết hạn sau <strong>{escape(expires_short_label)}</strong>.</p>

                  <div style="text-align:center; margin:28px 0;">
                    <a href="{escape(reset_link)}" style="display:inline-block; background:#2563eb; color:#ffffff; text-decoration:none; font-weight:700; padding:14px 24px; border-radius:10px; font-size:15px;">Đặt lại mật khẩu ngay</a>
                  </div>

                  <div style="background:#f8fafc; border:1px solid #e5e7eb; border-radius:12px; padding:16px;">
                    <div style="font-size:13px; color:#6b7280; margin-bottom:8px;">Hoặc sao chép liên kết này vào trình duyệt:</div>
                    <div style="word-break:break-all; font-size:13px; color:#111827;">{escape(reset_link)}</div>
                  </div>

                  <p style="margin:24px 0 0; font-size:13px; line-height:1.6; color:#6b7280;">Nếu bạn không yêu cầu thao tác này, hãy bỏ qua email này. Mật khẩu của bạn sẽ không thay đổi cho đến khi bạn mở liên kết và hoàn tất đặt lại.</p>
                </div>
              </div>
            </div>
          </body>
        </html>
        """.strip()

        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = settings.mail_user
        message["To"] = to_email
        message.set_content(text_body)
        message.add_alternative(html_body, subtype="html")

        logger.info("[MailService] Connecting to SMTP server at %s:%s to send email", self.smtp_host, self.smtp_port)
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as smtp:
                smtp.starttls()
                smtp.login(settings.mail_user, settings.mail_password)
                smtp.send_message(message)
            logger.info("[MailService] Reset password email sent successfully to %s", to_email)
        except Exception as e:
            logger.error("[MailService] Failed to send reset password email to %s: %s", to_email, str(e), exc_info=True)
            raise
