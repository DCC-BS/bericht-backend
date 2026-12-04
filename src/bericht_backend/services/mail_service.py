"""Sends report emails with the generated Word document attached."""

import asyncio
import smtplib
from email.message import EmailMessage

from dcc_backend_common.logger import get_logger

from bericht_backend.utils.app_config import AppConfig

logger = get_logger(__name__)

DOCX_MAINTYPE = "application"
DOCX_SUBTYPE = "vnd.openxmlformats-officedocument.wordprocessingml.document"


class MailService:
    """Sends emails through the configured SMTP server."""

    def __init__(self, app_config: AppConfig) -> None:
        self.app_config = app_config

    def build_message(
        self,
        to_email: str,
        subject: str,
        body: str,
        word_attachment: bytes | None = None,
        word_filename: str = "document.docx",
    ) -> EmailMessage:
        """Build the email, attaching the Word document if one is given."""
        msg = EmailMessage()
        msg["From"] = self.app_config.mail_from
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)

        if word_attachment:
            msg.add_attachment(
                word_attachment,
                maintype=DOCX_MAINTYPE,
                subtype=DOCX_SUBTYPE,
                filename=word_filename,
            )
        return msg

    def _send(self, msg: EmailMessage) -> None:
        with smtplib.SMTP(self.app_config.smtp_host, self.app_config.smtp_port, timeout=30) as server:
            server.send_message(msg)

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        word_attachment: bytes | None = None,
        word_filename: str = "document.docx",
    ) -> bool:
        """Send an email, optionally with a Word document attached.

        smtplib is blocking, so the send runs in a worker thread.

        Returns:
            True if the email was sent, False otherwise.
        """
        msg = self.build_message(to_email, subject, body, word_attachment, word_filename)
        try:
            await asyncio.to_thread(self._send, msg)
        except smtplib.SMTPException, OSError:
            logger.exception("Failed to send email", subject=subject)
            return False

        logger.info("Email sent successfully", subject=subject)
        return True
