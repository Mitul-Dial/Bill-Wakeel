"""Downloadable PDF Evidence Report generator using ReportLab."""

from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.calculation_engine.comparator import RESULT_CATEGORIES
from app.models.investigation import Investigation


def generate_evidence_report_pdf(investigation: Investigation) -> bytes:
    """Build a structured, consumer-ready PDF Evidence Report for an Investigation."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Bill Wakeel Evidence Report - {investigation.id[:8]}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BWTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0F3D3E"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "BWH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0F3D3E"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BWBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1F2937"),
    )
    small_style = ParagraphStyle(
        "BWSmall",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#4B5563"),
    )

    elements = []
    verdict_label = RESULT_CATEGORIES.get(investigation.result_category, investigation.result_category)

    elements.append(Paragraph("BILL WAKEEL — CONSUMER BILLING EVIDENCE REPORT", title_style))
    elements.append(
        Paragraph(
            f"<b>Case ID:</b> {investigation.id} &nbsp;|&nbsp; "
            f"<b>Date:</b> {investigation.created_at.strftime('%Y-%m-%d %H:%M UTC') if investigation.created_at else 'N/A'}",
            small_style,
        )
    )
    if investigation.is_demo_calculation:
        elements.append(Spacer(1, 4))
        elements.append(
            Paragraph(
                "<b>NOTICE (DEMO TARIFF DATA):</b> This calculation used clearly labelled DEMO tariff tables "
                "for demonstration. Verify figures against official NEPRA/DISCO SRO notifications before filing.",
                small_style,
            )
        )

    elements.append(Spacer(1, 8))
    elements.append(Paragraph("1. Investigation Verdict & Summary", h2_style))
    elements.append(
        Paragraph(
            f"<b>Verdict:</b> {verdict_label} (Confidence: {investigation.confidence_level.upper()})<br/>"
            f"<b>DISCO / Category:</b> {investigation.disco} / {investigation.consumer_category}<br/>"
            f"<b>Billing Month:</b> {investigation.billing_month_label or 'Unspecified'} &nbsp;|&nbsp; "
            f"<b>Ref (Masked):</b> {investigation.masked_reference_no or 'N/A'}",
            body_style,
        )
    )
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(investigation.plain_explanation, body_style))

    # Financial summary table
    elements.append(Spacer(1, 6))
    elements.append(Paragraph("2. Billed vs. Deterministic Expected Comparison", h2_style))
    trace = investigation.calculation_trace
    table_data = [["Component", "Billed (PKR)", "Expected (PKR)", "Variance (PKR)"]]

    if trace and trace.billed_vs_expected:
        for row in trace.billed_vs_expected.get("line_comparison", []):
            b = f"{row['billed_pkr']:,.2f}" if row.get("billed_pkr") is not None else "—"
            e = f"{row['expected_pkr']:,.2f}" if row.get("expected_pkr") is not None else "—"
            d = f"{row['difference_pkr']:+,.2f}" if row.get("difference_pkr") is not None else "—"
            table_data.append([row["component"], b, e, d])

    billed_tot = f"{investigation.billed_total_pkr:,.2f}" if investigation.billed_total_pkr is not None else "—"
    exp_tot = f"{investigation.expected_total_pkr:,.2f}" if investigation.expected_total_pkr is not None else "—"
    diff_tot = f"{investigation.difference_pkr:+,.2f}" if investigation.difference_pkr is not None else "—"
    table_data.append(["TOTAL PAYABLE", billed_tot, exp_tot, diff_tot])

    tbl = Table(table_data, colWidths=[76 * mm, 32 * mm, 32 * mm, 32 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F3D3E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#F1F5F9")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(tbl)

    if trace and trace.calculation_breakdown and trace.calculation_breakdown.get("slab_breakdown"):
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("3. Deterministic Slab Breakdown", h2_style))
        slab_rows = [["Slab Tier", "Units (kWh)", "Rate (PKR/kWh)", "Amount (PKR)"]]
        for s in trace.calculation_breakdown["slab_breakdown"]:
            slab_rows.append(
                [
                    s["slab_label"],
                    str(s["units_in_slab"]),
                    f"{s['rate_per_unit_pkr']:.2f}",
                    f"{s['amount_pkr']:,.2f}",
                ]
            )
        stbl = Table(slab_rows, colWidths=[76 * mm, 32 * mm, 32 * mm, 32 * mm])
        stbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(stbl)

    if investigation.supporting_sources:
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("4. Regulatory Rule Provenance", h2_style))
        for src in investigation.supporting_sources:
            elements.append(
                Paragraph(
                    f"• <b>Rule:</b> {src.get('rule_code')} (v{src.get('version')}) | "
                    f"<b>Effective:</b> {src.get('effective_from')} to {src.get('effective_to')}<br/>"
                    f"<b>Source:</b> {src.get('title')} ({src.get('document_url')})<br/>"
                    f"<b>SHA-256:</b> {src.get('sha256_hash')}",
                    small_style,
                )
            )

    if investigation.limitations:
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("5. Confidence & Limitations", h2_style))
        for lim in investigation.limitations:
            elements.append(Paragraph(f"• {lim}", small_style))

    if investigation.complaint_draft:
        cd = investigation.complaint_draft
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("6. Consumer-Reviewed Complaint Draft", h2_style))
        elements.append(
            Paragraph(
                f"<b>Approval Status:</b> {'Approved by Consumer' if cd.consumer_approved else 'Draft Pending Consumer Approval'}<br/>"
                f"<b>Recipient:</b> {cd.recipient_office}",
                small_style,
            )
        )
        elements.append(Spacer(1, 4))
        formatted_body = cd.body_text.replace("\n", "<br/>")
        elements.append(Paragraph(formatted_body, body_style))

        if cd.official_channels:
            elements.append(Spacer(1, 6))
            elements.append(Paragraph("7. Verified Official Submission Channels (Manual Submission)", h2_style))
            for ch in cd.official_channels:
                elements.append(
                    Paragraph(
                        f"• <b>{ch.get('channel_name')}</b> ({ch.get('level')}): {ch.get('target')} — {ch.get('notes')}",
                        small_style,
                    )
                )

    doc.build(elements)
    return buffer.getvalue()
