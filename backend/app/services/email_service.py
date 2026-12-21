import asyncio
import smtplib
import ssl
from email.message import EmailMessage
from typing import List, Optional, Tuple
from fastapi import HTTPException, status
from backend.app.core.config import is_placeholder_value, settings


class EmailService:
    """
    SMTP email delivery service for registration verification and password-reset OTPs.
    Configuration is strictly read from environment variables; missing or placeholder config fails loudly.
    """

    def check_configuration(self) -> Tuple[bool, List[str]]:
        missing = []
        if not settings.SMTP_HOST or is_placeholder_value(settings.SMTP_HOST):
            missing.append("SMTP_HOST")
        if not settings.SMTP_USER or is_placeholder_value(settings.SMTP_USER):
            missing.append("SMTP_USER")
        if not settings.SMTP_PASSWORD or is_placeholder_value(settings.SMTP_PASSWORD):
            missing.append("SMTP_PASSWORD")
        if not settings.SMTP_FROM_EMAIL or is_placeholder_value(settings.SMTP_FROM_EMAIL):
            missing.append("SMTP_FROM_EMAIL")
        return len(missing) == 0, missing

    def get_safe_diagnostics(self) -> dict:
        ok, missing = self.check_configuration()
        return {
            "configured": ok,
            "missingCount": len(missing),
            "missingVariables": missing,
            "useTls": bool(settings.SMTP_USE_TLS),
            "useSsl": bool(settings.SMTP_USE_SSL),
            "port": int(settings.SMTP_PORT),
            "deliveryChannel": "email",
        }

    def ensure_configured(self):
        ok, missing = self.check_configuration()
        if not ok:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Email delivery service is not configured on this server. "
                    f"Missing or placeholder environment variable(s): {', '.join(missing)}."
                ),
            )

    def _classify_smtp_error(self, exc: Exception) -> Tuple[str, str]:
        if isinstance(exc, smtplib.SMTPAuthenticationError):
            return (
                "authentication_failed",
                "SMTP authentication failed. For Gmail, ensure 2-Step Verification is enabled and use an App Password instead of your normal password.",
            )
        if isinstance(exc, smtplib.SMTPRecipientsRefused):
            return ("recipient_refused", "The recipient email address was rejected by the SMTP server.")
        if isinstance(exc, ssl.SSLError):
            return ("ssl_tls_error", "SSL/TLS negotiation failed with the SMTP server. Verify SMTP_PORT, SMTP_USE_TLS, and SMTP_USE_SSL.")
        if isinstance(exc, (TimeoutError, smtplib.SMTPServerDisconnected)):
            return ("connection_timeout", "Timed out or disconnected while communicating with the SMTP server.")
        if isinstance(exc, OSError):
            return ("connection_refused", "Could not connect to the configured SMTP host and port.")
        return (f"smtp_{type(exc).__name__}", f"Failed to send verification email via configured SMTP server ({type(exc).__name__}).")

    def _send_sync(self, msg: EmailMessage):
        context = ssl.create_default_context()
        if settings.SMTP_USE_SSL or settings.SMTP_PORT == 465:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15, context=context) as server:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                server.ehlo()
                if settings.SMTP_USE_TLS:
                    server.starttls(context=context)
                    server.ehlo()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)

    async def send_otp_email(
        self,
        to_email: str,
        recipient_name: str,
        otp: str,
        purpose: str,
        expires_minutes: int,
    ) -> None:
        self.ensure_configured()

        is_reset = purpose == "password_reset"
        subject = (
            "Resilify Password Reset Verification Code"
            if is_reset
            else "Verify Your Resilify User Account"
        )
        action_label = "reset your password" if is_reset else "complete your Resilify account registration"
        safe_name = (recipient_name or "User").strip()

        text_body = (
            f"Hello {safe_name},\n\n"
            f"Use the following 6-digit verification code to {action_label}:\n\n"
            f"    {otp}\n\n"
            f"This code expires in {expires_minutes} minutes.\n"
            "Do not share this code with anyone. If you did not request this, you can safely ignore this email.\n\n"
            "- Resilify Digital Wellbeing Security Team"
        )

        html_body = f"""
        <div style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 520px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 14px; background-color: #ffffff;">
          <h2 style="color: #4f46e5; margin: 0 0 12px 0;">Resilify Security Verification</h2>
          <p style="color: #334155; font-size: 14px; line-height: 1.6;">
            Hello <strong>{safe_name}</strong>,
          </p>
          <p style="color: #334155; font-size: 14px; line-height: 1.6;">
            Enter the 6-digit verification code below to {action_label}:
          </p>
          <div style="margin: 22px 0; padding: 16px; background-color: #eef2ff; border: 1px dashed #6366f1; border-radius: 10px; text-align: center;">
            <span style="font-family: Consolas, monospace; font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #1e1b4b;">{otp}</span>
          </div>
          <p style="color: #64748b; font-size: 12px; line-height: 1.5;">
            This verification code is valid for <strong>{expires_minutes} minutes</strong> and can only be used once.
          </p>
          <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 18px 0;" />
          <p style="color: #94a3b8; font-size: 11px;">
            If you did not initiate this request, please disregard this message. Never share your OTP with anyone.
          </p>
        </div>
        """

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        msg["To"] = to_email
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")

        try:
            await asyncio.to_thread(self._send_sync, msg)
        except Exception as exc:
            # Never log SMTP credentials or OTP; report clear diagnostic reason
            reason_code, safe_detail = self._classify_smtp_error(exc)
            print(f"[Email] SMTP delivery failure ({reason_code}).")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=safe_detail,
            ) from exc


email_service = EmailService()
