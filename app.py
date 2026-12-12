"""Streamlit web application for Invoice and Receipt Data Extraction & Validation."""

import json
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from invoice_extractor import (
    DEFAULT_MODEL,
    extract_invoice_from_file,
    extract_invoice_from_text,
    is_api_key_configured,
)
from models import ExtractedInvoice
from sample_invoices import SAMPLE_INVOICES
from validator import (
    invoice_summary_dataframe,
    invoice_to_dataframe,
    measure_field_accuracy,
    validate_invoice,
    validate_invoice_dict,
)

load_dotenv()

MODEL_OPTIONS = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-pro",
    "gemini-4-hydrogen",
]


def init_session_state() -> None:
    """Initialize Streamlit session state variables on first load."""
    defaults: Dict[str, Any] = {
        "extraction_version": 0,
        "extracted_invoice": None,
        "edited_invoice": None,
        "source_type": None,  # "file", "text", or "sample"
        "source_label": "",
        "raw_text": "",
        "preview_images": [],
        "pdf_embedded_text": "",
        "active_ground_truth": None,
        "base_items_df": pd.DataFrame(
            columns=["description", "quantity", "unit_price", "line_total"]
        ),
        "benchmark_results": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _build_items_dataframe(invoice: ExtractedInvoice) -> pd.DataFrame:
    """Build a Pandas DataFrame from ExtractedInvoice.line_items for st.data_editor."""
    if not invoice.line_items:
        return pd.DataFrame(
            [{"description": "", "quantity": 1.0, "unit_price": 0.0, "line_total": 0.0}]
        )
    rows = [
        {
            "description": item.description,
            "quantity": float(item.quantity),
            "unit_price": float(item.unit_price),
            "line_total": (
                float(item.line_total)
                if item.line_total is not None
                else item.calculated_total()
            ),
        }
        for item in invoice.line_items
    ]
    return pd.DataFrame(rows)


def set_active_extraction(
    invoice: ExtractedInvoice,
    source_type: str,
    source_label: str,
    raw_text: str = "",
    preview_images: Optional[List[bytes]] = None,
    pdf_embedded_text: str = "",
    ground_truth: Optional[Dict[str, Any]] = None,
) -> None:
    """Store a newly extracted invoice in session state and bump widget version."""
    st.session_state.extraction_version += 1
    st.session_state.extracted_invoice = invoice
    st.session_state.edited_invoice = invoice
    st.session_state.source_type = source_type
    st.session_state.source_label = source_label
    st.session_state.raw_text = raw_text
    st.session_state.preview_images = preview_images or []
    st.session_state.pdf_embedded_text = pdf_embedded_text
    st.session_state.active_ground_truth = ground_truth
    st.session_state.base_items_df = _build_items_dataframe(invoice)


def _safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    """Safely convert widget/DataFrame values (including NaN or blank) to float."""
    if value is None or pd.isna(value):
        return default
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return default
        return float(cleaned)
    return float(value)


def render_sidebar() -> str:
    """Render sidebar settings and return the selected Gemini model name."""
    with st.sidebar:
        st.header("Configuration")

        default_idx = (
            MODEL_OPTIONS.index(DEFAULT_MODEL)
            if DEFAULT_MODEL in MODEL_OPTIONS
            else 0
        )
        selected_model = st.selectbox(
            "Gemini Model",
            options=MODEL_OPTIONS,
            index=default_idx,
            help="Select the Google Gemini model used for extraction.",
        )

        if is_api_key_configured():
            st.success("GEMINI_API_KEY detected in environment.")
        else:
            st.error(
                "GEMINI_API_KEY not found. Copy `.env.example` to `.env` and add your API key before extracting."
            )

        st.divider()
        st.subheader("Workflow")
        st.markdown(
            "1. Upload a **PDF, JPG, or PNG**, paste text, or pick one of **15 sample invoices**.\n"
            "2. Review the **original document** beside the **extracted fields**.\n"
            "3. Edit any field or line item—**Pydantic** & math checks update live.\n"
            "4. Inspect **confidence**, **accuracy**, and export **JSON / CSV**."
        )

    return selected_model


def render_original_document() -> None:
    """Display the original uploaded PDF/image or raw invoice text on the left."""
    st.subheader("Original Invoice")
    source_type = st.session_state.source_type
    source_label = st.session_state.source_label

    if source_label:
        st.caption(f"Source: {source_label}")

    if source_type == "file" and st.session_state.preview_images:
        for idx, img_bytes in enumerate(st.session_state.preview_images, start=1):
            st.image(
                img_bytes,
                caption=f"Page {idx}" if len(st.session_state.preview_images) > 1 else source_label,
                use_container_width=True,
            )
        if st.session_state.pdf_embedded_text:
            with st.expander("View Embedded PDF Text (PyMuPDF)"):
                st.text(st.session_state.pdf_embedded_text)
    else:
        st.text_area(
            "Original Text",
            value=st.session_state.raw_text,
            height=520,
            disabled=True,
            label_visibility="collapsed",
        )


def render_confidence_section(invoice: ExtractedInvoice) -> None:
    """Display model confidence scores and reasoning notes."""
    conf = invoice.confidence
    st.markdown("#### Confidence Information")
    st.progress(
        min(max(conf.overall, 0.0), 1.0),
        text=f"Overall Extraction Confidence: {conf.overall * 100:.0f}%",
    )

    if conf.notes:
        st.info(f"Model Notes: {conf.notes}")

    with st.expander("Field-Level Confidence Breakdown"):
        conf_df = pd.DataFrame(
            [
                {"Field": "Vendor Name", "Confidence (%)": round(conf.vendor_name * 100, 1)},
                {"Field": "Invoice Number", "Confidence (%)": round(conf.invoice_number * 100, 1)},
                {"Field": "Date", "Confidence (%)": round(conf.date * 100, 1)},
                {"Field": "Line Items", "Confidence (%)": round(conf.line_items * 100, 1)},
                {"Field": "Subtotal", "Confidence (%)": round(conf.subtotal * 100, 1)},
                {"Field": "Tax", "Confidence (%)": round(conf.tax * 100, 1)},
                {"Field": "Total", "Confidence (%)": round(conf.total * 100, 1)},
            ]
        )
        st.dataframe(conf_df, use_container_width=True, hide_index=True)


def render_validation_section(invoice: ExtractedInvoice) -> None:
    """Run validation checks and display missing fields, date status, and math mismatches."""
    report = validate_invoice(invoice)
    st.markdown("#### Validation & Math Check")

    if report.is_valid:
        st.success("All Pydantic, date format, missing field, and total math checks passed.")
    else:
        st.warning("Validation found missing fields, date issues, or calculation mismatches.")

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Line Items Sum",
        f"{invoice.currency} {report.totals.calculated_line_items_sum:,.2f}",
    )
    c2.metric(
        "Expected Total",
        f"{invoice.currency} {report.totals.calculated_total:,.2f}"
        if report.totals.calculated_total is not None
        else "N/A",
    )
    c3.metric(
        "Extracted Total",
        f"{invoice.currency} {report.totals.extracted_total:,.2f}"
        if report.totals.extracted_total is not None
        else "N/A",
        delta=(
            f"{report.totals.total_difference:+.2f} diff"
            if report.totals.total_mismatch
            else "Match"
        ),
        delta_color="inverse" if report.totals.total_mismatch else "normal",
    )

    if report.missing_fields:
        st.warning(f"Missing fields: {', '.join(report.missing_fields)}")

    if report.date_valid:
        st.caption(f"Date check: {report.date_message}")
    else:
        st.error(f"Date check: {report.date_message}")

    for issue in report.issues:
        if issue.level == "error":
            st.error(f"[{issue.field}] {issue.message}")
        elif issue.level == "warning" and issue.field not in report.missing_fields:
            st.warning(f"[{issue.field}] {issue.message}")


