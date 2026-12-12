"""Pydantic data models for invoice extraction, validation, and accuracy measurement."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class LineItem(BaseModel):
    """Represents a single line item on an invoice or receipt."""

    description: str = Field(
        default="",
        description="Name or description of the purchased item or service.",
    )
    quantity: float = Field(
        default=1.0,
        ge=0.0,
        description="Quantity of units purchased.",
    )
    unit_price: float = Field(
        default=0.0,
        ge=0.0,
        description="Price per single unit.",
    )
    line_total: Optional[float] = Field(
        default=None,
        description="Total price for this line item as shown on the document.",
    )

    @field_validator("quantity", "unit_price", mode="before")
    @classmethod
    def coerce_non_negative_float(cls, value: object) -> float:
        """Convert None or numeric strings safely into non-negative floats."""
        if value is None or value == "":
            return 0.0
        return float(value)

    @field_validator("line_total", mode="before")
    @classmethod
    def coerce_optional_float(cls, value: object) -> Optional[float]:
        """Convert empty values to None or parse numeric strings to float."""
        if value is None or value == "":
            return None
        return float(value)

    def calculated_total(self) -> float:
        """Calculate expected line total as quantity * unit_price."""
        return round(self.quantity * self.unit_price, 2)


class FieldConfidence(BaseModel):
    """Confidence scores (0.0 to 1.0) reported for each extracted section."""

    vendor_name: float = Field(default=0.0, ge=0.0, le=1.0)
    invoice_number: float = Field(default=0.0, ge=0.0, le=1.0)
    date: float = Field(default=0.0, ge=0.0, le=1.0)
    line_items: float = Field(default=0.0, ge=0.0, le=1.0)
    subtotal: float = Field(default=0.0, ge=0.0, le=1.0)
    tax: float = Field(default=0.0, ge=0.0, le=1.0)
    total: float = Field(default=0.0, ge=0.0, le=1.0)
    overall: float = Field(default=0.0, ge=0.0, le=1.0)
    notes: str = Field(
        default="",
        description="Short explanation of extraction confidence or ambiguities.",
    )


class ExtractedInvoice(BaseModel):
    """Structured invoice/receipt schema validated by Pydantic."""

    vendor_name: Optional[str] = Field(
        default=None,
        description="Name of the vendor, store, or service provider.",
    )
    invoice_number: Optional[str] = Field(
        default=None,
        description="Invoice, bill, or receipt number.",
    )
    date: Optional[str] = Field(
        default=None,
        description="Invoice date formatted as YYYY-MM-DD when possible.",
    )
    currency: str = Field(
        default="USD",
        description="Three-letter currency code such as USD, EUR, GBP, or INR.",
    )
    line_items: List[LineItem] = Field(
        default_factory=list,
        description="List of extracted line items.",
    )
    subtotal: Optional[float] = Field(
        default=None,
        description="Subtotal amount before tax.",
    )
    tax: Optional[float] = Field(
        default=None,
        description="Tax or VAT amount.",
    )
    total: Optional[float] = Field(
        default=None,
        description="Final grand total amount.",
    )
    confidence: FieldConfidence = Field(
        default_factory=FieldConfidence,
        description="Model confidence scores for extracted fields.",
    )

    @field_validator("vendor_name", "invoice_number", "date", mode="before")
    @classmethod
    def clean_optional_string(cls, value: object) -> Optional[str]:
        """Convert blank strings to None and strip extra whitespace."""
        if value is None:
            return None
        text = str(value).strip()
        return text if text else None

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> str:
        """Ensure currency always defaults to a clean uppercase string."""
        if value is None or str(value).strip() == "":
            return "USD"
        return str(value).strip().upper()

    @field_validator("subtotal", "tax", "total", mode="before")
    @classmethod
    def coerce_summary_amount(cls, value: object) -> Optional[float]:
        """Convert empty strings to None or parse numeric summary fields."""
        if value is None or value == "":
            return None
        return float(value)


class ValidationIssue(BaseModel):
    """Represents a single validation finding (error, warning, or info)."""

    level: Literal["error", "warning", "info"]
    field: str
    message: str


class TotalsComparison(BaseModel):
    """Detailed breakdown of calculated vs. extracted invoice totals."""

    calculated_line_items_sum: float = 0.0
    extracted_subtotal: Optional[float] = None
    subtotal_mismatch: bool = False
    subtotal_difference: float = 0.0
    calculated_total: Optional[float] = None
    extracted_total: Optional[float] = None
    total_mismatch: bool = False
    total_difference: float = 0.0
    line_item_mismatches: List[str] = Field(default_factory=list)


class ValidationReport(BaseModel):
    """Full validation report for an ExtractedInvoice."""

    is_valid: bool
    missing_fields: List[str] = Field(default_factory=list)
    date_valid: bool = False
    normalized_date: Optional[str] = None
    date_message: str = ""
    totals: TotalsComparison = Field(default_factory=TotalsComparison)
    issues: List[ValidationIssue] = Field(default_factory=list)
    pydantic_errors: List[str] = Field(default_factory=list)


class FieldAccuracyResult(BaseModel):
    """Comparison result for one field against ground truth."""

    field_name: str
    expected: str
    extracted: str
    is_match: bool
    score: float = Field(ge=0.0, le=1.0)


class AccuracyReport(BaseModel):
    """Field-level accuracy summary for a single invoice."""

    overall_accuracy: float = Field(ge=0.0, le=100.0)
    matched_fields: int
    total_fields: int
    field_results: List[FieldAccuracyResult] = Field(default_factory=list)
