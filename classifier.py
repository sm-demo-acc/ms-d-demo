"""Classification pipeline: prompt building, LLM call, validation, retry,
threshold gating and routing."""

from __future__ import annotations

import hashlib
import json
import logging
import re
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator

import config
from llm import LLMError, LLMProvider
from pii import mask_pii

logger = logging.getLogger(__name__)


class ClassificationResult(BaseModel):
    """Validated LLM output for one email."""

    category: str = Field(description="One of the six defined categories")
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = Field(description="One German sentence")
    # Literal -> enum in the JSON schema, so the grammar constrains the value.
    language: Literal["de", "en", "fr", "it", "other"] = Field(
        description="Language of the email text itself"
    )
    draft_response: str | None = Field(
        default=None,
        description="Draft reply in the email's language, only for draft-allowed categories",
    )

    @field_validator("confidence", mode="before")
    @classmethod
    def _normalize_confidence(cls, value: object) -> object:
        """Small local models sometimes report confidence as a percentage
        (e.g. 85 instead of 0.85) — grammar-constrained decoding enforces the
        JSON structure but not numeric ranges, so normalize here."""
        if isinstance(value, (int, float)) and 1.0 < value <= 100.0:
            return value / 100.0
        return value


class PIIItem(BaseModel):
    """One piece of personal data the LLM found in the (regex-masked) text."""

    text: str = Field(description="Exact substring from the email")
    kind: Literal["name", "address", "other"] = Field(description="Type of personal data")


class PIIExtraction(BaseModel):
    """LLM output for the PII pass."""

    items: list[PIIItem]


class AIDraft(BaseModel):
    """LLM output for the free-form draft feature."""

    draft: str = Field(description="The drafted reply text")


@dataclass(frozen=True)
class RoutingDecision:
    """Threshold-gated routing outcome for a classification result."""

    queue: str
    auto_routed: bool
    effective_category: str  # category, or "Unklassifiziert" below threshold
    draft: str | None        # draft only when auto-routed and category allows it


def email_hash(text: str) -> str:
    """Stable cache key for an email text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


# Stopword sets for deterministic language detection. A small LLM primed with
# a German prompt reliably misdetects the email language (it answers "de" for
# English mails), so this is decided in code and injected into the prompt —
# which also guarantees drafts are written in the customer's language.
_LANG_MARKERS: dict[str, frozenset[str]] = {
    "de": frozenset({
        "der", "die", "das", "und", "ist", "nicht", "ich", "mit", "fuer", "für",
        "sie", "wir", "haben", "mein", "meine", "bitte", "danke", "gruesse",
        "grüsse", "guten", "bestellung", "seit", "noch", "kein", "keine",
        "schon", "auch", "wurde", "ihnen", "freundliche", "sehr", "leider",
    }),
    "en": frozenset({
        "the", "and", "is", "not", "my", "you", "please", "thanks", "thank",
        "have", "with", "for", "was", "order", "hello", "dear", "still",
        "would", "could", "received", "waiting", "regards", "yet", "when",
        "this", "your", "been", "get", "any",
    }),
    "fr": frozenset({
        "le", "les", "et", "je", "ne", "pas", "est", "mon", "bonjour", "merci",
        "vous", "votre", "commande", "avec", "pour", "une", "des", "suis",
        "depuis", "toujours", "livraison",
    }),
    "it": frozenset({
        "il", "lo", "di", "non", "sono", "mio", "mia", "per", "grazie", "ho",
        "che", "ordine", "con", "una", "buongiorno", "salve", "ancora",
        "giorni", "vorrei", "della", "avete",
    }),
}


def detect_language(text: str) -> str:
    """Deterministic stopword-based detection: de/en/fr/it, else "other"."""
    words = set(re.findall(r"[a-zA-ZäöüéèàìùÄÖÜ]+", text.lower()))
    scores = {lang: len(words & markers) for lang, markers in _LANG_MARKERS.items()}
    best = max(scores, key=lambda lang: scores[lang])
    return best if scores[best] >= 2 else "other"


_DRAFT_LANGUAGE_RULES = {
    "de": "auf DEUTSCH (hoefliche Schweizer Geschaeftssprache in Sie-Form, kein Eszett)",
    "en": "in ENGLISH (professional and friendly)",
    "fr": "auf FRANZOESISCH (hoeflich und professionell)",
    "it": "auf ITALIENISCH (hoeflich und professionell)",
    "other": "in der Sprache der E-Mail",
}


def build_prompt(masked_email: str, language: str) -> str:
    """Assemble the classification prompt for one PII-masked email.

    `language` is detected deterministically beforehand (see
    `detect_language`) and injected so the draft comes out in the customer's
    language even when a small model would misjudge it.
    """
    category_blocks = []
    for name, meta in config.CATEGORY_DEFINITIONS.items():
        examples = "\n".join(f'  - Beispiel: "{e}"' for e in meta["examples"])
        category_blocks.append(f"- {name}: {meta['definition']}\n{examples}")
    categories_text = "\n".join(category_blocks)
    draft_categories = ", ".join(sorted(config.DRAFT_ALLOWED_CATEGORIES))
    draft_language = _DRAFT_LANGUAGE_RULES.get(language, _DRAFT_LANGUAGE_RULES["other"])

    return f"""Du bist ein E-Mail-Klassifizierungssystem fuer den Kundenservice eines E-Commerce-Fulfillment-Unternehmens (Nordwind Commerce AG).

