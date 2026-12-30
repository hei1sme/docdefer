"""Amounts in Vietnamese words, used to check the figures against the words on an invoice."""

DIGITS = "không một hai ba bốn năm sáu bảy tám chín".split()
UNITS = ["", " nghìn", " triệu", " tỷ"]


def _three(n: int, full: bool) -> str:
    h, t, u = n // 100, n // 10 % 10, n % 10
    out = []
    if h or full:
        out.append(f"{DIGITS[h]} trăm")
    if t == 0:
        if u and out:
            out.append("lẻ")
    elif t == 1:
        out.append("mười")
    else:
        out.append(f"{DIGITS[t]} mươi")
    if u:
        if u == 1 and t > 1:
            out.append("mốt")
        elif u == 5 and t > 0:
            out.append("lăm")
        else:
            out.append(DIGITS[u])
    return " ".join(out)


def to_words(n: int) -> str:
    """1250000 -> 'một triệu hai trăm năm mươi nghìn'. Works below 1,000 billion."""
    if not 0 <= n < 10**12:
        raise ValueError("amount out of range")
    if n == 0:
        return "không"
    groups = []
    while n:
        groups.append(n % 1000)
        n //= 1000
    parts = []
    for i in range(len(groups) - 1, -1, -1):
        if groups[i]:
            parts.append(_three(groups[i], full=i < len(groups) - 1) + UNITS[i])
    return " ".join(parts)
