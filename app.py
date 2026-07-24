"""Inbox Copilot – Streamlit UI, bilingual (German with Swiss spelling / English).

Navigation: a home screen with four cards (classify, batch inbox, evaluation,
capabilities & limitations); each page has a back button. Runs live against a
self-hosted llama.cpp server when reachable, otherwise falls back to a demo
mode that replays pre-computed results from data/cached_results.json.
UI strings live in i18n.py; the language dropdown is in the sidebar.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd
import streamlit as st

import auth
import config
import evaluation
import i18n
import llm
from classifier import (
    ClassificationResult,
    RoutingDecision,
    apply_threshold,
    classify_email,
    generate_ai_draft,
    mask_email,
)

DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(
    page_title="Inbox Copilot – E-Mail-Klassifizierung",
    page_icon="📬",
    layout="wide",
)

# --- Styling ---------------------------------------------------------------

st.markdown(
    """
    <style>
    .block-container { padding-top: 2.2rem; max-width: 1200px; }
    h1, h2, h3 { color: #0F3D5C; }
    div[data-testid="stSidebar"] { background-color: #F4F7F9; }
    .badge {
        display: inline-block; padding: 0.25rem 0.75rem; border-radius: 999px;
        color: white; font-weight: 600; font-size: 0.95rem; letter-spacing: 0.02em;
    }
    .sandbox-badge {
        display: inline-block; padding: 0.3rem 0.7rem; border-radius: 6px;
        background: #FEF3C7; color: #92400E; font-weight: 600; font-size: 0.8rem;
        border: 1px solid #F59E0B;
    }
    .queue-box {
        padding: 0.6rem 0.9rem; border-radius: 8px; background: #EFF6FF;
        border-left: 4px solid #0F3D5C; font-weight: 600; color: #0F3D5C;
    }
    .manual-box {
        padding: 0.6rem 0.9rem; border-radius: 8px; background: #F5F3FF;
        border-left: 4px solid #7C3AED; font-weight: 600; color: #5B21B6;
    }
    /* Home navigation cards */
    .st-key-home_grid div.stButton > button {
        height: 8.5rem; border-radius: 14px; border: 1px solid #CBD5E1;
        background: white; color: #0F3D5C; font-size: 1.15rem; font-weight: 700;
        box-shadow: 0 1px 3px rgba(15, 61, 92, 0.08);
        transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s;
        white-space: pre-line;
    }
    .st-key-home_grid div.stButton > button:hover {
        border-color: #0E7490; color: #0E7490;
        box-shadow: 0 4px 12px rgba(14, 116, 144, 0.18);
        transform: translateY(-2px);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def badge(category: str) -> str:
    """HTML badge for a category in its configured color."""
    color = config.CATEGORY_COLORS.get(category, "#52525B")
    return f'<span class="badge" style="background:{color}">{category}</span>'


# --- Login gate --------------------------------------------------------------
# Rendered before anything else; labels are bilingual because the language
# switch lives in the (still hidden) sidebar.

if not st.session_state.get("authenticated", False):
    _, center, _ = st.columns([1, 1.2, 1])
    with center:
        st.markdown("## 📬 Inbox Copilot")
        st.markdown("**Anmeldung / Login**")
        if not auth.credentials_configured():
            st.error(
                "Zugangsdaten sind nicht konfiguriert / login credentials are "
                "not configured (APP_USERNAME, APP_PASSWORD_SALT, APP_PASSWORD_HASH)."
            )
        with st.form("login"):
            username = st.text_input("Benutzername / Username")
            password = st.text_input("Passwort / Password", type="password")
            submitted = st.form_submit_button("Anmelden / Sign in", type="primary")
        if submitted:
            if auth.verify(username, password):
                st.session_state.authenticated = True
                st.rerun()
            else:
                time.sleep(1)  # slow down brute-force attempts
                st.error("Ungueltige Anmeldedaten / Invalid credentials.")
        st.caption("Sandbox – nur synthetische Daten / synthetic data only")
    st.stop()


# --- Data loading ----------------------------------------------------------

@st.cache_data
def load_emails() -> list[dict]:
    """Load the synthetic labeled inbox."""
    with open(DATA_DIR / "synthetic_emails.json", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data
def load_demo_cache() -> dict[str, dict]:
    """Load pre-computed classifications for demo mode, keyed by email id."""
    path = DATA_DIR / "cached_results.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def demo_result(email_id: str) -> ClassificationResult | None:
    """Cached demo classification for one email, validated through pydantic."""
    raw = load_demo_cache().get(email_id)
    return ClassificationResult.model_validate(raw) if raw else None


@st.cache_data(ttl=30)
def llm_server_reachable() -> bool:
    """Probe the LLM server (cached briefly so reruns stay snappy)."""
    return llm.server_reachable()


# --- Session state ---------------------------------------------------------

if "live_cache" not in st.session_state:
    st.session_state.live_cache = {}  # email-hash -> ClassificationResult
if "batch_results" not in st.session_state:
    st.session_state.batch_results = {}  # email-id -> ClassificationResult
if "page" not in st.session_state:
    st.session_state.page = "home"


def goto(page: str) -> None:
    """Navigate to a page on the next rerun."""
    st.session_state.page = page
    st.rerun()


# --- Sidebar ---------------------------------------------------------------

with st.sidebar:
    st.markdown("## 📬 Inbox Copilot")

    lang_choice = st.selectbox("Sprache / Language", list(i18n.LANGUAGES.keys()))
    lang = i18n.LANGUAGES[lang_choice]

    def t(key: str, **kwargs) -> str:
        """Translate a UI string into the selected language."""
        return i18n.translate(key, lang, **kwargs)

    st.markdown(
        f'<span class="sandbox-badge">{t("sandbox_badge")}</span>',
        unsafe_allow_html=True,
    )
    st.divider()

    threshold = st.slider(
        t("threshold_label"),
        min_value=0.5, max_value=0.95,
        value=config.DEFAULT_CONFIDENCE_THRESHOLD, step=0.05,
        help=t("threshold_help"),
    )

    if llm_server_reachable():
        demo_mode = st.toggle(
            t("demo_toggle"),
            value=False,
            help=t("demo_toggle_help"),
        )
    else:
        demo_mode = True
        st.warning(t("no_llm_warning", url=config.LLM_BASE_URL), icon="ℹ️")

    st.divider()
    if st.button(t("logout"), width="stretch"):
        st.session_state.authenticated = False
        st.rerun()


# --- Helpers ---------------------------------------------------------------

def get_provider_or_none() -> llm.LLMProvider | None:
    """Provider instance for live mode; None in demo mode."""
    return None if demo_mode else llm.get_provider()


def back_button() -> None:
    """Navigation back to the home card grid."""
    if st.button(t("back")):
        goto("home")


def render_result(email_text: str, result: ClassificationResult) -> None:
    """Render classification outcome: badge, confidence, routing, draft."""
    decision: RoutingDecision = apply_threshold(result, threshold)

    col_cat, col_conf = st.columns([1, 2])
    with col_cat:
        st.markdown(t("r_category"))
        st.markdown(badge(result.category), unsafe_allow_html=True)
        st.caption(t("r_language", code=result.language))
    with col_conf:
        st.markdown(t("r_confidence", conf=f"{result.confidence:.0%}"))
        st.progress(min(max(result.confidence, 0.0), 1.0))

    if decision.auto_routed:
        st.markdown(
            f'<div class="queue-box">{t("r_routed", queue=decision.queue)}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="manual-box">'
            f'{t("r_manual", queue=config.MANUAL_REVIEW_QUEUE, conf=f"{result.confidence:.0%}", threshold=f"{threshold:.0%}")}'
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown(t("r_reasoning", text=result.reasoning))

    st.markdown("---")
    st.markdown(t("r_draft_header"))
    if decision.draft:
        st.text_area(
            t("r_draft_label"),
            value=decision.draft, height=220, key=f"draft_{hash(email_text)}",
        )
        st.button(
            t("r_send_button"),
            disabled=True, key=f"send_{hash(email_text)}",
        )
    elif result.category in config.DRAFT_ALLOWED_CATEGORIES and not decision.auto_routed:
        st.info(t("r_no_draft_threshold"))
    else:
        st.info(t("r_no_draft_category", category=result.category))


def collect_predictions() -> dict[str, ClassificationResult]:
    """Predictions for the eval page: batch results if available, else demo cache."""
    if st.session_state.batch_results:
        return st.session_state.batch_results
    return {
        eid: ClassificationResult.model_validate(raw)
        for eid, raw in load_demo_cache().items()
    }


emails = load_emails()
email_by_id = {e["id"]: e for e in emails}

# --- Home: navigation cards --------------------------------------------------

if st.session_state.page == "home":
    st.title("Inbox Copilot")
    st.markdown(t("app_intro"))
    st.markdown("")

    cards = [
        ("classify", "✉️", t("tab_classify"), t("card_classify_desc")),
        ("inbox", "📥", t("tab_inbox"), t("card_inbox_desc")),
        ("eval", "📊", t("tab_eval"), t("card_eval_desc")),
        ("capabilities", "🧭", t("tab_capabilities"), t("card_capabilities_desc")),
    ]
    with st.container(key="home_grid"):
        for row in (cards[:2], cards[2:]):
            col_a, col_b = st.columns(2, gap="large")
            for col, (page, icon, title, desc) in zip((col_a, col_b), row):
                with col:
                    if st.button(f"{icon}  {title}\n{desc}", key=f"card_{page}",
                                 width="stretch"):
                        goto(page)

# --- Page: single classification ---------------------------------------------

elif st.session_state.page == "classify":
    back_button()
    st.subheader(t("t1_header"))

    source = st.radio(
        "Quelle / Source",
        [t("t1_source_sample"), t("t1_source_custom")],
        horizontal=True, label_visibility="collapsed",
    )

    if source == t("t1_source_sample"):
        options = {f'{e["id"]} · {e["subject"]}': e["id"] for e in emails}
        choice = st.selectbox(t("t1_select_label"), list(options.keys()))
        selected = email_by_id[options[choice]]
        subject, body = selected["subject"], selected["body"]
        email_id: str | None = selected["id"]
        st.caption(
            t("t1_sender_caption",
              sender=f'{selected["sender_name"]} <{selected["sender_email"]}>')
        )
    else:
        subject = st.text_input(t("t1_subject"), placeholder=t("t1_subject_ph"))
        body = st.text_area(t("t1_body"), height=180, placeholder=t("t1_body_ph"))
        email_id = None

    if st.button(t("t1_button"), type="primary", disabled=not (subject or body)):
        provider = get_provider_or_none()
        full_text = f"Betreff: {subject}\n\n{body}"
        # Regex always; with a live provider an additional LLM pass masks
        # names/addresses (best effort).
        with st.spinner(t("spinner_classifying")):
            masked = mask_email(subject, body, provider)

        col_orig, col_masked = st.columns(2)
        with col_orig:
            st.markdown(t("t1_original"))
            st.text_area("Original", value=full_text, height=220, disabled=True,
                         label_visibility="collapsed")
        with col_masked:
            st.markdown(t("t1_masked"))
            st.text_area("Masked", value=masked, height=220, disabled=True,
                         label_visibility="collapsed")
            st.caption(t("pii_method_llm") if provider else t("pii_method_regex"))

        result: ClassificationResult | None = None
        if demo_mode:
            if email_id:
                result = demo_result(email_id)
            if result is None:
                st.info(t("t1_demo_only_info"))
        elif provider:
            try:
                with st.spinner(t("spinner_classifying")):
                    result = classify_email(
                        subject, body, provider,
                        cache=st.session_state.live_cache, masked=masked,
                    )
            except llm.LLMError:
                st.error(t("api_error_msg"))

        if result:
            st.markdown("---")
            render_result(full_text, result)

    # --- Draft with AI -------------------------------------------------------
    st.divider()
    st.subheader(f'✍️ {t("ai_draft_header")}')
    st.caption(t("ai_draft_caption"))
    topic = st.text_input(t("ai_topic"), placeholder=t("ai_topic_ph"))
    context = st.text_area(t("ai_context"), height=100, placeholder=t("ai_context_ph"))

    if st.button(t("ai_draft_button"), disabled=not topic):
        if demo_mode:
            st.info(t("ai_draft_demo_info"))
        else:
            try:
                with st.spinner(t("spinner_drafting")):
                    draft = generate_ai_draft(topic, context, lang, llm.get_provider())
                st.text_area(t("r_draft_label"), value=draft, height=220,
                             key="ai_draft_output")
                st.button(t("r_send_button"), disabled=True, key="ai_draft_send")
            except llm.LLMError:
                st.error(t("api_error_msg"))

# --- Page: batch inbox ---------------------------------------------------------

elif st.session_state.page == "inbox":
    back_button()
    st.subheader(t("t2_header"))
    if demo_mode:
        st.caption(t("t2_caption_demo", n=len(emails)))
    else:
        st.caption(t("t2_caption_live", n=len(emails)))

    if st.button(t("t2_button"), type="primary"):
        progress = st.progress(0.0, text=t("t2_progress"))
        results: dict[str, ClassificationResult] = {}
        provider = get_provider_or_none()
        aborted = False

        for i, email in enumerate(emails):
            progress.progress((i + 1) / len(emails), text=f'{email["id"]} · {email["subject"]}')
            if demo_mode:
                res = demo_result(email["id"])
            else:
                # Batch stays regex-only for throughput; the LLM PII pass is
                # applied on the interactive classify page.
                masked = mask_email(email["subject"], email["body"])
                from classifier import email_hash  # local import avoids top-level clutter
                cached = email_hash(masked) in st.session_state.live_cache
                try:
                    res = classify_email(
                        email["subject"], email["body"], provider,
                        cache=st.session_state.live_cache, masked=masked,
                    )
                except llm.LLMError:
                    st.error(t("api_error_msg") + t("partial_note"))
                    aborted = True
                    break
                if not cached:
                    time.sleep(config.RATE_LIMIT_DELAY_SECONDS)
            if res:
                results[email["id"]] = res

        progress.empty()
        st.session_state.batch_results = results
        if not aborted:
            st.success(t("t2_success", n=len(results)))

    if st.session_state.batch_results:
        results = st.session_state.batch_results
        rows = []
        for email in emails:
            res = results.get(email["id"])
            if not res:
                continue
            decision = apply_threshold(res, threshold)
            rows.append({
                "ID": email["id"],
                t("t2_col_subject"): email["subject"],
                t("t2_col_true"): email["true_category"],
                t("t2_col_pred"): decision.effective_category,
                t("t2_col_conf"): round(res.confidence, 2),
                t("t2_col_routing"): decision.queue,
                t("t2_col_draft"): t("t2_yes") if decision.draft else t("t2_no"),
            })
        df = pd.DataFrame(rows)

        total = len(df)
        auto = int((df[t("t2_col_pred")] != "Unklassifiziert").sum())
        c1, c2, c3 = st.columns(3)
        c1.metric(t("t2_metric_total"), total)
        c2.metric(t("t2_metric_auto"), f"{auto / total:.0%}" if total else "–")
        c3.metric(t("t2_metric_manual"), f"{(total - auto) / total:.0%}" if total else "–")

        def highlight_mismatch(row: pd.Series) -> list[str]:
            """Red background where prediction (post-threshold) misses ground truth."""
            wrong = (
                row[t("t2_col_pred")] != row[t("t2_col_true")]
                and row[t("t2_col_pred")] != "Unklassifiziert"
            )
            unclassified = row[t("t2_col_pred")] == "Unklassifiziert"
            if wrong:
                return ["background-color: #FEE2E2"] * len(row)
            if unclassified:
                return ["background-color: #F5F3FF"] * len(row)
            return [""] * len(row)

        st.dataframe(
            df.style.apply(highlight_mismatch, axis=1),
            width="stretch", height=560, hide_index=True,
        )
        st.caption(t("t2_legend"))

# --- Page: evaluation ----------------------------------------------------------

elif st.session_state.page == "eval":
    back_button()
    st.subheader(t("t3_header"))

    predictions = collect_predictions()
    if not predictions:
        st.info(t("t3_no_results"))
    else:
        source_note = (
            t("t3_source_batch")
            if st.session_state.batch_results else t("t3_source_cache")
        )
        st.caption(t("t3_caption", source=source_note, threshold=f"{threshold:.0%}"))

        y_true, y_pred = [], []
        for email in emails:
            res = predictions.get(email["id"])
            if not res:
                continue
            y_true.append(email["true_category"])
            y_pred.append(apply_threshold(res, threshold).effective_category)

        classified = [(tr, p) for tr, p in zip(y_true, y_pred) if p != "Unklassifiziert"]
        acc_all = evaluation.accuracy(y_true, y_pred)
        acc_routed = evaluation.accuracy(
            [tr for tr, _ in classified], [p for _, p in classified]
        )
        coverage = len(classified) / len(y_true) if y_true else 0.0

        c1, c2, c3 = st.columns(3)
        c1.metric(t("t3_acc_all"), f"{acc_all:.0%}", help=t("t3_acc_all_help"))
        c2.metric(t("t3_acc_routed"), f"{acc_routed:.0%}", help=t("t3_acc_routed_help"))
        c3.metric(t("t3_coverage"), f"{coverage:.0%}")

        st.markdown(t("t3_prf_header"))
        metrics_df = evaluation.per_category_metrics(y_true, y_pred, config.CATEGORIES)
        metrics_df.index.name = t("metrics_index")
        metrics_df = metrics_df.rename(columns={"Anzahl (wahr)": t("metrics_support")})
        st.dataframe(metrics_df, width="stretch")

        st.markdown(t("t3_cm_header"))
        cm = evaluation.confusion_matrix(y_true, y_pred, config.CATEGORIES)
        cm.index.name = t("cm_index")
        cm.columns.name = t("cm_columns")

        def heat(value: int) -> str:
            """Petrol-scale background, no matplotlib needed."""
            if cm.values.max() == 0:
                return ""
            alpha = value / cm.values.max()
            return f"background-color: rgba(14, 116, 144, {0.08 + 0.72 * alpha:.2f}); " \
                   + ("color: white;" if alpha > 0.55 else "")

        st.dataframe(cm.style.map(heat), width="stretch")
        st.caption(t("t3_cm_caption"))

        st.markdown(t("t3_explain_header"))
        st.markdown(t("t3_explanation"))

# --- Page: capabilities & limitations -------------------------------------------

elif st.session_state.page == "capabilities":
    back_button()
    st.subheader(t("t4_header"))
    st.markdown(t("t4_body"))
