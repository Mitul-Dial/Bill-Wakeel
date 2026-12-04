"""Verified official Pakistani consumer complaint & regulatory escalation channels."""

from typing import Any, Dict, List


def get_official_complaint_channels(disco: str = "IESCO") -> List[Dict[str, Any]]:
    """
    Return verified public complaint submission channels for Pakistani electricity consumers.
    Bill Wakeel prepares drafts for consumer approval and never claims automatic submission.
    """
    disco_upper = (disco or "IESCO").upper()
    channels = [
        {
            "channel_name": "National Electricity Helpline (118)",
            "level": "First-Line DISCO Complaint",
            "target": f"{disco_upper} / PITC 24/7 Helpline: Dial 118",
            "url": "https://iesco.com.pk",
            "notes": "Call 118 or visit your local IESCO Sub-Divisional Officer (SDO) / Revenue Office with your printed bill and calculation evidence.",
        },
        {
            "channel_name": "IESCO Customer Care & Official Portal",
            "level": "DISCO Regional / Chief Executive Cell",
            "target": "https://iesco.com.pk (Contact Directory & Customer Services)",
            "url": "https://iesco.com.pk",
            "notes": "Submit written billing correction requests to the concerned XEN / SDO office or via PITC CCMS portal.",
        },
        {
            "channel_name": "NEPRA Online Complaint Management System (CMS)",
            "level": "Federal Regulator Escalation",
            "target": "https://cms.nepra.org.pk | NEPRA Asaan Approach App",
            "url": "https://cms.nepra.org.pk",
            "notes": "If your DISCO fails to resolve a billing or tariff grievance, escalate with your DISCO complaint ticket to NEPRA Consumer Affairs Department (cad@nepra.org.pk, +92-51-2013200, NEPRA Tower G-5/1 Islamabad).",
        },
    ]
    return channels
