"""Bill PDF/image extraction using PyMuPDF, optional Tesseract OCR, and optional Gemini Vision."""

import json
from pathlib import Path
import re
from typing import Any, Dict, Optional, Tuple

import fitz  # PyMuPDF
from PIL import Image

from app.core.config import get_settings

try:
    import pytesseract
except ImportError:  # pragma: no cover
    pytesseract = None


def is_tesseract_available() -> bool:
    """Check whether Tesseract OCR binary is accessible on this system."""
    if pytesseract is None:
        return False
    settings = get_settings()
    if settings.TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def parse_bill_text_fields(text: str) -> Dict[str, Any]:
    """Deterministically parse standard Pakistani electricity bill fields from extracted text."""
    fields: Dict[str, Any] = {}
    upper = text.upper()

    for disco in ["IESCO", "LESCO", "MEPCO", "GEPCO", "FESCO", "PESCO", "HESCO", "SEPCO", "QESCO", "K-ELECTRIC"]:
        if disco in upper:
            fields["disco"] = disco
            break

    if "PROTECTED" in upper or "A-1(P)" in upper:
        fields["consumer_category"] = "domestic_protected"
    elif "TOU" in upper or "TIME OF USE" in upper or "A-1(B)" in upper:
        fields["consumer_category"] = "domestic_tou"
    elif "COMMERCIAL" in upper or "A-2" in upper:
        fields["consumer_category"] = "commercial"
    elif "A-1" in upper or "DOMESTIC" in upper or "RESIDENTIAL" in upper:
        fields["consumer_category"] = "domestic_unprotected"

    patterns = {
        "reference_number": r"(?:REF(?:ERENCE)?\s*NO\.?|CONSUMER\s*ID)\s*[:#-]?\s*([0-9\- ]{10,20})",
        "billing_month_label": r"(?:BILL\s*MONTH|BILLING\s*MONTH)\s*[:#-]?\s*([A-Za-z]{3,9}\s*[-/]?\s*20\d{2})",
        "billing_period_start": r"(?:PERIOD\s*START|FROM\s*DATE)\s*[:#-]?\s*(20\d{2}-\d{2}-\d{2})",
        "billing_period_end": r"(?:PERIOD\s*END|TO\s*DATE|READING\s*DATE)\s*[:#-]?\s*(20\d{2}-\d{2}-\d{2})",
        "units_consumed": r"(?:UNITS\s*CONSUMED|TOTAL\s*UNITS|KWH\s*BILLED)\s*[:#-]?\s*([0-9,]+)",
        "peak_units": r"(?:PEAK\s*UNITS)\s*[:#-]?\s*([0-9,]+)",
        "offpeak_units": r"(?:OFF[-\s]?PEAK\s*UNITS)\s*[:#-]?\s*([0-9,]+)",
        "previous_reading": r"(?:PREV(?:IOUS)?\s*READING)\s*[:#-]?\s*([0-9,]+)",
        "current_reading": r"(?:CURR(?:ENT)?\s*READING|PRESENT\s*READING)\s*[:#-]?\s*([0-9,]+)",
        "previous_6_month_avg_units": r"(?:6[-\s]?MONTH\s*AVG(?:\s*UNITS)?)\s*[:#-]?\s*([0-9,]+)",
        "billed_energy_charges_pkr": r"(?:COST\s*OF\s*ELECTRICITY|ENERGY\s*CHARGES)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_fixed_charges_pkr": r"(?:FIXED\s*CHARGES?)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_fpa_pkr": r"(?:FPA|FUEL\s*PRICE\s*ADJUSTMENT)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_qtr_pkr": r"(?:QTA|QTR(?:\s*TARIFF\s*ADJ(?:USTMENT)?)?)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_electricity_duty_pkr": r"(?:ELECTRICITY\s*DUTY|E\.?D\.?)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_gst_pkr": r"(?:G\.?S\.?T\.?|GENERAL\s*SALES\s*TAX)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_tv_fee_pkr": r"(?:TV\s*FEE|PTV\s*FEE)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_other_charges_pkr": r"(?:OTHER\s*CHARGES|SURCHARGE)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_arrears_pkr": r"(?:ARREARS)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
        "billed_total_pkr": r"(?:PAYABLE\s*WITHIN\s*DUE\s*DATE|TOTAL\s*PAYABLE|CURRENT\s*BILL)\s*[:#-]?\s*(?:PKR|RS\.?)?\s*([0-9,]+(?:\.\d{1,2})?)",
    }

    int_keys = {
        "units_consumed",
        "peak_units",
        "offpeak_units",
        "previous_reading",
        "current_reading",
        "previous_6_month_avg_units",
    }
    float_keys = {
        "billed_energy_charges_pkr",
        "billed_fixed_charges_pkr",
        "billed_fpa_pkr",
        "billed_qtr_pkr",
        "billed_electricity_duty_pkr",
        "billed_gst_pkr",
        "billed_tv_fee_pkr",
        "billed_other_charges_pkr",
        "billed_arrears_pkr",
        "billed_total_pkr",
    }

    for key, pattern in patterns.items():
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            raw_val = m.group(1).strip().replace(",", "")
            if key in int_keys:
                try:
                    fields[key] = int(float(raw_val))
                except ValueError:
                    pass
            elif key in float_keys:
                try:
                    fields[key] = round(float(raw_val), 2)
                except ValueError:
                    pass
            else:
                fields[key] = raw_val

    return fields


