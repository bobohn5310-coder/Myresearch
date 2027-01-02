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
import hashlib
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


def page(out_path, *, title, description, body, nav, updated=None, crumb=None, article=False, ads=True):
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
    """등급·국내개최와 함께 '반도체', '인공지능' 같은 한글 주제도 보여 준다 (한글 주제어로 찾는 사람이 많다)"""
    keep = [t for t in (c.get("tags") or "").split(",") if t and t != "해외"]
    return "".join(f'<span class="tag">{esc(t)}</span>' for t in keep)


def _name(c):
    title = esc(c.get("title") or "")
    url = c.get("url") or ""
    if url.startswith(("http://", "https://")):
        title = f'<a href="{esc(url)}" rel="nofollow noopener" target="_blank">{title}</a>'
    org = c.get("org") or ""
    sub = f'<br><span class="muted">{esc(org)}</span>' if org and org != c.get("title") else ""
    return title + sub


def _same_event(rows):
    """WikiCFP 에는 같은 학회가 'IMIP 2027', 'SPIE IMIP 2027' 처럼 이름만 바꿔 두 번 올라온다.
    정식 이름과 시작일이 같으면 짧은 이름 하나만 보여 준다."""
    best = {}
    for c in rows:
        k = ((c.get("org") or c["title"]).lower(), c["start_date"]) if c.get("source") == "wikicfp" else c["external_id"]
        if k not in best or len(c["title"]) < len(best[k]["title"]):
            best[k] = c
    return list(best.values())


def _year_label(confs):
    """제목에 쓸 연도. 다음 해 학회가 열에 하나는 돼야 '2026~2027' 처럼 함께 적는다."""
    later = sum(c["_start"].year > TODAY.year for c in confs)
    return f"{TODAY.year}~{TODAY.year + 1}" if later * 10 >= len(confs) else str(TODAY.year)