def render_accuracy_section(invoice: ExtractedInvoice) -> None:
    """Display field-level accuracy when ground truth is available (sample invoices)."""
    ground_truth = st.session_state.active_ground_truth
    if not ground_truth:
        return

    accuracy = measure_field_accuracy(invoice, ground_truth)
    st.markdown("#### Field-Level Accuracy (vs. Sample Ground Truth)")
    st.metric(
        "Overall Field Accuracy",
        f"{accuracy.overall_accuracy:.1f}%",
        help=f"{accuracy.matched_fields} of {accuracy.total_fields} evaluated fields matched.",
    )

    acc_rows = [
        {
            "Field": item.field_name,
            "Expected": item.expected,
            "Extracted": item.extracted,
            "Match": "Pass" if item.is_match else "Mismatch",
        }
        for item in accuracy.field_results
    ]
    st.dataframe(pd.DataFrame(acc_rows), use_container_width=True, hide_index=True)


def render_editable_extraction() -> Optional[ExtractedInvoice]:
    """Render editable invoice fields on the right column and re-validate via Pydantic."""
    st.subheader("Extracted & Editable Fields")
    base_invoice: ExtractedInvoice = st.session_state.extracted_invoice
    version = st.session_state.extraction_version

    col_a, col_b = st.columns(2)
    with col_a:
        vendor_name = st.text_input(
            "Vendor Name",
            value=base_invoice.vendor_name or "",
            key=f"vendor_name_{version}",
        )
        date_str = st.text_input(
            "Invoice Date (YYYY-MM-DD)",
            value=base_invoice.date or "",
            key=f"date_{version}",
        )
    with col_b:
        invoice_number = st.text_input(
            "Invoice / Receipt Number",
            value=base_invoice.invoice_number or "",
            key=f"invoice_number_{version}",
        )
        currency = st.text_input(
            "Currency",
            value=base_invoice.currency or "USD",
            key=f"currency_{version}",
        )

    st.markdown("##### Line Items (Edit cells or add/delete rows)")
    edited_df = st.data_editor(
        st.session_state.base_items_df,
        key=f"line_items_editor_{version}",
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "description": st.column_config.TextColumn("Description", required=False),
            "quantity": st.column_config.NumberColumn("Quantity", min_value=0.0, step=1.0),
            "unit_price": st.column_config.NumberColumn("Unit Price", min_value=0.0, step=0.01, format="%.2f"),
            "line_total": st.column_config.NumberColumn("Line Total", min_value=0.0, step=0.01, format="%.2f"),
        },
    )

    col_s, col_t, col_tot = st.columns(3)
    with col_s:
        subtotal_text = st.text_input(
            "Subtotal",
            value="" if base_invoice.subtotal is None else f"{base_invoice.subtotal:.2f}",
            key=f"subtotal_{version}",
        )
    with col_t:
        tax_text = st.text_input(
            "Tax",
            value="" if base_invoice.tax is None else f"{base_invoice.tax:.2f}",
            key=f"tax_{version}",
        )
    with col_tot:
        total_text = st.text_input(
            "Total",
            value="" if base_invoice.total is None else f"{base_invoice.total:.2f}",
            key=f"total_{version}",
        )

    line_items_payload: List[Dict[str, Any]] = []
    for _, row in edited_df.iterrows():
        desc = "" if pd.isna(row.get("description")) else str(row.get("description")).strip()
        qty = _safe_float(row.get("quantity"), 0.0) or 0.0
        unit_p = _safe_float(row.get("unit_price"), 0.0) or 0.0
        line_tot = _safe_float(row.get("line_total"), None)
        if not desc and qty == 0.0 and unit_p == 0.0 and line_tot is None:
            continue
        line_items_payload.append(
            {
                "description": desc,
                "quantity": qty,
                "unit_price": unit_p,
                "line_total": line_tot,
            }
        )

    try:
        raw_payload = {
            "vendor_name": vendor_name,
            "invoice_number": invoice_number,
            "date": date_str,
            "currency": currency,
            "line_items": line_items_payload,
            "subtotal": _safe_float(subtotal_text, None),
            "tax": _safe_float(tax_text, None),
            "total": _safe_float(total_text, None),
            "confidence": base_invoice.confidence.model_dump(),
        }
    except ValueError as exc:
        st.error(f"Invalid numeric input in totals: {exc}")
        return None

    validated_invoice, pydantic_errors = validate_invoice_dict(raw_payload)
    if pydantic_errors or validated_invoice is None:
        st.error("Pydantic Validation Errors:")
        for err in pydantic_errors:
            st.error(err)
        return None

    st.session_state.edited_invoice = validated_invoice

    st.divider()
    render_validation_section(validated_invoice)
    st.divider()
    render_confidence_section(validated_invoice)
    render_accuracy_section(validated_invoice)

    return validated_invoice


