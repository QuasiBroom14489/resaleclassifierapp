"""Title tokenizer for keyword matching."""

from __future__ import annotations

import re
import unicodedata

STOPWORDS = frozenset(
    """
    a an and are as at be but by for from has have in is it its of on or the this to with
    new nwt nwot euc vguc guc bnwt brand authentic genuine size sz free ship shipping
    fast price firm obo listing reserved hold sale only no not great good excellent
    condition used worn like cute super very all one
    """.split()
)

_SPLIT = re.compile(r"[^a-z0-9]+")


def tokenize(text: str, stop: frozenset[str] = STOPWORDS) -> list[str]:
    """Lowercase, fold accents, strip Mercari's [rm] redaction, split on non-alphanumerics.

    Single letters are dropped, but digits are kept ("iphone 7" must not match an iPhone 6).
    Returns unique tokens in first-seen order.
    """
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    text = text.lower().replace("[rm]", " ")
    seen: dict[str, None] = {}
    for tok in _SPLIT.split(text):
        if not tok or tok in stop:
            continue
        if len(tok) == 1 and not tok.isdigit():
            continue
        seen.setdefault(tok, None)
    return list(seen)


def dropped_tokens(text: str, stop: frozenset[str] = STOPWORDS) -> list[tuple[str, str]]:
    """For the X-ray: which raw words were dropped, and why."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii").lower()
    out = []
    if "[rm]" in text:
        out.append(("[rm]", "redacted"))
    for tok in _SPLIT.split(text.replace("[rm]", " ")):
        if not tok:
            continue
        if tok in stop:
            out.append((tok, "stopword"))
        elif len(tok) == 1 and not tok.isdigit():
            out.append((tok, "single letter"))
    return out
