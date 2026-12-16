# -*- coding: utf-8 -*-
"""소재별 모음 페이지 생성 (2026-12-16 대표님 승인, 첫 페이지: 진공증착용 귀금속).

materials/precious-metals.html = 소재모음_틀_귀금속.html + 귀금속 기사 목록.
기사자동생성.generate_seo_files()가 끝에서 부르므로 매일 자동으로 갱신된다. AI 호출 없음.
- 소재타임스 기사: archive/*.json 에서 제목으로 고른다.
- 시그널코리아 기사: rss.xml(최신 30건)에서 골라 materials/signal.json 에 쌓는다. 못 읽으면 쌓아 둔 것만 쓴다.
랩소재 제품 표는 쇼핑몰 공개 뒤에 넣는다(시안: ~/My World/80_아이디어/소재모음_시안/귀금속.html).
"""
import glob
import html
import json
import os
import re
import urllib.request
from email.utils import parsedate_to_datetime

PAGE = "materials/precious-metals.html"
TEMPLATE = "소재모음_틀_귀금속.html"
SIGNAL_FILE = "materials/signal.json"
SIGNAL = "https://www.thesignalkorea.co.kr"
MAX_ITEMS = 7
# '희귀금속'은 귀금속이 아니고, '은·금'은 조사와 헷갈리므로 시장 낱말이 붙을 때만 인정한다.
MATCH = re.compile(
    r"백금|플래티넘|팔라듐|이리듐|루테늄|로듐|(?<!희)귀금속"
    r"|(?:^|[\s·,…])(?:금|은|금·은)\s?(?:값|가격|시세|시장|공급|수요|현물|선물|증착|타깃|타겟)")
# 제목에는 없지만 본문이 귀금속 이야기인 기사 (YYYY-MM-DD, 제목 일부)
PINNED = [("2026-07-18", "한민에코텍")]


def is_match(title: str) -> bool:
    return bool(MATCH.search(title or ""))


def own_items() -> list:
    out = []
    for path in glob.glob("archive/20??-??-??.json"):
        date = os.path.basename(path)[:10]
        try:
            with open(path, encoding="utf-8") as f:
                articles = json.load(f).get("articles", [])
        except (OSError, ValueError):
            continue
        for i, a in enumerate(articles):
            title = a.get("title", "")
            if is_match(title) or any(date == d and key in title for d, key in PINNED):
                out.append({"date": date, "title": title, "summary": a.get("summary", ""),
                            "url": f"../news/{date}-{i}.html", "site": "소재타임스"})
    return out


def signal_items() -> list:
    try:
        with open(SIGNAL_FILE, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = []
    known = {x["url"]: x for x in saved}
    try:
        with urllib.request.urlopen(f"{SIGNAL}/rss.xml", timeout=15) as r:
            xml = r.read().decode("utf-8")
        for item in re.findall(r"<item>(.*?)</item>", xml, re.S):
            def tag(name):
                m = re.search(rf"<{name}[^>]*>(.*?)</{name}>", item, re.S)
                return html.unescape(m.group(1)).strip() if m else ""
            url, title = tag("link"), tag("title")
            if is_match(title) and re.fullmatch(re.escape(SIGNAL) + r"/news/[\w-]+\.html", url):
                known[url] = {"date": parsedate_to_datetime(tag("pubDate")).strftime("%Y-%m-%d"),
                              "title": title, "summary": tag("description"), "url": url, "site": "시그널코리아 해설"}
    except Exception as e:  # 네트워크 문제로 기사 발행을 막지 않는다
        print(f"ℹ️ 시그널코리아 RSS 읽기 실패 — 쌓아 둔 목록 사용: {str(e)[:80]}")
    items = sorted(known.values(), key=lambda x: x["date"], reverse=True)
    with open(SIGNAL_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    return items


def build_news(items: list) -> str:
    e = html.escape
    tag = lambda x: f'<span class="tag">{e(x["site"])}<time datetime="{x["date"]}">{x["date"].replace("-", ".")}</time></span>'
    first, rest = items[0], items[1:]
    rows = "\n".join(f'<li><a href="{e(x["url"])}">{tag(x)}<h3>{e(x["title"])}</h3></a></li>' for x in rest)
    return (f'<div class="read">\n<a class="big" href="{e(first["url"])}">{tag(first)}<h3>{e(first["title"])}</h3>'
            f'<p>{e(first["summary"])}</p></a>\n<ul>{rows}</ul></div>')


def main() -> int:
    os.makedirs("materials", exist_ok=True)
    items = sorted(own_items() + signal_items(), key=lambda x: x["date"], reverse=True)[:MAX_ITEMS]
    with open(TEMPLATE, encoding="utf-8") as f:
        page = f.read()
    if page.count("<!--소식-->") != 1:
        raise ValueError("틀에 <!--소식--> 자리가 없습니다")
    page = page.replace("<!--소식-->", build_news(items) if items else "<p>관련 기사를 준비하고 있습니다.</p>")
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"🧱 소재별 모음 저장 — 귀금속 기사 {len(items)}건")
    return len(items)


if __name__ == "__main__":
    main()