Klassifiziere die folgende E-Mail in genau eine dieser Kategorien:

{categories_text}

Die Sprache der E-Mail wurde bereits bestimmt: "{language}".

Anweisungen:
1. "category": exakt einer der Kategorienamen oben.
2. "confidence": deine Sicherheit als Zahl zwischen 0 und 1.
3. "reasoning": genau ein deutscher Satz (Schweizer Schreibweise, kein Eszett), der die Entscheidung begruendet.
4. "language": genau "{language}" (vorab bestimmt).
5. "draft_response": NUR wenn die Kategorie {draft_categories} ist, formuliere einen Antwortentwurf {draft_language}. Verwende Platzhalter wie [Bestellnummer] bzw. [order number] statt konkreter Nummern. Beende den Entwurf mit dem Hinweis, dass ein Mitarbeitender die Antwort vor dem Versand prueft. Fuer alle anderen Kategorien: null.

Antworte AUSSCHLIESSLICH mit einem JSON-Objekt, ohne weiteren Text.

E-Mail (personenbezogene Daten sind maskiert):
---
{masked_email}
---"""


def _fallback_result(error: str) -> ClassificationResult:
    """Result used when the LLM output stays invalid after one retry."""
    logger.error("Classification failed, falling back to Sonstiges: %s", error)
    return ClassificationResult(
        category="Sonstiges",
        confidence=0.0,
        reasoning="Automatische Klassifizierung fehlgeschlagen, manuelle Pruefung erforderlich.",
        language="other",
        draft_response=None,
    )


def _parse_and_validate(raw: str) -> ClassificationResult:
    """Parse the raw JSON string and enforce a known category."""
    result = ClassificationResult.model_validate(json.loads(raw))
    if result.category not in config.CATEGORIES:
        raise ValidationError.from_exception_data(
            "ClassificationResult",
            [{"type": "value_error", "loc": ("category",),
              "input": result.category,
              "ctx": {"error": f"unknown category {result.category!r}"}}],
        )
    return result


_PII_PLACEHOLDERS = {"name": "[NAME]", "address": "[ADRESSE]", "other": "[PII]"}


def apply_llm_pii(text: str, provider: LLMProvider) -> str:
    """Best-effort second masking pass: ask the LLM for personal data the
    regexes cannot catch (names, addresses) and replace the exact substrings.

    Best effort by design — a small model may miss items, so this complements
    the deterministic regex pass, never replaces it. Any error returns the
    text unchanged rather than blocking classification.
    """
    prompt = f"""Finde personenbezogene Daten in der folgenden Kundenservice-E-Mail, die noch NICHT durch Platzhalter wie [EMAIL], [TELEFON], [IBAN] oder [BESTELLNR] maskiert sind – insbesondere Personennamen und Adressen. Firmenname (Nordwind Commerce AG), Produktnamen und Ortsangaben ohne Personenbezug zaehlen NICHT dazu.

Gib fuer jeden Fund den exakten Teilstring aus dem Text zurueck. Antworte ausschliesslich mit JSON. Keine Funde: leere Liste.

