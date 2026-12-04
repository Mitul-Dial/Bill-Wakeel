"""Regulatory Intelligence Agent: monitors sources, hashes documents, detects conflicts, and flags candidate rules."""

from datetime import date, datetime, timezone
import json
from typing import Any, Dict, List
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import compute_sha256
from app.models.regulatory import (
    ActivityLog,
    RegulatoryDocument,
    RegulatorySource,
    TariffRule,
)
from app.services.storage import get_storage_backend


def _extract_candidate_summary_with_gemini(
    source_name: str, document_title: str, snippet: str
) -> Dict[str, Any]:
    """Use Gemini structured output when available to summarize discovered regulatory links."""
    settings = get_settings()
    if not settings.gemini_configured:
        return {
            "document_type": "tariff_notification_candidate",
            "summary": f"Discovered via live source scan of {source_name}: {document_title}. Queued for human verification.",
            "requires_human_review": True,
            "confidence": "demo_fallback",
        }
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        prompt = (
            f"You are the Regulatory Intelligence Agent for Bill Wakeel (Pakistan electricity tariffs). "
            f"Analyze this discovered regulatory notice from '{source_name}'.\n"
            f"Title: {document_title}\nContent snippet:\n{snippet[:2500]}\n\n"
            "Return JSON with keys: document_type (string), summary (string, max 2 sentences), "
            "mentions_fpa_or_qta (boolean), suggested_effective_date (YYYY-MM-DD or null), "
            "uncertainty_flags (array of strings)."
        )
        res = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        if res.text:
            return json.loads(res.text)
    except Exception as exc:
        return {
            "document_type": "tariff_notification_candidate",
            "summary": f"Discovered from {source_name} (Gemini extraction fallback: {exc}).",
            "requires_human_review": True,
        }
    return {
        "document_type": "tariff_notification_candidate",
        "summary": f"Discovered from {source_name}: {document_title}.",
        "requires_human_review": True,
    }