def _top_names(soon):
    """검색 결과 설명에 넣을, 마감이 가까운 대표 학회"""
    # 구글에 저장된 설명은 며칠 늦게 바뀌므로 일주일 넘게 남은 마감만 쓴다
    top = [c for c in soon if (c["_next"] - TODAY).days >= 7 and {"CCF-A", "CORE-A*"} <= set((c.get("tags") or "").split(","))]
    return ", ".join(f"{re.sub(r' 20[0-9][0-9]$', '', c['title'])}({c['_next'].month}/{c['_next'].day})" for c in top[:4])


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
    confs = _same_event(confs)

    soon = sorted([c for c in confs if c["_next"] and (c["_next"] - TODAY).days <= 120], key=lambda c: (c["_next"], c["title"]))
    sections = []   # (주소 표시, 제목, 학회들). 공학은 많이 찾는 반도체·디스플레이를 따로 떼어 보여 준다
    for f in FIELD_ORDER:
        lst = sorted([c for c in confs if c.get("field") == f], key=lambda c: (c["_start"], c["title"]))
        if f == "eng":
            chip = [c for c in lst if {"반도체", "디스플레이"} & set((c.get("tags") or "").split(","))]
            sections += [("f-chip", "반도체·디스플레이", chip), ("f-eng", "재료·로봇·공학", [c for c in lst if c not in chip])]
        else:
            sections.append((f"f-{f}", FIELD_LABEL[f], lst))
    korea = sorted([c for c in confs if "국내개최" in (c.get("tags") or "").split(",")], key=lambda c: (c["_start"], c["title"]))
    years = _year_label(confs)
    # 월별·IEEE 모음은 이름만 짧게 보여 준다. WikiCFP 는 이름에 IEEE 를 붙여 모집하는 행사가 많아 뺀다.
    known = sorted([c for c in confs if c.get("source") != "wikicfp"], key=lambda c: (c["_start"], c["title"]))
    ieee = [c for c in known if "IEEE" in f"{c['title']} {c.get('org') or ''}"]
    months = {}
    for c in known:
        months.setdefault((c["_start"].year, c["_start"].month), []).append(c)

    def brief(lst):
        return ", ".join(f"{esc(re.sub(r' [(].*[)]$', '', c['title']))}({c['_start'].month}/{c['_start'].day})" for c in lst)

    def when(c):
        s = _fmt(c["_start"])
        return s if not c["_end"] or c["_end"] == c["_start"] else f"{s} ~ {_fmt(c['_end'])[5:]}"

    soon_rows = "".join(
        f"<tr><td style=\"white-space:nowrap\"><b>{_fmt(c['_next'])}</b><br><span class=\"muted\">{_dday(c['_next'])}</span></td>"
        f"<td>{_name(c)} {_tags(c)}</td><td>{esc(FIELD_LABEL.get(c.get('field'), ''))}</td><td>{when(c)}<br><span class=\"muted\">{esc(c.get('location') or '')}</span></td></tr>"
        for c in soon)
    parts = [
        # 휴대폰에서는 표 네 칸이 너무 좁아져 학회 하나를 한 묶음으로 쌓아 보여 준다
        '<style>h2{scroll-margin-top:72px}.conf .d{white-space:nowrap}'
        '@media(max-width:600px){h2{scroll-margin-top:104px}.conf table,.conf tbody,.conf tr,.conf td{display:block}.conf tr:first-child{display:none}'
        '.conf tr{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin:10px 0}.conf td{border:0;padding:2px 0}.conf td.none{display:none}}</style>',
        '<div class="lead">국내외 학회의 <b>초록·논문 투고 마감</b>과 <b>개최 일정</b>을 분야별로 한 페이지에 모았어요. '
        f'매일 새벽 자동으로 갱신되며, 지금 목록은 <b>{TODAY.year}년 {TODAY.month}월 {TODAY.day}일</b> 기준 다가오는 학회 {len(confs)}개예요.</div>',
        '<div class="tip"><p><b>마감 날짜 읽는 법</b> — 해외 학회 마감은 대부분 현지 시간이나 AoE(지구 마지막 시간대) 기준이라, '
        '한국 시간으로는 하루 늦게 끝나는 경우가 많아요. 자세한 계산법은 '
        '<a href="guide/conference-deadline-timezone">학회 마감 시간, 한국 시간으로 언제일까?</a>에 정리했어요.</p>'
        '<p>마감과 일정은 학회 사정으로 바뀔 수 있으니, 제출 전에는 꼭 학회 공식 사이트(학회 이름 링크)에서 확인하세요.</p></div>',
        '<p>필요한 분야로 바로 가기: ' + " · ".join(f'<a href="#{i}">{label} ({len(lst)})</a>' for i, label, lst in sections)
        + f' · <a href="#korea">국내 학회 ({len(korea)})</a> · <a href="#ieee">IEEE 학회 ({len(ieee)})</a> · <a href="#month">월별 보기</a></p>',
        f'<h2 id="soon">✍️ 120일 안에 마감되는 학회 ({len(soon)})</h2>',
        "<p>초록 마감과 논문 투고 마감 중 더 빠른 날짜 순서예요. 학회 이름 옆 CCF·CORE 표시는 컴퓨터 분야 학회 등급이에요"
        ' (<a href="guide/conference-rankings">등급 읽는 법</a>).</p>',
        '<div class="tbl conf"><table><tr><th>다음 마감</th><th>학회</th><th>분야</th><th>개최</th></tr>' + soon_rows + "</table></div>",
    ]
    for i, label, lst in [("korea", "국내(한국 개최)", korea)] + sections:
        trs = "".join(
            f"<tr><td style=\"white-space:nowrap\">{when(c)}</td><td>{_name(c)} {_tags(c)}</td><td>{esc(c.get('location') or '-')}</td>"
            f"<td class=\"d{'' if c['_abs'] or c['_paper'] else ' none'}\">{'초록 마감 ' + _fmt(c['_abs']) + '<br>' if c['_abs'] else ''}{'투고 마감 ' + _fmt(c['_paper']) if c['_paper'] else ('' if c['_abs'] else '-')}</td></tr>"
            for c in lst)
        parts.append(f'<h2 id="{i}">{years} {label} 학회 일정 ({len(lst)})</h2>')
        if i == "korea":
            parts.append("<p>서울·부산·제주 등 국내에서 열리는 학회의 춘계·추계·동계 학술대회와 국제학회를 모았어요.</p>")
        parts.append('<div class="tbl conf"><table><tr><th>개최일</th><th>학회</th><th>장소</th><th>마감</th></tr>' + trs + "</table></div>")
    parts.append(f'<h2 id="ieee">{years} IEEE 학회 일정 ({len(ieee)})</h2><p>IEEE가 열거나 함께 여는 학회예요. 괄호 안은 시작하는 날이고, 마감은 위의 분야별 표에 있어요.</p><p>{brief(ieee)}</p>')
    parts.append('<h2 id="month">월별 학회 일정</h2><p>몇 월에 어떤 학회가 열리는지 주요 학회만 모았어요. 괄호 안은 시작하는 날이에요.</p>'
                 + "".join(f"<h3>{y}년 {m}월 학회 ({len(lst)})</h3><p>{brief(lst)}</p>" for (y, m), lst in sorted(months.items())))
    parts.append(
        '<h2>이 일정표는 어떻게 만들어지나요?</h2>'
        '<p>컴퓨터·AI 분야는 연구자들이 함께 관리하는 공개 마감 목록(ccf-deadlines), 그 밖의 분야는 WikiCFP 등 공개 학술행사 공지에서 매일 모으고, '
        '국내 학회와 빠진 학회는 운영자가 직접 확인해 넣어요. 끝난 학회는 자동으로 빠져요. '
        '빠진 학회나 틀린 날짜를 발견하면 <a href="contact">문의</a>나 홈의 “빠진 학회 알려 주기”로 알려 주세요.</p>'
        '<p><a class="cta" href="./">내 분야 학회만 모아 보고 D-day 알림 받기 →</a></p>')
    return [(page("conferences.html", title=f"{years} 국내·해외 학회 일정·초록 마감 총정리", nav="conferences",
                  updated=TODAY.isoformat(), body="\n".join(parts),
                  description=f"{years} 국내·해외 학회 {len(confs)}개의 초록·논문 마감과 개최 일정을 매일 갱신해요."
                              + (f" 곧 마감: {names}." if (names := _top_names(soon)) else "")
                              + f" AI·컴퓨터, 반도체, 생명·의학, 에너지 분야와 국내 학회 {len(korea)}개, IEEE 학회, 월별 일정까지 한눈에."),
             TODAY.isoformat())]


