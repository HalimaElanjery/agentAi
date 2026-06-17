import json
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    consultation_id: Mapped[int] = mapped_column(ForeignKey("consultations.id"), unique=True)
    patient_answers: Mapped[str] = mapped_column(Text, default="[]")
    diagnostic_summary: Mapped[str] = mapped_column(Text, default="")
    interim_care: Mapped[str] = mapped_column(Text, default="")
    physician_treatment: Mapped[str] = mapped_column(Text, default="")
    physician_conduct: Mapped[str] = mapped_column(Text, default="")
    final_report: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    consultation = relationship("Consultation", back_populates="report")

    def set_patient_answers(self, answers: list) -> None:
        self.patient_answers = json.dumps(answers, ensure_ascii=False)

    def get_patient_answers(self) -> list:
        return json.loads(self.patient_answers) if self.patient_answers else []
