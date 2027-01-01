#!/usr/bin/env python3
"""읽는 페이지(소개·문의·연구 가이드·학회 일정표)를 정적 HTML 로 만든다.

홈(index.html)은 자바스크립트로 그려지는 한 장짜리 앱이라, 검색엔진과 애드센스 심사 로봇이
읽을 수 있는 글이 거의 없다. 이 스크립트는 같은 내용을 자바스크립트 없이도 읽히는 페이지로 만든다.

  content/pages/*.html   : 소개·문의 같은 고정 페이지 (맨 위 --- 사이에 제목·설명)
  content/guide/*.html   : 연구 가이드 글. 목록 페이지 guide/index.html 은 자동으로 만든다
  data/conferences.json  : 학회 일정표 conferences.html (매일 학회 수집 뒤 다시 만든다)
  data/clover-labs/public-labs.json + data/lab-research/ : 연구실별 페이지 lab/번호.html, 학교별 목록 lab/*.html

사용법
  python scripts/build_pages.py            # 전부 다시 만들고 sitemap.xml 도 갱신
  python scripts/build_pages.py --refresh-labs   # 공개 연구실 목록을 사이트에서 새로 받은 뒤 만든다
외부 라이브러리 없이 파이썬 표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://myresearchcal.com"
KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()

NAV = [
    ("home", "", "홈"),
    ("conferences", "conferences", "학회 일정표"),
    ("lab", "lab/", "연구실 찾기"),
    ("guide", "guide/", "연구 가이드"),
    ("about", "about", "소개"),
    ("contact", "contact", "문의"),
]
FIELD_LABEL = {"cs": "AI·컴퓨터", "eng": "공학·반도체·재료", "bio": "생명·의학", "energy": "에너지·이차전지", "quantum": "양자·통신"}
FIELD_ORDER = ["cs", "eng", "bio", "energy", "quantum"]
ADSENSE = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8855158825430155" crossorigin="anonymous"></script>'
REDIRECT = ("<script>(function(){var h=location.hostname;if(/\\.github\\.io$|\\.netlify\\.app$/.test(h)){var p=location.pathname"
            ".replace(/^\\/myresearch(?=\\/|$)/i,'')||'/';location.replace('https://myresearchcal.com'+p+location.search+location.hash);}})();</script>")

esc = html.escape


def read_source(path):
    """--- 로 감싼 머리말(key: value)과 본문을 나눠 읽는다."""
    text = open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        sys.exit(f"{path}: 맨 위에 --- 머리말이 없어요")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    meta["body"] = text[m.end():].strip()
    return meta


def public_path(out_path):
    """사이트에서 실제로 열리는 주소. Cloudflare 가 .html 을 뺀 주소로 넘기므로 대표 주소·사이트맵도 똑같이 맞춘다."""
    if out_path.endswith("index.html"):
        return out_path[:-len("index.html")]
    return out_path[:-len(".html")] if out_path.endswith(".html") else out_path


def page(out_path, *, title, description, body, nav, updated=None, crumb=None, article=False, ads=True, ld_json=None):
    """공통 머리·메뉴·바닥을 씌워 out_path(사이트 루트 기준)에 쓴다."""
    depth = out_path.count("/")
    up = "../" * depth
    url = SITE + "/" + public_path(out_path)
    nav_html = "".join(
        f'<a href="{up}{href}"{" class=\"on\"" if key == nav else ""}>{label}</a>' for key, href, label in NAV if key != "home"
    )
    crumb_html = ""
    if crumb:
        crumb_html = '<div class="crumb">' + " › ".join(
            f'<a href="{up}{h}">{esc(t)}</a>' if h is not None else esc(t) for t, h in crumb) + "</div>"
    meta_line = f'<div class="meta">마이리서치캘린더 · {updated} 업데이트</div>' if updated else ""
    ld = ""
    if article:
        ld = '<script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@type": "Article", "headline": title, "description": description,
            "dateModified": updated, "inLanguage": "ko", "mainEntityOfPage": url,
            "publisher": {"@type": "Organization", "name": "마이리서치캘린더", "url": SITE + "/"},
        }, ensure_ascii=False) + "</script>\n"
    if ld_json:  # 바깥에서 모은 글이 들어가므로 </script> 로 끊기지 않게 < 를 바꿔 쓴다
        ld += '<script type="application/ld+json">' + json.dumps(ld_json, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n"
    ad = "<!-- 구글 애드센스 (광고) -->\n" + ADSENSE + "\n" if ads else ""
    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
{REDIRECT}
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)} | 마이리서치캘린더</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{'article' if article else 'website'}">
<meta property="og:site_name" content="마이리서치캘린더">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og-image.png">
<link rel="icon" type="image/png" sizes="32x32" href="{up}assets/favicon-32.png">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/page.css">
{ld}{ad}</head>
<body>
<header class="top"><div class="top-in"><a class="brand" href="{up or './'}">📅 마이리서치캘린더</a><nav>{nav_html}</nav></div></header>
<main><div class="card">
{crumb_html}<h1>{esc(title)}</h1>
{meta_line}{body}
</div></main>
<footer><a href="{up or './'}">홈</a> · <a href="{up}conferences">학회 일정표</a> · <a href="{up}lab/">연구실 찾기</a> · <a href="{up}guide/">연구 가이드</a> · <a href="{up}about">소개</a> · <a href="{up}contact">문의</a> · <a href="{up}terms">이용약관</a> · <a href="{up}privacy">개인정보처리방침</a><br>© {TODAY.year} My Research Calendar</footer>
</body>
</html>
"""
    full = os.path.join(ROOT, out_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(doc)
    return out_path


# ───────── 고정 페이지 ─────────
def build_static_pages():
    out = []
    d = os.path.join(ROOT, "content", "pages")
    for name in sorted(os.listdir(d)):
        if not name.endswith(".html"):
            continue
        m = read_source(os.path.join(d, name))
        out.append((page(name, title=m["title"], description=m["description"], body=m["body"], nav=m.get("nav", "")), m.get("updated")))
    return out


# ───────── 연구 가이드 ─────────
def build_guides():
    d = os.path.join(ROOT, "content", "guide")
    guides = []
    for name in sorted(os.listdir(d)):
        if name.endswith(".html"):
            m = read_source(os.path.join(d, name))
            m["slug"] = name[:-5]
            guides.append(m)
    guides.sort(key=lambda g: int(g.get("order", 99)))
    out = []
    for g in guides:
        others = [o for o in guides if o is not g][:4]
        related = '<div class="related"><h2>함께 읽으면 좋은 글</h2><div class="cards">' + "".join(
            f'<a href="{o["slug"]}"><div class="t">{esc(o["title"])}</div><div class="d">{esc(o["description"])}</div></a>' for o in others
        ) + '</div><p><a class="cta" href="../conferences">다가오는 학회 마감 보기 →</a></p></div>'
        out.append((page(f"guide/{g['slug']}.html", title=g["title"], description=g["description"], body=g["body"] + related,
                         nav="guide", updated=g.get("updated"), crumb=[("홈", ""), ("연구 가이드", "guide/"), (g["title"], None)],
                         article=True), g.get("updated")))
    cards = '<div class="cards">' + "".join(
        f'<a href="{g["slug"]}"><div class="t">{esc(g["title"])}</div><div class="d">{esc(g["description"])}</div></a>' for g in guides
    ) + "</div>"
    body = ('<div class="lead">학회 마감을 놓치지 않는 법부터 첫 해외 학회 준비, 연구실 고르기까지. '
            '대학원 생활에서 자주 묻는 질문을 마이리서치캘린더가 정리했어요. 글은 계속 늘려 갈게요.</div>' + cards +
            '<p class="muted">다뤘으면 하는 주제가 있으면 <a href="../contact">문의</a>로 알려 주세요.</p>')
    newest = max((g.get("updated", "") for g in guides), default=None)
    out.append((page("guide/index.html", title="대학원생 연구 가이드", nav="guide", updated=newest, body=body,
                     description="학회 초록 마감 시간 계산, 학회 등급 읽는 법, 첫 해외 학회 준비, 연구실 고르는 법 등 대학원생을 위한 실전 가이드 모음."),
                newest))
    return out


# ───────── 학회 일정표 ─────────
def _d(s):
    try:
        return dt.date.fromisoformat((s or "")[:10])
    except ValueError:
        return None


def _fmt(d):
    return f"{d.year}.{d.month:02d}.{d.day:02d}" if d else "-"


def _dday(d):
    n = (d - TODAY).days
    return "오늘 마감" if n == 0 else f"D-{n}"


def _tags(c):
    keep = [t for t in (c.get("tags") or "").split(",") if t and (t.startswith(("CCF-", "CORE-")) or t in ("국내개최",))]
    return "".join(f'<span class="tag">{esc(t)}</span>' for t in keep)


def _name(c):
    title = esc(c.get("title") or "")
    url = c.get("url") or ""
    if url.startswith(("http://", "https://")):
        title = f'<a href="{esc(url)}" rel="nofollow noopener" target="_blank">{title}</a>'
    org = c.get("org") or ""
    sub = f'<br><span class="muted">{esc(org)}</span>' if org and org != c.get("title") else ""
    return title + sub


def build_conferences():
    rows = json.load(open(os.path.join(ROOT, "data", "conferences.json"), encoding="utf-8"))
    confs = []
    for c in rows:
        start, end = _d(c.get("start_date")), _d(c.get("end_date"))
        if not start or (end or start) < TODAY:
            continue
        dl = [x for x in (_d(c.get("abstract_deadline")), _d(c.get("date"))) if x and x >= TODAY]
        c["_start"], c["_end"], c["_next"] = start, end, min(dl) if dl else None
        c["_abs"], c["_paper"] = _d(c.get("abstract_deadline")), _d(c.get("date"))
        confs.append(c)

    soon = sorted([c for c in confs if c["_next"] and (c["_next"] - TODAY).days <= 120], key=lambda c: (c["_next"], c["title"]))
    by_field = {f: sorted([c for c in confs if c.get("field") == f], key=lambda c: (c["_start"], c["title"])) for f in FIELD_ORDER}

    def when(c):
        s = _fmt(c["_start"])
        return s if not c["_end"] or c["_end"] == c["_start"] else f"{s} ~ {_fmt(c['_end'])[5:]}"

    soon_rows = "".join(
        f"<tr><td style=\"white-space:nowrap\"><b>{_fmt(c['_next'])}</b><br><span class=\"muted\">{_dday(c['_next'])}</span></td>"
        f"<td>{_name(c)} {_tags(c)}</td><td>{esc(FIELD_LABEL.get(c.get('field'), ''))}</td><td>{when(c)}<br><span class=\"muted\">{esc(c.get('location') or '')}</span></td></tr>"
        for c in soon)
    parts = [
        '<div class="lead">국내외 학회의 <b>초록·논문 투고 마감</b>과 <b>개최 일정</b>을 분야별로 한 페이지에 모았어요. '
        f'매일 새벽 자동으로 갱신되며, 지금 목록은 <b>{TODAY.year}년 {TODAY.month}월 {TODAY.day}일</b> 기준 다가오는 학회 {len(confs)}개예요.</div>',
        '<div class="tip"><p><b>마감 날짜 읽는 법</b> — 해외 학회 마감은 대부분 현지 시간이나 AoE(지구 마지막 시간대) 기준이라, '
        '한국 시간으로는 하루 늦게 끝나는 경우가 많아요. 자세한 계산법은 '
        '<a href="guide/conference-deadline-timezone">학회 마감 시간, 한국 시간으로 언제일까?</a>에 정리했어요.</p>'
        '<p>마감과 일정은 학회 사정으로 바뀔 수 있으니, 제출 전에는 꼭 학회 공식 사이트(학회 이름 링크)에서 확인하세요.</p></div>',
        '<p>필요한 분야로 바로 가기: ' + " · ".join(f'<a href="#f-{f}">{FIELD_LABEL[f]} ({len(by_field[f])})</a>' for f in FIELD_ORDER) + "</p>",
        f'<h2 id="soon">✍️ 120일 안에 마감되는 학회 ({len(soon)})</h2>',
        "<p>초록 마감과 논문 투고 마감 중 더 빠른 날짜 순서예요. 학회 이름 옆 CCF·CORE 표시는 컴퓨터 분야 학회 등급이에요"
        ' (<a href="guide/conference-rankings">등급 읽는 법</a>).</p>',
        '<div class="tbl"><table><tr><th>다음 마감</th><th>학회</th><th>분야</th><th>개최</th></tr>' + soon_rows + "</table></div>",
    ]
    for f in FIELD_ORDER:
        lst = by_field[f]
        trs = "".join(
            f"<tr><td style=\"white-space:nowrap\">{when(c)}</td><td>{_name(c)} {_tags(c)}</td><td>{esc(c.get('location') or '-')}</td>"
            f"<td>{'초록 ' + _fmt(c['_abs']) + '<br>' if c['_abs'] else ''}{'투고 ' + _fmt(c['_paper']) if c['_paper'] else ('' if c['_abs'] else '-')}</td></tr>"
            for c in lst)
        parts.append(f'<h2 id="f-{f}">{FIELD_LABEL[f]} 학회 ({len(lst)})</h2>')
        parts.append('<div class="tbl"><table><tr><th>개최일</th><th>학회</th><th>장소</th><th>마감</th></tr>' + trs + "</table></div>")
    parts.append(
        '<h2>이 일정표는 어떻게 만들어지나요?</h2>'
        '<p>컴퓨터·AI 분야는 연구자들이 함께 관리하는 공개 마감 목록(ccf-deadlines), 그 밖의 분야는 WikiCFP 등 공개 학술행사 공지에서 매일 모으고, '
        '국내 학회와 빠진 학회는 운영자가 직접 확인해 넣어요. 끝난 학회는 자동으로 빠져요. '
        '빠진 학회나 틀린 날짜를 발견하면 <a href="contact">문의</a>나 홈의 “빠진 학회 알려 주기”로 알려 주세요.</p>'
        '<p><a class="cta" href="./">내 분야 학회만 모아 보고 D-day 알림 받기 →</a></p>')
    return [(page("conferences.html", title=f"{TODAY.year}~{TODAY.year + 1} 학회 일정·초록 마감 총정리", nav="conferences",
                  updated=TODAY.isoformat(), body="\n".join(parts),
                  description=f"AI·컴퓨터, 반도체·공학, 생명·의학, 에너지, 양자 분야 국내외 학회 {len(confs)}개의 초록·논문 마감과 개최 일정을 매일 갱신해 한 페이지에 정리했어요."),
             TODAY.isoformat())]


# ───────── 연구실 페이지 ─────────
# 앱 화면(#lab-번호)은 # 뒤가 구글에 별도 주소로 잡히지 않아서, 연구실마다 진짜 주소(lab/번호)를 만든다.
# 운영자 등록 연구실(공개 정보)만 다룬다. 회원이 만든 연구실과 클로버 점수·한줄평은 넣지 않는다.
LAB_FILE = os.path.join(ROOT, "data", "clover-labs", "public-labs.json")
LAB_KEYS = ["id", "univ", "dept", "name", "topic", "prof", "homepage"]
LAB_MIN_PAPERS = 5   # 최근 논문이 이보다 적거나 주제가 없으면 내용이 얇아서 따로 페이지를 만들지 않는다
SB_URL = "https://ryikaxrcgfrgaczmmgnh.supabase.co"
SB_KEY = "sb_publishable_-WzxQGfWdMzjXDok_tBiNg_w5W11MMX"   # index.html 에도 있는 공개용 키
UNIV = {  # 정식 이름: (주소, 흔히 부르는 이름)
    "서울대학교": ("snu", "서울대"), "한국과학기술원": ("kaist", "KAIST"), "경희대학교": ("khu", "경희대"),
    "한양대학교": ("hanyang", "한양대"), "성균관대학교": ("skku", "성균관대"), "연세대학교": ("yonsei", "연세대"),
    "고려대학교": ("korea", "고려대"), "중앙대학교": ("cau", "중앙대"), "포항공과대학교": ("postech", "포스텍"),
    "숭실대학교": ("ssu", "숭실대"), "울산과학기술원": ("unist", "UNIST"), "아주대학교": ("ajou", "아주대"),
    "전북대학교": ("jbnu", "전북대"), "광주과학기술원": ("gist", "GIST"), "대구경북과학기술원": ("dgist", "DGIST"),
    "서강대학교": ("sogang", "서강대"), "제주대학교": ("jejunu", "제주대"),
}


def refresh_labs():
    """사이트에 공개된 연구실 목록을 새로 받는다. 실패하면 지난번 목록을 그대로 쓴다."""
    rows = []
    try:
        while True:
            req = urllib.request.Request(f"{SB_URL}/rest/v1/rpc/clover_board?order=id&offset={len(rows)}&limit=1000", data=b"{}",
                                         headers={"apikey": SB_KEY, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                got = json.load(r)
            if not got:
                break
            rows += got
    except Exception as e:
        print(f"::warning::연구실 목록을 새로 받지 못해 지난번 목록을 써요: {e}")
        return
    labs = [{k: x[k] for k in LAB_KEYS if x.get(k)} for x in rows if x.get("source") == "admin" and x.get("prof")]
    old = json.load(open(LAB_FILE, encoding="utf-8"))
    if len(labs) < len(old["labs"]) // 2:
        print(f"::warning::연구실 목록이 갑자기 줄어 지난번 목록을 써요: {len(old['labs'])} → {len(labs)}곳")
        return
    old["labs"] = labs
    with open(LAB_FILE, "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False, indent=0)


def _prof(p):
    """이름이 같은 교수님을 구분하려고 붙여 둔 표시는 뗀다 (index.html 의 clvProf 와 같은 규칙)"""
    return re.sub(r"([가-힣])\s*(\([A-Z]\)|[A-Z])$", r"\1", p).strip()


def _span(a):
    return f"{a[0]}년" if a[0] == a[1] else f"{a[0]}~{a[1]}년"


def _short(a):
    return f"{a[0]}년" if a[0] == a[1] else f"{a[0]}~{a[1] % 100:02d}년"   # 표 머리글용: 휴대폰에서 주제 칸이 좁아지지 않게 짧게


def _link(url, text):
    return f'<a href="{esc(url)}" rel="nofollow noopener" target="_blank">{text}</a>' if re.match(r"https?://", url or "", re.I) else text


def _paper(p):
    meta = " · ".join(x for x in (esc(p.get("venue") or ""), (p.get("date") or "")[:7].replace("-", "."),
                                  f"인용 {p['cited']}회" if p.get("cited") else "") if x)
    return f'<li>{_link(p.get("url"), esc(p["title"]))}<br><span class="muted">{meta}</span></li>'


def _trend(t):
    d = t["pct"] - t["before"]
    return "늘었어요" if d >= 5 else "줄었어요" if d <= -5 else "비슷해요"


def _lab_page(l, r, similar):
    univ, short, slug, prof = l["univ"], l["short"], l["slug"], l["p"]
    title = f"{prof} 교수 연구실 - {short} {l['dept']}"
    names = [t["name"] for t in r["topics"]]
    span, before = _span(r["span"]), r.get("span_before")
    lead = f"<b>{esc(univ)} {esc(l['dept'])} {esc(prof)} 교수</b>의 연구실 정보예요. "
    if l.get("topic"):
        lead += f"연구 분야는 <b>{esc(l['topic'])}</b>예요. "
    lead += f"{span} 논문 {r['recent_count']}편 가운데 <b>{esc(names[0])}</b> 관련 논문이 가장 많았어요."
    up = [t["name"] for t in r["topics"] if before and t["pct"] - t["before"] >= 5][:2]
    if up:
        lead += f" {_span(before)}보다 비중이 늘어난 주제: <b>{esc(', '.join(up))}</b>."
    info = [("지도교수", f"{esc(prof)} 교수"), ("소속", f'<a href="{slug}">{esc(univ)}</a> {esc(l["dept"])}')]
    if l.get("name") and l["name"] != f"{l['prof']} 연구실":
        info.insert(0, ("연구실", esc(l["name"])))
    if l.get("topic"):
        info.append(("연구 분야", esc(l["topic"])))
    if re.match(r"https?://", l.get("homepage") or "", re.I):
        info.append(("홈페이지", _link(l["homepage"], esc(re.sub(r"^https?://|/$", "", l["homepage"])))))
    topics = "".join(f"<tr><td><b>{esc(t['name'])}</b></td><td>{t['n']}편 ({t['pct']}%)</td>"
                     + (f"<td>{t['before']}%</td><td>{_trend(t)}</td>" if before else "") + "</tr>" for t in r["topics"])
    years = r["years"]
    body = [
        f'<div class="lead">{lead}</div>',
        '<div class="tbl"><table>' + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in info) + "</table></div>",
        f'<p><a class="cta" href="../#lab-{l["id"]}">🍀 이 연구실의 클로버·한줄평 보기 →</a></p>',
        f"<h2>{esc(prof)} 교수 연구실은 요즘 무엇을 연구하나요?</h2>",
        '<div class="tbl"><table><tr><th>주제</th><th>' + _short(r["span"]) + "</th>"
        + (f"<th>{_short(before)}</th><th>변화</th>" if before else "") + "</tr>" + topics + "</table></div>",
        '<p class="muted">괄호와 % 는 그 기간 논문에서 차지하는 비중이에요. 논문 제목과 키워드로 자동 분류했고, 한 논문이 여러 주제에 들어갈 수 있어요.</p>',
        "<h2>연도별 논문 수</h2>",
        '<div class="tbl"><table><tr>' + "".join(f"<th>{y}</th>" for y, _ in years) + "</tr><tr>" + "".join(f"<td>{n}편</td>" for _, n in years) + "</tr></table></div>",
        f'<p class="muted">{esc(univ)} 소속으로 교신저자이거나 마지막 저자인 논문만 셌어요. 최근 논문은 늦게 집계될 수 있어요.</p>',
        f"<h2>많이 인용된 최근 논문</h2><ul>{''.join(_paper(p) for p in r['top'][:3])}</ul>",
    ]
    seen = {p["title"] for p in r["top"][:3]}
    latest = [p for p in r["latest"] if p["title"] not in seen][:3]
    if latest:
        body.append(f"<h2>새로 나온 논문</h2><ul>{''.join(_paper(p) for p in latest)}</ul>")
    if similar:
        body.append('<div class="related"><h2>비슷한 주제를 연구하는 연구실</h2><div class="cards">' + "".join(
            f'<a href="{o["id"]}"><div class="t">{esc(o["p"])} 교수 연구실</div><div class="d">{esc(o["short"])} {esc(o["dept"])}<br>겹치는 주제: {esc(", ".join(c))}</div></a>'
            for o, c in similar) + "</div></div>")
    body.append(f'<p class="muted">학과·연구실 홈페이지의 공개 정보와 <a href="https://openalex.org" rel="noopener" target="_blank">OpenAlex</a> 공개 논문 정보로 자동 정리했어요 '
                f'({r["updated"]} 기준). 빠지거나 잘못 연결된 내용이 있을 수 있어요. 교수님이나 연구실에서 수정·삭제를 원하시면 <a href="../contact">문의</a>로 알려 주세요.</p>')
    path = f"lab/{l['id']}.html"
    return page(path, title=title, nav="lab", updated=r["updated"], body="\n".join(body), ads=False,
                description=f"{univ}({short}) {l['dept']} {prof} 교수 연구실의 연구 분야와 최근 논문 경향. 주요 주제: {', '.join(names[:3])}. {span} 논문 {r['recent_count']}편, 대표 논문과 홈페이지 정리.",
                crumb=[("홈", ""), ("연구실 찾기", "lab/"), (univ, f"lab/{slug}"), (f"{prof} 교수 연구실", None)],
                ld_json={"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "연구실 찾기", "item": f"{SITE}/lab/"},
                    {"@type": "ListItem", "position": 2, "name": univ, "item": f"{SITE}/lab/{slug}"},
                    {"@type": "ListItem", "position": 3, "name": f"{prof} 교수 연구실"}]}), r["updated"]


def build_labs():
    labs, research = json.load(open(LAB_FILE, encoding="utf-8"))["labs"], {}
    for l in labs:
        if l["univ"] not in UNIV:   # 새 학교가 들어오면 UNIV 에 주소를 정해 줄 때까지 번호로 만든다
            print(f"::warning::UNIV 에 없는 학교예요: {l['univ']}")
        l["slug"], l["short"] = UNIV.get(l["univ"], (f"u{l['id']}", l["univ"]))
        UNIV.setdefault(l["univ"], (l["slug"], l["short"]))
        l["p"] = _prof(l["prof"])
        f = os.path.join(ROOT, "data", "lab-research", f"{l['id']}.json")
        if os.path.exists(f):
            r = json.load(open(f, encoding="utf-8"))
            if r["topics"] and r["recent_count"] >= LAB_MIN_PAPERS:
                research[l["id"]] = r
    by_id = {l["id"]: l for l in labs}
    pct = {i: {t["name"]: t["pct"] for t in r["topics"]} for i, r in research.items()}

    def similar(i):
        scored = []
        for j, other in pct.items():
            common = [t for t in pct[i] if t in other]
            if j != i and common:
                scored.append((-sum(min(pct[i][t], other[t]) for t in common), j, common[:3]))
        return [(by_id[j], c) for _, j, c in sorted(scored)[:4]]

    # 숨기거나 지운 연구실의 페이지가 남지 않게 매번 비우고 다시 만든다
    d = os.path.join(ROOT, "lab")
    if os.path.isdir(d):
        for name in os.listdir(d):
            if name.endswith(".html"):
                os.remove(os.path.join(d, name))
    out = [_lab_page(by_id[i], r, similar(i)) for i, r in sorted(research.items())]

    univs = {}
    for l in labs:
        univs.setdefault(l["univ"], []).append(l)
    univs = sorted(univs.items(), key=lambda x: -len(x[1]))
    newest = max((r["updated"] for r in research.values()), default=None)
    for univ, ls in univs:
        slug, short = ls[0]["slug"], ls[0]["short"]
        depts = {}
        for l in ls:
            depts.setdefault(l["dept"], []).append(l)
        parts = [f'<div class="lead">{esc(univ)}({esc(short)}) 이공계 연구실 <b>{len(ls)}곳</b>의 교수님과 연구 분야를 학과별로 모았어요. '
                 '교수님 이름을 누르면 최근 논문 주제와 대표 논문을 볼 수 있어요.</div>',
                 "<p>" + " · ".join(f'<a href="#d{n}">{esc(k)} ({len(v)})</a>' for n, (k, v) in enumerate(depts.items(), 1)) + "</p>"]
        for n, (dept, v) in enumerate(depts.items(), 1):
            rows = ""
            for l in sorted(v, key=lambda x: x["p"]):
                name = f'{esc(l["p"])} 교수'
                if l["id"] in research:
                    name = f'<a href="{l["id"]}">{name}</a>'
                sub = f'<br><span class="muted">{esc(l["name"])}</span>' if l.get("name") and l["name"] != f"{l['prof']} 연구실" else ""
                field = l.get("topic") or ", ".join(list(pct.get(l["id"], {}))[:3]) or "-"
                rows += f"<tr><td>{name}{sub}</td><td>{esc(field)}</td><td>{_link(l['homepage'], '홈페이지') if l.get('homepage') else '-'}</td></tr>"
            parts.append(f'<h2 id="d{n}">{esc(short)} {esc(dept)} 연구실 ({len(v)})</h2><div class="tbl"><table><tr><th>교수님</th><th>연구 분야</th><th>링크</th></tr>{rows}</table></div>')
        parts.append('<p class="muted">학과 홈페이지의 공개 정보로 정리했어요. 빠진 연구실이나 수정·삭제 요청은 <a href="../contact">문의</a>로 알려 주세요.</p>')
        out.append((page(f"lab/{slug}.html", title=f"{univ} 이공계 연구실·교수님 목록 {len(ls)}곳", nav="lab", updated=newest, body="\n".join(parts), ads=False,
                         description=f"{univ}({short}) {', '.join(list(depts)[:4])} 등 이공계 연구실 {len(ls)}곳의 교수님, 연구 분야, 홈페이지, 최근 논문 경향을 학과별로 정리했어요.",
                         crumb=[("홈", ""), ("연구실 찾기", "lab/"), (univ, None)]), newest))
    cards = '<div class="cards">' + "".join(
        f'<a href="{ls[0]["slug"]}"><div class="t">{esc(u)}</div><div class="d">연구실 {len(ls)}곳</div></a>' for u, ls in univs) + "</div>"
    out.append((page("lab/index.html", title="대학원 연구실 찾기 - 학교별 교수님·연구 분야", nav="lab", updated=newest, ads=False,
                     body=f'<div class="lead">{len(univs)}개 대학 이공계 연구실 <b>{len(labs):,}곳</b>의 연구 분야와 최근 논문 경향을 모았어요. 가고 싶은 학교를 골라 보세요.</div>'
                     + cards + '<p>연구실을 고르는 기준이 궁금하면 <a href="../guide/choosing-a-lab">연구실 고르는 법</a>을 먼저 읽어 보세요.</p>'
                     '<p><a class="cta" href="../#clover">🍀 클로버 지수로 연구실 분위기 보기 →</a></p>',
                     description=f"{', '.join(ls[0]['short'] for _, ls in univs[:6])} 등 {len(univs)}개 대학 이공계 연구실 {len(labs):,}곳의 교수님, 연구 분야, 최근 논문 경향을 한곳에서 찾아보세요.",
                     crumb=[("홈", ""), ("연구실 찾기", None)]), newest))
    return out


def write_sitemap(pages):
    urls = [("", TODAY.isoformat(), "daily")] + [
        (public_path(p), lm, "daily" if p == "conferences.html" else "weekly" if p.startswith("lab/") else "monthly") for p, lm in pages
    ] + [("terms", None, "yearly"), ("privacy", None, "yearly")]
    body = "".join(
        f"  <url><loc>{SITE}/{u}</loc>{f'<lastmod>{lm}</lastmod>' if lm else ''}<changefreq>{cf}</changefreq></url>\n" for u, lm, cf in urls)
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "</urlset>\n")


def main():
    if "--refresh-labs" in sys.argv[1:]:
        refresh_labs()
    pages = build_static_pages() + build_guides() + build_conferences() + build_labs()
    write_sitemap(pages)
    for p, _ in pages:
        if not p.startswith("lab/"):
            print("만듦:", p)
    print("만듦: 연구실 페이지", sum(p.startswith("lab/") for p, _ in pages), "개")


if __name__ == "__main__":
    main()