E-Mail:
---
{text}
---"""
    try:
        raw = provider.generate_json(prompt, PIIExtraction)
        extraction = PIIExtraction.model_validate(json.loads(raw))
    except (json.JSONDecodeError, ValidationError, LLMError) as exc:
        logger.warning("LLM PII pass failed, keeping regex-only masking: %s", exc)
        return text
    for item in extraction.items:
        candidate = item.text.strip()
        if len(candidate) >= 3 and not candidate.startswith("["):
            text = text.replace(candidate, _PII_PLACEHOLDERS[item.kind])
    return text


def mask_email(subject: str, body: str, provider: LLMProvider | None = None) -> str:
    """Regex-mask an email; with a provider, add the best-effort LLM PII pass."""
    masked = mask_pii(f"Betreff: {subject}\n\n{body}")
    if provider is not None:
        masked = apply_llm_pii(masked, provider)
    return masked


def generate_ai_draft(
    topic: str, context: str, language: str, provider: LLMProvider
) -> str:
    """Draft a short customer-service reply from a topic and context.

    `language` is the UI language ("de"/"en"); German drafts use Swiss
    business style (Sie-Form, no eszett). The draft is never sent — the UI
    shows it in an editable field with a disabled send button.
    """
    lang_rule = (
        "auf Deutsch in hoeflicher Schweizer Geschaeftssprache (Sie-Form, KEIN Eszett – immer ss)"
        if language == "de"
        else "in professional, friendly English"
    )
    prompt = f"""Du bist Kundenservice-Mitarbeitender der Nordwind Commerce AG (E-Commerce-Fulfillment). Verfasse einen kurzen Antwortentwurf (maximal 150 Woerter) {lang_rule}.

Thema: {topic}
Kontext: {context}

Regeln:
- Verwende Platzhalter wie [Bestellnummer] bzw. [order number] statt konkreter Daten.
- Beende den Entwurf mit dem Hinweis, dass ein Mitarbeitender die Antwort vor dem Versand prueft.
- Antworte ausschliesslich mit JSON: {{"draft": "..."}}"""
    raw = provider.generate_json(prompt, AIDraft)
    try:
        return AIDraft.model_validate(json.loads(raw)).draft
    except (json.JSONDecodeError, ValidationError) as exc:
        raise LLMError(f"Invalid draft response: {exc}") from exc


def classify_email(
    subject: str,
    body: str,
    provider: LLMProvider,
    cache: dict[str, ClassificationResult] | None = None,
    masked: str | None = None,
) -> ClassificationResult:
    """Mask PII, classify one email, validate the output.

    Pass `masked` to reuse a text already prepared via `mask_email` (e.g. so
    the UI shows exactly what the LLM received). On invalid JSON the call is
    retried once with a repair instruction; a second failure falls back to
    Sonstiges with confidence 0. Connection errors propagate as
    `llm.LLMError` so the UI can show a localized message.
    """
    if masked is None:
        masked = mask_email(subject, body)
    key = email_hash(masked)
    if cache is not None and key in cache:
        return cache[key]

    language = detect_language(masked)
    prompt = build_prompt(masked, language)
    raw = provider.generate_json(prompt, ClassificationResult)
    try:
        result = _parse_and_validate(raw)
    except (json.JSONDecodeError, ValidationError) as first_error:
        repair_prompt = (
            prompt
            + "\n\nDeine letzte Antwort war kein gueltiges JSON im geforderten Schema. "
            + f"Fehler: {first_error}. Antworte erneut, ausschliesslich mit gueltigem JSON."
        )
        try:
            raw = provider.generate_json(repair_prompt, ClassificationResult)
            result = _parse_and_validate(raw)
        except (json.JSONDecodeError, ValidationError, LLMError) as second_error:
            result = _fallback_result(str(second_error))

    # The deterministic detection is authoritative regardless of what the
    # model echoed back.
    result = result.model_copy(update={"language": language})

    if cache is not None:
        cache[key] = result
    return result


def apply_threshold(result: ClassificationResult, threshold: float) -> RoutingDecision:
    """Gate a classification by confidence: below threshold the email goes to
    manual review, is labeled "Unklassifiziert" and never receives a draft."""
    if result.confidence < threshold:
        return RoutingDecision(
            queue=config.MANUAL_REVIEW_QUEUE,
            auto_routed=False,
            effective_category="Unklassifiziert",
            draft=None,
        )
    draft = result.draft_response if result.category in config.DRAFT_ALLOWED_CATEGORIES else None
    return RoutingDecision(
        queue=config.ROUTING_TABLE[result.category],
        auto_routed=True,
        effective_category=result.category,
        draft=draft,
    )
