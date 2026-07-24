"""Central configuration: categories, routing, thresholds, LLM settings.

All user-facing strings are German (Swiss spelling: no eszett, always "ss").
"""

from __future__ import annotations

# --- Categories ---------------------------------------------------------

CATEGORIES: list[str] = [
    "Retoure",
    "Lieferstatus",
    "Reklamation",
    "Rechnungsfrage",
    "Produktanfrage",
    "Sonstiges",
]

# Definition + two short few-shot examples per category, used in the prompt.
CATEGORY_DEFINITIONS: dict[str, dict] = {
    "Retoure": {
        "definition": (
            "Kunde moechte einen Artikel zurueckgeben oder umtauschen "
            "(Ruecksendung, Umtausch, Rueckerstattung nach Ruecksendung)."
        ),
        "examples": [
            "Die Jacke passt leider nicht, wie kann ich sie zuruecksenden?",
            "I'd like to exchange the tent for a larger size, please.",
        ],
    },
    "Lieferstatus": {
        "definition": (
            "Kunde fragt nach dem Verbleib oder Status einer Bestellung "
            "(Sendungsverfolgung, Lieferverzoegerung, Versandbestaetigung)."
        ),
        "examples": [
            "Wo bleibt meine Bestellung [BESTELLNR]? Sie ist seit einer Woche unterwegs.",
            "Could you tell me when my order will arrive? I haven't received tracking info.",
        ],
    },
    "Reklamation": {
        "definition": (
            "Kunde beschwert sich: beschaedigter oder falscher Artikel, "
            "schlechte Qualitaet, unzufrieden mit Service oder Produkt."
        ),
        "examples": [
            "Der Grill kam mit einem grossen Kratzer an, das ist inakzeptabel.",
            "You sent me the wrong item twice now. I am really disappointed.",
        ],
    },
    "Rechnungsfrage": {
        "definition": (
            "Fragen zu Rechnung oder Zahlung: falscher Betrag, Mahnung, "
            "Zahlungsart, Rechnungskopie, Rueckerstattungsstatus einer Zahlung."
        ),
        "examples": [
            "Ich habe eine Mahnung erhalten, obwohl ich bereits bezahlt habe.",
            "Can you send me a copy of the invoice for my last order?",
        ],
    },
    "Produktanfrage": {
        "definition": (
            "Frage vor dem Kauf: Produkteigenschaften, Verfuegbarkeit, "
            "Kompatibilitaet, Groessenberatung."
        ),
        "examples": [
            "Ist der Schlafsack auch fuer Temperaturen unter null Grad geeignet?",
            "Do you ship the garden furniture set to Austria?",
        ],
    },
    "Sonstiges": {
        "definition": (
            "Alles andere: Spam, Bewerbungen, Partnerschaftsanfragen, "
            "fehlgeleitete Mails, unklare Anliegen ohne erkennbare Absicht."
        ),
        "examples": [
            "Ich bewerbe mich auf die Stelle im Lagerteam.",
            "Increase your web traffic with our SEO services!",
        ],
    },
}

# --- Routing -------------------------------------------------------------

ROUTING_TABLE: dict[str, str] = {
    "Retoure": "Team Retouren & Umtausch",
    "Lieferstatus": "Team Versand & Tracking",
    "Reklamation": "Team Kundenzufriedenheit",
    "Rechnungsfrage": "Team Finanzen & Billing",
    "Produktanfrage": "Team Sales Support",
    "Sonstiges": "Team Office Management",
}

# Queue for anything below the confidence threshold.
MANUAL_REVIEW_QUEUE: str = "Unklassifiziert – manuelle Pruefung"

# --- Thresholds & drafts -------------------------------------------------

DEFAULT_CONFIDENCE_THRESHOLD: float = 0.75

# Drafts only for high-volume, low-risk categories.
DRAFT_ALLOWED_CATEGORIES: frozenset[str] = frozenset({"Lieferstatus", "Retoure"})

# --- LLM provider (self-hosted llama.cpp server, OpenAI-compatible) --------

import os

# llama.cpp server endpoint. Locally e.g. an SSH port-forward of the headless
# box (http://localhost:8080); in production the host's tailnet name/IP.
# Overridable via environment so the Docker image needs no edits.
LLM_BASE_URL: str = os.environ.get("LLM_BASE_URL", "http://localhost:8080")
LLM_MODEL: str = os.environ.get("LLM_MODEL", "Qwen2.5-3B-Instruct-Q4_K_M.gguf")
LLM_TIMEOUT_SECONDS: float = 120.0  # local models can be slow on first load

# A self-hosted server has no API quota; the short pause between batch calls
# just keeps the host responsive for other work.
RATE_LIMIT_DELAY_SECONDS: float = 0.2

# --- UI ------------------------------------------------------------------

CATEGORY_COLORS: dict[str, str] = {
    "Retoure": "#0E7490",        # petrol
    "Lieferstatus": "#1D4ED8",   # blue
    "Reklamation": "#B91C1C",    # dark red
    "Rechnungsfrage": "#92400E", # amber-brown
    "Produktanfrage": "#15803D", # green
    "Sonstiges": "#52525B",      # neutral grey
    "Unklassifiziert": "#7C3AED",# violet for manual review
}