def scan_regulatory_source(db: Session, source: RegulatorySource) -> Dict[str, Any]:
    """
    Fetch public HTML/PDF links from a monitored regulatory source (e.g. IESCO or NEPRA),
    store snapshot hashes, deduplicate by SHA-256, and flag newly discovered documents
    for human review without ever auto-activating uncertain rules.
    """
    storage = get_storage_backend()
    discovered_count = 0
    skipped_duplicates = 0
    error_msg: str | None = None
    sample_links: List[str] = []

    try:
        with httpx.Client(timeout=12.0, follow_redirects=True) as client:
            resp = client.get(
                source.source_url,
                headers={"User-Agent": "BillWakeel-RegulatoryAgent/1.0 (+consumer-transparency)"},
            )
            resp.raise_for_status()
            raw_bytes = resp.content
            content_type = resp.headers.get("content-type", "")

            if "pdf" in content_type.lower() or source.source_url.lower().endswith(".pdf"):
                doc_hash = compute_sha256(raw_bytes)
                existing = (
                    db.query(RegulatoryDocument)
                    .filter(RegulatoryDocument.sha256_hash == doc_hash)
                    .first()
                )
                if not existing:
                    key = storage.save_bytes("regulatory", f"{source.authority}.pdf", raw_bytes)
                    doc = RegulatoryDocument(
                        source_id=source.id,
                        title=f"{source.authority} Direct PDF ({date.today().isoformat()})",
                        document_type="official_pdf",
                        document_url=source.source_url,
                        storage_key=key,
                        sha256_hash=doc_hash,
                        publication_date=date.today(),
                        processing_status="extracted",
                        is_demo_data=False,
                        extracted_summary="Fetched PDF from official source; awaiting human rule extraction & review.",
                    )
                    db.add(doc)
                    discovered_count += 1
                else:
                    skipped_duplicates += 1
            else:
                soup = BeautifulSoup(resp.text, "html.parser")
                keywords = ("tariff", "notification", "sro", "fpa", "fca", "qta", "schedule", "determination")
                candidates: List[tuple[str, str]] = []
                for a in soup.find_all("a", href=True):
                    href = str(a["href"]).strip()
                    text = " ".join(a.get_text(" ", strip=True).split())
                    if not href or href.startswith("#") or href.startswith("javascript:"):
                        continue
                    combined = f"{text} {href}".lower()
                    if any(k in combined for k in keywords) or href.lower().endswith(".pdf"):
                        full_url = urljoin(source.source_url, href)
                        candidates.append((text or full_url, full_url))

                # Deduplicate candidates and inspect up to 3 relevant links per scan
                seen_urls: set[str] = set()
                for title, link_url in candidates:
                    if link_url in seen_urls:
                        continue
                    seen_urls.add(link_url)
                    sample_links.append(link_url)
                    if len(sample_links) > 3:
                        break

                    doc_hash = compute_sha256(f"{source.id}:{link_url}:{title}".encode("utf-8"))
                    existing = (
                        db.query(RegulatoryDocument)
                        .filter(RegulatoryDocument.sha256_hash == doc_hash)
                        .first()
                    )
                    if existing:
                        skipped_duplicates += 1
                        continue

                    extraction = _extract_candidate_summary_with_gemini(
                        source.name, title[:220], f"URL: {link_url}\nTitle: {title}"
                    )
                    key = storage.save_bytes(
                        "regulatory",
                        f"{source.authority}_index.html",
                        raw_bytes[:200_000],
                    )
                    doc = RegulatoryDocument(
                        source_id=source.id,
                        title=title[:280] or f"{source.authority} Regulatory Notice",
                        document_type=str(extraction.get("document_type", "tariff_notification_candidate"))[:90],
                        document_url=link_url[:490],
                        storage_key=key,
                        sha256_hash=doc_hash,
                        publication_date=date.today(),
                        processing_status="extracted",
                        is_demo_data=False,
                        extracted_summary=str(extraction.get("summary", ""))[:1000],
                        raw_metadata=extraction,
                    )
                    db.add(doc)
                    discovered_count += 1

        source.status = "active"
        source.last_checked_at = datetime.now(timezone.utc)
        source.last_check_result = (
            f"Checked live: {discovered_count} new notice(s) queued, {skipped_duplicates} already tracked."
        )
    except Exception as exc:
        error_msg = str(exc)
        source.status = "unreachable"
        source.last_checked_at = datetime.now(timezone.utc)
        source.last_check_result = f"Live fetch failed gracefully: {error_msg[:150]}"

    db.add(
        ActivityLog(
            actor="regulatory_intelligence_agent",
            action="scanned_regulatory_source",
            entity_type="regulatory_source",
            entity_id=source.id,
            details={
                "source_name": source.name,
                "discovered": discovered_count,
                "duplicates": skipped_duplicates,
                "error": error_msg,
            },
        )
    )
    db.commit()
    return {
        "source_id": source.id,
        "source_name": source.name,
        "status": source.status,
        "discovered": discovered_count,
        "skipped_duplicates": skipped_duplicates,
        "error": error_msg,
    }


def run_scheduled_regulatory_check(db: Session) -> List[Dict[str, Any]]:
    """Run regulatory monitoring across all enabled sources."""
    sources = (
        db.query(RegulatorySource)
        .filter(RegulatorySource.monitoring_enabled.is_(True))
        .all()
    )
    results = [scan_regulatory_source(db, src) for src in sources]
    return results


def detect_rule_conflicts(db: Session, candidate_rule: TariffRule) -> List[str]:
    """Detect overlapping verified active rules for the same DISCO and consumer category."""
    overlaps = (
        db.query(TariffRule)
        .filter(
            TariffRule.id != candidate_rule.id,
            TariffRule.disco == candidate_rule.disco,
            TariffRule.consumer_category == candidate_rule.consumer_category,
            TariffRule.verification_status == "verified",
            TariffRule.lifecycle_status == "effective",
        )
        .all()
    )
    conflicts: List[str] = []
    for existing in overlaps:
        cand_end = candidate_rule.effective_to or date(2099, 12, 31)
        exist_end = existing.effective_to or date(2099, 12, 31)
        if candidate_rule.effective_from <= exist_end and existing.effective_from <= cand_end:
            conflicts.append(
                f"Overlaps effective window with verified rule '{existing.rule_code}' (v{existing.version})."
            )
    return conflicts
