"""Local demo API for the Package Operator expanded prototype."""

import math
from typing import Literal
from uuid import uuid4
from datetime import date, datetime, time as time_type, timedelta

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from .integrations import IntegrationConfigurationError, Provider, adapter_for
from .validation import contains_surrogate


class DemoModel(BaseModel):
    @field_validator("*", mode="before")
    @classmethod
    def reject_surrogates(cls, value):
        if contains_surrogate(value):
            raise ValueError("String contains an invalid Unicode surrogate")
        return value


app = FastAPI(title="Package Operator Demo API", version="0.1.0")


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_request, exc: RequestValidationError) -> JSONResponse:
    """Return validation errors without serializing non-finite input values."""
    details = [
        {"type": error["type"], "loc": error["loc"], "msg": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


AUDIT_EVENTS: list[dict] = []
PORTAL_RECORDS: dict[str, list[dict]] = {"appointments": [], "documents": [], "esignatures": []}
SERVICE_RECORDS: list[dict] = []
DEMO_RECORDS: dict[str, list[dict]] = {
    "needs_assessments": [],
    "estate_checklists": [],
    "integrations": [],
    "consents": [],
}


class NeedsAssessmentRequest(DemoModel):
    product_line: Literal["life", "disability", "long_term_care", "annuity"]
    annual_income: float = Field(ge=0, allow_inf_nan=False)
    dependents: int = Field(ge=0, le=1000)
    existing_coverage: float = Field(ge=0, allow_inf_nan=False)
    goals: list[str] = Field(default_factory=list)


@app.post("/api/insurance/needs")
def insurance_needs_assessment(payload: NeedsAssessmentRequest) -> dict:
    """Create a synthetic needs assessment and a follow-up task."""
    multipliers = {
        "life": 1.5,
        "disability": 1.0,
        "long_term_care": 0.75,
        "annuity": 0.5,
    }
    estimated_need = payload.annual_income * multipliers[payload.product_line]
    estimated_need += payload.dependents * 10000
    coverage_gap = max(estimated_need - payload.existing_coverage, 0)
    if not math.isfinite(estimated_need) or not math.isfinite(coverage_gap):
        raise HTTPException(status_code=422, detail="Numeric result is too large")
    DEMO_RECORDS["needs_assessments"].append({"product_line": payload.product_line, "coverage_gap": coverage_gap})
    return {
        "product_line": payload.product_line,
        "estimated_need": round(estimated_need, 2),
        "coverage_gap": round(coverage_gap, 2),
        "recommendations": [
            "Review coverage against the client's goals",
            "Schedule an insurance needs conversation",
        ],
        "follow_up_task": {"created": True, "type": "needs_review"},
        "synthetic": True,
    }


class ReceptionistIntakeRequest(DemoModel):
    channel: Literal["call", "text", "form"]
    message: str = Field(min_length=1)


@app.post("/api/receptionist/intake")
def receptionist_intake(payload: ReceptionistIntakeRequest) -> dict:
    """Capture a synthetic receptionist conversation as a structured record."""
    record_id = f"INT-{uuid4().hex[:8].upper()}"
    event_id = f"AUD-{uuid4().hex[:8].upper()}"
    AUDIT_EVENTS.append(
        {
            "event_id": event_id,
            "event_type": "receptionist_intake",
            "record_id": record_id,
            "channel": payload.channel,
        }
    )
    return {
        "record_id": record_id,
        "status": "structured",
        "channel": payload.channel,
        "message": payload.message,
        "audit_event_id": event_id,
        "synthetic": True,
    }


class EstateChecklistRequest(DemoModel):
    items: dict[str, bool]


@app.post("/api/estate/checklist")
def estate_checklist(payload: EstateChecklistRequest) -> dict:
    """Evaluate a synthetic estate-planning document checklist."""
    completed = sum(1 for complete in payload.items.values() if complete)
    total = len(payload.items)
    missing = [item for item, complete in payload.items.items() if not complete]
    percent_complete = round((completed / total * 100) if total else 0, 2)
    DEMO_RECORDS["estate_checklists"].append({"completed": completed, "total": total, "percent_complete": percent_complete})
    return {
        "completed": completed,
        "total": total,
        "percent_complete": percent_complete,
        "missing_items": missing,
        "referral_task": {"created": bool(missing), "type": "advisor_referral"},
        "synthetic": True,
    }


class AppointmentRequest(DemoModel):
    client_id: str
    preferred_date: date
    preferred_time: time_type
    channel: Literal["call", "text", "email", "in_person"] = "call"


@app.post("/api/portal/appointments")
def schedule_appointment(payload: AppointmentRequest) -> dict:
    """Schedule a synthetic client appointment."""
    if payload.preferred_time.tzinfo is not None:
        raise HTTPException(status_code=422, detail="Timezone-aware appointment times are not supported")
    appointment_datetime = datetime.combine(payload.preferred_date, payload.preferred_time)
    if appointment_datetime <= datetime.now():
        raise HTTPException(status_code=422, detail="Appointment date and time must be in the future")
    PORTAL_RECORDS["appointments"].append(
        {"client_id": payload.client_id, "preferred_date": payload.preferred_date.isoformat(), "channel": payload.channel}
    )
    return {
        "appointment_id": f"DEMO-{uuid4().hex[:8].upper()}",
        "client_id": payload.client_id,
        "status": "scheduled",
        "confirmation": f"Synthetic {payload.channel} appointment on {payload.preferred_date.isoformat()} at {payload.preferred_time.isoformat()}",
        "synthetic": True,
    }


class DocumentRequest(DemoModel):
    client_id: str
    document_type: str
    filename: str


@app.post("/api/portal/documents")
def receive_document(payload: DocumentRequest) -> dict:
    """Record a synthetic client document without storing file contents."""
    PORTAL_RECORDS["documents"].append(
        {"client_id": payload.client_id, "document_type": payload.document_type, "filename": payload.filename}
    )
    return {
        "document_id": f"DOC-{uuid4().hex[:8].upper()}",
        "client_id": payload.client_id,
        "document_type": payload.document_type,
        "filename": payload.filename,
        "status": "received",
        "synthetic": True,
    }


class ESignRequest(DemoModel):
    document_type: str
    signer_name: str = Field(min_length=1)
    client_id: str = "DEMO-CLIENT-001"


@app.post("/api/portal/esign")
def record_esignature(payload: ESignRequest) -> dict:
    """Record a synthetic e-signature without storing signature contents."""
    PORTAL_RECORDS["esignatures"].append(
        {"client_id": payload.client_id, "document_type": payload.document_type}
    )
    return {
        "signature_id": f"SIG-{uuid4().hex[:8].upper()}",
        "document_type": payload.document_type,
        "signer_name": payload.signer_name,
        "status": "signed",
        "synthetic": True,
    }


@app.get("/api/portal/status")
def portal_status(client_id: str) -> dict:
    """Return synthetic portal counts for a demo client."""
    counts = {
        key: sum(1 for record in records if record.get("client_id") == client_id)
        for key, records in PORTAL_RECORDS.items()
    }
    return {
        "client_id": client_id,
        "documents_received": counts["documents"],
        "appointments_scheduled": counts["appointments"],
        "esignatures_recorded": counts["esignatures"],
        "policy_status": "active",
        "synthetic": True,
    }


class PolicyReviewRequest(DemoModel):
    policy_id: str
    review_type: Literal["annual", "beneficiary", "renewal", "claims"]


@app.post("/api/service/reviews")
def schedule_policy_review(payload: PolicyReviewRequest) -> dict:
    """Schedule a synthetic ongoing-service review."""
    days = {"annual": 365, "beneficiary": 30, "renewal": 7, "claims": 1}
    next_review = date.today() + timedelta(days=days[payload.review_type])
    SERVICE_RECORDS.append(
        {"policy_id": payload.policy_id, "review_type": payload.review_type, "next_review_date": next_review.isoformat()}
    )
    return {
        "review_id": f"REV-{uuid4().hex[:8].upper()}",
        "policy_id": payload.policy_id,
        "review_type": payload.review_type,
        "status": "scheduled",
        "next_review_date": next_review.isoformat(),
        "synthetic": True,
    }


class ClaimRequest(DemoModel):
    policy_id: str
    claim_type: str = Field(min_length=1)


@app.post("/api/service/claims")
def intake_claim(payload: ClaimRequest) -> dict:
    """Record a synthetic claims intake and schedule its next review."""
    next_review = date.today() + timedelta(days=1)
    SERVICE_RECORDS.append(
        {"policy_id": payload.policy_id, "review_type": "claims", "next_review_date": next_review.isoformat()}
    )
    return {
        "claim_id": f"CLM-{uuid4().hex[:8].upper()}",
        "policy_id": payload.policy_id,
        "claim_type": payload.claim_type,
        "status": "intake_recorded",
        "next_review_date": next_review.isoformat(),
        "synthetic": True,
    }


@app.get("/api/education")
def education_resources() -> dict:
    """Return synthetic educational resources and calculator definitions."""
    return {
        "resources": [
            {"title": "Life insurance needs", "life_stage": "family_planning"},
            {"title": "Retirement income planning", "life_stage": "retirement"},
            {"title": "Estate document checklist", "life_stage": "estate_planning"},
        ],
        "calculators": [
            {"id": "life_needs", "name": "Life insurance needs calculator"},
            {"id": "retirement_income", "name": "Retirement income calculator"},
            {"id": "disability_care", "name": "Disability and long-term care checklist"},
        ],
        "synthetic": True,
    }


class RetirementCalculatorRequest(DemoModel):
    annual_expenses: float = Field(ge=0, allow_inf_nan=False)
    guaranteed_income: float = Field(ge=0, allow_inf_nan=False)
    desired_income: float = Field(ge=0, allow_inf_nan=False)


@app.post("/api/education/retirement")
def retirement_income_calculator(payload: RetirementCalculatorRequest) -> dict:
    """Calculate a synthetic retirement income gap."""
    coverage_ratio = (payload.guaranteed_income / payload.annual_expenses) * 100 if payload.annual_expenses else 0
    income_gap = max(payload.desired_income - payload.guaranteed_income, 0)
    if not math.isfinite(coverage_ratio) or not math.isfinite(income_gap):
        raise HTTPException(status_code=422, detail="Numeric result is too large")
    expense_coverage = round(coverage_ratio)
    return {
        "expense_coverage_percent": expense_coverage,
        "income_gap": income_gap,
        "next_step": "Review retirement income options with an agent",
        "synthetic": True,
    }


@app.get("/api/analytics")
def analytics_overview() -> dict:
    """Return synthetic pipeline and service metrics for the demo dashboard."""
    record_counts = {key: len(records) for key, records in DEMO_RECORDS.items()}
    record_counts["service_records"] = len(SERVICE_RECORDS)
    record_counts["portal_records"] = sum(len(records) for records in PORTAL_RECORDS.values())
    latest_estate = DEMO_RECORDS["estate_checklists"][-1] if DEMO_RECORDS["estate_checklists"] else None
    estate_completion = latest_estate or {"completed": 2, "total": 6, "percent_complete": 33.33}
    return {
        "product_lines": [
            {"product_line": "life", "pipeline": 12, "needs_review": 3},
            {"product_line": "disability", "pipeline": 5, "needs_review": 1},
            {"product_line": "long_term_care", "pipeline": 4, "needs_review": 2},
            {"product_line": "annuity", "pipeline": 7, "needs_review": 2},
        ],
        "follow_up_aging": {"0_7_days": 8, "8_30_days": 3, "31_plus_days": 1},
        "estate_document_completion": estate_completion,
        "record_counts": record_counts,
        "synthetic": True,
    }


class IntegrationSyncRequest(DemoModel):
    record_id: str


@app.post("/api/integrations/{provider}/sync")
def sync_integration(provider: Provider, payload: IntegrationSyncRequest) -> dict:
    """Synchronize through a local demo adapter and record an audit event."""
    try:
        result = adapter_for(provider).sync(payload.record_id)
    except IntegrationConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    event_id = f"AUD-{uuid4().hex[:8].upper()}"
    AUDIT_EVENTS.append(
        {
            "event_id": event_id,
            "event_type": "integration_sync",
            "provider": provider,
            "record_id": payload.record_id,
            "synthetic": bool(result.get("synthetic", True)),
        }
    )
    DEMO_RECORDS["integrations"].append({"provider": provider})
    return {**result, "audit_event_id": event_id}


US_STATE_CODES = frozenset(
    "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
)


class ConsentRequest(DemoModel):
    client_id: str
    channel: Literal["call", "text", "email"]
    consent: bool
    state: str = Field(min_length=2, max_length=2)
    license_verified: bool

    @field_validator("state")
    @classmethod
    def validate_state_code(cls, value: str) -> str:
        if not value.isascii() or not value.isalpha():
            raise ValueError("Invalid US state or district code")
        value = value.upper()
        if value not in US_STATE_CODES:
            raise ValueError("Invalid US state or district code")
        return value


@app.post("/api/compliance/consent")
def capture_consent(payload: ConsentRequest) -> dict:
    """Record a synthetic consent and licensing check with an audit event."""
    event_id = f"AUD-{uuid4().hex[:8].upper()}"
    cleared = payload.consent and payload.license_verified
    AUDIT_EVENTS.append(
        {
            "event_id": event_id,
            "event_type": "consent",
            "client_id": payload.client_id,
            "channel": payload.channel,
            "state": payload.state.upper(),
            "cleared": cleared,
        }
    )
    DEMO_RECORDS["consents"].append({"cleared": cleared, "channel": payload.channel})
    return {
        "compliance_status": "cleared" if cleared else "blocked",
        "audit_event_id": event_id,
        "synthetic": True,
    }


@app.get("/api/compliance/audit")
def compliance_audit() -> dict:
    """Return the audit event feed with synthetic/live labels."""
    events = list(AUDIT_EVENTS)
    return {
        "events": events,
        "synthetic": all(event.get("synthetic", True) for event in events),
    }
