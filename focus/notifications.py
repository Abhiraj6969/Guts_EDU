"""Local export and authorized email providers for reviewed messages."""

import base64
import json
import os
import re
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

import httpx

SCOPES = {"gmail": "https://www.googleapis.com/auth/gmail.send", "smtp": "https://mail.google.com/"}
SERVICE = "GUTS EDU report sender"


def address(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}", value
    ):
        raise ValueError("Enter one complete email address.")
    return value


@dataclass(frozen=True)
class EmailPayload:
    sender: str
    recipient: str
    subject: str
    body: str
    key: str

    def mime(self):
        msg = EmailMessage()
        msg["From"] = address(self.sender)
        msg["To"] = address(self.recipient)
        msg["Subject"] = self.subject
        msg["Message-ID"] = f"<{self.key}@guts.local>"
        msg.set_content(self.body)
        return msg


class NotificationProvider(Protocol):
    def submit(self, payload: EmailPayload) -> str: ...


class Retryable(Exception):
    """Provider rejected the submission temporarily before acceptance."""


class Rejected(Exception):
    """Provider definitively rejected the submission."""


class LocalExport:
    def __init__(self, folder):
        self.folder = Path(folder)

    def submit(self, payload):
        from tempfile import NamedTemporaryFile

        self.folder.mkdir(parents=True, exist_ok=True)
        dest = self.folder / (payload.key + ".txt")
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.folder, delete=False) as tmp:
            tmp.write(payload.body)
        os.replace(tmp.name, dest)
        return str(dest)


def client_config():
    path = os.getenv("GUTS_GOOGLE_CLIENT_JSON")
    if not path:
        raise ValueError("Set GUTS_GOOGLE_CLIENT_JSON to your Google desktop OAuth client file.")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    client = data["installed"]
    # Tokens and authorization codes may only go to Google.
    if (
        client["auth_uri"] != "https://accounts.google.com/o/oauth2/auth"
        or client["token_uri"] != "https://oauth2.googleapis.com/token"
    ):
        raise ValueError("Use a Google-issued desktop client file.")
    return data


def vault():
    from keyring.backends.Windows import WinVaultKeyring

    return WinVaultKeyring()


def connect(provider):
    from google.auth.transport.requests import Request
    from google.oauth2.id_token import verify_oauth2_token
    from google_auth_oauthlib.flow import InstalledAppFlow

    config = client_config()
    flow = InstalledAppFlow.from_client_config(
        config,
        scopes=["openid", "https://www.googleapis.com/auth/userinfo.email", SCOPES[provider]],
        autogenerate_code_verifier=True,
    )
    creds = flow.run_local_server(
        host="127.0.0.1", port=0, timeout_seconds=120, prompt="consent", access_type="offline"
    )
    claims = verify_oauth2_token(creds.id_token, Request(), config["installed"]["client_id"])
    if claims.get("email_verified") is not True or not creds.refresh_token:
        raise ValueError("Google did not verify the sender and grant offline authorization.")
    sender = address(claims["email"])
    vault().set_password(SERVICE, provider + ":" + sender, creds.refresh_token)
    return sender


def access_token(provider, sender):
    from google.auth.exceptions import RefreshError, TransportError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    refresh = vault().get_password(SERVICE, provider + ":" + address(sender))
    if not refresh:
        raise Rejected("Connect this sender in settings.")
    cfg = client_config()["installed"]
    creds = Credentials(
        None,
        refresh_token=refresh,
        token_uri=cfg["token_uri"],
        client_id=cfg["client_id"],
        client_secret=cfg["client_secret"],
    )
    try:
        creds.refresh(Request())
    except TransportError as exc:
        raise Retryable("Google authorization temporarily unavailable.") from exc
    except RefreshError as exc:
        raise Rejected("Reconnect the sender account.") from exc
    return creds.token


class GoogleMail:
    def __init__(self, provider):
        if provider not in SCOPES:
            raise ValueError("Unknown email provider.")
        self.provider = provider

    def submit(self, payload):
        msg = payload.mime()
        token = access_token(self.provider, payload.sender)
        if self.provider == "gmail":
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            try:
                response = httpx.post(
                    "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                    headers={"Authorization": "Bearer " + token},
                    json={"raw": raw},
                    timeout=12,
                )
            except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
                raise Retryable("Could not connect to Gmail.") from exc
            if response.status_code == 429:
                raise Retryable("Gmail rate limit.")
            if 400 <= response.status_code < 500:
                raise Rejected("Gmail rejected the message.")
            response.raise_for_status()
            return response.json()["id"]
        try:
            server = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=12, context=ssl.create_default_context())
        except OSError as exc:
            raise Retryable("Could not connect to SMTP.") from exc
        try:
            server.ehlo()
            server.auth(
                "XOAUTH2",
                lambda challenge=None: (
                    f"user={payload.sender}\x01auth=Bearer {token}\x01\x01" if challenge is None else ""
                ),
            )
            server.send_message(msg)
            return str(msg["Message-ID"])
        except smtplib.SMTPRecipientsRefused as exc:
            if all(400 <= code < 500 for code, _ in exc.recipients.values()):
                raise Retryable("Temporary recipient rejection.") from exc
            raise Rejected("SMTP rejected the recipient.") from exc
        except smtplib.SMTPResponseException as exc:
            if 400 <= exc.smtp_code < 500:
                raise Retryable("Temporary SMTP rejection.") from exc
            raise Rejected("SMTP rejected the message.") from exc
        finally:
            server.close()
