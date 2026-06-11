"""Phishing Email & URL Classifier — Gradio Web App."""
import os
import sys
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import gradio as gr
import plotly.graph_objects as go

from models.email_classifier import EmailClassifier
from models.url_classifier import URLClassifier
from utils.url_features import extract_urls_from_email

# ── Sample data ───────────────────────────────────────────────────────────────
SAMPLE_PHISHING_EMAIL = """Dear Customer,

We have detected UNUSUAL ACTIVITY on your PayPal account. Your account has been TEMPORARILY SUSPENDED for security reasons.

To restore access, you must verify your identity IMMEDIATELY:

http://192.168.45.12/verify.php?token=abc123def456

IMPORTANT: If you do not verify within 24 HOURS, your account will be permanently deleted.

This is your FINAL NOTICE.

PayPal Security Team"""

SAMPLE_LEGIT_EMAIL = """Hi Sarah,

Thank you for your recent order! We're pleased to let you know that order #ORD-847291 has shipped.

Order Summary:
- Item: Wireless Headphones
- Tracking: 1Z847291000
- Estimated Delivery: January 15, 2024

Questions? Contact support@amazon.com

Best regards,
The Amazon Team"""

SAMPLE_PHISHING_URL = "http://192.168.1.1/login.php?token=abc123def456"
SAMPLE_LEGIT_URL    = "https://docs.python.org/3/tutorial/index.html"

# ── Model loading ─────────────────────────────────────────────────────────────
email_clf = EmailClassifier()
url_clf   = URLClassifier()

EMAIL_READY = False
URL_READY   = False

if EmailClassifier.is_available():
    try:
        email_clf.load(); EMAIL_READY = True
    except Exception as e:
        print(f"[ERROR] Email model: {e}")

if URLClassifier.is_available():
    try:
        url_clf.load(); URL_READY = True
    except Exception as e:
        print(f"[ERROR] URL model: {e}")

# ── Design tokens ─────────────────────────────────────────────────────────────
RED    = "#ef4444"
GREEN  = "#22c55e"
ORANGE = "#f59e0b"
BLUE   = "#3b82f6"
DARK   = "#1e293b"
MUTED  = "#64748b"
BG     = "#f8fafc"
CARD   = "#ffffff"
BORDER = "#e2e8f0"

# ── CSS ───────────────────────────────────────────────────────────────────────
CSS = """
/* ─── Container ──────────────────────────────────────── */
.gradio-container {
    max-width: 1140px !important;
    margin: 0 auto !important;
    padding: 16px 12px !important;
    background: #f8fafc !important;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
}
footer { display: none !important; }

/* ─── Tab bar — multiple selectors for Gradio 6 ─────── */
/* Background of the whole tab strip */
.tabs,
div[class*="tabs"],
.tab-nav,
div[class*="tab-nav"] {
    background: #ffffff !important;
    border-bottom: 1px solid #e2e8f0 !important;
}

/* Every button inside any tab navigation */
.tab-nav button,
div[class*="tab-nav"] button,
.tabs button,
[role="tablist"] button,
[role="tab"] {
    color: #374151 !important;
    background: transparent !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    padding: 10px 20px !important;
    border: none !important;
    border-bottom: 3px solid transparent !important;
    transition: color .15s, border-color .15s !important;
    opacity: 1 !important;
}

/* Selected / active tab */
.tab-nav button.selected,
div[class*="tab-nav"] button.selected,
.tabs button.selected,
[role="tab"][aria-selected="true"],
[role="tab"].selected,
button[aria-selected="true"] {
    color: #2563eb !important;
    border-bottom-color: #2563eb !important;
    background: transparent !important;
    opacity: 1 !important;
}

/* Hover on unselected tabs */
.tab-nav button:not(.selected):hover,
[role="tab"]:not([aria-selected="true"]):hover {
    color: #1e293b !important;
    border-bottom-color: #cbd5e1 !important;
}

/* ─── Action buttons ─────────────────────────────────── */
button.primary,
.gr-button-primary {
    background: #2563eb !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    transition: background .15s !important;
}
button.primary:hover,
.gr-button-primary:hover { background: #1d4ed8 !important; }

button.secondary,
.gr-button-secondary {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 8px !important;
    color: #374151 !important;
    font-weight: 500 !important;
    transition: background .15s !important;
}
button.secondary:hover,
.gr-button-secondary:hover { background: #f8fafc !important; }

/* ─── Textbox ────────────────────────────────────────── */
textarea, input[type=text] {
    border-radius: 8px !important;
    border: 1px solid #e2e8f0 !important;
    font-size: 13px !important;
    background: #ffffff !important;
    color: #1e293b !important;
}
textarea:focus, input[type=text]:focus {
    border-color: #2563eb !important;
    box-shadow: 0 0 0 3px rgba(37,99,235,.1) !important;
    outline: none !important;
}

/* ─── Plot panels ────────────────────────────────────── */
.gr-plot, .plot-container {
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
}
"""

