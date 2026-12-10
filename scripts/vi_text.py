#!/usr/bin/env python3
"""Chuẩn hóa văn bản tiếng Việt trước khi đưa vào TTS: số, tiền, %, đơn vị → chữ.

    "Một bát 35.000đ, lãi 3,5tr/tháng, 135–220k/kg, 30%"
 →  "Một bát ba mươi lăm nghìn đồng, lãi ba phẩy năm triệu một tháng, một trăm ba mươi lăm đến hai trăm hai mươi nghìn một ki lô gam, ba mươi phần trăm"

Phụ đề vẫn hiện số (dễ đọc); chỉ giọng đọc dùng bản chữ.
"""
import re

DIG = "không một hai ba bốn năm sáu bảy tám chín".split()


def _under_1000(n, full):
    """n < 1000. full=True: nhóm không đứng đầu → đọc đủ 'không trăm linh …'."""
    h, t, u = n // 100, (n // 10) % 10, n % 10
    out = []
    if h or full:
        out += [DIG[h], "trăm"]
    if t == 0:
        if u and (h or full):
            out += ["linh", DIG[u]]
        elif u:
            out.append(DIG[u])
    elif t == 1:
        out.append("mười")
        if u == 5: out.append("lăm")
        elif u: out.append(DIG[u])
    else:
        out += [DIG[t], "mươi"]
        if u == 1: out.append("mốt")
        elif u == 4: out.append("tư")
        elif u == 5: out.append("lăm")
        elif u: out.append(DIG[u])
    return out


def int_words(n):
    if n == 0: return "không"
    if n < 0: return "âm " + int_words(-n)
    units = ["", "nghìn", "triệu", "tỷ", "nghìn tỷ", "triệu tỷ"]
    groups = []
    while n:
        groups.append(n % 1000); n //= 1000
    out = []
    top = len(groups) - 1
    for i in range(top, -1, -1):
        g = groups[i]
        if g == 0:
            continue
        out += _under_1000(g, full=(i != top))
        if units[i]: out.append(units[i])
    return " ".join(out)


def num_words(s):
    """'35.000' → 35000; '3,5' → ba phẩy năm; '1.200.000,75'."""
    s = s.strip()
    if "," in s:
        a, b = s.split(",", 1)
        a = int(a.replace(".", "") or 0)
        return int_words(a) + " phẩy " + (int_words(int(b)) if not b.startswith("0") else " ".join(DIG[int(c)] for c in b))
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        return int_words(int(s.replace(".", "")))
    if "." in s:                       # 3.5 kiểu Anh
        a, b = s.split(".", 1)
        return int_words(int(a)) + " phẩy " + " ".join(DIG[int(c)] for c in b)
    return int_words(int(s))


NUM = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[,\.]\d+)?"
SUF = {  # hậu tố dính liền sau số
    "k": "nghìn", "K": "nghìn", "nghìn": "nghìn", "ngàn": "nghìn",
    "tr": "triệu", "triệu": "triệu", "tỷ": "tỷ", "tỉ": "tỷ",
    "đ": "đồng", "đồng": "đồng", "vnđ": "đồng", "VNĐ": "đồng", "VND": "đồng",
    "%": "phần trăm", "m2": "mét vuông", "m²": "mét vuông", "m": "mét", "km": "ki lô mét",
    "kg": "ki lô gam", "g": "gam", "h": "giờ", "ml": "mi li lít", "l": "lít",
}
SUF_RE = "|".join(sorted(map(re.escape, SUF), key=len, reverse=True))


def normalize(text):
    t = text
    t = re.sub(r"\[[^\]]*\]", " ", t)
    # 10h30 → 10 giờ 30
    t = re.sub(r"\b(\d{1,2})h(\d{2})\b", r"\1 giờ \2", t)
    # khoảng: 135–220k  /  10 - 15 triệu
    t = re.sub(rf"({NUM})\s*(?:–|—|-|~)\s*(?=\d)", r"\1 đến ", t)
    # số + hậu tố (có thể ghép 2 hậu tố: 3,5trđ, 35kđ)
    def rep(m):
        n, s1, s2 = m.group(1), m.group(2) or "", m.group(3) or ""
        w = num_words(n)
        if s1: w += " " + SUF[s1]
        if s2: w += " " + SUF[s2]
        return w
    t = re.sub(rf"(?<![\w.,])({NUM})\s?({SUF_RE})?(?:\s?(đ|đồng))?(?![\wÀ-ỹ])", rep, t)
    t = re.sub(r"(?<=[\wÀ-ỹ])\s*/\s*(?=[\wÀ-ỹ])", " một ", t)   # 35k/bát → … một bát
    for k, v in (("kg", "ki lô gam"), ("km", "ki lô mét"), ("m2", "mét vuông"), ("m²", "mét vuông"), ("VNĐ", "đồng"), ("vnđ", "đồng")):
        t = re.sub(rf"(?<![\wÀ-ỹ]){re.escape(k)}(?![\wÀ-ỹ])", v, t)
    t = t.replace("&", " và ").replace("+", " cộng ").replace("x2", " gấp đôi")
    t = re.sub(r"\s*\n+\s*", " ", t)
    return re.sub(r"\s{2,}", " ", t).strip()


if __name__ == "__main__":
    import sys
    tests = ["Một bát cháo lòng giá 35.000đ.", "Lòng non 135–220k/kg, tim 95-135k", "lãi 3,5tr/tháng, khoảng 30%",
             "mặt bằng 25m2 giá 12 triệu", "Bán từ 5h30 đến 10h", "1.005 bát, 2.021 năm, 115 khách, 1.200.000đ", "21 24 25 105 1000000000"]
    for s in (sys.argv[1:] or tests):
        print(s, "→", normalize(s))
