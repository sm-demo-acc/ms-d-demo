"""UI translations (German with Swiss spelling — no eszett — and English).

Category names, team queue names and LLM output (reasoning, drafts) are
domain data and stay as produced; only the UI chrome is translated.
"""

from __future__ import annotations

LANGUAGES: dict[str, str] = {"Deutsch": "de", "English": "en"}

TRANSLATIONS: dict[str, dict[str, str]] = {
    # --- Sidebar ---
    "sandbox_badge": {
        "de": "Sandbox – nur synthetische Daten",
        "en": "Sandbox – synthetic data only",
    },
    "threshold_label": {
        "de": "Konfidenz-Schwellenwert",
        "en": "Confidence threshold",
    },
    "threshold_help": {
        "de": "E-Mails unterhalb dieser Konfidenz gehen in die manuelle Pruefung "
              "und erhalten keinen Antwortentwurf.",
        "en": "Emails below this confidence go to manual review and never "
              "receive a draft response.",
    },
    "demo_toggle": {
        "de": "Demo-Modus (gecachte Ergebnisse)",
        "en": "Demo mode (cached results)",
    },
    "demo_toggle_help": {
        "de": "Verwendet vorberechnete Klassifizierungen statt des LLM (offline nutzbar).",
        "en": "Replays pre-computed classifications instead of calling the LLM (works offline).",
    },
    "no_llm_warning": {
        "de": "Der LLM-Server unter `{url}` ist nicht erreichbar. Die App laeuft im **Demo-Modus** "
              "mit vorberechneten Ergebnissen – Klassifizierung eigener Texte ist deaktiviert.",
        "en": "The LLM server at `{url}` is not reachable. The app runs in **demo mode** with "
              "pre-computed results – classifying your own text is disabled.",
    },
    "logout": {"de": "Abmelden", "en": "Log out"},
    # --- Header, home cards & pages ---
    "app_intro": {
        "de": "**E-Mail-Klassifizierung fuer Operations-Teams** – Prototyp mit synthetischen Daten. "
              "Jede E-Mail wird PII-maskiert, kategorisiert, an ein Team geroutet und – wo sinnvoll – "
              "mit einem Antwortentwurf versehen, den immer ein Mensch prueft.",
        "en": "**Email classification for operations teams** – a prototype on synthetic data. "
              "Every email is PII-masked, categorized, routed to a team and – where sensible – "
              "given a draft response that a human always reviews.",
    },
    "tab_classify": {"de": "Klassifizieren", "en": "Classify"},
    "tab_inbox": {"de": "Posteingang (Batch)", "en": "Inbox (batch)"},
    "tab_eval": {"de": "Evaluation", "en": "Evaluation"},
    "tab_capabilities": {"de": "Faehigkeiten & Grenzen", "en": "Capabilities & Limitations"},
    "card_classify_desc": {
        "de": "Einzelne E-Mail analysieren, routen und Antwortentwurf pruefen",
        "en": "Analyze a single email, route it and review the draft reply",
    },
    "card_inbox_desc": {
        "de": "Den gesamten synthetischen Posteingang klassifizieren",
        "en": "Classify the whole synthetic inbox in one run",
    },
    "card_eval_desc": {
        "de": "Genauigkeit, Precision/Recall und Konfusionsmatrix",
        "en": "Accuracy, precision/recall and the confusion matrix",
    },
    "card_capabilities_desc": {
        "de": "Was der Prototyp kann – und wo seine Grenzen liegen",
        "en": "What the prototype can do – and where its limits are",
    },
    "back": {"de": "← Zurueck zur Uebersicht", "en": "← Back to overview"},
    # --- Tab 1 ---
    "t1_header": {"de": "Einzelne E-Mail klassifizieren", "en": "Classify a single email"},
    "t1_source_sample": {"de": "Beispiel-E-Mail auswaehlen", "en": "Pick a sample email"},
    "t1_source_custom": {"de": "Eigenen Text einfuegen", "en": "Paste your own text"},
    "t1_select_label": {"de": "Beispiel-E-Mail", "en": "Sample email"},
    "t1_sender_caption": {"de": "Absender: {sender}", "en": "Sender: {sender}"},
    "t1_subject": {"de": "Betreff", "en": "Subject"},
    "t1_subject_ph": {
        "de": "z. B. Wo ist meine Bestellung ORD-12345?",
        "en": "e.g. Where is my order ORD-12345?",
    },
    "t1_body": {"de": "Nachricht", "en": "Message"},
    "t1_body_ph": {
        "de": "E-Mail-Text hier einfuegen …",
        "en": "Paste the email text here …",
    },
    "t1_button": {"de": "Klassifizieren", "en": "Classify"},
    "t1_original": {"de": "**Original**", "en": "**Original**"},
    "t1_masked": {
        "de": "**PII-maskiert (geht an das LLM)**",
        "en": "**PII-masked (what the LLM sees)**",
    },
    "t1_demo_only_info": {
        "de": "Im Demo-Modus koennen nur die Beispiel-E-Mails klassifiziert werden. "
              "Fuer eigene Texte muss der LLM-Server erreichbar sein.",
        "en": "In demo mode only the sample emails can be classified. "
              "The LLM server must be reachable to classify your own text.",
    },
    "spinner_classifying": {"de": "Klassifiziere …", "en": "Classifying …"},
    "pii_method_llm": {
        "de": "Maskierung: Regex + LLM-Pass (Namen, Adressen – best effort)",
        "en": "Masking: regex + LLM pass (names, addresses – best effort)",
    },
    "pii_method_regex": {
        "de": "Maskierung: Regex (E-Mail, Telefon, IBAN, Bestellnummer)",
        "en": "Masking: regex (email, phone, IBAN, order number)",
    },
    # --- Draft with AI ---
    "ai_draft_header": {"de": "Mit KI entwerfen", "en": "Draft with AI"},
    "ai_draft_caption": {
        "de": "Thema und Kontext angeben – die KI verfasst einen kurzen Antwortentwurf "
              "in der gewaehlten Oberflaechensprache. Auch hier gilt: kein automatischer Versand.",
        "en": "Provide a topic and context – the AI writes a short draft reply in the "
              "selected interface language. As always: nothing is sent automatically.",
    },
    "ai_topic": {"de": "Thema", "en": "Topic"},
    "ai_topic_ph": {
        "de": "z. B. Verspaetete Lieferung wegen Zollabfertigung",
        "en": "e.g. Delayed delivery due to customs clearance",
    },
    "ai_context": {"de": "Kontext", "en": "Context"},
    "ai_context_ph": {
        "de": "z. B. Kunde wartet seit 10 Tagen, Ware haengt am Zoll, Gutschein von 10 % anbieten",
        "en": "e.g. Customer waiting 10 days, parcel stuck at customs, offer a 10% voucher",
    },
    "ai_draft_button": {"de": "Entwurf erstellen", "en": "Generate draft"},
    "ai_draft_demo_info": {
        "de": "Fuer KI-Entwuerfe muss der LLM-Server erreichbar sein (Demo-Modus deaktiviert).",
        "en": "AI drafting needs a reachable LLM server (disabled in demo mode).",
    },
    "spinner_drafting": {"de": "Erstelle Entwurf …", "en": "Drafting …"},
    # --- Result rendering ---
    "r_category": {"de": "**Kategorie**", "en": "**Category**"},
    "r_language": {"de": "Erkannte Sprache: {code}", "en": "Detected language: {code}"},
    "r_confidence": {"de": "**Konfidenz: {conf}**", "en": "**Confidence: {conf}**"},
    "r_routed": {"de": "Weiterleitung an: {queue}", "en": "Routing to: {queue}"},
    "r_manual": {
        "de": "⚠ {queue} (Konfidenz {conf} unter Schwellenwert {threshold})",
        "en": "⚠ {queue} (confidence {conf} below threshold {threshold})",
    },
    "r_reasoning": {"de": "**Begruendung:** {text}", "en": "**Reasoning:** {text}"},
    "r_draft_header": {"de": "**Antwortentwurf**", "en": "**Draft response**"},
    "r_draft_label": {
        "de": "Entwurf (editierbar – wird nie automatisch versendet)",
        "en": "Draft (editable – never sent automatically)",
    },
    "r_send_button": {
        "de": "Senden (deaktiviert – Mensch prueft zuerst)",
        "en": "Send (disabled – human reviews first)",
    },
    "r_no_draft_threshold": {
        "de": "Kein Entwurf: Konfidenz unter dem Schwellenwert – manuelle Pruefung.",
        "en": "No draft: confidence below the threshold – manual review.",
    },
    "r_no_draft_category": {
        "de": "Kein Entwurf: Kategorie «{category}» ist nicht fuer "
              "automatische Antwortentwuerfe freigegeben.",
        "en": "No draft: category “{category}” is not enabled for "
              "automatic draft responses.",
    },
    # --- Errors ---
    "api_error_msg": {
        "de": "Die Anfrage an das Sprachmodell ist fehlgeschlagen. Ist der "
              "LLM-Server erreichbar und das Modell geladen? "
              "Alternativ steht der Demo-Modus zur Verfuegung.",
        "en": "The request to the language model failed. Is the LLM server "
              "reachable and the model loaded? Demo mode is available as a fallback.",
    },
    "partial_note": {
        "de": " Teilergebnisse werden angezeigt.",
        "en": " Partial results are shown.",
    },
    # --- Tab 2 ---
    "t2_header": {"de": "Gesamten Posteingang verarbeiten", "en": "Process the whole inbox"},
    "t2_caption_demo": {
        "de": "{n} synthetische E-Mails. Demo-Modus: vorberechnete Ergebnisse werden geladen.",
        "en": "{n} synthetic emails. Demo mode: pre-computed results are loaded.",
    },
    "t2_caption_live": {
        "de": "{n} synthetische E-Mails. Live-Modus: bereits klassifizierte E-Mails kommen "
              "aus dem Cache; neue Anfragen gehen an den lokalen LLM-Server.",
        "en": "{n} synthetic emails. Live mode: already-classified emails come from the "
              "cache; new requests go to the local LLM server.",
    },
    "t2_button": {"de": "Posteingang verarbeiten", "en": "Process inbox"},
    "t2_progress": {"de": "Verarbeite …", "en": "Processing …"},
    "t2_success": {"de": "{n} E-Mails verarbeitet.", "en": "{n} emails processed."},
    "t2_metric_total": {"de": "E-Mails verarbeitet", "en": "Emails processed"},
    "t2_metric_auto": {"de": "Automatisch geroutet", "en": "Auto-routed"},
    "t2_metric_manual": {"de": "Manuelle Pruefung", "en": "Manual review"},
    "t2_col_subject": {"de": "Betreff", "en": "Subject"},
    "t2_col_true": {"de": "Wahr", "en": "True"},
    "t2_col_pred": {"de": "Vorhergesagt", "en": "Predicted"},
    "t2_col_conf": {"de": "Konfidenz", "en": "Confidence"},
    "t2_col_routing": {"de": "Routing", "en": "Routing"},
    "t2_col_draft": {"de": "Entwurf", "en": "Draft"},
    "t2_yes": {"de": "ja", "en": "yes"},
    "t2_no": {"de": "nein", "en": "no"},
    "t2_legend": {
        "de": "Rot: Vorhersage weicht von der wahren Kategorie ab. "
              "Violett: unter dem Schwellenwert → manuelle Pruefung.",
        "en": "Red: prediction differs from the true category. "
              "Violet: below the threshold → manual review.",
    },
    # --- Tab 3 ---
    "t3_header": {
        "de": "Evaluation gegen Ground-Truth-Labels",
        "en": "Evaluation against ground-truth labels",
    },
    "t3_no_results": {
        "de": "Keine Ergebnisse vorhanden – bitte zuerst den Posteingang verarbeiten.",
        "en": "No results available – please process the inbox first.",
    },
    "t3_source_batch": {
        "de": "Batch-Lauf aus dieser Session",
        "en": "batch run from this session",
    },
    "t3_source_cache": {
        "de": "vorberechneter Demo-Cache",
        "en": "pre-computed demo cache",
    },
    "t3_caption": {
        "de": "Datenquelle: {source} · Schwellenwert {threshold} "
              "(Vorhersagen darunter zaehlen als «Unklassifiziert»).",
        "en": "Data source: {source} · threshold {threshold} "
              "(predictions below it count as “Unklassifiziert” / unclassified).",
    },
    "t3_acc_all": {"de": "Genauigkeit (alle E-Mails)", "en": "Accuracy (all emails)"},
    "t3_acc_all_help": {
        "de": "Unklassifizierte zaehlen als Fehler – konservative Sicht.",
        "en": "Unclassified emails count as errors – the conservative view.",
    },
    "t3_acc_routed": {
        "de": "Genauigkeit (automatisch geroutet)",
        "en": "Accuracy (auto-routed)",
    },
    "t3_acc_routed_help": {
        "de": "Nur E-Mails ueber dem Schwellenwert.",
        "en": "Only emails above the threshold.",
    },
    "t3_coverage": {"de": "Abdeckung (automatisch)", "en": "Coverage (automatic)"},
    "t3_prf_header": {
        "de": "#### Precision / Recall / F1 pro Kategorie",
        "en": "#### Precision / recall / F1 per category",
    },
    "t3_cm_header": {"de": "#### Konfusionsmatrix", "en": "#### Confusion matrix"},
    "t3_cm_caption": {
        "de": "Zeilen: wahre Kategorie · Spalten: Vorhersage (inkl. «Unklassifiziert»).",
        "en": "Rows: true category · columns: prediction (incl. “Unklassifiziert”).",
    },
    "t3_explain_header": {
        "de": "#### Was bedeuten diese Zahlen?",
        "en": "#### What do these numbers mean?",
    },
    "t3_explanation": {
        "de": """
- **Precision** einer Kategorie: Wie viele der E-Mails, die das System dieser Kategorie
  zugeordnet hat, gehoeren wirklich dorthin? Wichtig, damit Teams keine falschen Mails erhalten.
- **Recall**: Wie viele der tatsaechlich zugehoerigen E-Mails wurden gefunden?
  Wichtig, damit nichts liegen bleibt.
- **F1** kombiniert beide Werte zu einer Zahl.
- **Der Schwellenwert steuert den Kompromiss zwischen Abdeckung und Fehlerrate:**
  Ein hoeherer Schwellenwert schickt mehr E-Mails in die manuelle Pruefung (weniger Abdeckung),
  dafuer sinkt die Fehlerquote bei den automatisch gerouteten E-Mails. Ein tieferer Schwellenwert
  automatisiert mehr, riskiert aber Fehlleitungen. Verschieben Sie den Regler in der Seitenleiste –
  die Zahlen hier werden sofort neu berechnet.
""",
        "en": """
- **Precision** of a category: of the emails the system assigned to this category,
  how many really belong there? Important so teams don't receive misrouted mail.
- **Recall**: of the emails that truly belong to the category, how many were found?
  Important so nothing is left behind.
- **F1** combines both values into a single number.
- **The threshold controls the trade-off between coverage and error rate:**
  a higher threshold sends more emails to manual review (less coverage) but lowers
  the error rate among auto-routed emails. A lower threshold automates more but risks
  misrouting. Move the slider in the sidebar – the numbers here recompute instantly.
""",
    },
    "metrics_index": {"de": "Kategorie", "en": "Category"},
    "metrics_support": {"de": "Anzahl (wahr)", "en": "Support (true)"},
    "cm_index": {"de": "Wahr", "en": "True"},
    "cm_columns": {"de": "Vorhergesagt", "en": "Predicted"},
    # --- Tab 4 ---
    "t4_header": {
        "de": "Was dieser Prototyp kann – und was (noch) nicht",
        "en": "What this prototype can do – and what it can't (yet)",
    },
    "t4_body": {
        "de": """
#### ✔ Was funktioniert

- **Klassifizierung** in sechs Kategorien mit Konfidenzwert und deutscher Begruendung,
  ueber ein LLM mit strukturiertem JSON-Output (validiert mit pydantic, ein Retry bei Fehlern).
- **Routing** an definierte Team-Queues; unterhalb des Schwellenwerts konsequent
  «Unklassifiziert – manuelle Pruefung» statt riskanter Automatik.
- **Antwortentwuerfe** fuer die zwei haeufigsten, risikoarmen Kategorien
  (Lieferstatus, Retoure) – in der Sprache der Kundin oder des Kunden, immer als Entwurf.
- **PII-Maskierung** vor jedem LLM-Aufruf: Regex ersetzt E-Mail-Adressen,
  Telefonnummern, IBANs und Bestellnummern; ein zusaetzlicher LLM-Pass maskiert
  Namen und Adressen (best effort).
- **KI-Entwuerfe auf Zuruf**: Thema und Kontext angeben, die KI verfasst einen
  kurzen Antwortentwurf – immer nur als Entwurf.
- **Evaluation** gegen Ground-Truth-Labels: Genauigkeit, Precision/Recall/F1,
  Konfusionsmatrix – live neu berechnet, wenn der Schwellenwert veraendert wird.

#### ✘ Grenzen

- **Kleines Sprachmodell**: Die Klassifizierung laeuft lokal auf einem kompakten
  Modell (Qwen2.5, 3 Mrd. Parameter). Solche Modelle haben inhaerente Grenzen:
  gelegentliche Fehlklassifizierungen bei mehrdeutigen E-Mails, holprige
  Formulierungen in Entwuerfen und wenig verlaessliche Konfidenz-Selbsteinschaetzung.
  Ein groesseres Modell verbessert alle drei Punkte – auf Kosten der Geschwindigkeit.
- **PII-Maskierung ist nicht garantiert vollstaendig** – der LLM-Pass fuer Namen
  ist best effort und kann personenbezogene Daten uebersehen; produktiv braeuchte
  es dediziertes NER (z. B. spaCy oder Presidio).
- **Kein echter Postfach-Anschluss** – nur ein synthetischer Datensatz (Sandbox).
- **Kein automatischer Versand** – der Senden-Button ist bewusst deaktiviert;
  jede Antwort geht durch einen Menschen.
- **Kein Lernen aus Korrekturen** – Feedback der Agentinnen und Agenten fliesst
  noch nicht ins System zurueck.
- **Konfidenzwerte sind Selbstauskuenfte des Modells**, keine kalibrierten
  Wahrscheinlichkeiten.

#### → Weg in die Produktion

1. **Postfach-Integration** ueber Microsoft Graph API oder IMAP (nur Lesezugriff zu Beginn).
2. **Shadow-Mode fuer 1–2 Wochen**: Das System klassifiziert mit, routet aber nicht –
   das Team vergleicht Vorschlaege mit der eigenen Triage.
3. **Benannte Ownerin / benannter Owner im Operations-Team** plus Runbook
   (was tun bei Ausfall, Fehlklassifizierung, API-Limit).
4. **IT- und Security-Freigabe**: Datenfluesse, Auftragsverarbeitung, Schweizer DSG /
   DSGVO-Konformitaet, Hosting-Region des LLM-Anbieters.
5. **Monitoring**: Klassifizierungsvolumen, Konfidenzverteilung, Korrekturquote pro Woche;
   Alarm bei Drift.
6. Erst danach: schrittweise Aktivierung des Routings, Kategorie fuer Kategorie.
""",
        "en": """
#### ✔ What works

- **Classification** into six categories with a confidence value and a German reasoning
  sentence, via an LLM with structured JSON output (pydantic-validated, one retry on errors).
- **Routing** to defined team queues; below the threshold, emails consistently go to
  “Unklassifiziert – manuelle Pruefung” (manual review) instead of risky automation.
- **Draft responses** for the two highest-volume, low-risk categories
  (Lieferstatus, Retoure) – in the customer's language, always as a draft.
- **PII masking** before every LLM call: regex replaces email addresses, phone
  numbers, IBANs and order numbers; an additional LLM pass masks names and
  addresses (best effort).
- **AI drafting on demand**: provide a topic and context and the AI writes a
  short draft reply – always only a draft.
- **Evaluation** against ground-truth labels: accuracy, precision/recall/F1 and a
  confusion matrix – recomputed live when the threshold changes.

#### ✘ Limitations

- **Small language model**: classification runs locally on a compact model
  (Qwen2.5, 3B parameters). Such models have inherent limits: occasional
  misclassifications on ambiguous emails, clumsy phrasing in drafts, and
  unreliable confidence self-assessment. A larger model improves all three —
  at the cost of speed.
- **PII masking is not guaranteed to be complete** – the LLM pass for names is
  best effort and can miss personal data; production would need dedicated NER
  (e.g. spaCy or Presidio).
- **No real mailbox connection** – only a synthetic dataset (sandbox).
- **No automatic sending** – the send button is deliberately disabled;
  every reply goes through a human.
- **No learning loop** – agent corrections don't flow back into the system yet.
- **Confidence values are model self-reports**, not calibrated probabilities.

#### → Path to production

1. **Mailbox integration** via Microsoft Graph API or IMAP (read-only at first).
2. **Shadow mode for 1–2 weeks**: the system classifies alongside the team without
   routing – the team compares suggestions with its own triage.
3. **A named owner in the operations team** plus a runbook
   (what to do on outage, misclassification, API limits).
4. **IT and security sign-off**: data flows, data-processing agreements, Swiss DSG /
   GDPR compliance, hosting region of the LLM provider.
5. **Monitoring**: classification volume, confidence distribution, weekly correction
   rate; alerts on drift.
6. Only then: gradual activation of routing, category by category.
""",
    },
}


def translate(key: str, lang: str, **kwargs) -> str:
    """Look up `key` for `lang` ("de"/"en"), applying str.format kwargs if given."""
    text = TRANSLATIONS[key][lang]
    return text.format(**kwargs) if kwargs else text
