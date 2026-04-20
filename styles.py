"""CRT Retro theme -- CSS injection for Streamlit."""

import streamlit as st


def inject_styles() -> None:
    """Inject the full CRT Retro stylesheet into the Streamlit app."""
    st.markdown(_CSS, unsafe_allow_html=True)


_CSS = """<style>
/* 1. Google Fonts */
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600;700&family=Share+Tech+Mono&family=VT323&display=swap');

/* 2. Custom Properties */
:root {
    --bg-black: #040a0e;
    --crt-blue: #00ccff;
    --crt-glow: #00eeff;
    --btn-blue: #1a5c8a;
    --btn-blue-hi: #2890d0;
    --btn-blue-lo: #0c3450;
    --amber: #ffaa00;
    --font-title: 'Chakra Petch', sans-serif;
    --font-body: 'Share Tech Mono', monospace;
}

/* 3. Global Background */
.stApp,
[data-testid="stAppViewContainer"] {
    background-color: var(--bg-black) !important;
    color: var(--crt-blue);
}
.block-container,
[data-testid="stAppViewBlockContainer"] {
    max-width: 960px;
    margin: 0 auto;
    padding-top: 2rem;
    position: relative;
    z-index: 1;
}

/* 4. Hide Streamlit Chrome + Sidebar */
#MainMenu,
footer,
[data-testid="stHeader"],
[data-testid="stDecoration"] {
    display: none !important;
    visibility: hidden !important;
}
[data-testid="stSidebar"],
.stSidebar {
    display: none !important;
}

/* 5. Typography */
h1, h2, h3, h4, h5, h6 {
    font-family: var(--font-title);
    color: var(--crt-blue);
    letter-spacing: 0.04em;
}
body, p, span, div, label, li {
    font-family: var(--font-body);
    color: var(--crt-blue);
}

/* 6. Keyframe Animations */
@keyframes starDriftSlow {
    from { transform: translateY(0); }
    to { transform: translateY(-1200px); }
}
@keyframes starDriftMedium {
    from { transform: translateY(0); }
    to { transform: translateY(-1600px); }
}
@keyframes starDriftFast {
    from { transform: translateY(0); }
    to { transform: translateY(-2000px); }
}
@keyframes glowPulse {
    0%, 100% {
        text-shadow:
            0 0 10px rgba(0, 204, 255, 0.4),
            0 0 20px rgba(0, 204, 255, 0.2);
    }
    50% {
        text-shadow:
            0 0 20px rgba(0, 204, 255, 0.8),
            0 0 40px rgba(0, 204, 255, 0.4),
            0 0 60px rgba(0, 204, 255, 0.2);
    }
}
@keyframes crtFlicker {
    from { opacity: 0.95; }
    to { opacity: 0.98; }
}
@keyframes cardEntrance {
    from {
        opacity: 0;
        transform: translateY(10px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

/* 7. ASCII Noise Layers */
.stars-slow,
.stars-medium,
.stars-fast {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 200%;
    pointer-events: none;
    z-index: 0;
    overflow: hidden;
    font-family: 'Share Tech Mono', monospace;
    word-break: break-all;
    white-space: pre-wrap;
    will-change: transform;
    user-select: none;
}
.stars-slow {
    font-size: 11px;
    line-height: 2.4;
    letter-spacing: 0.5em;
    color: rgba(0, 204, 255, 0.04);
    animation: starDriftSlow 120s linear infinite;
}
.stars-medium {
    font-size: 13px;
    line-height: 2.0;
    letter-spacing: 0.6em;
    color: rgba(0, 204, 255, 0.07);
    animation: starDriftMedium 70s linear infinite;
}
.stars-fast {
    font-size: 12px;
    line-height: 2.2;
    letter-spacing: 0.4em;
    color: rgba(255, 170, 0, 0.05);
    animation: starDriftFast 40s linear infinite;
}

/* 8. CRT Scanline Overlay */
.crt-overlay {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 9999;
    background: repeating-linear-gradient(
        0deg,
        transparent,
        transparent 2px,
        rgba(0, 204, 255, 0.06) 2px,
        rgba(0, 204, 255, 0.06) 3px
    );
    animation: crtFlicker 0.15s infinite alternate;
}

/* 9. Title */
.retro-title {
    font-family: var(--font-title) !important;
    font-weight: 700;
    font-size: 3rem;
    text-align: center;
    color: var(--crt-blue) !important;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin-bottom: 0.5rem;
    animation: glowPulse 3s ease-in-out infinite;
}

/* 9b. Hide Streamlit heading anchor icons */
[data-testid="stHeaderActionElements"],
.stMarkdown h1 a,
h1 a.header-anchor,
[data-testid="StyledLinkIconContainer"] {
    display: none !important;
}

/* 10. Text Inputs */
[data-testid="stTextInput"] input,
.stTextInput input {
    background-color: rgba(4, 10, 14, 0.9) !important;
    color: var(--crt-blue) !important;
    border: 1px solid var(--crt-blue) !important;
    border-radius: 0;
    font-family: var(--font-body);
}
[data-testid="stTextInput"] input:focus,
.stTextInput input:focus {
    box-shadow: 0 0 10px rgba(0, 204, 255, 0.3) !important;
    border-color: var(--crt-glow) !important;
}
[data-testid="stTextInput"] label,
.stTextInput label {
    color: var(--crt-blue) !important;
    font-family: var(--font-body);
}

/* 11. Transparent Barrel Buttons -- ASCII 3D */
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-secondary"] *,
.stButton > button,
.stButton > button * {
    font-family: 'Chakra Petch', sans-serif !important;
    font-weight: 600 !important;
}
[data-testid="stBaseButton-secondary"],
.stButton > button {
    width: 100% !important;
    background: transparent !important;
    border: 1.5px solid var(--crt-blue) !important;
    border-radius: 50% !important;
    box-shadow:
        3px 3px 0 rgba(0, 204, 255, 0.25) !important;
    color: var(--crt-blue) !important;
    font-size: 1.25rem !important;
    text-transform: uppercase !important;
    letter-spacing: 5px !important;
    padding: 20px 48px !important;
    min-height: 64px;
    transform: translate(0, 0);
    transition: all 0.12s ease !important;
    margin-bottom: 16px;
}
[data-testid="stBaseButton-secondary"]:hover,
.stButton > button:hover {
    background: transparent !important;
    border-color: var(--crt-glow) !important;
    color: var(--crt-glow) !important;
    text-shadow: 0 0 8px var(--crt-glow), 0 0 20px rgba(0, 204, 255, 0.2);
    box-shadow:
        3px 3px 0 rgba(0, 238, 255, 0.35),
        0 0 12px rgba(0, 204, 255, 0.1) !important;
}
[data-testid="stBaseButton-secondary"]:active,
.stButton > button:active {
    transform: translate(2px, 2px) !important;
    box-shadow:
        1px 1px 0 rgba(0, 204, 255, 0.15) !important;
}

/* 12. Result Cards */
.result-card {
    background: rgba(0, 20, 40, 0.7);
    border: 1px solid rgba(0, 204, 255, 0.2);
    border-radius: 0;
    padding: 16px;
    margin-bottom: 16px;
    animation: cardEntrance 0.4s ease-out both;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.result-card:hover {
    border-color: var(--crt-blue);
    box-shadow: 0 0 15px rgba(0, 204, 255, 0.15);
}
.result-card-content {
    display: flex;
    gap: 16px;
}
.result-card-poster img {
    width: 120px;
    min-height: 170px;
    object-fit: cover;
    border-radius: 0;
    border: 1px solid rgba(0, 204, 255, 0.2);
    image-rendering: pixelated;
}
.result-card-text {
    flex: 1;
    min-width: 0;
}
.result-card-title {
    font-family: var(--font-title);
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--amber);
    margin-bottom: 6px;
    letter-spacing: 0.02em;
}
.result-card-meta {
    font-family: var(--font-body);
    font-size: 0.85rem;
    color: var(--crt-blue);
    margin-bottom: 8px;
    opacity: 0.8;
}
.result-card-plot {
    font-family: var(--font-body);
    font-size: 0.82rem;
    color: rgba(0, 204, 255, 0.7);
    line-height: 1.5;
    margin-bottom: 10px;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
}
.result-card-scores {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
}

/* 13. Component Classes (crt- prefix) */
.crt-section-header {
    font-family: var(--font-title);
    font-size: 1rem;
    font-weight: 700;
    color: var(--crt-blue);
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 16px 0 8px 0;
}
.crt-section-subtitle {
    font-family: var(--font-body);
    font-size: 0.85rem;
    color: rgba(0, 204, 255, 0.6);
    text-transform: none;
    letter-spacing: normal;
    margin-top: 4px;
}

.crt-alert {
    font-family: var(--font-body);
    font-size: 0.85rem;
    padding: 10px 14px;
    border-radius: 0;
    margin: 8px 0;
    border-left: 3px solid;
}
.crt-alert-info {
    background-color: rgba(0, 204, 255, 0.06);
    border-left-color: var(--crt-blue);
    color: var(--crt-blue);
}
.crt-alert-success {
    background-color: rgba(0, 255, 100, 0.06);
    border-left-color: #00ff66;
    color: #00ff66;
}
.crt-alert-warning {
    background-color: rgba(255, 170, 0, 0.06);
    border-left-color: var(--amber);
    color: var(--amber);
}
.crt-alert-error {
    background-color: rgba(255, 50, 50, 0.06);
    border-left-color: #ff3232;
    color: #ff3232;
}
.crt-alert-prefix {
    color: rgba(0, 204, 255, 0.5);
    margin-right: 8px;
}

.crt-divider {
    border: none;
    border-top: 1px solid rgba(0, 204, 255, 0.15);
    margin: 16px 0;
}

.crt-score-badge {
    display: inline-block;
    background-color: rgba(0, 20, 40, 0.8);
    border: 1px solid rgba(0, 204, 255, 0.3);
    color: var(--crt-blue);
    font-family: var(--font-body);
    font-size: 0.75rem;
    font-weight: 400;
    padding: 3px 8px;
    border-radius: 0;
    letter-spacing: 0.04em;
}

.crt-kpi {
    background-color: rgba(0, 20, 40, 0.5);
    border: 1px solid rgba(0, 204, 255, 0.2);
    border-radius: 2px;
    padding: 12px 16px;
    margin: 8px 0;
}
.crt-kpi-value {
    font-family: var(--font-title);
    font-size: 1.4rem;
    font-weight: 700;
    color: var(--crt-glow);
}
.crt-kpi-label {
    font-family: var(--font-body);
    font-size: 0.8rem;
    color: rgba(0, 204, 255, 0.6);
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-top: 4px;
}
.crt-kpi-delta {
    font-family: var(--font-body);
    font-size: 0.85rem;
    color: rgba(0, 204, 255, 0.5);
    margin-top: 4px;
}

/* 14. Captions */
[data-testid="stCaptionContainer"],
.stCaption {
    color: rgba(0, 204, 255, 0.5);
    font-family: var(--font-body);
    font-size: 0.85rem;
}

/* 15. Spinner Override */
.stSpinner > div {
    color: var(--crt-blue);
    font-family: var(--font-body);
}

/* 16. Form */
[data-testid="stForm"],
.stForm {
    background-color: rgba(4, 10, 14, 0.6);
    border: 1px solid rgba(0, 204, 255, 0.15);
    border-radius: 2px;
    padding: 16px;
}

/* 17. JSON / Code Blocks */
[data-testid="stJson"],
.stJson,
pre, code {
    background-color: rgba(0, 20, 40, 0.5);
    color: var(--crt-blue);
    font-family: var(--font-body);
    border-radius: 2px;
}

/* 18. Responsive */
@media (max-width: 768px) {
    .block-container,
    [data-testid="stAppViewBlockContainer"] {
        max-width: 100%;
        padding: 1rem;
    }
    .retro-title {
        font-size: 1.8rem;
    }
    .result-card {
        padding: 12px;
    }
    .result-card-poster img {
        width: 80px;
        min-height: 120px;
    }
    .result-card-title {
        font-size: 0.95rem;
    }
    .result-card-plot {
        font-size: 0.78rem;
    }
    .crt-score-badge {
        font-size: 0.7rem;
        padding: 2px 6px;
    }
}
</style>"""