# ───────── 연구실 페이지 ─────────
# 앱 화면(#lab-번호)은 # 뒤가 구글에 별도 주소로 잡히지 않아서, 연구실마다 진짜 주소(lab/번호)를 만든다.
# 운영자 등록 연구실(공개 정보)만 다룬다. 회원이 만든 연구실은 넣지 않는다.
# 클로버는 공개 기준을 넘긴 연구실의 평균만 넣는다. 한줄평 글은 넣지 않는다: 이 저장소가 공개라서,
# 한 번 넣으면 신고·삭제된 글도 깃 기록에 계속 남는다. 한줄평은 assets/lab.js 가 열 때마다 불러온다.
LAB_FILE = os.path.join(ROOT, "data", "clover-labs", "public-labs.json")
LAB_KEYS = ["id", "univ", "dept", "name", "topic", "prof", "homepage"]
CLV_ITEMS = [("pay", "인건비"), ("guide", "지도"), ("mood", "분위기"), ("balance", "워라밸")]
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


def _score(x):
    """클로버 평균. 공개 기준보다 적게 모인 연구실은 서버가 비워서 보내므로 아무것도 저장하지 않는다."""
    keys = ["total"] + [k for k, _ in CLV_ITEMS]
    return {"clv": {k: float(x[k]) for k in keys}} if all(x.get(k) is not None for k in keys) else {}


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
    labs = [{k: x[k] for k in LAB_KEYS if x.get(k)} | _score(x) for x in rows if x.get("source") == "admin" and x.get("prof")]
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
    return f"{a[0]}년" if a[0] == a[1] else f"{a[0]}~{a[1] % 100:02d}년"


def _link(url, text):
    return f'<a href="{esc(url)}" rel="nofollow noopener" target="_blank">{text}</a>' if re.match(r"https?://", url or "", re.I) else text


def _paper(p):
    d = (p.get("date") or "").split("-")
    meta = " · ".join(x for x in (esc(p.get("venue") or ""), f"{d[0]}.{int(d[1])}" if len(d) > 1 else "",
                                  f"인용 {p['cited']}회" if p.get("cited") else "",
                                  _link(p["url"], "논문 보기 ↗") if p.get("url") else "") if x)
    tags = "".join(f"<span>{esc(t)}</span>" for t in p.get("topics", [])[:4])
    return f'<div class="lp-card"><div class="t">{esc(p["title"])}</div><div class="m">{meta}</div>' + (f'<div class="lp-tg">{tags}</div>' if tags else "") + "</div>"


