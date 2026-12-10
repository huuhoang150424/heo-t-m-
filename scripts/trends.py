#!/usr/bin/env python3
"""Tìm chủ đề hot: gom xu hướng tìm kiếm Google (VN) + tin RSS của các báo lớn, chấm điểm, ghi bảng ứng viên.

    python3 trends.py [<thư mục ra>] [--days 3] [--top 25] [--feeds extra.txt] [--geo VN]

Ghi <thư mục ra>/trends_<ngày>.md (bảng để đọc) + trends_<ngày>.json (dữ liệu thô).
Chỉ đọc RSS công khai (tiêu đề, link, ngày). Không tải ảnh, không lấy nội dung bài.
Threads / Facebook / TikTok không có RSS công khai: tra bằng WebSearch (xem references/trend-scouting.md).

Điểm mỗi cụm chủ đề = số nguồn khác nhau cùng đưa tin (độ lan) + lượt tìm Google Trends + tín hiệu "chuyện tiền"
(giá, tăng, giảm, triệu, lãi, lỗ, sốt, xếp hàng, đóng cửa...) — hợp với kênh phân tích con số đời sống.
"""
import argparse, datetime as dt, email.utils, html, json, os, re, sys, urllib.request
from collections import defaultdict

FEEDS = [
    ("Google Trends", "https://trends.google.com/trending/rss?geo={geo}"),
    ("VnExpress", "https://vnexpress.net/rss/tin-noi-bat.rss"),
    ("VnExpress", "https://vnexpress.net/rss/kinh-doanh.rss"),
    ("VnExpress", "https://vnexpress.net/rss/doi-song.rss"),
    ("VnExpress", "https://vnexpress.net/rss/so-hoa.rss"),
    ("Tuổi Trẻ", "https://tuoitre.vn/rss/tin-moi-nhat.rss"),
    ("Tuổi Trẻ", "https://tuoitre.vn/rss/kinh-doanh.rss"),
    ("Tuổi Trẻ", "https://tuoitre.vn/rss/nhip-song-tre.rss"),
    ("Thanh Niên", "https://thanhnien.vn/rss/kinh-te.rss"),
    ("Thanh Niên", "https://thanhnien.vn/rss/home.rss"),
    ("Dân trí", "https://dantri.com.vn/rss/kinh-doanh.rss"),
    ("Dân trí", "https://dantri.com.vn/rss/home.rss"),
]

# tín hiệu "chuyện tiền / hiện tượng đời sống" (trọng số)
MONEY = {"giá": 2, "tăng": 1, "giảm": 1, "triệu": 1, "tỷ": 1, "nghìn": 1, "đồng": 1, "lãi": 2, "lỗ": 2,
         "doanh thu": 3, "lợi nhuận": 3, "chi phí": 2, "lương": 2, "thu nhập": 2, "thuê": 2, "mặt bằng": 2,
         "sốt": 3, "xếp hàng": 3, "cháy hàng": 3, "đắt": 2, "rẻ": 2, "đổ xô": 3, "đóng cửa": 3, "phá sản": 3,
         "mở quán": 3, "kinh doanh": 2, "buôn bán": 2, "khởi nghiệp": 2, "trend": 3, "viral": 3, "hot": 2,
         "giới trẻ": 2, "săn": 2, "hốt bạc": 3, "bán chạy": 3, "khan hàng": 3, "tiểu thương": 2, "chủ quán": 3,
         "vàng": 1, "xăng": 1, "điện": 1, "học phí": 2, "nhà trọ": 2, "giá nhà": 2, "tiền": 1}
# chủ đề không nên làm (tai nạn, án mạng, chính trị, thể thao trực tiếp...)
AVOID = ["tử vong", "thiệt mạng", "tai nạn", "án mạng", "giết", "khởi tố", "bắt giữ", "xâm hại", "tự tử",
         "đâm", "cháy nhà", "bầu cử", "đại hội", "tổng bí thư", "chủ tịch nước", "xổ số", "kết quả xổ số",
         "trực tiếp", "tỷ số", "lịch thi đấu", "bóng đá", "highlight", "thủ tướng", "bộ chính trị", "bí thư",
         "quốc hội", "bộ trưởng", "/bong-da", "/the-thao", "/thoi-su", "/chinh-tri", "/phap-luat", "/the-gioi/quan-su"]
