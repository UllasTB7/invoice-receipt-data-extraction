"""Invoice and receipt extraction powered by Google Gemini (google-genai) and PyMuPDF."""

import json
import os
from typing import List, Tuple

import fitz  # PyMuPDF
from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from models import ExtractedInvoice

load_dotenv()

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

SYSTEM_INSTRUCTION = """You are a precise financial document data extraction engine.
Extract structured fields from invoices and receipts accurately and honestly.

Rules:
1. Never invent or guess missing values. If a field (like invoice_number or tax) is missing or unreadable, return null.
2. Format dates as YYYY-MM-DD whenever the date is unambiguous. If the document only has a partial or unreadable date, keep the raw text or return null.
3. For currency, return the 3-letter ISO code (e.g., USD, EUR, GBP, INR). Default to USD if "$" is shown without another country indicator.
4. Extract every line item with description, quantity, unit_price, and line_total. If quantity is not explicitly printed, use 1.0.
5. Do NOT alter printed subtotal, tax, or total numbers to force math to match; extract the exact numbers printed on the document so downstream validation can detect mismatches.
6. Provide realistic confidence scores between 0.0 and 1.0 for each field and overall, plus brief notes explaining any ambiguity, missing fields, or low-quality text.
"""


def get_api_key() -> str:
    """Read GEMINI_API_KEY from environment variables safely."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    placeholders = {"", "your_gemini_api_key_here", "MY_GEMINI_API_KEY"}
    if api_key in placeholders:
        raise ValueError(
            "GEMINI_API_KEY is not configured. Copy .env.example to .env and add your real Gemini API key."
        )
    return api_key


def is_api_key_configured() -> bool:
    """Return True if a non-placeholder GEMINI_API_KEY exists in the environment."""
    try:
        get_api_key()
        return True
    except ValueError:
        return False


def get_gemini_client() -> genai.Client:
    """Create and return an authenticated google-genai Client."""
    api_key = get_api_key()
    return genai.Client(api_key=api_key)


def extract_pdf_images_and_text(pdf_bytes: bytes, dpi: int = 150) -> Tuple[List[bytes], str]:
    """
    Use PyMuPDF (fitz) to render PDF pages as PNG images for side-by-side preview
    and extract embedded text from the PDF.
    """
    if not pdf_bytes:
        raise ValueError("Uploaded PDF file is empty.")

    page_images: List[bytes] = []
    text_chunks: List[str] = []

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Could not open PDF file with PyMuPDF: {exc}") from exc

    try:
        if doc.needs_pass:
            raise ValueError("This PDF is password-protected. Please upload an unlocked PDF.")
        if doc.page_count == 0:
            raise ValueError("The PDF file has 0 pages.")

        for page_index in range(doc.page_count):
            page = doc.load_page(page_index)
            pixmap = page.get_pixmap(dpi=dpi)
            page_images.append(pixmap.tobytes("png"))

            page_text = page.get_text("text").strip()
            if page_text:
                text_chunks.append(f"--- Page {page_index + 1} ---\n{page_text}")
    finally:
        doc.close()

    return page_images, "\n\n".join(text_chunks)


def _clean_json_text(raw_text: str) -> str:
    """Strip accidental Markdown code fences from JSON text if present."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def _parse_gemini_response(response_text: str) -> ExtractedInvoice:
    """Parse and validate Gemini's JSON response using Pydantic."""
    if not response_text or not response_text.strip():
        raise RuntimeError("Gemini returned an empty response.")

    cleaned_json = _clean_json_text(response_text)

    try:
        return ExtractedInvoice.model_validate_json(cleaned_json)
    except ValidationError:
        try:
            data = json.loads(cleaned_json)
            return ExtractedInvoice.model_validate(data)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to validate extracted JSON with Pydantic: {exc}\nRaw output: {cleaned_json[:500]}"
            ) from exc


def _call_gemini(contents: list, model_name: str) -> ExtractedInvoice:
    """Send contents to Gemini with structured JSON schema and handle API errors."""
    client = get_gemini_client()

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        response_mime_type="application/json",
        response_schema=ExtractedInvoice,
    )

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=config,
        )
    except genai_errors.APIError as exc:
        raise RuntimeError(
            f"Gemini API error ({exc.code}): {exc.message}"
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"Unexpected error calling Gemini API: {exc}") from exc

    return _parse_gemini_response(response.text or "")


def extract_invoice_from_text(
    invoice_text: str,
    model_name: str = DEFAULT_MODEL,
) -> ExtractedInvoice:
    """Extract structured invoice fields from raw pasted or sample text."""
    if not invoice_text or not invoice_text.strip():
        raise ValueError("Please provide non-empty invoice text before extracting.")

    prompt = (
        "Extract the vendor name, invoice number, date, currency, line items "
        "(description, quantity, unit_price, line_total), subtotal, tax, total, "
        "and confidence scores from the following invoice/receipt text:\n\n"
        f"{invoice_text.strip()}"
    )
    return _call_gemini(contents=[prompt], model_name=model_name)


def extract_invoice_from_file(
    file_bytes: bytes,
    mime_type: str,
    model_name: str = DEFAULT_MODEL,
) -> Tuple[ExtractedInvoice, List[bytes], str]:
    """
    Extract structured invoice fields from an uploaded PDF, JPG, or PNG file.

    Returns:
        (extracted_invoice, preview_images, extracted_pdf_text)
    """
    if not file_bytes:
        raise ValueError("Uploaded file is empty.")

    supported_types = {"application/pdf", "image/jpeg", "image/jpg", "image/png"}
    normalized_mime = "image/jpeg" if mime_type == "image/jpg" else mime_type
    if normalized_mime not in supported_types:
        raise ValueError(f"Unsupported file type: {mime_type}. Please upload PDF, JPG, or PNG.")

    preview_images: List[bytes] = []
    extracted_pdf_text = ""

    if normalized_mime == "application/pdf":
        preview_images, extracted_pdf_text = extract_pdf_images_and_text(file_bytes)
        prompt = (
            "Extract all structured invoice/receipt fields from this PDF document. "
            "Follow all schema rules and report honest confidence scores."
        )
        if extracted_pdf_text:
            prompt += f"\n\nEmbedded PDF text reference:\n{extracted_pdf_text[:6000]}"
    else:
        preview_images = [file_bytes]
        prompt = (
            "Extract all structured invoice/receipt fields from this invoice/receipt image. "
            "Follow all schema rules and report honest confidence scores."
        )

    file_part = types.Part.from_bytes(data=file_bytes, mime_type=normalized_mime)
    extracted = _call_gemini(contents=[file_part, prompt], model_name=model_name)
    return extracted, preview_images, extracted_pdf_text