def render_export_controls(invoice: ExtractedInvoice, key_prefix: str) -> None:
    """Render structured JSON preview and CSV/JSON download buttons."""
    st.markdown("### Export Structured Data")
    json_str = invoice.model_dump_json(indent=2)
    items_csv = invoice_to_dataframe(invoice).to_csv(index=False).encode("utf-8")
    summary_csv = invoice_summary_dataframe(invoice).to_csv(index=False).encode("utf-8")

    b1, b2, b3 = st.columns(3)
    with b1:
        st.download_button(
            label="Download Line Items CSV",
            data=items_csv,
            file_name="invoice_line_items.csv",
            mime="text/csv",
            use_container_width=True,
            key=f"{key_prefix}_line_items_csv",
        )
    with b2:
        st.download_button(
            label="Download Summary CSV",
            data=summary_csv,
            file_name="invoice_summary.csv",
            mime="text/csv",
            use_container_width=True,
            key=f"{key_prefix}_summary_csv",
        )
    with b3:
        st.download_button(
            label="Download Structured JSON",
            data=json_str.encode("utf-8"),
            file_name="invoice_extracted.json",
            mime="application/json",
            use_container_width=True,
            key=f"{key_prefix}_structured_json",
        )

    with st.expander("Structured JSON Output"):
        st.code(json_str, language="json")


