"""Durable reviewed submissions. An ambiguous submission is never replayed automatically."""

import hashlib
import hmac
import secrets
import time
from uuid import uuid4

import httpx

from focus.notifications import EmailPayload, GoogleMail, Rejected, Retryable, address
from focus.progress_report import valid_phone

SCHEMA = """
CREATE TABLE IF NOT EXISTS session_reports(session_id INTEGER PRIMARY KEY,body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS session_activity(session_id INTEGER,kind TEXT,value TEXT,ref TEXT,
 PRIMARY KEY(session_id,kind,ref));
CREATE TABLE IF NOT EXISTS verified_contacts(address TEXT PRIMARY KEY,challenge TEXT,expires REAL,attempts INTEGER,verified INTEGER);
CREATE TABLE IF NOT EXISTS report_outbox(id TEXT PRIMARY KEY,session_id INTEGER,provider TEXT,sender TEXT,recipient TEXT,
 body TEXT,status TEXT,tries INTEGER DEFAULT 0,next_try REAL DEFAULT 0,receipt TEXT DEFAULT '',
 UNIQUE(session_id,provider,recipient));
"""


class ReportQueue:
    def __init__(self, db, config):
        self.db, self.config = db, config

    def is_verified(self, target):
        with self.db.connection() as db:
            return bool(
                db.execute(
                    "SELECT 1 FROM verified_contacts WHERE address=? AND verified=1", (target,)
                ).fetchone()
            )

    def _send_sms(self, target, body):
        cfg = self.config
        if not (
            cfg.twilio_account_sid
            and cfg.twilio_auth_token
            and valid_phone(cfg.twilio_from_number)
            and valid_phone(target)
        ):
            raise Rejected("SMS sender or recipient unavailable.")
        response = httpx.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{cfg.twilio_account_sid}/Messages.json",
            auth=(cfg.twilio_account_sid, cfg.twilio_auth_token),
            data={"From": cfg.twilio_from_number, "To": target, "Body": body},
            timeout=12,
        )
        if response.status_code == 429:
            raise Retryable("SMS rate limit.")
        if 400 <= response.status_code < 500:
            raise Rejected("SMS rejected.")
        response.raise_for_status()
        data = response.json()
        if data.get("status") in ("failed", "undelivered", "canceled"):
            raise Rejected("SMS failed.")
        return ("confirmed" if data["status"] == "delivered" else "submitted"), data["sid"]

    def challenge(self, target, provider, sender):
        if provider != "sms":
            target = address(target)
        elif not valid_phone(target):
            raise ValueError("Enter a valid phone number.")
        code = f"{secrets.randbelow(100_000_000):08d}"
        key = uuid4().hex
        digest = hashlib.sha256((key + code).encode()).hexdigest()
        with self.db.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT expires FROM verified_contacts WHERE address=?", (target,)).fetchone()
            if row and row[0] > time.time() + 540:
                raise ValueError("Wait one minute before requesting another code.")
            db.execute(
                "INSERT OR REPLACE INTO verified_contacts VALUES (?,?,?,?,0)",
                (target, key + ":" + digest, time.time() + 600, 0),
            )
        body = f"Your GUTS EDU verification code is {code}. It expires in 10 minutes. Share it with the student only if you agree to receive reviewed study reports."
        if provider == "sms":
            self._send_sms(target, body)
        else:
            GoogleMail(provider).submit(
                EmailPayload(sender, target, "Verify GUTS EDU report recipient", body, key)
            )

    def verify(self, target, code):
        with self.db.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM verified_contacts WHERE address=?", (target,)).fetchone()
            if not row or row["verified"] or row["expires"] < time.time() or row["attempts"] >= 5:
                return False
            salt, digest = row["challenge"].split(":")
            ok = hmac.compare_digest(hashlib.sha256((salt + code).encode()).hexdigest(), digest)
            db.execute(
                "UPDATE verified_contacts SET verified=?,attempts=attempts+1 WHERE address=?",
                (int(ok), target),
            )
            return ok

    def approve(self, session, provider, sender, target, reviewed):
        if provider == "sms":
            if not valid_phone(target) or not self.is_verified(target):
                raise ValueError("Verify the SMS recipient first.")
        elif not self.is_verified(address(target)) or provider not in ("gmail", "smtp"):
            raise ValueError("Verify the intended email recipient first.")
        else:
            address(sender)
        with self.db.connection() as db:
            source = db.execute("SELECT body FROM session_reports WHERE session_id=?", (session,)).fetchone()
            if not source or source[0] != reviewed:
                raise ValueError("Review the current report before sharing.")
            db.execute(
                """INSERT OR IGNORE INTO report_outbox(id,session_id,provider,sender,recipient,body,status)
             VALUES (?,?,?,?,?,?,'queued')""",
                (uuid4().hex, session, provider, sender, target, reviewed),
            )

    def process_one(self):
        now = time.time()
        with self.db.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "UPDATE report_outbox SET status='unknown' WHERE status='submitting' AND next_try<?", (now,)
            )
            row = db.execute(
                "SELECT * FROM report_outbox WHERE status='queued' AND next_try<=? ORDER BY rowid LIMIT 1",
                (now,),
            ).fetchone()
            if not row:
                return
            db.execute(
                "UPDATE report_outbox SET status='submitting',tries=tries+1,next_try=? WHERE id=?",
                (now + 600, row["id"]),
            )
        payload = EmailPayload(
            row["sender"], row["recipient"], "GUTS EDU study progress report", row["body"], row["id"]
        )
        receipt = ""
        try:
            if row["provider"] == "sms":
                state, receipt = self._send_sms(payload.recipient, payload.body)
            else:
                receipt = GoogleMail(row["provider"]).submit(payload)
                state = "submitted"
        except Retryable:
            state = "queued" if row["tries"] < 2 else "failed"
        except (Rejected, FileNotFoundError):
            state = "failed"
        except Exception:
            state = "unknown"
        with self.db.connection() as db:
            db.execute(
                "UPDATE report_outbox SET status=?,receipt=?,next_try=? WHERE id=?",
                (state, receipt, time.time() + 30 * 2 ** row["tries"], row["id"]),
            )
        return state
