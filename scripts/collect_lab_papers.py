#!/usr/bin/env python3
"""클로버 연구실의 최근 논문을 OpenAlex(공개 논문 정보)에서 모아 data/lab-research/<연구실 번호>.json 으로 저장한다.

  data/clover-labs/openalex-authors.json : 연구실 번호 ↔ OpenAlex 저자 번호 (사람이 확인해 넣은 것만)
  scripts/lab_topics.py                  : 영어 제목·키워드 → 한글 주제 규칙

동명이인 논문이 섞이지 않도록 아래를 모두 만족하는 논문만 센다.
  · 교수님 저자 번호가 맞고, 그 논문에 적힌 교수님 소속이 해당 학교일 것
  · 교수님이 교신저자이거나 마지막 저자일 것
이런 논문이 MIN_PAPERS 편보다 적은 연구실은 파일을 만들지 않는다 (화면에는 '정리하고 있어요'로 보임).
외부 라이브러리·비밀값 없이 파이썬 표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import html
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_topics import topics_of  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "MyResearchCalendar-LabPapers/1.0 (+https://myresearchcal.com/)"
KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
MIN_PAPERS = 4
TYPES = "article|review|conference-paper"
FIELDS = "doi,title,type,publication_date,publication_year,authorships,keywords,awards,primary_location,cited_by_count"
# 국내 연구비 지원기관만 보여 준다 (해외 과제는 대부분 공동 연구자의 것)
FUNDERS = {
    "National Research Foundation of Korea": "한국연구재단",
    "Ministry of Science and ICT, South Korea": "과학기술정보통신부",
    "Ministry of Trade, Industry and Energy": "산업통상자원부",
    "Institute for Information and Communications Technology Promotion": "정보통신기획평가원",
    "Korea Institute of Energy Technology Evaluation and Planning": "한국에너지기술평가원",
    "Korea Evaluation Institute of Industrial Technology": "한국산업기술기획평가원",
    "Korea Institute for Advancement of Technology": "한국산업기술진흥원",
    "Defense Acquisition Program Administration": "방위사업청",
    "Agency for Defense Development": "국방과학연구소",
    "Korea Health Industry Development Institute": "한국보건산업진흥원",
    "Ministry of SMEs and Startups": "중소벤처기업부",
    "National Research Council of Science and Technology": "국가과학기술연구회",
    "Ministry of Health and Welfare": "보건복지부",
    "Ministry of Agriculture, Food and Rural Affairs": "농림축산식품부",
}


class QuotaExceeded(Exception):
    """오늘 쓸 수 있는 OpenAlex 무료 호출을 다 썼다 (키 없이는 하루 약 1,000번, 한국시간 오전 9시에 초기화)."""


STOP = threading.Event()   # 한도에 걸리면 남은 연구실은 부르지 않는다


def get(params):
    if STOP.is_set():
        raise QuotaExceeded
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    for t in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            wait = e.headers.get("Retry-After") or ""
            if e.code == 429 and (b"daily_budget" in e.read() or (wait.isdigit() and int(wait) > 60)):
                STOP.set()
                raise QuotaExceeded
        except OSError:
            pass
        time.sleep(2 + 3 * t)
    raise RuntimeError("OpenAlex 응답 없음")


def clean(s, n=300):
    s = re.sub(r"<[^>]*>", "", html.unescape(html.unescape(s or "")))
    return re.sub(r"\s+", " ", s.replace("<", "").replace(">", "")).strip()[:n]


def norm_award(s):
    s = re.sub(r"u201[0-5]", "", (s or ""), flags=re.I).upper()
    s = re.sub(r"[^A-Z0-9]", "", s)
    m = re.fullmatch(r"RS(20\d\d)(\d{8})", s)
    if m:
        return f"RS-{m[1]}-{m[2]}"
    return s if len(re.findall(r"\d", s)) >= 7 and len(s) <= 20 else None


def fetch(lab, since):
    ids, out, page = set(lab["authors"]), [], 1
    seen = 0
    while True:
        d = get({"filter": f"author.id:{'|'.join(lab['authors'])},from_publication_date:{since}-01-01,to_publication_date:{TODAY},type:{TYPES}",
                 "select": FIELDS, "per-page": 100, "page": page})
        seen += len(d["results"])
        out += d["results"]
        if seen >= d["meta"]["count"] or not d["results"]:
            break
        page += 1
    keep, titles = [], set()
    for w in out:
        key = re.sub(r"\W", "", (w["title"] or "").lower())
        if not key or key in titles or re.match(r"(correction|erratum|retract|corrigendum|author correction)", key):
            continue
        for a in w["authorships"]:
            if (a["author"]["id"] or "").rsplit("/", 1)[-1] in ids:
                here = any(i["id"].endswith("/" + lab["inst"]) for i in a["institutions"])
                if here and (a["is_corresponding"] or a["author_position"] == "last"):
                    titles.add(key)
                    keep.append(w)
                break
    return keep


def summarize(lab, works):
    y = TODAY.year
    # 올해 자료가 아직 적은 1~3월에는 지난해까지를 '최근 2년'으로 본다
    end = y if TODAY.month > 3 else y - 1
    now, old = (end - 1, y), (end - 4, end - 3)
    rows = []
    for w in works:
        src = ((w["primary_location"] or {}).get("source") or {}).get("display_name")
        doi = w["doi"] if (w["doi"] or "").startswith("https://doi.org/") else None
        rows.append({"title": clean(w["title"]), "venue": clean(src, 120), "date": w["publication_date"], "year": w["publication_year"],
                     "url": doi, "cited": w["cited_by_count"], "topics": topics_of(w["title"], [k["display_name"] for k in w["keywords"] or []]),
                     "awards": w["awards"] or []})
    rows.sort(key=lambda r: r["date"], reverse=True)
    recent = [r for r in rows if now[0] <= r["year"] <= now[1]]
    before = [r for r in rows if old[0] <= r["year"] <= old[1]]
    if len(recent) < 3:                       # 최근 논문이 적으면 전체 기간으로 주제만 보여 준다
        recent, before, now = rows, [], (rows[-1]["year"], rows[0]["year"])
    cn = collections.Counter(t for r in recent for t in r["topics"])
    co = collections.Counter(t for r in before for t in r["topics"])
    compare = len(recent) >= 10 and len(before) >= 10   # 편수가 적으면 늘었다/줄었다를 말하지 않는다
    topics = []
    for t, n in sorted(cn.items(), key=lambda x: (-x[1], x[0])):
        if n < 2 or len(topics) >= 6:
            break
        ex = max((r for r in recent if t in r["topics"]), key=lambda r: r["cited"])
        o = {"name": t, "n": n, "pct": round(100 * n / len(recent)), "example": ex["title"], "url": ex["url"]}
        if compare:
            o["before"] = round(100 * co[t] / len(before))
        topics.append(o)
    aw = {}
    for r in recent:
        done = set()
        for g in r["awards"]:
            f, a = FUNDERS.get(g.get("funder_display_name")), norm_award(g.get("funder_award_id"))
            if f and a:
                x = aw.setdefault(a, {"no": a, "funders": [], "n": 0})
                if f not in x["funders"]:
                    x["funders"].append(f)
                if a not in done:
                    x["n"] += 1
                    done.add(a)
    grants = sorted((x for x in aw.values() if x["n"] >= 2), key=lambda x: (-x["n"], x["no"]))[:6]
    pub = lambda r: {k: r[k] for k in ("title", "venue", "date", "url", "cited", "topics")}
    years = collections.Counter(r["year"] for r in rows)
    return {
        "id": lab["id"], "updated": TODAY.isoformat(), "source": "OpenAlex",
        "span": [now[0], min(now[1], y)], "span_before": list(old) if compare else None,
        "recent_count": len(recent), "years": [[k, years.get(k, 0)] for k in range(y - 4, y + 1)],
        "topics": topics,
        "top": [pub(r) for r in sorted(recent, key=lambda r: (-r["cited"], r["date"]))[:3]],
        "latest": [pub(r) for r in rows[:15]],
        "grants": grants,
    }


def last_updated(out, lab_id):
    """파일이 없으면 가장 먼저 모으도록 빈 문자열."""
    try:
        with open(os.path.join(out, f"{lab_id}.json"), encoding="utf-8") as f:
            return json.load(f)["updated"]
    except (OSError, ValueError, KeyError):
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--authors", default=os.path.join(ROOT, "data/clover-labs/openalex-authors.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data/lab-research"))
    ap.add_argument("--limit", type=int, default=0, help="이번에 모을 연구실 수 (0 = 전부). 모은 지 오래된 곳부터 고른다")
    a = ap.parse_args()
    labs = json.load(open(a.authors, encoding="utf-8"))["labs"]
    os.makedirs(a.out, exist_ok=True)
    if a.limit:
        labs = sorted(labs, key=lambda l: last_updated(a.out, l["id"]))[:a.limit]

    def run(lab):
        try:
            return lab, fetch(lab, TODAY.year - 5), None
        except Exception as e:  # 한 곳이 실패해도 나머지는 계속한다
            return lab, None, e

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(run, labs))
    skipped = sum(isinstance(e, QuotaExceeded) for _, _, e in res)
    failed = [l["id"] for l, w, e in res if w is None and not isinstance(e, QuotaExceeded)]
    if len(failed) > len(labs) // 4:
        sys.exit(f"실패가 너무 많아 저장하지 않아요: {len(failed)}곳, 예: {[e for _, _, e in res if e][:1]}")
    made = 0
    for lab, works, _ in res:
        path = os.path.join(a.out, f"{lab['id']}.json")
        if works is None:
            continue                          # 지난번 파일을 그대로 둔다
        if len(works) < MIN_PAPERS:
            if os.path.exists(path):
                os.remove(path)
            continue
        with open(path, "w", encoding="utf-8") as f:
            json.dump(summarize(lab, works), f, ensure_ascii=False, separators=(",", ":"))
        made += 1
    print(f"연구실 {len(labs)}곳 중 {made}곳 저장, 실패 {len(failed)}곳 {failed}, 호출 한도로 다음에 모을 곳 {skipped}곳")


if __name__ == "__main__":
    main()