def render_extract_tab(selected_model: str) -> None:
    """Render Tab 1: Upload / Paste / Load Sample and Side-by-Side Workspace."""
    input_mode = st.radio(
        "Choose Input Method",
        options=[
            "Upload File (PDF / JPG / PNG)",
            "Paste Invoice Text",
            "Load Sample Invoice (15 Samples)",
        ],
        horizontal=True,
    )

    if input_mode == "Upload File (PDF / JPG / PNG)":
        uploaded_file = st.file_uploader(
            "Upload an invoice or receipt",
            type=["pdf", "jpg", "jpeg", "png"],
            help="Supports PDF documents (rendered via PyMuPDF) as well as JPG and PNG images.",
        )
        if uploaded_file is not None:
            if st.button("Extract from Uploaded File", type="primary"):
                with st.spinner("Extracting structured fields with Gemini..."):
                    try:
                        file_bytes = uploaded_file.getvalue()
                        mime_type = uploaded_file.type or "application/octet-stream"
                        if uploaded_file.name.lower().endswith(".pdf"):
                            mime_type = "application/pdf"
                        elif uploaded_file.name.lower().endswith((".jpg", ".jpeg")):
                            mime_type = "image/jpeg"
                        elif uploaded_file.name.lower().endswith(".png"):
                            mime_type = "image/png"

                        invoice, previews, pdf_text = extract_invoice_from_file(
                            file_bytes=file_bytes,
                            mime_type=mime_type,
                            model_name=selected_model,
                        )
                        set_active_extraction(
                            invoice=invoice,
                            source_type="file",
                            source_label=uploaded_file.name,
                            preview_images=previews,
                            pdf_embedded_text=pdf_text,
                        )
                        st.success("Extraction complete.")
                    except Exception as exc:
                        st.error(f"Extraction failed: {exc}")

    elif input_mode == "Paste Invoice Text":
        pasted_text = st.text_area(
            "Paste raw invoice or receipt text below",
            height=180,
            placeholder="Paste invoice text here (vendor, invoice #, date, line items, subtotal, tax, total)...",
        )
        if st.button("Extract from Pasted Text", type="primary"):
            with st.spinner("Extracting structured fields with Gemini..."):
                try:
                    invoice = extract_invoice_from_text(
                        invoice_text=pasted_text,
                        model_name=selected_model,
                    )
                    set_active_extraction(
                        invoice=invoice,
                        source_type="text",
                        source_label="Pasted Invoice Text",
                        raw_text=pasted_text,
                    )
                    st.success("Extraction complete.")
                except Exception as exc:
                    st.error(f"Extraction failed: {exc}")

    else:
        sample_titles = [s["title"] for s in SAMPLE_INVOICES]
        selected_title = st.selectbox("Select one of the 15 sample invoices", sample_titles)
        sample = next(s for s in SAMPLE_INVOICES if s["title"] == selected_title)

        col_btn1, col_btn2 = st.columns([1, 1])
        with col_btn1:
            if st.button("Extract Selected Sample with Gemini", type="primary", use_container_width=True):
                with st.spinner(f"Extracting {sample['title']}..."):
                    try:
                        invoice = extract_invoice_from_text(
                            invoice_text=sample["raw_text"],
                            model_name=selected_model,
                        )
                        set_active_extraction(
                            invoice=invoice,
                            source_type="sample",
                            source_label=f"{sample['title']} [{sample['category']}]",
                            raw_text=sample["raw_text"],
                            ground_truth=sample["ground_truth"],
                        )
                        st.success("Sample extracted successfully.")
                    except Exception as exc:
                        st.error(f"Extraction failed: {exc}")
        with col_btn2:
            if st.button("Load Sample Ground Truth (Offline Demo)", use_container_width=True):
                gt = dict(sample["ground_truth"])
                gt["confidence"] = {
                    "vendor_name": 1.0,
                    "invoice_number": 1.0 if gt.get("invoice_number") else 0.0,
                    "date": 1.0,
                    "line_items": 1.0,
                    "subtotal": 1.0,
                    "tax": 1.0,
                    "total": 1.0,
                    "overall": 0.95,
                    "notes": "Loaded directly from sample ground truth for offline validation preview.",
                }
                demo_invoice = ExtractedInvoice.model_validate(gt)
                set_active_extraction(
                    invoice=demo_invoice,
                    source_type="sample",
                    source_label=f"{sample['title']} (Offline Demo)",
                    raw_text=sample["raw_text"],
                    ground_truth=sample["ground_truth"],
                )

    st.divider()

    if st.session_state.extracted_invoice is None:
        st.info("Upload a document, paste invoice text, or select a sample above to begin.")
        return

    col_left, col_right = st.columns([1, 1], gap="large")
    with col_left:
        render_original_document()
    with col_right:
        updated_invoice = render_editable_extraction()

    if updated_invoice is not None:
        st.divider()
        render_export_controls(updated_invoice, key_prefix="extract_tab")


