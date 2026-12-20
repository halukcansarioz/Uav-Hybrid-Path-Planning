"""Birim test sayısının belgelerde otomatik güncellenmesi için ortak yardımcılar.

Eski sayıları elle yazılmış listelerle takip etmek yerine, metinde geçen test sayısı kalıplarından
eski sayılar bulunur ve güncel sayıyla değiştirilir. Yalnızca test bağlamındaki kalıplar eşleşir
(örn. "73/73 birim testi", "73 test içerir", "Ran 73 tests"); "30/30" gibi tohum sayıları etkilenmez.
"""
from __future__ import annotations

import re

# (kalıp, ek açıklama): her kalıp ilk grupta sayıyı yakalar.
_PATTERNS = (
    re.compile(r"\b(\d{2,3})/\1(?= birim| Birim| OK\b|`\))"),
    re.compile(r"\b(\d{2,3}) (?=birim test|test içerir|tests\b)"),
)


def stale_numbers(text: str, count: int) -> list[int]:
    """Güncel sayıdan farklı, test bağlamında geçen sayıları döndürür."""
    found: set[int] = set()
    for pattern in _PATTERNS:
        found.update(int(m.group(1)) for m in pattern.finditer(text))
    return sorted(n for n in found if n != count)


def token_pairs(text: str, count: int) -> list[tuple[str, str]]:
    """(eski, yeni) değiştirme çiftleri; mevcut find/replace altyapısıyla kullanılır."""
    ratio = f"{count}/{count}"
    pairs: list[tuple[str, str]] = []
    for n in stale_numbers(text, count):
        old_ratio = f"{n}/{n}"
        for suffix in (" birim", " Birim", " OK", "`)"):
            pairs.append((old_ratio + suffix, ratio + suffix))
        for suffix in (" birim test", " test içerir", " tests"):
            pairs.append((f"{n}{suffix}", f"{count}{suffix}"))
    return pairs


def update_text(text: str, count: int) -> str:
    for old, new in token_pairs(text, count):
        text = text.replace(old, new)
    return text