# ── HTML helpers ──────────────────────────────────────────────────────────────
def _card(content: str, padding: str = "20px") -> str:
    return (f'<div style="background:{CARD};border:1px solid {BORDER};'
            f'border-radius:12px;padding:{padding};height:100%;">{content}</div>')


def _section_head(icon: str, title: str, desc: str = "") -> str:
    desc_html = f'<p style="margin:4px 0 0;color:{MUTED};font-size:13px;">{desc}</p>' if desc else ""
    return (f'<div style="margin-bottom:16px;">'
            f'<h3 style="margin:0;font-size:15px;font-weight:700;color:{DARK};">'
            f'{icon} {title}</h3>{desc_html}</div>')


def _placeholder() -> str:
    return (
        f'<div style="display:flex;flex-direction:column;align-items:center;'
        f'justify-content:center;min-height:280px;text-align:center;gap:8px;'
        f'background:#f1f5f9;border:2px dashed #cbd5e1;border-radius:12px;padding:32px 24px;">'
        f'<div style="font-size:2.8rem;filter:grayscale(30%);">🛡️</div>'
        f'<p style="margin:4px 0 0;font-size:14px;font-weight:600;color:#475569;">'
        f'Results will appear here</p>'
        f'<p style="margin:0;font-size:12px;color:#64748b;">'
        f'Use the sample buttons or paste your own input</p>'
        f'</div>'
    )


def _verdict_card(prediction: str, confidence: float, advice: str,
                  advice_class: str) -> str:
    if prediction == "phishing":
        bg = f"linear-gradient(135deg,{RED},{RED}cc)"
        icon, label = "⚠", "PHISHING DETECTED"
    else:
        bg = f"linear-gradient(135deg,{GREEN},{GREEN}cc)"
        icon, label = "✓", "LOOKS SAFE"

    advice_colors = {
        "danger": (RED,   "#fef2f2"),
        "warn":   (ORANGE,"#fffbeb"),
        "safe":   (GREEN, "#f0fdf4"),
    }
    border_c, bg_c = advice_colors.get(advice_class, (BLUE, "#eff6ff"))

    return (
        f'<div style="background:{bg};color:#fff;padding:14px 20px;border-radius:10px;'
        f'font-size:19px;font-weight:800;text-align:center;letter-spacing:1px;">'
        f'{icon} {label}</div>'
        f'<p style="text-align:center;color:{MUTED};font-size:13px;margin:6px 0 12px;">'
        f'Confidence: <strong style="color:{DARK};">{confidence:.1%}</strong></p>'
        f'<div style="border-left:4px solid {border_c};background:{bg_c};'
        f'padding:9px 14px;border-radius:6px;font-size:13px;font-weight:600;'
        f'color:{DARK};">{advice}</div>'
    )


