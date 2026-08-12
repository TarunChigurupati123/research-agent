"""Heuristic source-credibility scoring.

This is intentionally transparent and rule-based rather than a black box. It
blends a TLD/domain-class prior with a small allow/deny list. Scores are a
*prior* on trust, not a verdict on any specific claim — corroboration across
independent sources (see validate node) does the heavier lifting.
"""
from __future__ import annotations

# Curated priors for well-known domains (0..1).
_DOMAIN_SCORES: dict[str, float] = {
    # Reference / standards
    "wikipedia.org": 0.72,
    "who.int": 0.9,
    "nih.gov": 0.92,
    "ncbi.nlm.nih.gov": 0.92,
    "nature.com": 0.9,
    "science.org": 0.9,
    "arxiv.org": 0.7,  # preprint: not peer-reviewed
    "ec.europa.eu": 0.85,
    # Reputable press
    "reuters.com": 0.85,
    "apnews.com": 0.85,
    "bbc.com": 0.82,
    "economist.com": 0.82,
    "ft.com": 0.82,
    "nytimes.com": 0.8,
    "wsj.com": 0.8,
    # Lower-trust / user-generated
    "medium.com": 0.4,
    "substack.com": 0.4,
    "reddit.com": 0.3,
    "quora.com": 0.3,
    "blogspot.com": 0.25,
    "wordpress.com": 0.25,
}

# Priors by TLD / suffix class.
_TLD_SCORES: list[tuple[str, float]] = [
    (".gov", 0.88),
    (".edu", 0.82),
    (".ac.uk", 0.82),
    (".int", 0.85),
    (".org", 0.6),
    (".com", 0.5),
    (".net", 0.45),
    (".io", 0.45),
]

_DEFAULT = 0.45


def score_domain(domain: str) -> float:
    """Return a credibility prior in [0, 1] for a bare domain (no scheme)."""
    if not domain:
        return _DEFAULT
    domain = domain.lower().removeprefix("www.")
    if domain in _DOMAIN_SCORES:
        return _DOMAIN_SCORES[domain]
    # Match on registrable suffix.
    for suffix, score in _TLD_SCORES:
        if domain.endswith(suffix):
            return score
    return _DEFAULT


def label(score: float) -> str:
    if score >= 0.8:
        return "high"
    if score >= 0.55:
        return "moderate"
    return "low"