def render_benchmark_tab(selected_model: str) -> None:
    """Render Tab 2: 15 Sample Invoices Catalog & Batch Field-Level Accuracy Benchmark."""
    st.subheader("15 Sample Invoices & Field-Level Accuracy Evaluation")
    st.write(
        "Test extraction accuracy across the built-in suite of 15 varied invoices and receipts. "
        "Sample #15 intentionally contains a missing invoice number and a total mismatch to demonstrate validation flagging."
    )

    sample_map = {s["title"]: s for s in SAMPLE_INVOICES}
    selected_titles = st.multiselect(
        "Select samples to evaluate",
        options=list(sample_map.keys()),
        default=list(sample_map.keys())[:5],
    )

    if st.button("Run Batch Accuracy Benchmark with Gemini", type="primary"):
        if not selected_titles:
            st.warning("Please select at least one sample invoice.")
        else:
            results: List[Dict[str, Any]] = []
            progress = st.progress(0, text="Starting evaluation...")
            total_count = len(selected_titles)

            for idx, title in enumerate(selected_titles, start=1):
                sample = sample_map[title]
                progress.progress(
                    idx / total_count,
                    text=f"Evaluating {idx}/{total_count}: {title}",
                )
                try:
                    extracted = extract_invoice_from_text(
                        invoice_text=sample["raw_text"],
                        model_name=selected_model,
                    )
                    acc = measure_field_accuracy(extracted, sample["ground_truth"])
                    val = validate_invoice(extracted)
                    field_lookup = {r.field_name: r.is_match for r in acc.field_results}
                    results.append(
                        {
                            "Sample": sample["title"],
                            "Category": sample["category"],
                            "Accuracy (%)": acc.overall_accuracy,
                            "Matched Fields": f"{acc.matched_fields}/{acc.total_fields}",
                            "Vendor": "Pass" if field_lookup.get("vendor_name") else "Fail",
                            "Invoice #": "Pass" if field_lookup.get("invoice_number") else "Fail",
                            "Date": "Pass" if field_lookup.get("date") else "Fail",
                            "Subtotal": "Pass" if field_lookup.get("subtotal") else "Fail",
                            "Tax": "Pass" if field_lookup.get("tax") else "Fail",
                            "Total": "Pass" if field_lookup.get("total") else "Fail",
                            "Validation Status": "Valid" if val.is_valid else f"{len(val.issues)} Flag(s)",
                            "Confidence (%)": round(extracted.confidence.overall * 100, 1),
                        }
                    )
                except Exception as exc:
                    results.append(
                        {
                            "Sample": sample["title"],
                            "Category": sample["category"],
                            "Accuracy (%)": 0.0,
                            "Matched Fields": "Error",
                            "Vendor": "Error",
                            "Invoice #": "Error",
                            "Date": "Error",
                            "Subtotal": "Error",
                            "Tax": "Error",
                            "Total": "Error",
                            "Validation Status": str(exc)[:60],
                            "Confidence (%)": 0.0,
                        }
                    )

            progress.empty()
            st.session_state.benchmark_results = pd.DataFrame(results)

    if st.session_state.benchmark_results is not None:
        df_bench: pd.DataFrame = st.session_state.benchmark_results
        avg_acc = df_bench["Accuracy (%)"].mean()
        st.metric("Average Field-Level Accuracy Across Run", f"{avg_acc:.2f}%")
        st.dataframe(df_bench, use_container_width=True, hide_index=True)

        csv_bytes = df_bench.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Accuracy Benchmark CSV",
            data=csv_bytes,
            file_name="accuracy_benchmark_report.csv",
            mime="text/csv",
        )

    st.divider()
    st.markdown("#### Browse All 15 Sample Invoices")
    for sample in SAMPLE_INVOICES:
        with st.expander(f"{sample['title']} — {sample['category']}"):
            c1, c2 = st.columns(2)
            with c1:
                st.caption("Raw Sample Text")
                st.code(sample["raw_text"], language="text")
            with c2:
                st.caption("Ground Truth JSON")
                st.code(json.dumps(sample["ground_truth"], indent=2), language="json")


