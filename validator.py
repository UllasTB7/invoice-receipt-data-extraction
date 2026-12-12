"""Validation, date checking, math verification, CSV export, and field-level accuracy scoring."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from pydantic import ValidationError

from models import (
    AccuracyReport,
    ExtractedInvoice,
    FieldAccuracyResult,
    TotalsComparison,
    ValidationIssue,
    ValidationReport,
)

DATE_FORMATS = [
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%m-%d-%Y",
    "%b %d, %Y",
    "%B %d, %Y",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d %Y",
    "%B %d %Y",
]


def check_date_format(date_str: Optional[str]) -> Tuple[bool, Optional[str], str]:
    """
    Validate and normalize an invoice date string to YYYY-MM-DD.
    Returns (is_valid, normalized_date, message).
    """
    if not date_str or not date_str.strip():
        return False, None, "Date is missing."

    cleaned = date_str.strip()
    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(cleaned, fmt)
            normalized = parsed.strftime("%Y-%m-%d")
            if fmt == "%Y-%m-%d":
                return True, normalized, "Valid ISO date (YYYY-MM-DD)."
            return True, normalized, f"Parsed '{cleaned}' and normalized to {normalized}."
        except ValueError:
            continue

    return (
        False,
        None,
        f"Unrecognized date format: '{cleaned}'. Expected YYYY-MM-DD (e.g., 2026-10-05).",
    )


def check_missing_fields(invoice: ExtractedInvoice) -> List[str]:
    """Return a list of missing or empty required invoice fields."""
    missing: List[str] = []

    if not invoice.vendor_name or not invoice.vendor_name.strip():
        missing.append("vendor_name")
    if not invoice.invoice_number or not invoice.invoice_number.strip():
        missing.append("invoice_number")
    if not invoice.date or not invoice.date.strip():
        missing.append("date")
    if not invoice.line_items:
        missing.append("line_items")
    else:
        for idx, item in enumerate(invoice.line_items, start=1):
            if not item.description.strip():
                missing.append(f"line_items[{idx}].description")
            if item.quantity <= 0:
                missing.append(f"line_items[{idx}].quantity")

    if invoice.subtotal is None:
        missing.append("subtotal")
    if invoice.tax is None:
        missing.append("tax")
    if invoice.total is None:
        missing.append("total")

    return missing


def calculate_and_check_totals(
    invoice: ExtractedInvoice,
    tolerance: float = 0.02,
) -> TotalsComparison:
    """
    Verify line item math (quantity * unit_price = line_total),
    sum(line_items) vs subtotal, and subtotal + tax vs total.
    """
    line_item_mismatches: List[str] = []
    calculated_items_sum = 0.0

    for idx, item in enumerate(invoice.line_items, start=1):
        expected_line = round(item.quantity * item.unit_price, 2)
        if item.line_total is not None:
            diff = round(abs(expected_line - item.line_total), 2)
            if diff > tolerance:
                line_item_mismatches.append(
                    f"Item #{idx} ('{item.description or 'Unnamed'}'): "
                    f"{item.quantity:g} x {item.unit_price:.2f} = {expected_line:.2f}, "
                    f"but line_total is {item.line_total:.2f} (diff {diff:.2f})."
                )
            calculated_items_sum += item.line_total
        else:
            calculated_items_sum += expected_line

    calculated_items_sum = round(calculated_items_sum, 2)

    subtotal_mismatch = False
    subtotal_diff = 0.0
    if invoice.subtotal is not None and invoice.line_items:
        subtotal_diff = round(invoice.subtotal - calculated_items_sum, 2)
        if abs(subtotal_diff) > tolerance:
            subtotal_mismatch = True

    base_subtotal = invoice.subtotal if invoice.subtotal is not None else calculated_items_sum
    tax_amount = invoice.tax if invoice.tax is not None else 0.0
    calculated_total = round(base_subtotal + tax_amount, 2)

    total_mismatch = False
    total_diff = 0.0
    if invoice.total is not None:
        total_diff = round(invoice.total - calculated_total, 2)
        if abs(total_diff) > tolerance:
            total_mismatch = True

    return TotalsComparison(
        calculated_line_items_sum=calculated_items_sum,
        extracted_subtotal=invoice.subtotal,
        subtotal_mismatch=subtotal_mismatch,
        subtotal_difference=subtotal_diff,
        calculated_total=calculated_total,
        extracted_total=invoice.total,
        total_mismatch=total_mismatch,
        total_difference=total_diff,
        line_item_mismatches=line_item_mismatches,
    )


def validate_invoice_dict(raw_data: Dict[str, Any]) -> Tuple[Optional[ExtractedInvoice], List[str]]:
    """
    Validate a raw dictionary (for example, after user edits) using Pydantic.
    Returns (ExtractedInvoice or None, list_of_error_messages).
    """
    try:
        invoice = ExtractedInvoice.model_validate(raw_data)
        return invoice, []
    except ValidationError as exc:
        errors = []
        for err in exc.errors():
            location = " -> ".join(str(part) for part in err.get("loc", []))
            errors.append(f"{location}: {err.get('msg')}")
        return None, errors


def validate_invoice(invoice: ExtractedInvoice, tolerance: float = 0.02) -> ValidationReport:
    """Run missing field checks, date format validation, and math verification."""
    issues: List[ValidationIssue] = []

    missing_fields = check_missing_fields(invoice)
    for field_name in missing_fields:
        issues.append(
            ValidationIssue(
                level="warning",
                field=field_name,
                message=f"Required field '{field_name}' is missing or empty.",
            )
        )

    date_valid, normalized_date, date_message = check_date_format(invoice.date)
    if not date_valid:
        issues.append(
            ValidationIssue(
                level="error" if invoice.date else "warning",
                field="date",
                message=date_message,
            )
        )
    elif invoice.date and normalized_date and invoice.date.strip() != normalized_date:
        issues.append(
            ValidationIssue(
                level="info",
                field="date",
                message=date_message,
            )
        )

    totals = calculate_and_check_totals(invoice, tolerance=tolerance)

    for mismatch_msg in totals.line_item_mismatches:
        issues.append(
            ValidationIssue(
                level="error",
                field="line_items",
                message=mismatch_msg,
            )
        )

    if totals.subtotal_mismatch:
        issues.append(
            ValidationIssue(
                level="error",
                field="subtotal",
                message=(
                    f"Subtotal mismatch: line items sum to {totals.calculated_line_items_sum:.2f}, "
                    f"but extracted subtotal is {totals.extracted_subtotal:.2f} "
                    f"(difference: {totals.subtotal_difference:+.2f})."
                ),
            )
        )

    if totals.total_mismatch:
        issues.append(
            ValidationIssue(
                level="error",
                field="total",
                message=(
                    f"Total mismatch: subtotal + tax = {totals.calculated_total:.2f}, "
                    f"but extracted total is {totals.extracted_total:.2f} "
                    f"(difference: {totals.total_difference:+.2f})."
                ),
            )
        )

    has_errors = any(issue.level == "error" for issue in issues)
    is_valid = (not has_errors) and (len(missing_fields) == 0) and date_valid

    return ValidationReport(
        is_valid=is_valid,
        missing_fields=missing_fields,
        date_valid=date_valid,
        normalized_date=normalized_date,
        date_message=date_message,
        totals=totals,
        issues=issues,
        pydantic_errors=[],
    )


def _normalize_text(value: Optional[str]) -> str:
    """Normalize text for fair string comparisons."""
    if not value:
        return ""
    return " ".join(value.strip().lower().split())


def _numbers_match(a: Optional[float], b: Optional[float], tolerance: float = 0.02) -> bool:
    """Compare two optional numeric values within tolerance."""
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return abs(a - b) <= tolerance


def measure_field_accuracy(
    extracted: ExtractedInvoice,
    ground_truth: Dict[str, Any],
    tolerance: float = 0.02,
) -> AccuracyReport:
    """
    Measure field-level accuracy by comparing an ExtractedInvoice against ground truth.
    Evaluates header fields, totals, and line items.
    """
    results: List[FieldAccuracyResult] = []

    # 1. Vendor name
    exp_vendor = ground_truth.get("vendor_name")
    ext_vendor = extracted.vendor_name
    exp_v_norm = _normalize_text(exp_vendor)
    ext_v_norm = _normalize_text(ext_vendor)
    vendor_match = (exp_v_norm == ext_v_norm) or (
        bool(exp_v_norm) and bool(ext_v_norm) and (exp_v_norm in ext_v_norm or ext_v_norm in exp_v_norm)
    )
    results.append(
        FieldAccuracyResult(
            field_name="vendor_name",
            expected=str(exp_vendor),
            extracted=str(ext_vendor),
            is_match=vendor_match,
            score=1.0 if vendor_match else 0.0,
        )
    )

    # 2. Invoice number
    exp_inv = ground_truth.get("invoice_number")
    ext_inv = extracted.invoice_number
    if exp_inv is None and ext_inv is None:
        inv_match = True
    else:
        inv_match = _normalize_text(exp_inv) == _normalize_text(ext_inv)
    results.append(
        FieldAccuracyResult(
            field_name="invoice_number",
            expected=str(exp_inv),
            extracted=str(ext_inv),
            is_match=inv_match,
            score=1.0 if inv_match else 0.0,
        )
    )

    # 3. Date (compare normalized YYYY-MM-DD when possible)
    exp_date = ground_truth.get("date")
    ext_date = extracted.date
    _, exp_norm_date, _ = check_date_format(exp_date)
    _, ext_norm_date, _ = check_date_format(ext_date)
    date_match = (exp_norm_date or _normalize_text(exp_date)) == (
        ext_norm_date or _normalize_text(ext_date)
    )
    results.append(
        FieldAccuracyResult(
            field_name="date",
            expected=str(exp_date),
            extracted=str(ext_date),
            is_match=date_match,
            score=1.0 if date_match else 0.0,
        )
    )

    # 4. Subtotal, Tax, Total
    for num_field in ("subtotal", "tax", "total"):
        exp_val = ground_truth.get(num_field)
        ext_val = getattr(extracted, num_field)
        num_match = _numbers_match(
            float(exp_val) if exp_val is not None else None,
            float(ext_val) if ext_val is not None else None,
            tolerance=tolerance,
        )
        results.append(
            FieldAccuracyResult(
                field_name=num_field,
                expected=f"{exp_val:.2f}" if exp_val is not None else "None",
                extracted=f"{ext_val:.2f}" if ext_val is not None else "None",
                is_match=num_match,
                score=1.0 if num_match else 0.0,
            )
        )

    # 5. Line items (count + per-item description, quantity, unit_price)
    exp_items = ground_truth.get("line_items", [])
    ext_items = extracted.line_items
    count_match = len(exp_items) == len(ext_items)
    results.append(
        FieldAccuracyResult(
            field_name="line_items_count",
            expected=str(len(exp_items)),
            extracted=str(len(ext_items)),
            is_match=count_match,
            score=1.0 if count_match else 0.0,
        )
    )

    for idx, exp_item in enumerate(exp_items):
        if idx < len(ext_items):
            ext_item = ext_items[idx]
            exp_desc = _normalize_text(exp_item.get("description"))
            ext_desc = _normalize_text(ext_item.description)
            desc_ok = (exp_desc == ext_desc) or (
                bool(exp_desc) and bool(ext_desc) and (exp_desc in ext_desc or ext_desc in exp_desc)
            )
            qty_ok = _numbers_match(float(exp_item.get("quantity", 0)), ext_item.quantity, tolerance=0.01)
            price_ok = _numbers_match(float(exp_item.get("unit_price", 0)), ext_item.unit_price, tolerance=tolerance)
            item_ok = desc_ok and qty_ok and price_ok
            exp_summary = f"{exp_item.get('description')} ({exp_item.get('quantity')} x {exp_item.get('unit_price'):.2f})"
            ext_summary = f"{ext_item.description} ({ext_item.quantity} x {ext_item.unit_price:.2f})"
        else:
            item_ok = False
            exp_summary = f"{exp_item.get('description')} ({exp_item.get('quantity')} x {exp_item.get('unit_price'):.2f})"
            ext_summary = "Missing"

        results.append(
            FieldAccuracyResult(
                field_name=f"line_item_{idx + 1}",
                expected=exp_summary,
                extracted=ext_summary,
                is_match=item_ok,
                score=1.0 if item_ok else 0.0,
            )
        )

    total_fields = len(results)
    matched_fields = sum(1 for r in results if r.is_match)
    overall_accuracy = round((matched_fields / total_fields) * 100.0, 2) if total_fields else 0.0

    return AccuracyReport(
        overall_accuracy=overall_accuracy,
        matched_fields=matched_fields,
        total_fields=total_fields,
        field_results=results,
    )


def invoice_to_dataframe(invoice: ExtractedInvoice) -> pd.DataFrame:
    """Convert an ExtractedInvoice into a flattened Pandas DataFrame (one row per line item)."""
    rows: List[Dict[str, Any]] = []

    if invoice.line_items:
        for item in invoice.line_items:
            rows.append(
                {
                    "vendor_name": invoice.vendor_name or "",
                    "invoice_number": invoice.invoice_number or "",
                    "date": invoice.date or "",
                    "currency": invoice.currency,
                    "item_description": item.description,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "line_total": item.line_total if item.line_total is not None else item.calculated_total(),
                    "subtotal": invoice.subtotal,
                    "tax": invoice.tax,
                    "total": invoice.total,
                    "overall_confidence": invoice.confidence.overall,
                }
            )
    else:
        rows.append(
            {
                "vendor_name": invoice.vendor_name or "",
                "invoice_number": invoice.invoice_number or "",
                "date": invoice.date or "",
                "currency": invoice.currency,
                "item_description": "",
                "quantity": 0.0,
                "unit_price": 0.0,
                "line_total": 0.0,
                "subtotal": invoice.subtotal,
                "tax": invoice.tax,
                "total": invoice.total,
                "overall_confidence": invoice.confidence.overall,
            }
        )

    return pd.DataFrame(rows)


def invoice_summary_dataframe(invoice: ExtractedInvoice) -> pd.DataFrame:
    """Create a one-row summary Pandas DataFrame for the invoice."""
    return pd.DataFrame(
        [
            {
                "vendor_name": invoice.vendor_name or "",
                "invoice_number": invoice.invoice_number or "",
                "date": invoice.date or "",
                "currency": invoice.currency,
                "line_items_count": len(invoice.line_items),
                "subtotal": invoice.subtotal,
                "tax": invoice.tax,
                "total": invoice.total,
                "overall_confidence": invoice.confidence.overall,
            }
        ]
    )
