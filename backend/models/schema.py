"""
SQLAlchemy ORM models for the MSME Financial Health Card system.

Defines three core tables:
  - msme_entities: MSME business identity and registration data
  - credit_evaluations: Scoring results and credit decisions
  - evaluation_metrics: Raw metric snapshots per evaluation
"""

import uuid
from datetime import datetime, timedelta

from sqlalchemy import Column, String, Float, Integer, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


def _uuid_hex() -> str:
    """Generate a UUID4 hex string for use as a default primary key."""
    return uuid.uuid4().hex


class MSMEEntity(Base):
    """Represents a registered MSME business entity."""

    __tablename__ = "msme_entities"

    msme_id = Column(String, primary_key=True, default=_uuid_hex)
    gstin = Column(String, unique=True, nullable=False, index=True)
    pan = Column(String, nullable=True)
    udyam_id = Column(String, nullable=True)
    business_name = Column(String)
    entity_type = Column(String)
    sector = Column(String)
    city = Column(String)
    state = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    # One MSME can have many evaluations over time
    evaluations = relationship("CreditEvaluation", back_populates="msme")

    def __repr__(self) -> str:
        return f"<MSMEEntity gstin={self.gstin!r} name={self.business_name!r}>"


class CreditEvaluation(Base):
    """Stores the result of a single credit evaluation run."""

    __tablename__ = "credit_evaluations"

    evaluation_id = Column(String, primary_key=True, default=_uuid_hex)
    msme_id = Column(String, ForeignKey("msme_entities.msme_id"), nullable=False)
    evaluation_date = Column(DateTime, default=datetime.utcnow)
    valid_until = Column(DateTime)

    # Bureau credit-manager rank (-1 = NTC, 1-10 for existing)
    bureau_cmr = Column(Integer)
    composite_score = Column(Float)                    # 0-100
    cmr_equivalent_grade = Column(String)              # e.g. 'CMR-Equivalent 2'
    decision_status = Column(String)                   # APPROVED / REJECTED / MANUAL_REVIEW
    credit_limit_min = Column(Float)
    credit_limit_max = Column(Float)
    ai_explainability_log = Column(Text)               # JSON string

    msme = relationship("MSMEEntity", back_populates="evaluations")
    metrics = relationship("EvaluationMetric", back_populates="evaluation", uselist=False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Auto-set valid_until to evaluation_date + 90 days if not provided
        if self.valid_until is None and self.evaluation_date is not None:
            self.valid_until = self.evaluation_date + timedelta(days=90)

    def __repr__(self) -> str:
        return (
            f"<CreditEvaluation id={self.evaluation_id!r} "
            f"score={self.composite_score} decision={self.decision_status!r}>"
        )


class EvaluationMetric(Base):
    """Raw metric snapshot captured during a single evaluation."""

    __tablename__ = "evaluation_metrics"

    metric_id = Column(String, primary_key=True, default=_uuid_hex)
    evaluation_id = Column(
        String, ForeignKey("credit_evaluations.evaluation_id"), nullable=False
    )

    # Revenue triangulation signals
    gst_avg_monthly_revenue = Column(Float)
    bank_avg_monthly_credits = Column(Float)
    upi_avg_monthly_inward = Column(Float)
    triangulation_variance_pct = Column(Float)

    # Cash-flow health signals
    avg_monthly_balance = Column(Float)
    dr_cr_ratio = Column(Float)
    cheque_bounce_count = Column(Integer)

    # Compliance & bureau signals
    epfo_compliance_rate = Column(Float)
    bureau_cmr_raw = Column(Integer)

    evaluation = relationship("CreditEvaluation", back_populates="metrics")

    def __repr__(self) -> str:
        return f"<EvaluationMetric id={self.metric_id!r}>"