def render_export_tab() -> None:
    """Render Tab 3: Full DataFrame, JSON, and CSV Export view."""
    st.subheader("Structured JSON & Pandas CSV Export")
    invoice: Optional[ExtractedInvoice] = st.session_state.edited_invoice
    if invoice is None:
        st.info("Extract or load an invoice in the first tab to preview its JSON and CSV export.")
        return

    st.markdown("#### Flattened Line Items Table (Pandas DataFrame)")
    df_items = invoice_to_dataframe(invoice)
    st.dataframe(df_items, use_container_width=True, hide_index=True)

    st.markdown("#### Invoice Summary Table")
    df_summary = invoice_summary_dataframe(invoice)
    st.dataframe(df_summary, use_container_width=True, hide_index=True)

    render_export_controls(invoice, key_prefix="export_tab")


def main() -> None:
    """Main entry point for the Streamlit application."""
    st.set_page_config(
        page_title="Invoice & Receipt Data Extractor",
        page_icon="🧾",
        layout="wide",
    )
    init_session_state()

    st.title("Invoice & Receipt Data Extraction System")
    st.caption(
        "Extract structured invoice data from PDF, JPG, PNG, or raw text using Google Gemini, "
        "validate with Pydantic & math rules, edit side-by-side, measure accuracy, and export CSV/JSON."
    )

    selected_model = render_sidebar()

    tab1, tab2, tab3 = st.tabs(
        [
            "Extract & Validate (Side-by-Side)",
            "15 Sample Invoices & Accuracy Benchmark",
            "JSON & CSV Export",
        ]
    )

    with tab1:
        render_extract_tab(selected_model)
    with tab2:
        render_benchmark_tab(selected_model)
    with tab3:
        render_export_tab()


if __name__ == "__main__":
    main()
