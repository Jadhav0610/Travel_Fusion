import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from loguru import logger

from app.configuration.settings import settings


class EmailService:
    """Sends transactional email over SMTP. Falls back to logging when SMTP credentials
    are not configured, so the auth flow stays testable without a real mail account."""

    @staticmethod
    def _send(to_email: str, subject: str, html_body: str) -> None:
        if not settings.SMTP_USERNAME or not settings.SMTP_PASSWORD:
            logger.warning(
                f"SMTP not configured — email not sent. To={to_email} Subject='{subject}' Body:\n{html_body}"
            )
            return

        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = settings.SMTP_FROM_EMAIL
        message["To"] = to_email
        message.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM_EMAIL, to_email, message.as_string())

    @classmethod
    def send_otp_email(cls, to_email: str, otp_code: str) -> None:
        cls._send(
            to_email,
            "Verify your Travel Fusion account",
            f"<p>Your verification code is <b>{otp_code}</b>. It expires in 10 minutes.</p>",
        )

    @classmethod
    def send_password_reset_email(cls, to_email: str, reset_token: str) -> None:
        cls._send(
            to_email,
            "Reset your Travel Fusion password",
            f"<p>Use this token to reset your password (valid 15 minutes): <b>{reset_token}</b></p>",
        )