def _diff(t):
    d = t["pct"] - t["before"]
    return 1 if d >= 5 else -1 if d <= -5 else 0


def _clover(n, size):
    path = "M0 0C-1-2-9-4-9-9C-9-12-5-13-3-12C-1.5-11.3 0-10 0-8.5 0-10 1.5-11.3 3-12 5-13 9-12 9-9 9-4 1-2 0 0Z"
    return f'<svg width="{size}" height="{size}" viewBox="-14 -14 28 28" aria-hidden="true">' + "".join(
        f'<path d="{path}" transform="rotate({r})" fill="{"#16a34a" if i < n else "#e2e8f0"}" stroke="#fff" stroke-width=".8"/>'
        for i, r in enumerate((-45, 45, 135, 225))) + '<circle r="1.8" fill="#14532d"/></svg>'


def lab_assets():
    """연구실 화면 모양은 index.html 의 것을 그대로 가져와, 홈 디자인을 고치면 이 페이지도 따라가게 한다."""
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()

    def cut(start, end):
        i = src.find(start)
        j = src.find(end, i + 1)
        if i < 0 or j < 0:
            sys.exit(f"index.html 에서 연구실 화면 모양을 찾지 못했어요: {start}")
        return src[i:j].rstrip() + "\n"

    rules = [l for l in src.splitlines() if re.match(r"\.clv-(row|cmts?|cmts-h|lab-grow|chip)(\.on)?[ {]", l)]
    css = ("/* build_pages.py 가 index.html 에서 뽑아 만든 파일이에요. 직접 고치지 마세요. */\n"
           + cut(":root {", "/* ── PAGES ── */") + cut("/* ── 🔬 연구실 페이지", "/* 작은 카드 목록") + "\n".join(rules) + """
body{line-height:1.6}
[hidden]{display:none!important}
.navbar a{text-decoration:none;white-space:nowrap}
.lp-bc a{color:#15803d;font-weight:600}
.lp .lp-cta a,.lp .lp-cta button{display:inline-block;border-radius:12px;padding:12px 18px;font-weight:700;font-size:14px;line-height:1.5;text-align:center;border:1.5px solid #16a34a}
.lp .lp-cta a{background:#16a34a;color:#fff}
.lp-tabs a{padding:12px 16px;font-size:14.5px;font-weight:600;color:var(--text-muted);white-space:nowrap;border-bottom:2.5px solid transparent}
.lp-tabs a:hover,.lp-tabs a:first-child{color:#15803d}.lp-tabs a:first-child{border-color:#16a34a}
.lp-more{display:block;text-align:center;margin-top:12px;padding:12px;border:1.5px solid #bbf7d0;border-radius:12px;background:#fff}
.lp a.lp-card{display:block;color:inherit;font-weight:400}.lp a.lp-card:hover{border-color:#16a34a}
.lp .clv-row{gap:10px}.clv-row svg{margin-left:auto}.clv-row b{min-width:26px;text-align:right;color:#15803d}
.lab-gate{margin-top:10px;padding:16px;border-radius:12px;background:#f0fdf4;border:1px solid #bbf7d0;text-align:center;font-size:13.5px;line-height:1.7}.lab-gate b{display:block}
.lab-gate a{display:inline-block;margin-top:8px;padding:9px 18px;border-radius:10px;background:#16a34a;color:#fff}
.lab-foot{text-align:center;color:var(--text-muted);font-size:13px;line-height:2;padding:0 16px 40px}.lab-foot a{margin:0 5px}
@media(max-width:1180px){.navbar{padding:0 20px}.nav-logo-sub,.nav-badge{display:none}.nav-link{padding:7px 9px}}
@media(max-width:960px){.navbar{height:auto;flex-wrap:wrap;gap:6px 10px;padding:10px 16px 0}.nav-logo-icon{width:34px;height:34px}.nav-logo-text{font-size:16px}
.nav-links{order:3;width:100%;overflow-x:auto;scrollbar-width:none}.nav-links::-webkit-scrollbar{display:none}.nav-right .btn-cta{display:none}.btn-login{padding:6px 12px;font-size:13px}.nav-link{padding:8px 10px;font-size:13.5px}.lp-s{scroll-margin-top:110px}}
@media(max-width:760px){.lp .lp-cta a{flex:1;padding:12px 8px;white-space:nowrap}.lp-tabs a{padding:11px 12px;font-size:14px}}
""")
    with open(os.path.join(ROOT, "assets", "lab.css"), "w", encoding="utf-8") as f:
        f.write(css)
    js = open(os.path.join(ROOT, "assets", "lab.js"), encoding="utf-8").read()
    return tuple(hashlib.sha1(x.encode()).hexdigest()[:8] for x in (css, js))   # 고치면 주소가 바뀌어 바로 반영된다