STOP = set("""và của là có cho với các những một được này đã trong khi đến từ người tại không sẽ ra về theo
lên vào như nhiều hơn để bị thì mà nào gì sao vì bao còn rất cũng đang ở cùng năm ngày tháng mới nay
sau trước nhất lại đi làm thế nên chỉ hay đó ai họ ông bà anh chị em tôi việt nam vn""".split())
# từ quá chung, không dùng để gom cụm hay đặt nhãn
GENERIC = set("""triệu đồng tỷ tỉ usd nghìn tiếp tục đặc biệt lần đầu tiên tuần qua hôm nay nguy cơ đề xuất tp hcm
hà nội tphcm quốc tế thế giới xem nhanh 20h video clip ảnh chính thức nhanh mạnh lớn nhỏ cao thấp hơn
tăng giảm giá mức người dân doanh nghiệp cần phải có thể nhiều""".split())


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (trend-scout RSS reader)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def clean(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def parse_date(s):
    try:
        d = email.utils.parsedate_to_datetime(s)
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def tag(block, name):
    m = re.search(r"<" + name + r"(?:\s[^>]*)?>(.*?)</" + name + ">", block, re.S)
    if not m: return ""
    v = m.group(1).strip()
    c = re.match(r"<!\[CDATA\[(.*?)\]\]>$", v, re.S)
    return c.group(1) if c else v


def read_feed(src, url):
    """Đọc RSS bằng regex (không cần thư viện XML — Python hệ thống có thể thiếu expat)."""
    raw = fetch(url).decode("utf-8", "replace")
    out = []
    for blk in re.findall(r"<item\b[^>]*>(.*?)</item>", raw, re.S):
        news_blks = re.findall(r"<ht:news_item>(.*?)</ht:news_item>", blk, re.S)
        head = re.sub(r"<ht:news_item>.*?</ht:news_item>", "", blk, flags=re.S)
        title = clean(tag(head, "title"))
        if not title: continue
        e = {"source": src, "title": title, "link": clean(tag(head, "link")),
             "date": parse_date(tag(head, "pubDate")), "traffic": 0, "news": []}
        tr = tag(head, "ht:approx_traffic")
        if tr: e["traffic"] = int(re.sub(r"\D", "", tr) or 0)
        for n in news_blks:
            e["news"].append({"title": clean(tag(n, "ht:news_item_title")), "url": clean(tag(n, "ht:news_item_url")),
                              "source": clean(tag(n, "ht:news_item_source"))})
        out.append(e)
    return out


def words(t):
    return [w for w in re.findall(r"[0-9a-zà-ỹđ]+", t.lower()) if w not in STOP and len(w) > 1]


def grams(t):
    w = words(t)
    return {" ".join(w[i:i + 2]) for i in range(len(w) - 1)} | {" ".join(w[i:i + 3]) for i in range(len(w) - 2)}


def money_score(t):
    t = t.lower()
    return sum(v for k, v in MONEY.items() if re.search(r"(?<![a-zà-ỹđ])" + re.escape(k) + r"(?![a-zà-ỹđ])", t))


def avoid(t):
    t = t.lower()
    return any(k in t for k in AVOID)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=".")
    ap.add_argument("--days", type=float, default=3)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--geo", default="VN")
    ap.add_argument("--feeds", help="file thêm nguồn RSS, mỗi dòng: Tên|url")
    a = ap.parse_args()
    feeds = [(n, u.format(geo=a.geo)) for n, u in FEEDS]
    if a.feeds:
        for ln in open(a.feeds, encoding="utf-8"):
            if "|" in ln: n, u = ln.strip().split("|", 1); feeds.append((n.strip(), u.strip()))
    now = dt.datetime.now(dt.timezone.utc); cutoff = now - dt.timedelta(days=a.days)
    items, failed = [], []
    for n, u in feeds:
        try:
            items += read_feed(n, u)
        except Exception as ex:
            failed.append(f"{n} {u}: {ex}")
    items = [e for e in items if not e["date"] or e["date"] >= cutoff]
    trends = [e for e in items if e["source"] == "Google Trends"]
    news = [e for e in items if e["source"] != "Google Trends"]
    # bỏ trùng tiêu đề
    seen, uniq = set(), []
    for e in news:
        k = e["title"].lower()
        if k not in seen: seen.add(k); uniq.append(e)
    news = uniq

    # cụm = các tiêu đề cùng kể một chuyện (chung ≥ 3 từ khoá, hoặc chung cụm 3 chữ); nhãn = cụm từ chung nhiều nhất
    kws = [set(words(e["title"])) - GENERIC for e in news]
    tri = [{g for g in grams(e["title"]) if g.count(" ") == 2} for e in news]
    parent = list(range(len(news)))
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for i in range(len(news)):
        for j in range(i + 1, len(news)):
            if len(kws[i] & kws[j]) >= 3 or (tri[i] & tri[j] and len(kws[i] & kws[j]) >= 2):
                parent[find(i)] = find(j)
    groups = defaultdict(set)
    for i in range(len(news)): groups[find(i)].add(i)
    clusters = []
    # 1) mỗi xu hướng Google là một cụm, kéo theo tin báo khớp
    for t in trends:
        kw = set(words(t["title"])) - GENERIC
        hits = {i for i in range(len(news)) if kw and len(kw & kws[i]) >= max(1, len(kw) - 1)}
        arts = [{"title": n["title"], "link": n["url"], "source": n["source"]} for n in t["news"]] + \
               [{"title": news[i]["title"], "link": news[i]["link"], "source": news[i]["source"]} for i in hits]
        clusters.append({"topic": t["title"], "traffic": t["traffic"], "members": hits, "articles": arts, "google": True})
    # 2) cụm tin báo (≥ 2 bài), hoặc tin đơn lẻ có tín hiệu tiền mạnh
    used = set().union(*[c["members"] for c in clusters]) if clusters else set()
    for ids in groups.values():
        ids = ids - used
        if not ids or (len(ids) < 2 and money_score(news[next(iter(ids))]["title"]) < 5): continue
        cnt = defaultdict(int)
        for i in ids:
            for g in grams(news[i]["title"]):
                if not set(g.split()) & GENERIC: cnt[g] += 1
        best = max(cnt.items(), key=lambda kv: (kv[1], len(kv[0])), default=(None, 0))
        topic = best[0] if best[1] >= 2 else news[min(ids)]["title"]
        clusters.append({"topic": topic, "traffic": 0, "members": ids, "google": False,
                         "articles": [{"title": news[i]["title"], "link": news[i]["link"], "source": news[i]["source"]} for i in sorted(ids)]})
    rows = []
    for c in clusters:
        text = c["topic"] + " " + " ".join(x["title"] + " " + x["link"] for x in c["articles"])
        if avoid(text): continue
        text = c["topic"] + " " + " ".join(x["title"] for x in c["articles"])
        srcs = {x["source"] for x in c["articles"] if x["source"]}
        m = money_score(text) / max(1, len(c["articles"])) ** 0.5
        score = (4 if c.get("google") else 0) + 3 * len(srcs) + 2 * len(c["articles"]) ** 0.5 + min(c["traffic"], 200000) ** 0.5 / 40 + 1.5 * m
        rows.append({"topic": c["topic"], "score": round(score, 1), "sources": sorted(srcs),
                     "n_articles": len(c["articles"]), "traffic": c["traffic"], "money": round(m, 1),
                     "articles": c["articles"][:5]})
    rows.sort(key=lambda r: -r["score"]); rows = rows[:a.top]

    day = dt.date.today().isoformat()
    os.makedirs(a.out, exist_ok=True)
    jp = os.path.join(a.out, f"trends_{day}.json"); mp = os.path.join(a.out, f"trends_{day}.md")
    json.dump({"date": day, "days": a.days, "failed": failed, "topics": rows}, open(jp, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    L = [f"# Chủ đề hot {day} (tin {a.days:g} ngày gần nhất)", "",
         f"Nguồn: {len(feeds) - len(failed)}/{len(feeds)} RSS · {len(trends)} xu hướng Google · {len(news)} tin báo.",
         "Điểm = độ lan (số báo) + lượt tìm + tín hiệu chuyện tiền. Bước sau: chấm 5 tiêu chí trong references/trend-scouting.md.", "",
         "| # | Chủ đề | Điểm | Báo | Tìm kiếm | Tiền | Tin mẫu |", "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        ex = r["articles"][0] if r["articles"] else {"title": "", "link": ""}
        L.append(f"| {i} | {r['topic']} | {r['score']} | {len(r['sources'])} | {r['traffic'] or ''} | {r['money']} | "
                 f"[{ex['title'][:70]}]({ex['link']}) |")
    L += ["", "## Tin theo chủ đề"]
    for i, r in enumerate(rows, 1):
        L.append(f"\n**{i}. {r['topic']}** ({', '.join(r['sources'])})")
        L += [f"- [{x['title']}]({x['link']}) · {x['source']}" for x in r["articles"]]
    if failed: L += ["", "## Nguồn lỗi", *[f"- {f}" for f in failed]]
    open(mp, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"{len(rows)} chủ đề → {mp}")
    for i, r in enumerate(rows[:10], 1):
        print(f"{i:2}. [{r['score']:5}] {r['topic']}  ({len(r['sources'])} báo, tiền {r['money']})")
    if failed: print("Nguồn lỗi:", *failed, sep="\n  ")


if __name__ == "__main__":
    main()
