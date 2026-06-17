import json
import uuid

from sqlalchemy.orm import Session

from app.models.consultation import Consultation
from app.models.message import Message
from app.models.report import Report


def create_consultation(db: Session, thread_id: str, patient_case: str) -> Consultation:
    consultation = Consultation(
        thread_id=thread_id,
        patient_case=patient_case,
        status="started",
    )
    db.add(consultation)
    db.commit()
    db.refresh(consultation)
    return consultation


def get_consultation_by_thread(db: Session, thread_id: str) -> Consultation | None:
    return db.query(Consultation).filter(Consultation.thread_id == thread_id).first()


def save_message(db: Session, consultation_id: int, role: str, content: str) -> None:
    db.add(Message(consultation_id=consultation_id, role=role, content=content))
    db.commit()


def upsert_report(db: Session, consultation: Consultation, state: dict) -> Report:
    report = consultation.report
    if not report:
        report = Report(consultation_id=consultation.id)
        db.add(report)

    report.set_patient_answers(state.get("patient_answers", []))
    report.diagnostic_summary = state.get("diagnostic_summary", "") or report.diagnostic_summary
    report.interim_care = state.get("interim_care", "") or report.interim_care
    report.physician_treatment = state.get("physician_treatment", "") or report.physician_treatment
    report.physician_conduct = state.get("physician_conduct", "") or report.physician_conduct
    report.final_report = state.get("final_report", "") or report.final_report

    consultation.status = state.get("status", consultation.status)
    db.commit()
    db.refresh(report)
    return report


def sync_state_to_db(db: Session, thread_id: str, state: dict) -> Consultation | None:
    consultation = get_consultation_by_thread(db, thread_id)
    if not consultation:
        return None
    upsert_report(db, consultation, state)
    return consultation