LAB_NAV = """<nav class="navbar"><a class="nav-logo" href="/"><img class="nav-logo-icon" src="/assets/logo-144.png" alt="" width="44" height="44"><span><span class="nav-logo-text" style="font-weight:700;display:block">My Research Calendar</span><span class="nav-logo-sub" style="display:block;font-size:11px;color:var(--text-muted);text-align:center">나만의 연구 캘린더</span></span></a>
<div class="nav-links"><a class="nav-link" href="/">홈</a><a class="nav-link" href="/#lights">🕯️ 불빛 지도</a><a class="nav-link" href="/#info">학회정보</a><a class="nav-link" href="/#contest">🏆 공모전</a><a class="nav-link" href="/#news">국내연구소식</a><a class="nav-link active" href="/#clover">🍀 클로버 지수</a><a class="nav-link" href="/lab/">연구실 찾기</a></div>
<div class="nav-right lab-nav-right"><a class="btn-login" href="/?open=login">로그인</a><a class="btn-cta" href="/?open=signup">무료로 시작하기 →</a></div></nav>"""


def _lab_page(l, r, similar, ver):
    """홈의 연구실 화면(index.html 의 labHtml)과 같은 모양으로, 내용이 HTML 에 들어 있는 페이지를 만든다."""
    univ, short, slug, prof, i = l["univ"], l["short"], l["slug"], l["p"], l["id"]
    clv = l.get("clv")
    if r is None:   # 논문 자료는 적지만 후기가 공개된 연구실: 논문 부분을 빼고 만든다
        r = {"topics": [], "span": [0, 0], "recent_count": 0, "years": [], "grants": [], "top": [], "latest": [], "updated": TODAY.isoformat()}
    tp, span, before = r["topics"], _span(r["span"]), r.get("span_before")
    named = l.get("name") and l["name"] != f"{l['prof']} 연구실"
    who = f"{univ}({short}) {l['dept']} {prof} 교수{' ' + l['name'] if named else ' 연구실'}"
    papers = (f"주요 연구 주제: {', '.join(t['name'] for t in tp[:3])}. {span} 논문 {r['recent_count']}편의 경향과 대표 논문" if tp
              else f"연구 분야: {l['topic']}" if l.get("topic") else "")
    if clv:   # '후기'는 실제로 공개된 후기가 있을 때만 제목과 설명에 쓴다
        title = f"{prof} 교수 연구실 후기 - {short} {l['dept']}"
        desc = (f"{who} 후기. 클로버 지수 {clv['total']:.1f}점(4점 만점): "
                + "·".join(f"{t} {clv[k]:.1f}" for k, t in CLV_ITEMS) + f". {papers}{'도 함께 볼 수 있어요.' if tp else ''}").strip()
    else:
        title = f"{prof} 교수 연구실 - {short} {l['dept']}"
        desc = f"{who}. {papers}, 연구 과제를 정리했어요."
    url = f"{SITE}/lab/{i}"
    intro = f"<b>{esc(univ)} {esc(l['dept'])} {esc(prof)} 교수</b>의 연구실이에요. " + (f"<b>{esc(l['topic'])}</b> 분야를 연구해요. " if l.get("topic") else "")
    up = [t["name"] for t in tp if before and _diff(t) > 0][:2]
    if tp:
        intro += f"{span}에는 <b>{esc(tp[0]['name'])}</b> 논문이 가장 많았어요."
    if up:
        intro += f" {_span(before)}보다 비중이 늘어난 주제: <b>{esc(', '.join(up))}</b>."
    home = l.get("homepage") or ""
    kv = f"<b>지도교수</b><span>{esc(prof)} 교수</span><b>학교</b><span><a href=\"/lab/{slug}\">{esc(univ)}</a></span><b>학과</b><span>{esc(l['dept'])}</span>"
    if re.match(r"https?://", home, re.I):
        kv += f"<b>홈페이지</b><span>{_link(home, esc(re.sub(r'^https?://|/$', '', home)))}</span>"
    bars = ""
    for t in tp:
        d = _diff(t) if before else 0
        bars += f'<div class="lt-r{"" if before else " nc"}"><span>{esc(t["name"])}</span><div class="lt-b"><i style="width:{min(100, t["pct"])}%"></i></div>' + (
            f'<b>{t["pct"]}%</b><span class="lt-c{" up" if d > 0 else ""}">{"▲ 늘었어요" if d > 0 else "▼ 줄었어요" if d < 0 else "비슷해요"} ({t["before"]}%)</span>' if before else f'<b>{t["n"]}편</b>') + "</div>"
    top_n = max([1] + [n for _, n in r["years"]])
    grants = "".join(f'<div class="lp-card"><div class="t">{esc(" · ".join(g["funders"]))}</div><div class="m">과제번호 {esc(g["no"])} · 논문 {g["n"]}편에 표기</div></div>' for g in r["grants"])
    sim = "".join(f'<a class="lp-card" href="/lab/{o["id"]}"><h3>{esc(o["p"])} 교수 연구실</h3><span class="n">{esc(o["short"])} {esc(o["dept"])}</span><p><small>겹치는 주제</small>{esc(", ".join(c))}</p></a>' for o, c in similar)
    vote = f'<a class="lp-more" href="/?open=vote#lab-{i}" rel="nofollow">🍀 이 연구실 후기 남기기</a>'
    if clv:
        box = f'{_clover(round(clv["total"]), 56)}<b class="n">{clv["total"]:.1f}</b><span>클로버 지수 (4점 만점)</span>'
        review = ('<div class="lp-card">' + "".join(f'<div class="clv-row"><span>{t}</span>{_clover(round(clv[k]), 20)}<b>{clv[k]:.1f}</b></div>' for k, t in CLV_ITEMS)
                  + f'</div>{vote}')
    else:
        box = f"{_clover(2, 56)}<b>클로버가 자라는 중이에요</b><span>n명이 모이면 인건비·지도·분위기·워라밸 평균이 공개돼요</span>"
        review = (f'<div class="clv-lab-grow">{_clover(2, 44)}<div><b>아직 공개된 후기가 없어요</b>'
                  f'<span>n명이 모이면 클로버 평균과 한줄평이 보여요. 누가 남겼는지는 공개되지 않아요.</span></div></div>{vote}')
    tabs = [("intro", "소개"), ("clover", "후기")] + ([("field", "연구 분야"), ("trend", "논문 경향"), ("paper", "논문"), ("grant", "연구 과제")] if tp else [])
    if clv:   # 후기가 공개된 연구실은 후기를 맨 앞에 보여 준다
        tabs[:2] = tabs[1::-1]
    source = (f'논문·과제번호는 <a href="https://openalex.org" target="_blank" rel="noopener">OpenAlex</a> 공개 논문 정보에서 자동으로 모아요 ({r["updated"]} 기준). '
              '빠지거나 잘못 분류된 내용이 있을 수 있어요. ') if tp else ""
    crumbs = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "연구실 찾기", "item": f"{SITE}/lab/"},
        {"@type": "ListItem", "position": 2, "name": univ, "item": f"{SITE}/lab/{slug}"},
        {"@type": "ListItem", "position": 3, "name": f"{prof} 교수 연구실"}]}, ensure_ascii=False).replace("<", "\\u003c")
    intro_sec = f"""<section class="lp-s" id="intro"><h2>연구실 소개</h2><div class="lp-in"><div class="lp-card"><p>{intro}</p></div><div class="lp-card lp-kv">{kv}</div></div></section>
"""
    review_sec = f"""<section class="lp-s" id="clover"><h2>{esc(prof) + ' 교수 ' if clv else ''}연구실 후기</h2><p class="sub">연구실을 겪어 본 사람들이 남긴 클로버와 한줄평이에요</p><div id="lab-clv-body">{review}</div></section>
"""
    research = f"""<section class="lp-s" id="field"><h2>대표 연구 분야</h2><p class="sub">{span} 논문 {r['recent_count']}편에서 많이 나온 주제예요</p><div class="lp-3">{''.join(f'<div class="lp-card"><h3>{esc(t["name"])}</h3><span class="n">논문 {t["n"]}편</span><p><small>많이 인용된 논문</small>{esc(t["example"])}</p></div>' for t in tp[:3])}</div></section>
<section class="lp-s" id="trend"><h2>논문 경향</h2><p class="sub">{f'{_span(before)}과 {span}을 비교했어요' if before else f'{span} 논문 기준이에요'}</p><div class="lp-2"><div class="lp-card"><div class="lp-ct">주제별 비중</div>{bars}<div class="lt-n">{f'괄호 안은 {_span(before)} 비중이에요. ' if before else ''}논문 제목과 키워드로 자동 분류했고, 한 논문이 여러 주제에 들어갈 수 있어요.</div></div>
<div class="lp-card"><div class="lp-ct">연도별 논문 수 (편)</div><div class="lp-bars">{''.join(f'<div>{n}<i style="height:{round(n / top_n * 118)}px"></i></div>' for _, n in r['years'])}</div><div class="lp-x">{''.join(f'<span>{y}</span>' for y, _ in r['years'])}</div><div class="lt-n">이 학교 소속으로 교수님이 교신저자이거나 마지막 저자인 논문만 셌어요. 최근 논문은 늦게 집계될 수 있어요.</div></div></div></section>
<section class="lp-s" id="paper"><h2>논문</h2><p class="sub">{span} 논문 기준이에요</p><div class="lp-seg"><button class="clv-chip on" data-papers="top">많이 인용된 논문</button><button class="clv-chip" data-papers="new">최신 논문</button></div>
<div class="lp-l" id="lab-p-top">{''.join(_paper(p) for p in r['top'][:5])}</div><div class="lp-l" id="lab-p-new" hidden>{''.join(_paper(p) for p in r['latest'][:5])}</div><a class="lp-more" href="/#lab-{i}">논문 더 보기 →</a></section>
<section class="lp-s" id="grant"><h2>연구 과제</h2><p class="sub">{span} 논문에 두 번 이상 적힌 국내 지원 과제예요</p>{f'<div class="lp-l">{grants}</div>' if grants else '<div class="lp-wait">논문에서 확인된 국내 과제가 아직 없어요.</div>'}</section>""" if tp else ""
    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
{REDIRECT}
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)} | 마이리서치캘린더</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="마이리서치캘린더">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og-image.png">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@600;700;800&family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/lab.css?v={ver[0]}">
<script type="application/ld+json">{crumbs}</script>
</head>
<body data-lab="{i}">
{LAB_NAV}
<main class="lp">
<div class="lp-bc"><a href="/#clover">🍀 클로버 지수</a> › <a href="/lab/{slug}">{esc(univ)}</a> › {esc(l['dept'])}</div>
<section class="lp-hero"><div><div class="u">{esc(univ)} {esc(l['dept'])} · {esc(prof)} 교수</div><h1>{esc(l['name']) if named else esc(prof) + ' 교수 연구실'}</h1>
<div class="lp-tags">{''.join(f"<span>{esc(t['name'])}</span>" for t in tp[:4])}</div>
<div class="lp-cta"><a href="/?open=vote#lab-{i}" rel="nofollow">🍀 클로버 남기기</a><button class="sub" id="lab-save" aria-pressed="false">🔖 연구실 저장</button></div></div>
<div class="lp-clv" id="lab-clv">{box}</div></section>
<nav class="lp-tabs" aria-label="연구실 페이지 안에서 이동">{''.join(f'<a href="#{k}">{t}</a>' for k, t in tabs)}</nav>
{review_sec + intro_sec if clv else intro_sec + review_sec}{research}
{f'<section class="lp-s"><h2>비슷한 주제를 연구하는 연구실</h2><p class="sub">최근 논문 주제가 많이 겹치는 곳이에요</p><div class="lp-3">{sim}</div></section>' if sim else ''}
<div class="lp-ft">학과·연구실 홈페이지의 공개 정보로 등록했어요. {source}정보 수정·삭제를 원하시면 <a href="/contact">문의</a>로 알려 주세요.</div>
</main>
<footer class="lab-foot"><a href="/">홈</a>·<a href="/lab/">연구실 찾기</a>·<a href="/conferences">학회 일정표</a>·<a href="/guide/">연구 가이드</a>·<a href="/about">소개</a>·<a href="/contact">문의</a>·<a href="/terms">이용약관</a>·<a href="/privacy">개인정보처리방침</a><br>© {TODAY.year} My Research Calendar</footer>
<script src="/assets/lab.js?v={ver[1]}" defer></script>
</body>
</html>
"""
    path = f"lab/{i}.html"
    os.makedirs(os.path.join(ROOT, "lab"), exist_ok=True)
    with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
        f.write(doc)
    return path, r["updated"]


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
        if i not in pct:
            return []
        scored = []
        for j, other in pct.items():
            common = [t for t in pct[i] if t in other]
            if j != i and common:
                scored.append((-sum(min(pct[i][t], other[t]) for t in common), j, common[:3]))
        return [(by_id[j], c) for _, j, c in sorted(scored)[:3]]

    # 숨기거나 지운 연구실의 페이지가 남지 않게 매번 비우고 다시 만든다
    d = os.path.join(ROOT, "lab")
    if os.path.isdir(d):
        for name in os.listdir(d):
            if name.endswith(".html"):
                os.remove(os.path.join(d, name))
    ver = lab_assets()
    paged = sorted(set(research) | {l["id"] for l in labs if l.get("clv")})   # 논문이 적어도 후기가 공개됐으면 페이지를 만든다
    out = [_lab_page(by_id[i], research.get(i), similar(i), ver) for i in paged]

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
        rated = sorted((l for l in ls if l.get("clv")), key=lambda l: -l["clv"]["total"])
        if rated:
            parts.append(f'<h2 id="review">{esc(short)} 연구실 후기 ({len(rated)})</h2><p>겪어 본 사람들이 남긴 클로버 평균이에요 (4점 만점). 교수님 이름을 누르면 한줄평도 볼 수 있어요.</p>'
                         '<div class="tbl"><table><tr><th>교수님</th><th>종합</th>' + "".join(f"<th>{t}</th>" for _, t in CLV_ITEMS) + "</tr>"
                         + "".join(f'<tr><td><a href="{l["id"]}#clover">{esc(l["p"])} 교수</a><br><span class="muted">{esc(l["dept"])}</span></td><td><b>{l["clv"]["total"]:.1f}</b></td>'
                                   + "".join(f'<td>{l["clv"][k]:.1f}</td>' for k, _ in CLV_ITEMS) + "</tr>" for l in rated) + "</table></div>")
        for n, (dept, v) in enumerate(depts.items(), 1):
            rows = ""
            for l in sorted(v, key=lambda x: x["p"]):
                name = f'{esc(l["p"])} 교수'
                if l["id"] in paged:
                    name = f'<a href="{l["id"]}">{name}</a>'
                sub = f'<br><span class="muted">{esc(l["name"])}</span>' if l.get("name") and l["name"] != f"{l['prof']} 연구실" else ""
                field = l.get("topic") or ", ".join(list(pct.get(l["id"], {}))[:3]) or "-"
                rows += f"<tr><td>{name}{sub}</td><td>{esc(field)}</td><td>{_link(l['homepage'], '홈페이지') if l.get('homepage') else '-'}</td></tr>"
            parts.append(f'<h2 id="d{n}">{esc(short)} {esc(dept)} 연구실 ({len(v)})</h2><div class="tbl"><table><tr><th>교수님</th><th>연구 분야</th><th>링크</th></tr>{rows}</table></div>')
        parts.append('<p class="muted">학과 홈페이지의 공개 정보로 정리했어요. 빠진 연구실이나 수정·삭제 요청은 <a href="../contact">문의</a>로 알려 주세요.</p>')
        out.append((page(f"lab/{slug}.html", title=f"{univ} 이공계 연구실·교수님 목록 {len(ls)}곳{'과 연구실 후기' if rated else ''}", nav="lab", updated=newest, body="\n".join(parts), ads=False,
                         description=f"{univ}({short}) {', '.join(list(depts)[:4])} 등 이공계 연구실 {len(ls)}곳의 교수님, 연구 분야, 홈페이지, 최근 논문 경향을 학과별로 정리했어요."
                                     + (f" 겪어 본 사람들의 후기가 공개된 연구실 {len(rated)}곳의 인건비·지도·분위기·워라밸 점수도 볼 수 있어요." if rated else ""),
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
