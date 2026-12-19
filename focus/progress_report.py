"""Student-reviewed study progress report & optional parent notification."""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from core.config import AppConfig


@dataclass
class StudySummaryReport:
    student_name: str
    planned_minutes: int
    completed_minutes: float
    topics_covered: list[str]
    quiz_accuracy: float | None
    warnings_count: int
    exited_early: bool
    suggested_next_steps: str

    def to_text(self) -> str:
        topics = ", ".join(self.topics_covered) if self.topics_covered else "General Study"
        status_note = "Exited before planned session end." if self.exited_early else "Completed planned session!"
        accuracy = "Not scored" if self.quiz_accuracy is None else f"{self.quiz_accuracy:.1f}%"
        return (
            f"GUTS EDU — Study Session Report for {self.student_name}\n"
            f"Status: {status_note}\n"
            f"Study Completed: {self.completed_minutes:.1f} min / {self.planned_minutes} min planned\n"
            f"Topics Studied: {topics}\n"
            f"Quiz Accuracy: {accuracy}\n"
            f"Focus Warnings: {self.warnings_count}\n"
            f"Suggested Next Steps: {self.suggested_next_steps}\n"
        )


def valid_phone(number: str) -> bool:
    return re.fullmatch(r"\+[1-9][0-9]{6,14}", number) is not None


def send_parent_sms(report: StudySummaryReport, config: AppConfig, number: str) -> tuple[bool, str]:
    if not valid_phone(number):
        return False, "Enter the parent number with + and the country code."
    sid = config.twilio_account_sid
    if not (re.fullmatch(r"AC[0-9a-fA-F]{32}", sid) and config.twilio_auth_token and valid_phone(config.twilio_from_number)):
        return False, "SMS needs TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER in .env."
    status = "ended the study session early" if report.exited_early else "completed the planned session"
    topics = ", ".join(dict.fromkeys(report.topics_covered))[:180] or "No lesson topic recorded"
    body = (f"GUTS EDU: {report.student_name} {status}. "
            f"Active timer: {report.completed_minutes:.1f} of {report.planned_minutes} min. "
            f"Topics opened: {topics}. Focus reminders: {report.warnings_count}.")
    try:
        response = httpx.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                              auth=(sid, config.twilio_auth_token), timeout=8,
                              data={"To": number, "From": config.twilio_from_number, "Body": body})
        response.raise_for_status()
        result = response.json()
        status = result.get("status")
        if result.get("sid") and status in {"accepted", "queued", "sending", "sent", "delivered"}:
            return True, f"Parent SMS status: {status}."
        return False, "SMS provider did not confirm acceptance."
    except httpx.HTTPStatusError as exc:
        return False, f"SMS provider rejected the request (HTTP {exc.response.status_code})."
    except (httpx.HTTPError, ValueError):
        return False, "SMS status unknown. Check your provider message log."