def _extract_with_gemini_vision(file_bytes: bytes, mime_type: str) -> Optional[Dict[str, Any]]:
    """Use Gemini multimodal API to extract structured bill fields when GEMINI_API_KEY is configured."""
    settings = get_settings()
    if not settings.gemini_configured:
        return None
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        prompt = (
            "Extract Pakistani electricity bill fields from this document as strict JSON. "
            "Include keys only if clearly visible (use null otherwise): "
            "disco, consumer_category (one of domestic_unprotected, domestic_protected, domestic_tou, commercial), "
            "reference_number, billing_month_label, billing_period_start (YYYY-MM-DD), billing_period_end (YYYY-MM-DD), "
            "units_consumed, peak_units, offpeak_units, previous_reading, current_reading, "
            "billed_energy_charges_pkr, billed_fixed_charges_pkr, billed_fpa_pkr, billed_qtr_pkr, "
            "billed_electricity_duty_pkr, billed_gst_pkr, billed_tv_fee_pkr, billed_other_charges_pkr, "
            "billed_arrears_pkr, billed_total_pkr. Return JSON only."
        )
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
                prompt,
            ],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        if response.text:
            parsed = json.loads(response.text)
            return {k: v for k, v in parsed.items() if v is not None}
    except Exception:
        return None
    return None


def extract_bill_document(
    file_path: Path, content_type: str
) -> Tuple[Dict[str, Any], str, str, float]:
    """
    Extract raw text and structured bill fields from an uploaded PDF or image.
    Returns: (extracted_fields, raw_text, extraction_method, confidence)
    """
    ext = file_path.suffix.lower()
    raw_text = ""
    method = "unknown"
    confidence = 0.0

    if ext == ".pdf":
        doc = fitz.open(str(file_path))
        pages_text = [page.get_text("text") for page in doc]
        raw_text = "\n".join(pages_text).strip()
        if len(raw_text) >= 40:
            method = "pymupdf_text"
            fields = parse_bill_text_fields(raw_text)
            confidence = min(0.95, 0.45 + 0.05 * len(fields))
            doc.close()
            return fields, raw_text, method, round(confidence, 2)

        # Scanned PDF fallback: render first page to PNG
        if len(doc) > 0:
            pix = doc[0].get_pixmap(dpi=200)
            img_bytes = pix.tobytes("png")
            doc.close()
            vision_fields = _extract_with_gemini_vision(img_bytes, "image/png")
            if vision_fields:
                return vision_fields, "[Extracted via Gemini Vision from scanned PDF]", "gemini_vision", 0.85
            if is_tesseract_available():
                from io import BytesIO

                ocr_text = pytesseract.image_to_string(Image.open(BytesIO(img_bytes)))
                fields = parse_bill_text_fields(ocr_text)
                return fields, ocr_text, "tesseract_ocr", min(0.85, 0.35 + 0.05 * len(fields))
            return {}, "Scanned PDF detected without embedded text. Add GEMINI_API_KEY or install Tesseract OCR, or verify fields manually.", "manual_entry_required", 0.1
        doc.close()
        return {}, "", "empty_pdf", 0.0

    # Image file (.png, .jpg, .jpeg, .webp)
    file_bytes = file_path.read_bytes()
    vision_fields = _extract_with_gemini_vision(file_bytes, content_type or "image/png")
    if vision_fields:
        return vision_fields, "[Extracted via Gemini Vision from uploaded image]", "gemini_vision", 0.85

    if is_tesseract_available():
        ocr_text = pytesseract.image_to_string(Image.open(file_path))
        fields = parse_bill_text_fields(ocr_text)
        conf = min(0.85, 0.35 + 0.05 * len(fields))
        return fields, ocr_text, "tesseract_ocr", round(conf, 2)

    return (
        {},
        "Image uploaded without local Tesseract OCR or GEMINI_API_KEY. Please enter or confirm key bill fields below.",
        "manual_entry_required",
        0.1,
    )
