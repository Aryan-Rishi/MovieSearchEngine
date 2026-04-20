"""CRT Retro components -- reusable styled wrappers for Streamlit."""

import html

import streamlit as st


def render_kpi(label: str, value: str, delta: str | None = None) -> None:
    """Render a styled KPI metric."""
    delta_html = ""
    if delta is not None:
        delta_html = f'<div class="crt-kpi-delta">{html.escape(delta)}</div>'
    st.markdown(
        f'<div class="crt-kpi">'
        f'<div class="crt-kpi-value">{html.escape(value)}</div>'
        f'<div class="crt-kpi-label">{html.escape(label)}</div>'
        f'{delta_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str | None = None) -> None:
    """Render a styled section header."""
    subtitle_html = ""
    if subtitle is not None:
        subtitle_html = f'<div class="crt-section-subtitle">{html.escape(subtitle)}</div>'
    st.markdown(
        f'<div class="crt-section-header">'
        f'{html.escape(title)}'
        f'{subtitle_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


_ALERT_PREFIXES = {
    "info": "[i]",
    "success": "[+]",
    "warning": "[!]",
    "error": "[x]",
}


def render_alert(message: str, level: str = "info") -> None:
    """Render a styled alert box. Levels: info, success, warning, error."""
    prefix = _ALERT_PREFIXES.get(level, "[i]")
    st.markdown(
        f'<div class="crt-alert crt-alert-{html.escape(level)}">'
        f'<span class="crt-alert-prefix">{prefix}</span>'
        f'{html.escape(message)}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_divider() -> None:
    """Render a styled horizontal divider."""
    st.markdown('<hr class="crt-divider" />', unsafe_allow_html=True)


def render_score_badges(scores: dict[str, float]) -> None:
    """Render inline score badges."""
    badges = "".join(
        f'<span class="crt-score-badge">{html.escape(label)}: {value:.4f}</span>'
        for label, value in scores.items()
    )
    st.markdown(badges, unsafe_allow_html=True)


def render_result_card(
    title: str,
    year: int | None,
    rating: float | None,
    description: str,
    scores: dict[str, float],
    poster_url: str | None,
    index: int = 0,
) -> None:
    """Render a styled result card with poster, metadata, and scores."""
    delay = index * 0.1

    # Poster HTML
    if poster_url and "None" not in poster_url and poster_url.startswith("http"):
        poster_html = (
            f'<div class="result-card-poster">'
            f'<img src="{html.escape(poster_url)}" alt="{html.escape(title)}" '
            f'onerror="this.style.display=\'none\'" />'
            f'</div>'
        )
    else:
        poster_html = ""

    # Meta line (Year | Rating)
    meta_parts = []
    if year is not None:
        meta_parts.append(str(year))
    if rating is not None:
        meta_parts.append(f"Rating: {rating}")
    meta_html = " | ".join(meta_parts)

    # Score badges
    badges_html = "".join(
        f'<span class="crt-score-badge">{html.escape(label)}: {value:.4f}</span>'
        for label, value in scores.items()
    )

    st.markdown(
        f'<div class="result-card" style="animation-delay: {delay}s">'
        f'<div class="result-card-content">'
        f'{poster_html}'
        f'<div class="result-card-text">'
        f'<div class="result-card-title">{html.escape(title)}</div>'
        f'<div class="result-card-meta">{html.escape(meta_html)}</div>'
        f'<div class="result-card-plot">{html.escape(description)}</div>'
        f'<div class="result-card-scores">{badges_html}</div>'
        f'</div>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