def _divider() -> str:
    return f'<hr style="border:none;border-top:1px solid {BORDER};margin:16px 0;">'


def _not_ready_html() -> str:
    return (
        f'<div style="background:#fef9c3;border:1px solid #fde047;border-radius:10px;'
        f'padding:16px 20px;color:#713f12;font-size:13px;">'
        f'⚠ Models not trained. Run <code>python3 train.py</code> in the project folder, '
        f'then restart the app.</div>'
    )


def _empty_plot() -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        height=200,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis_visible=False,
        yaxis_visible=False,
        margin=dict(l=0, r=0, t=0, b=0),
    )
    return fig


# ── Chart helpers ─────────────────────────────────────────────────────────────
def _gauge(probability: float, label: str = "Phishing Risk") -> go.Figure:
    color = RED if probability > 0.5 else GREEN
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=round(probability * 100, 1),
        number={"suffix": "%", "font": {"size": 32, "color": color, "family": "inherit"}},
        title={"text": label, "font": {"size": 13, "color": MUTED}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": BORDER},
            "bar":  {"color": color, "thickness": 0.26},
            "bgcolor": "white",
            "borderwidth": 0,
            "steps": [
                {"range": [0,  35], "color": "#dcfce7"},
                {"range": [35, 65], "color": "#fef9c3"},
                {"range": [65, 100],"color": "#fee2e2"},
            ],
            "threshold": {"line": {"color": DARK, "width": 2},
                          "thickness": 0.75, "value": 50},
        },
    ))
    fig.update_layout(
        height=220,
        margin=dict(l=16, r=16, t=44, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _tokens_chart(tokens: list) -> go.Figure:
    if not tokens:
        return _empty_plot()
    words  = [t["word"]  for t in tokens[:8]]
    scores = [t["score"] for t in tokens[:8]]
    fig = go.Figure(go.Bar(
        x=scores, y=words, orientation="h",
        marker_color=[RED if s > 0 else GREEN for s in scores],
        marker_line_width=0,
    ))
    fig.update_layout(
        title=dict(text="Top signal words", font=dict(size=13, color=MUTED)),
        height=220,
        margin=dict(l=8, r=32, t=36, b=8),
        xaxis=dict(title="", showgrid=False, zeroline=False),
        yaxis=dict(autorange="reversed", tickfont=dict(size=11)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _url_chart(features: dict, importances: dict) -> go.Figure:
    top  = list(importances.keys())[:10]
    vals = [features.get(f, 0) for f in top]
    imps = [importances[f]     for f in top]
    fig  = go.Figure()
    fig.add_trace(go.Bar(
        name="Value", x=top, y=vals,
        marker_color=BLUE, opacity=0.75, marker_line_width=0, yaxis="y",
    ))
    fig.add_trace(go.Scatter(
        name="Importance", x=top, y=imps,
        mode="lines+markers",
        marker=dict(color=RED, size=7),
        line=dict(color=RED, width=2),
        yaxis="y2",
    ))
    fig.update_layout(
        title=dict(text="URL feature analysis", font=dict(size=13, color=MUTED)),
        height=240,
        margin=dict(l=8, r=56, t=36, b=64),
        xaxis=dict(tickangle=-30, tickfont=dict(size=10), showgrid=False),
        yaxis=dict(title="Value", showgrid=False),
        yaxis2=dict(title="Importance", overlaying="y", side="right", showgrid=False),
        legend=dict(orientation="h", x=0, y=-0.3, font=dict(size=11)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


# ── Text helpers ──────────────────────────────────────────────────────────────
def _highlight(text: str) -> str:
    patterns = [
        (r"\b(urgent|immediately|suspended|verify|confirm|click here|act now|expires|"
         r"warning|alert|limited time|will be deleted|will be closed|unauthorized|"
         r"compromised|validate|reactivate|final notice|within \d+ hours?)\b",
         RED),
        (r"https?://\S+|www\.\S+",   ORANGE),
        (r"\$\d[\d,]*(?:\.\d{2})?",  "#8b5cf6"),
    ]
    esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for pattern, color in patterns:
        esc = re.sub(
            pattern,
            lambda m, c=color: (
                f'<mark style="background:{c};color:#fff;padding:1px 5px;'
                f'border-radius:3px;font-weight:700;">{m.group()}</mark>'
            ),
            esc, flags=re.IGNORECASE,
        )
    return esc.replace("\n", "<br>")


def _url_indicators_table(features: dict) -> str:
    rows = [
        ("HTTPS",               "✅ Yes"  if features["has_https"]             else "❌ No"),
        ("IP address in URL",   "🚨 Yes"  if features["has_ip"]                else "✅ No"),
        ("@ symbol",            "🚨 Yes"  if features["has_at_symbol"]         else "✅ No"),
        ("Brand impersonation", "🚨 Yes"  if features["brand_impersonation"]   else "✅ No"),
        ("Suspicious TLD",      "🚨 Yes"  if features["suspicious_tld"]        else "✅ No"),
        ("Suspicious keywords", str(features["suspicious_keyword_count"])),
        ("Subdomains",          str(features["num_subdomains"])),
        ("URL length",          str(features["url_length"]) + " chars"),
    ]
    trs = "".join(
        f'<tr><td style="padding:7px 12px;border-bottom:1px solid {BORDER};'
        f'font-weight:600;color:{MUTED};font-size:13px;width:52%;">{name}</td>'
        f'<td style="padding:7px 12px;border-bottom:1px solid {BORDER};'
        f'font-size:13px;color:{DARK};">{val}</td></tr>'
        for name, val in rows
    )
    return (f'<table style="width:100%;border-collapse:collapse;">'
            f'<thead><tr>'
            f'<th style="padding:8px 12px;background:{BG};border-bottom:2px solid {BORDER};'
            f'font-size:12px;color:{MUTED};text-align:left;font-weight:700;letter-spacing:.5px;">INDICATOR</th>'
            f'<th style="padding:8px 12px;background:{BG};border-bottom:2px solid {BORDER};'
            f'font-size:12px;color:{MUTED};text-align:left;font-weight:700;letter-spacing:.5px;">VALUE</th>'
            f'</tr></thead><tbody>{trs}</tbody></table>')


# ── Analysis functions ────────────────────────────────────────────────────────
def analyze_email(text: str):
    empty = (_empty_plot(), _empty_plot())
    if not EMAIL_READY:
        return _not_ready_html(), *empty
    if not text.strip():
        return _placeholder(), *empty

    r   = email_clf.predict(text)
    pct = r["phishing_probability"] * 100

    if pct > 65:
        advice, ac = "🚨 High risk — do not click any links or reply.", "danger"
    elif pct > 40:
        advice, ac = "⚠️ Moderate risk — treat with caution.", "warn"
    else:
        advice, ac = "✅ Low risk — appears legitimate.", "safe"

    verdict_section = _verdict_card(r["prediction"], r["confidence"], advice, ac)
    gauge  = _gauge(r["phishing_probability"], "Phishing Risk")
    tokens = _tokens_chart(r.get("top_phishing_tokens", []))
    highlighted = (
        _divider()
        + f'<p style="font-size:12px;font-weight:700;color:{MUTED};'
        f'letter-spacing:.5px;margin:0 0 8px;">HIGHLIGHTED SIGNALS</p>'
        + f'<div style="background:{BG};border:1px solid {BORDER};border-radius:8px;'
        f'padding:14px 16px;font-family:monospace;font-size:12.5px;line-height:1.9;'
        f'max-height:240px;overflow-y:auto;">{_highlight(text)}</div>'
    )
    return verdict_section + highlighted, gauge, tokens


def analyze_url(url: str):
    empty = (_empty_plot(), _empty_plot())
    if not URL_READY:
        return _not_ready_html(), *empty
    if not url.strip():
        return _placeholder(), *empty

    r        = url_clf.predict(url.strip())
    features = r["features"]
    pct      = r["phishing_probability"] * 100

    if pct > 65:
        advice, ac = "🚨 High risk — do not visit this URL.", "danger"
    elif pct > 40:
        advice, ac = "⚠️ Moderate risk — proceed with caution.", "warn"
    else:
        advice, ac = "✅ Low risk — URL appears safe.", "safe"

    verdict_section = (
        _verdict_card(r["prediction"], r["confidence"], advice, ac)
        + _divider()
        + f'<p style="font-size:12px;font-weight:700;color:{MUTED};'
        f'letter-spacing:.5px;margin:0 0 8px;">URL INDICATORS</p>'
        + _url_indicators_table(features)
    )
    gauge    = _gauge(r["phishing_probability"], "Phishing Risk")
    feat_fig = _url_chart(features, r["feature_importances"])
    return verdict_section, gauge, feat_fig


def full_scan(text: str):
    if not (EMAIL_READY and URL_READY):
        return _not_ready_html(), _empty_plot()
    if not text.strip():
        return _placeholder(), _empty_plot()

    email_r  = email_clf.predict(text)
    urls     = extract_urls_from_email(text)
    url_rs   = [(u, url_clf.predict(u)) for u in urls]
    scores   = [email_r["phishing_probability"]] + [r["phishing_probability"] for _, r in url_rs]
    overall  = max(scores)

    if overall > 0.65:
        bg_grad = f"linear-gradient(135deg,{RED},{RED}cc)"
        banner  = "⚠ HIGH RISK — Do not interact with this email"
        bar_c   = RED
    elif overall > 0.4:
        bg_grad = f"linear-gradient(135deg,{ORANGE},{ORANGE}cc)"
        banner  = "⚠ MODERATE RISK — Treat with caution"
        bar_c   = ORANGE
    else:
        bg_grad = f"linear-gradient(135deg,{GREEN},{GREEN}cc)"
        banner  = "✓ LOW RISK — Appears legitimate"
        bar_c   = GREEN

    icon_e = "🚨" if email_r["prediction"] == "phishing" else "✅"

    summary = (
        f'<div style="background:{bg_grad};color:#fff;padding:14px 20px;border-radius:10px;'
        f'font-size:18px;font-weight:800;text-align:center;letter-spacing:1px;">{banner}</div>'
        f'<div style="margin-top:14px;padding:10px 14px;background:{BG};border-radius:8px;'
        f'border:1px solid {BORDER};font-size:13px;">'
        f'<b>Email body:</b> {icon_e} '
        f'<span style="font-weight:700;">{email_r["prediction"].upper()}</span> — '
        f'{email_r["phishing_probability"]*100:.0f}% phishing risk '
        f'<span style="color:{MUTED};">(conf. {email_r["confidence"]:.0%})</span></div>'
    )

    if url_rs:
        items = ""
        for url, res in url_rs:
            ic   = "🚨" if res["prediction"] == "phishing" else "✅"
            short = url[:68] + ("…" if len(url) > 68 else "")
            pct_c = RED if res["prediction"] == "phishing" else GREEN
            items += (
                f'<div style="padding:8px 12px;border-bottom:1px solid {BORDER};">'
                f'<div style="font-family:monospace;font-size:11.5px;color:{DARK};'
                f'word-break:break-all;">{ic} {short}</div>'
                f'<div style="margin-top:3px;font-size:12px;">'
                f'<span style="font-weight:700;color:{pct_c};">{res["prediction"].upper()}</span>'
                f' &nbsp;·&nbsp; Risk: <b>{res["phishing_probability"]*100:.0f}%</b>'
                f' &nbsp;·&nbsp; Conf: {res["confidence"]:.0%}</div></div>'
            )
        summary += (
            _divider()
            + f'<p style="font-size:12px;font-weight:700;color:{MUTED};'
            f'letter-spacing:.5px;margin:0 0 8px;">URLS FOUND ({len(url_rs)})</p>'
            + f'<div style="border:1px solid {BORDER};border-radius:8px;overflow:hidden;">'
            + items + "</div>"
        )
    else:
        summary += f'<p style="color:{MUTED};font-size:13px;margin-top:12px;">No URLs found in email body.</p>'

    gauge = _gauge(overall, "Overall Risk")
    return summary, gauge


# ── Header HTML ───────────────────────────────────────────────────────────────
STATUS_DOT = (
    f'<span style="color:{GREEN if EMAIL_READY else RED};">●</span> Email model'
    f' &nbsp;|&nbsp; '
    f'<span style="color:{GREEN if URL_READY else RED};">●</span> URL model'
)

HEADER_HTML = f"""
<div style="background:linear-gradient(135deg,{DARK} 0%,#334155 100%);
            border-radius:14px;padding:28px 24px 22px;text-align:center;margin-bottom:4px;">
  <div style="font-size:2.4rem;margin-bottom:6px;">🛡️</div>
  <h1 style="margin:0;color:#fff;font-size:1.7rem;font-weight:800;letter-spacing:-0.5px;">
    Phishing Email &amp; URL Classifier</h1>
  <p style="margin:6px 0 14px;color:#94a3b8;font-size:14px;">
    Machine-learning detection of phishing attacks — email body &amp; URL analysis</p>
  <div style="display:inline-block;background:rgba(255,255,255,.1);
              border-radius:20px;padding:5px 18px;font-size:13px;color:#e2e8f0;">
    {STATUS_DOT}
  </div>
</div>
"""

WARN_HTML = (
    f'<div style="background:#fef9c3;border:1px solid #fde047;border-radius:10px;'
    f'padding:12px 18px;color:#713f12;font-size:13px;margin-bottom:4px;">'
    f'⚠ Models not found. Run <code>python3 train.py</code> in the project folder, '
    f'then restart the app.</div>'
) if not (EMAIL_READY and URL_READY) else ""


# ── Input panel HTML ──────────────────────────────────────────────────────────
def _input_panel(icon: str, title: str, desc: str) -> str:
    return (
        f'<div style="margin-bottom:12px;">'
        f'<h3 style="margin:0 0 4px;font-size:14px;font-weight:700;color:{DARK};">'
        f'{icon} {title}</h3>'
        f'<p style="margin:0;color:{MUTED};font-size:12.5px;">{desc}</p>'
        f'</div>'
    )


# ── Build interface ───────────────────────────────────────────────────────────
with gr.Blocks(title="Phishing Detector") as demo:

    gr.HTML(HEADER_HTML)
    if WARN_HTML:
        gr.HTML(WARN_HTML)

    with gr.Tabs():

        # ── Tab 1: Email Analyzer ─────────────────────────────────────────────
        with gr.TabItem("📧  Email Analyzer"):
            with gr.Row(equal_height=True):

                # Left: input
                with gr.Column(scale=1, min_width=320):
                    gr.HTML(_input_panel(
                        "📝", "Email Body",
                        "Paste the email text below and click Analyze."
                    ))
                    email_input = gr.Textbox(
                        lines=14, show_label=False,
                        placeholder="Paste email subject + body here…",
                    )
                    with gr.Row():
                        e_phish_btn = gr.Button("📧 Phishing sample", variant="secondary", size="sm")
                        e_legit_btn = gr.Button("✉️ Legit sample",    variant="secondary", size="sm")
                    e_analyze_btn = gr.Button("🔍  Analyze Email", variant="primary", size="lg")

                # Right: results
                with gr.Column(scale=1, min_width=320):
                    gr.HTML(_input_panel(
                        "📊", "Analysis Results",
                        "Verdict, confidence score, and highlighted signals."
                    ))
                    e_result_html = gr.HTML(value=_placeholder())
                    with gr.Row():
                        e_gauge  = gr.Plot(value=None, show_label=False, min_width=160)
                        e_tokens = gr.Plot(value=None, show_label=False, min_width=160)

            # wire buttons
            e_phish_btn.click(lambda: SAMPLE_PHISHING_EMAIL, outputs=email_input)
            e_legit_btn.click(lambda: SAMPLE_LEGIT_EMAIL,    outputs=email_input)
            e_analyze_btn.click(
                analyze_email, inputs=email_input,
                outputs=[e_result_html, e_gauge, e_tokens],
            )

        # ── Tab 2: URL Analyzer ───────────────────────────────────────────────
        with gr.TabItem("🌐  URL Analyzer"):
            with gr.Row(equal_height=True):

                # Left: input
                with gr.Column(scale=1, min_width=320):
                    gr.HTML(_input_panel(
                        "🔗", "URL Input",
                        "Enter any URL to check whether it's phishing or legitimate."
                    ))
                    url_input = gr.Textbox(
                        lines=2, show_label=False,
                        placeholder="https://example.com/path?param=value",
                    )
                    with gr.Row():
                        u_phish_btn = gr.Button("🎣 Phishing URL", variant="secondary", size="sm")
                        u_safe_btn  = gr.Button("🌐 Safe URL",     variant="secondary", size="sm")
                    u_analyze_btn = gr.Button("🔍  Analyze URL", variant="primary", size="lg")

                # Right: results
                with gr.Column(scale=1, min_width=320):
                    gr.HTML(_input_panel(
                        "📊", "Analysis Results",
                        "Verdict, risk indicators, and feature importance."
                    ))
                    u_result_html = gr.HTML(value=_placeholder())
                    with gr.Row():
                        u_gauge = gr.Plot(value=None, show_label=False, min_width=160)
                        u_chart = gr.Plot(value=None, show_label=False, min_width=160)

            # wire buttons
            u_phish_btn.click(lambda: SAMPLE_PHISHING_URL, outputs=url_input)
            u_safe_btn.click( lambda: SAMPLE_LEGIT_URL,    outputs=url_input)
            u_analyze_btn.click(
                analyze_url, inputs=url_input,
                outputs=[u_result_html, u_gauge, u_chart],
            )

        # ── Tab 3: Full Email Scan ─────────────────────────────────────────────
        with gr.TabItem("🔎  Full Scan"):
            with gr.Row(equal_height=True):

                # Left: input
                with gr.Column(scale=1, min_width=320):
                    gr.HTML(_input_panel(
                        "📋", "Full Email",
                        "Classifies the email body AND every URL found inside it."
                    ))
                    scan_input = gr.Textbox(
                        lines=14, show_label=False,
                        placeholder="Paste the complete email here…",
                    )
                    with gr.Row():
                        s_phish_btn = gr.Button("📧 Phishing sample", variant="secondary", size="sm")
                        s_legit_btn = gr.Button("✉️ Legit sample",    variant="secondary", size="sm")
                    s_scan_btn = gr.Button("🔍  Run Full Scan", variant="primary", size="lg")

                # Right: results
                with gr.Column(scale=1, min_width=320):
                    gr.HTML(_input_panel(
                        "📊", "Scan Results",
                        "Overall risk assessment + individual URL breakdown."
                    ))
                    s_result_html = gr.HTML(value=_placeholder())
                    s_gauge = gr.Plot(value=None, show_label=False)

            # wire buttons
            s_phish_btn.click(lambda: SAMPLE_PHISHING_EMAIL, outputs=scan_input)
            s_legit_btn.click(lambda: SAMPLE_LEGIT_EMAIL,    outputs=scan_input)
            s_scan_btn.click(
                full_scan, inputs=scan_input,
                outputs=[s_result_html, s_gauge],
            )

# ── Launch ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        css=CSS,
        theme=gr.themes.Base(),
    )
