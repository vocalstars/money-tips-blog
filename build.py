#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IdeaWider 정적 블로그 빌더

    python3 build.py                      # dist/ 생성
    python3 build.py --base-url https://xxx.pages.dev

content/posts/*.md  : 글 (맨 위 front matter + 본문 마크다운)
content/pages/*.md  : 소개 / 개인정보처리방침 / 이용약관 / 문의
static/             : css, js, 이미지, ads.txt 등 그대로 복사할 파일
dist/               : 결과물. 이 폴더를 그대로 커밋하면 Cloudflare Pages에서
                      Framework=None, Output directory=dist 로 바로 서빙된다.
"""

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from datetime import date, datetime
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
DIST = ROOT / "dist"
FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
# 빌드 환경에 따라 같은 글꼴이 .otf 로 없고 .ttf 로만 있는 경우가 있어, 있는 것을 쓴다.
# 둘 다 없으면 기본 글꼴로 떨어져 한글이 네모로 그려지므로 순서대로 확인한다.
FONT_CANDIDATES = (
    FONT_PATH,
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
)


def load_font(size):
    """표지·기본 OG 이미지에 쓸 한글 글꼴. 못 찾으면 기본 글꼴(영문만)."""
    from PIL import ImageFont
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()

# 표지 디자인 판(레이아웃·여백)이 바뀌면 올린다. 이미지 주소의 ?v= 값에 들어가
# 1년 캐시(immutable)에 남은 예전 표지를 방문자 브라우저에서 갈아치운다.
COVER_DESIGN = "2"

# 정적 자원 캐시 무효화용 버전 값 (main()에서 파일 해시로 채운다)
VER = {"css": "1", "js": "1"}
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
CATS = {c["slug"]: c for c in SITE["categories"]}
CAT_ORDER = [c["slug"] for c in SITE["categories"]]


def image_version() -> str:
    """이미지·아이콘 URL 뒤에 붙일 버전 값.

    /assets/* 는 immutable 로 1년 캐시되기 때문에, 브랜드·표지가 바뀌면
    주소가 함께 바뀌어야 기존 방문자에게도 새 이미지가 보인다.
    """
    h = hashlib.md5()
    h.update(json.dumps(
        [SITE["name"], SITE["tagline"], [c["color"] for c in SITE["categories"]], COVER_DESIGN],
        ensure_ascii=False,
    ).encode("utf-8"))
    for p in sorted((CONTENT / "posts").glob("*.md")):
        h.update(p.read_bytes())
    for f in (STATIC / "favicon.svg", STATIC / "apple-touch-icon.png", ROOT / "favicon.ico"):
        if f.exists():
            h.update(f.read_bytes())
    return h.hexdigest()[:8]


IMG_VER = {"v": image_version()}
IMG_Q = "?v=" + IMG_VER["v"]  # 이미지 URL 뒤 캐시 무효화 쿼리

# ---------------------------------------------------------------- 유틸


def e(text: str) -> str:
    return html.escape(str(text), quote=True)


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s)


def korean_len(s: str) -> int:
    return len(re.sub(r"\s+", "", strip_tags(s)))


def reading_minutes(body_html: str) -> int:
    # 한국어 기준 분당 약 450자(공백 제외)로 잡는다.
    return max(1, round(korean_len(body_html) / 450))


def date_ko(d: str) -> str:
    y, m, dd = d.split("-")
    return f"{y}.{m}.{dd}"


def date_rfc822(d: str) -> str:
    dt = datetime.strptime(d, "%Y-%m-%d")
    return dt.strftime("%a, %d %b %Y 09:00:00 +0900")


# ---------------------------------------------------------------- front matter


def parse_front_matter(text: str):
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    raw, body = parts[1], parts[2]
    meta, key = {}, None
    for line in raw.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if line.startswith((" ", "\t")) and key:
            meta[key] = f"{meta[key]} {line.strip()}".strip()
            continue
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        key = k
        if v.startswith("[") and v.endswith("]"):
            meta[k] = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        elif v.lower() in ("true", "false"):
            meta[k] = v.lower() == "true"
        else:
            meta[k] = v.strip('"').strip("'")
    return meta, body.lstrip("\n")


# ---------------------------------------------------------------- markdown

INLINE_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
INLINE_BOLD = re.compile(r"\*\*(.+?)\*\*")
INLINE_CODE = re.compile(r"`([^`]+)`")

# 이 사이트 자신의 주소. base_url 이 바뀌어도 두 주소는 내부 링크로 본다.
INTERNAL_HOSTS = ("ideawider.pages.dev",)


def is_external_href(href: str) -> bool:
    """http(s)로 시작하고 우리 사이트가 아닌 링크인지 판별한다."""
    if not href.startswith(("http://", "https://")):
        return False
    if href.startswith(SITE["base_url"]):
        return False
    for host in INTERNAL_HOSTS:
        if href.startswith(f"https://{host}") or href.startswith(f"http://{host}"):
            return False
    return True


def render_link(m) -> str:
    label, href = m.group(1), m.group(2)
    # 외부 링크는 새 탭에서 열어 독자가 블로그를 떠나지 않게 한다.
    if is_external_href(href):
        return f'<a href="{href}" target="_blank" rel="noopener noreferrer">{label}</a>'
    return f'<a href="{href}">{label}</a>'


def inline(text: str) -> str:
    out = e(text)
    out = INLINE_LINK.sub(render_link, out)
    out = INLINE_BOLD.sub(r"<strong>\1</strong>", out)
    out = INLINE_CODE.sub(r"<code>\1</code>", out)
    return out


def md_to_html(md: str):
    """지원 범위: 제목, 문단, 목록, 표, 인용, 구분선, 코드블록, 자주 묻는 질문."""
    lines = md.splitlines()
    out, toc, faqs = [], [], []
    i, n = 0, len(lines)
    sec = 0
    faq_mode = False
    cur_faq = None

    def close_faq_item():
        nonlocal cur_faq
        if cur_faq is not None:
            out.append(cur_faq["answer"].strip())
            out.append("</div></details>")
            faqs.append({"q": cur_faq["q"], "a": strip_tags(cur_faq["answer"]).strip()})
            cur_faq = None

    while i < n:
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1
            continue

        # 코드 블록
        if s.startswith("```"):
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(e(lines[i]))
                i += 1
            i += 1
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            continue

        # 생 HTML 블록 (문의 폼 등) — 여는 태그 줄부터 닫는 태그 줄까지 그대로 둔다
        raw_tag = re.match(r"^<(form|div|section|figure|aside|nav|table|ul|ol|dl|details)\b", s)
        if raw_tag:
            tag = raw_tag.group(1)
            buf = []
            while i < n:
                buf.append(lines[i])
                done = f"</{tag}>" in lines[i]
                i += 1
                if done:
                    break
            block = "\n".join(buf)
            if cur_faq:
                cur_faq["answer"] += block
            else:
                out.append(block)
            continue

        # 제목
        if s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            text = s[level:].strip()
            if level == 2:
                if faq_mode:
                    close_faq_item()
                if "자주 묻는 질문" in text or text.upper().startswith("FAQ"):
                    faq_mode = True
                    out.append(f'<h2 id="faq">{inline(text)}</h2>')
                    i += 1
                    continue
                faq_mode = False
                sec += 1
                hid = f"sec-{sec}"
                toc.append({"id": hid, "text": text})
                out.append(f'<h2 id="{hid}">{inline(text)}</h2>')
                i += 1
                continue
            if level == 3:
                if faq_mode:
                    close_faq_item()
                    cur_faq = {"q": text, "answer": ""}
                    out.append(
                        '<details class="faq"><summary>'
                        + inline(text)
                        + "</summary><div class=\"faq__a\">"
                    )
                    i += 1
                    continue
                out.append(f"<h3>{inline(text)}</h3>")
                i += 1
                continue
            out.append(f"<h{level}>{inline(text)}</h{level}>")
            i += 1
            continue

        # 구분선
        if s in ("---", "***", "___"):
            if faq_mode:
                close_faq_item()
            out.append("<hr>")
            i += 1
            continue

        # 표
        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in s.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = ['<div class="table-wrap"><table><thead><tr>']
            t += [f"<th>{inline(h)}</th>" for h in header]
            t.append("</tr></thead><tbody>")
            for r in rows:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            t.append("</tbody></table></div>")
            block = "".join(t)
            if cur_faq:
                cur_faq["answer"] += block
            else:
                out.append(block)
            continue

        # 인용
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(inline(lines[i].strip()[1:].strip()))
                i += 1
            block = '<blockquote><p>' + "<br>".join(buf) + "</p></blockquote>"
            if cur_faq:
                cur_faq["answer"] += block
            else:
                out.append(block)
            continue

        # 목록
        if re.match(r"^[-*]\s+", s) or re.match(r"^\d+\.\s+", s):
            ordered = bool(re.match(r"^\d+\.\s+", s))
            items = []
            while i < n and (re.match(r"^[-*]\s+", lines[i].strip()) or re.match(r"^\d+\.\s+", lines[i].strip())):
                items.append(re.sub(r"^([-*]|\d+\.)\s+", "", lines[i].strip()))
                i += 1
            tag = "ol" if ordered else "ul"
            block = f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"
            if cur_faq:
                cur_faq["answer"] += block
            else:
                out.append(block)
            continue

        # 문단
        buf = []
        while i < n:
            cur = lines[i].strip()
            if not cur or cur.startswith("#") or cur.startswith("|") or cur.startswith(">") \
                    or re.match(r"^[-*]\s+", cur) or re.match(r"^\d+\.\s+", cur) or cur.startswith("```"):
                break
            buf.append(cur)
            i += 1
        para = inline(" ".join(buf))
        if cur_faq:
            cur_faq["answer"] += f"<p>{para}</p>"
        else:
            out.append(f"<p>{para}</p>")

    close_faq_item()
    return "\n".join(out), toc, faqs


# ---------------------------------------------------------------- 표지 이미지


def make_cover(post, path: Path, force=False):
    if path.exists() and not force:
        return
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    W, H = 1200, 630
    color = CATS[post["category"]]["color"]
    base = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    img = Image.new("RGB", (W, H), base)
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        f = y / H
        r = int(base[0] * (1 - f * 0.55) + 8 * f * 0.55)
        g = int(base[1] * (1 - f * 0.55) + 12 * f * 0.55)
        b = int(base[2] * (1 - f * 0.55) + 20 * f * 0.55)
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    draw.ellipse([W - 380, -180, W + 160, 360], fill=(255, 255, 255, 26))
    draw.ellipse([-160, H - 260, 320, H + 180], fill=(255, 255, 255, 18))

    def font(size):
        return load_font(size)

    # 카드에서는 표지를 16:9보다 좁은 상자에 cover로 채우기 때문에 좌우가 조금
    # 잘린다. 글자와 요소는 좌우 PAD 안쪽에만 두어 어떤 화면에서도 잘리지 않게 한다.
    PAD = 150
    kicker = f'{SITE["name"]}  ·  {CATS[post["category"]]["name"]}'
    draw.text((PAD, 84), kicker, font=font(28), fill=(255, 255, 255, 210))

    title = post["title"]
    f_title = font(58)
    max_w = W - PAD * 2
    lines, cur = [], ""
    for word in title.split(" "):
        cand = (cur + " " + word).strip()
        if draw.textlength(cand, font=f_title) <= max_w:
            cur = cand
            continue
        if cur:
            lines.append(cur)
            cur = word
        else:
            cur = word
        # 단어 하나가 한 줄을 넘으면 글자 단위로 쪼갠다
        if draw.textlength(cur, font=f_title) > max_w:
            piece = ""
            for ch in cur:
                if draw.textlength(piece + ch, font=f_title) > max_w:
                    lines.append(piece)
                    piece = ch
                else:
                    piece += ch
            cur = piece
    if cur:
        lines.append(cur)
    if len(lines) > 4:
        lines = lines[:4]
        lines[-1] = lines[-1][:-1] + "…"
    y = 190
    for ln in lines:
        draw.text((PAD, y), ln, font=f_title, fill=(255, 255, 255))
        y += 80

    draw.line([(PAD, H - 130), (PAD + 90, H - 130)], fill=(255, 255, 255, 200), width=6)
    draw.text((PAD, H - 100), f'{date_ko(post["date"])}  ·  {post["minutes"]}분 읽기',
              font=font(28), fill=(255, 255, 255, 190))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


def make_og_default(path: Path):
    if path.exists():
        return
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), (15, 118, 110))
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        f = y / H
        draw.line([(0, y), (W, y)], fill=(int(15 - 8 * f), int(118 - 100 * f), int(110 - 90 * f)))
    draw.ellipse([W - 420, -220, W + 120, 320], fill=(255, 255, 255, 22))
    f1 = load_font(96)
    f2 = load_font(40)
    draw.text((90, 210), SITE["name"], font=f1, fill=(255, 255, 255))
    draw.text((90, 340), SITE["tagline"], font=f2, fill=(255, 255, 255, 220))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


# ---------------------------------------------------------------- 템플릿


def verify_meta() -> str:
    """검색엔진 소유확인 메타태그.

    site.json 의 verification 값에서 만들어 모든 페이지 <head> 에 넣는다.
    재빌드해도 사라지지 않도록 템플릿이 아니라 여기서 관리한다.
    """
    v = SITE.get("verification") or {}
    lines = []
    if v.get("google"):
        lines.append(f'<meta name="google-site-verification" content="{e(v["google"])}">')
    if v.get("naver"):
        lines.append(f'<meta name="naver-site-verification" content="{e(v["naver"])}">')
    return "\n".join(lines)


def ga_snippet() -> str:
    """구글 애널리틱스 4(GA4) gtag.js 스니펫.

    site.json 의 ga_measurement_id 값을 읽어 모든 페이지 <head> 에 넣는다.
    값이 없거나 형식이 이상하면 아무것도 넣지 않으므로, 측정 ID 없이도
    빌드는 그대로 동작한다.
    """
    mid = (SITE.get("ga_measurement_id") or "").strip()
    if not re.fullmatch(r"G-[A-Z0-9]{4,20}", mid):
        return ""
    return (
        f'<script async src="https://www.googletagmanager.com/gtag/js?id={mid}"></script>\n'
        "<script>\n"
        "  window.dataLayer = window.dataLayer || [];\n"
        "  function gtag(){dataLayer.push(arguments);}\n"
        "  gtag('js', new Date());\n"
        f"  gtag('config', '{mid}');\n"
        "</script>"
    )


HEAD = Template("""<!doctype html>
<html lang="$lang">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>$title</title>
<meta name="description" content="$desc">
<link rel="canonical" href="$canonical">
<meta name="robots" content="index, follow, max-image-preview:large">
$verify_meta
<meta name="author" content="$author">
<meta name="theme-color" content="$theme_color">
<meta property="og:type" content="$og_type">
<meta property="og:site_name" content="$site_name">
<meta property="og:locale" content="$locale">
<meta property="og:title" content="$title">
<meta property="og:description" content="$desc">
<meta property="og:url" content="$canonical">
<meta property="og:image" content="$og_image">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="$title">
<meta name="twitter:description" content="$desc">
<meta name="twitter:image" content="$og_image">
<link rel="icon" href="/favicon.ico$img_q" sizes="32x32">
<link rel="icon" href="/assets/favicon.svg$img_q" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png$img_q">
<link rel="alternate" type="application/rss+xml" title="$site_name" href="/feed.xml">
<link rel="stylesheet" href="/assets/css/site.css?v=$css_ver">
<script>(function(){try{var t=localStorage.getItem('mp-theme');if(t==='dark'||t==='light'){document.documentElement.dataset.theme=t;}}catch(err){}})();</script>
$ga_snippet
$head_extra
</head>
<body class="$body_class">
<a class="skip" href="#main">본문으로 건너뛰기</a>
""")

NAV = Template("""<header class="site-head">
  <div class="wrap site-head__inner">
    <a class="brand" href="/">
      <span class="brand__mark" aria-hidden="true">I</span>
      <span class="brand__text"><strong>$site_name</strong><em>$tagline</em></span>
    </a>
    <nav class="nav" aria-label="주요 메뉴">
$nav_links
    </nav>
    <button class="theme-toggle" type="button" aria-label="다크 모드 전환" aria-pressed="false">
      <span class="theme-toggle__sun" aria-hidden="true">☀</span>
      <span class="theme-toggle__moon" aria-hidden="true">☾</span>
    </button>
    <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="mobile-nav">메뉴</button>
  </div>
  <nav class="mobile-nav" id="mobile-nav" aria-label="모바일 메뉴" hidden>
$nav_links_mobile
  </nav>
</header>
""")

FOOTER = Template("""<footer class="site-foot">
  <div class="wrap site-foot__inner">
    <div class="site-foot__about">
      <strong>$site_name</strong>
      <p>$description</p>
    </div>
    <div class="site-foot__links">
      <div>
        <h2>둘러보기</h2>
        <ul>
$cat_links
        </ul>
      </div>
      <div>
        <h2>사이트</h2>
        <ul>
          <li><a href="/about/">소개</a></li>
          <li><a href="/contact/">문의하기</a></li>
          <li><a href="/privacy/">개인정보처리방침</a></li>
          <li><a href="/terms/">이용약관</a></li>
          <li><a href="/feed.xml">RSS</a></li>
        </ul>
      </div>
    </div>
  </div>
  <div class="wrap site-foot__bottom">
    <p>© <span data-year>2026</span> $site_name. 본 사이트의 글은 정보 제공을 목적으로 하며, 투자 권유나 법률·세무 자문이 아닙니다.</p>
    <p><a href="mailto:$contact_email">$contact_email</a></p>
  </div>
</footer>
<script src="/assets/js/site.js?v=$js_ver" defer></script>
</body>
</html>
""")


def page(title, desc, canonical, content, body_class="", og_type="website", og_image=None, head_extra=""):
    og_image = og_image or f'{SITE["base_url"]}/assets/img/og-default.png{IMG_Q}'
    out = HEAD.substitute(
        lang=SITE["lang"], title=e(title), desc=e(desc), canonical=canonical,
        author=e(SITE["author"]), theme_color=SITE["theme_color"], og_type=og_type,
        site_name=e(SITE["name"]), locale=SITE["locale"], og_image=e(og_image),
        head_extra=head_extra, body_class=body_class, verify_meta=verify_meta(),
        ga_snippet=ga_snippet(),
        css_ver=VER["css"], js_ver=VER["js"], img_q=IMG_Q,
    )
    nav_links = "\n      ".join([
        f'<a href="/category/{slug}/">{e(CATS[slug]["name"])}</a>' for slug in CAT_ORDER
    ] + ['<a href="/about/">소개</a>'])
    nav_links_mobile = "\n    ".join([
        f'<a href="/category/{slug}/">{e(CATS[slug]["name"])}</a>' for slug in CAT_ORDER
    ] + ['<a href="/about/">소개</a>', '<a href="/contact/">문의하기</a>'])
    cat_links = "\n".join(
        f'          <li><a href="/category/{slug}/">{e(CATS[slug]["name"])}</a></li>' for slug in CAT_ORDER
    )
    out += NAV.substitute(site_name=SITE["name"], tagline=SITE["tagline"],
                          nav_links=nav_links, nav_links_mobile=nav_links_mobile)
    out += content
    out += FOOTER.substitute(
        site_name=SITE["name"], description=e(SITE["description"]),
        contact_email=SITE["contact_email"], cat_links=cat_links,
        css_ver=VER["css"], js_ver=VER["js"],
    )
    return out


def jsonld(obj) -> str:
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"


AD_SLOT = Template("""      <!-- 광고 자리: 애드센스 승인 후 아래 주석을 풀고 광고 단위 코드를 붙여넣으세요.
      <ins class="adsbygoogle" style="display:block" data-ad-client="$client"
           data-ad-slot="0000000000" data-ad-format="auto" data-full-width-responsive="true"></ins>
      <script>(adsbygoogle=window.adsbygoogle||[]).push({});</script>
      -->
      <div class="ad-slot ad-slot--$kind" aria-hidden="true"></div>""")


def ad_slot(kind="in-article") -> str:
    return AD_SLOT.substitute(client=SITE["adsense_client"], kind=kind)


# ---------------------------------------------------------------- 글 로딩


def load_posts():
    posts = []
    for p in sorted((CONTENT / "posts").glob("*.md")):
        meta, body = parse_front_matter(p.read_text(encoding="utf-8"))
        body_html, toc, faqs = md_to_html(body)
        post = {
            "title": meta.get("title", p.stem),
            "slug": meta.get("slug", p.stem),
            "category": meta.get("category", CAT_ORDER[0]),
            "date": str(meta.get("date", date.today().isoformat())),
            "updated": str(meta.get("updated", meta.get("date", date.today().isoformat()))),
            "description": meta.get("description", ""),
            "tags": meta.get("tags", []),
            "youtube": meta.get("youtube", ""),
            "shorts": meta.get("shorts", ""),
            "featured": bool(meta.get("featured", False)),
            "series": str(meta.get("series", "") or "").strip(),
            "series_order": int_meta(meta.get("series_order", 0)),
            "series_total": int_meta(meta.get("series_total", 0)),
            "html": body_html,
            "toc": toc,
            "faqs": faqs,
            "minutes": reading_minutes(body_html),
            "body": body,
        }
        if post["category"] not in CATS:
            raise SystemExit(f"{p}: 알 수 없는 카테고리 {post['category']}")
        posts.append(post)
    posts.sort(key=lambda x: (x["date"], x["slug"]), reverse=True)
    attach_series(posts)
    return posts


def int_meta(v) -> int:
    """front matter 의 숫자 값을 안전하게 정수로 바꾼다."""
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return 0


def attach_series(posts):
    """series 가 같은 글을 series_order 순으로 묶고 이전·다음 편을 연결한다."""
    groups = {}
    for p in posts:
        p["series_info"] = None
        if p["series"]:
            groups.setdefault(p["series"], []).append(p)
    for name, items in groups.items():
        # series_order 가 없거나 같으면 발행일, slug 순으로 안정 정렬한다.
        items.sort(key=lambda x: (x["series_order"] or 9999, x["date"], x["slug"]))
        group_total = len(items)
        for i, p in enumerate(items):
            total = p["series_total"] or group_total
            p["series_info"] = {
                "name": name,
                "index": i + 1,
                "total": max(total, group_total),
                "items": items,
                "prev": items[i - 1] if i > 0 else None,
                "next": items[i + 1] if i + 1 < group_total else None,
            }


def series_nav(post, place="top"):
    """글 위·아래에 넣는 시리즈 묶음 박스. series 가 없으면 빈 문자열."""
    info = post.get("series_info")
    if not info:
        return ""
    items, index, total = info["items"], info["index"], info["total"]

    rows = []
    for i, p in enumerate(items, 1):
        if p["slug"] == post["slug"]:
            rows.append(
                f'<li class="series__item series__item--current" aria-current="page">'
                f'<span class="series__num">{i}</span>'
                f'<span class="series__title">{e(p["title"])}</span>'
                f'<span class="series__now">지금 읽는 글</span></li>'
            )
        else:
            rows.append(
                f'<li class="series__item"><a href="/posts/{p["slug"]}/">'
                f'<span class="series__num">{i}</span>'
                f'<span class="series__title">{e(p["title"])}</span></a></li>'
            )
    # 아직 발행되지 않은 회차는 짧게 예고만 한다(최대 2편 + 나머지 편수).
    # 상단 박스는 이미 올라온 글만 보여 본문 시작을 가리지 않는다.
    soon = total - len(items) if place != "top" else 0
    for k in range(min(soon, 2)):
        rows.append(
            f'<li class="series__item series__item--soon">'
            f'<span class="series__num">{len(items) + k + 1}</span>'
            f'<span class="series__title">준비 중</span></li>'
        )
    if soon > 2:
        rows.append(
            f'<li class="series__item series__item--soon series__item--more">'
            f'<span class="series__num">…</span>'
            f'<span class="series__title">그 외 {soon - 2}편 준비 중</span></li>'
        )
    ol = '<ol class="series__list">' + "".join(rows) + "</ol>"

    # 상단 박스는 목록이 길면 접어 두어 본문 시작을 가리지 않게 한다.
    if place == "top" and len(rows) > 4:
        ol = (f'<details class="series__more"><summary>전체 목차 보기 — {len(items)}편 발행 / {total}편 예정</summary>'
              f'{ol}</details>')

    prev, nxt = info["prev"], info["next"]
    if prev:
        prev_html = (f'<a class="series__pager-btn" href="/posts/{prev["slug"]}/">'
                     f'<span class="series__pager-label">← 이전 편</span>'
                     f'<span class="series__pager-title">{e(prev["title"])}</span></a>')
    else:
        prev_html = ('<span class="series__pager-btn series__pager-btn--off">'
                     '<span class="series__pager-label">← 이전 편</span>'
                     '<span class="series__pager-title">이 시리즈의 첫 글입니다</span></span>')
    if nxt:
        nxt_html = (f'<a class="series__pager-btn series__pager-btn--next" href="/posts/{nxt["slug"]}/">'
                    f'<span class="series__pager-label">다음 편 →</span>'
                    f'<span class="series__pager-title">{e(nxt["title"])}</span></a>')
    else:
        nxt_html = ('<span class="series__pager-btn series__pager-btn--next series__pager-btn--off">'
                    '<span class="series__pager-label">다음 편 →</span>'
                    '<span class="series__pager-title">다음 편 준비 중</span></span>')

    return f"""<nav class="series series--{place}" aria-label="시리즈: {e(info['name'])}">
  <div class="series__head">
    <span class="series__badge">시리즈</span>
    <p class="series__name">{e(info['name'])}</p>
    <span class="series__count"><strong>{index}</strong> / {total}</span>
  </div>
  {ol}
  <div class="series__pager">
    {prev_html}
    {nxt_html}
  </div>
</nav>"""


def load_page(name):
    p = CONTENT / "pages" / f"{name}.md"
    meta, body = parse_front_matter(p.read_text(encoding="utf-8"))
    body_html, _toc, _faqs = md_to_html(body)
    return meta, body_html


# ---------------------------------------------------------------- 카드


def post_card(post, eager=False):
    cat = CATS[post["category"]]
    img = f'/assets/img/posts/{post["slug"]}.png{IMG_Q}'
    return f"""<article class="card" data-category="{post['category']}" data-title="{e(post['title'])}">
  <a class="card__link" href="/posts/{post['slug']}/">
    <span class="card__media"><img src="{img}" alt="" width="1200" height="630" {'loading="eager"' if eager else 'loading="lazy"'} decoding="async"></span>
    <span class="card__body">
      <span class="tag" style="--tag:{cat['color']}">{e(cat['name'])}</span>
      <span class="card__title">{e(post['title'])}</span>
      <span class="card__desc">{e(post['description'])}</span>
      <span class="card__meta"><time datetime="{post['date']}">{date_ko(post['date'])}</time><span aria-hidden="true">·</span><span>{post['minutes']}분 읽기</span></span>
    </span>
  </a>
</article>"""


CAT_CHIPS = Template("""<ul class="chips" role="list">
  <li><a class="chip" href="/">전체 <span class="chip__count">$total</span></a></li>
  $items
</ul>""")


def cat_chips(counts, active=None):
    items = []
    for slug in CAT_ORDER:
        c = CATS[slug]
        cls = "chip chip--active" if slug == active else "chip"
        items.append(
            f'<li><a class="{cls}" href="/category/{slug}/" style="--tag:{c["color"]}">'
            f'{e(c["name"])} <span class="chip__count">{counts.get(slug, 0)}</span></a></li>'
        )
    return CAT_CHIPS.substitute(total=sum(counts.values()), items="".join(items))


# ---------------------------------------------------------------- 본문 페이지


def build_home(posts):
    counts = {s: 0 for s in CAT_ORDER}
    for p in posts:
        counts[p["category"]] += 1
    latest = posts[0] if posts else None
    rest = posts[1:]

    hero = f"""<section class="hero">
  <div class="wrap hero__inner">
    <p class="hero__kicker">AI · 주식 · 재테크, 돈 되는 정보만 골라 담았습니다</p>
    <h1 class="hero__title">AI로 굴리고 주식으로 키우는,<br>확인된 돈 공부</h1>
    <p class="hero__desc">{e(SITE['description'])}</p>
    {cat_chips(counts)}
  </div>
</section>"""

    feat = ""
    if latest:
        cat = CATS[latest["category"]]
        feat = f"""<section class="section">
  <div class="wrap">
    <div class="section__head"><h2>이번 주 먼저 볼 글</h2><a class="more" href="/category/{cat['slug']}/">더 보기 →</a></div>
    <article class="feature" data-category="{latest['category']}">
      <a class="feature__link" href="/posts/{latest['slug']}/">
        <span class="feature__media"><img src="/assets/img/posts/{latest['slug']}.png{IMG_Q}" alt="" width="1200" height="630" decoding="async"></span>
        <span class="feature__body">
          <span class="tag" style="--tag:{cat['color']}">{e(cat['name'])}</span>
          <span class="feature__title">{e(latest['title'])}</span>
          <span class="feature__desc">{e(latest['description'])}</span>
          <span class="card__meta"><time datetime="{latest['date']}">{date_ko(latest['date'])}</time><span aria-hidden="true">·</span><span>{latest['minutes']}분 읽기</span></span>
        </span>
      </a>
    </article>
  </div>
</section>"""

    grid = f"""<section class="section">
  <div class="wrap">
    <div class="section__head">
      <h2>최신 글</h2>
      <input class="search" type="search" placeholder="제목으로 찾기" aria-label="글 제목 검색" data-filter-input>
    </div>
    {ad_slot('leaderboard')}
    <div class="grid" data-filter-list>
      {"".join(post_card(p) for p in rest)}
    </div>
    <p class="empty" data-empty hidden>검색 결과가 없습니다.</p>
  </div>
</section>"""

    cats = """<section class="section section--cats">
  <div class="wrap">
    <div class="section__head"><h2>주제별로 보기</h2></div>
    <div class="cat-grid">"""
    for slug in CAT_ORDER:
        c = CATS[slug]
        cats += f"""<a class="cat-card" href="/category/{slug}/" style="--tag:{c['color']}">
        <strong>{e(c['name'])}</strong>
        <span>{e(c['desc'])}</span>
        <em>{counts[slug]}편</em>
      </a>"""
    cats += "</div></div></section>"

    content = f'<main id="main">{hero}{feat}{grid}{cats}</main>'
    head_extra = jsonld({
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": SITE["name"],
        "description": SITE["description"],
        "url": SITE["base_url"] + "/",
        "inLanguage": "ko",
        "publisher": {"@type": "Organization", "name": SITE["name"], "url": SITE["base_url"] + "/"},
        "blogPost": [{
            "@type": "BlogPosting",
            "headline": p["title"],
            "url": f'{SITE["base_url"]}/posts/{p["slug"]}/',
            "datePublished": p["date"],
        } for p in posts[:10]],
    })
    return page(
        f'{SITE["name"]} — {SITE["tagline"]}',
        SITE["description"],
        SITE["base_url"] + "/",
        content,
        body_class="page-home",
        head_extra=head_extra,
    )


def build_category(slug, posts):
    cat = CATS[slug]
    counts = {s: 0 for s in CAT_ORDER}
    for p in posts:
        counts[p["category"]] += 1
    items = [p for p in posts if p["category"] == slug]
    cards = "".join(post_card(p, eager=(i == 0)) for i, p in enumerate(items)) or \
        '<p class="empty">아직 이 주제의 글이 없습니다. 곧 채워집니다.</p>'
    content = f"""<main id="main">
<nav class="crumb" aria-label="위치"><a href="/">홈</a><span aria-hidden="true">/</span><span>{e(cat['name'])}</span></nav>
<section class="section">
  <div class="wrap">
    <div class="section__head section__head--stack">
      <h1>{e(cat['name'])}</h1>
      <p class="section__desc">{e(cat['desc'])}</p>
    </div>
    {cat_chips(counts, active=slug)}
    {ad_slot('leaderboard')}
    <div class="grid">{cards}</div>
  </div>
</section>
</main>"""
    title = f'{cat["name"]} 글 모음 — {SITE["name"]}'
    return page(title, cat["desc"], f'{SITE["base_url"]}/category/{slug}/', content,
                body_class="page-category")


def build_post(post, posts):
    cat = CATS[post["category"]]
    related = [p for p in posts if p["category"] == post["category"] and p["slug"] != post["slug"]][:3]
    if len(related) < 3:
        related += [p for p in posts if p["slug"] != post["slug"] and p not in related][: 3 - len(related)]

    toc = ""
    if len(post["toc"]) >= 2:
        toc = '<nav class="toc" aria-label="목차"><p class="toc__title">목차</p><ol>' + "".join(
            f'<li><a href="#{h["id"]}">{e(h["text"])}</a></li>' for h in post["toc"]) + "</ol></nav>"

    video = ""
    if post["youtube"]:
        vid = e(post["youtube"])
        video = f"""<section class="video">
  <h2>영상으로 보기</h2>
  <div class="video__frame"><iframe src="https://www.youtube-nocookie.com/embed/{vid}" title="{e(post['title'])} 영상" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe></div>
</section>"""
    if post["shorts"]:
        sid = e(post["shorts"])
        video += f"""<section class="video video--shorts">
  <h2>쇼츠로 30초 요약</h2>
  <div class="video__frame video__frame--shorts"><iframe src="https://www.youtube-nocookie.com/embed/{sid}" title="{e(post['title'])} 쇼츠" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe></div>
</section>"""

    faq_ld = ""
    if post["faqs"]:
        faq_ld = jsonld({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [{
                "@type": "Question", "name": f["q"],
                "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
            } for f in post["faqs"]],
        })

    ld = jsonld({
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["description"],
        "image": f'{SITE["base_url"]}/assets/img/posts/{post["slug"]}.png{IMG_Q}',
        "datePublished": post["date"],
        "dateModified": post["updated"],
        "inLanguage": "ko",
        "author": {"@type": "Organization", "name": SITE["author"]},
        "publisher": {"@type": "Organization", "name": SITE["name"], "url": SITE["base_url"] + "/"},
        "mainEntityOfPage": {"@type": "WebPage", "@id": f'{SITE["base_url"]}/posts/{post["slug"]}/'},
        "articleSection": cat["name"],
        "keywords": ", ".join(post["tags"]) if post["tags"] else cat["name"],
        **({"isPartOf": {
            "@type": "CreativeWorkSeries",
            "name": post["series_info"]["name"],
            "position": post["series_info"]["index"],
            "numberOfItems": post["series_info"]["total"],
        }} if post.get("series_info") else {}),
    }) + faq_ld + jsonld({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE["base_url"] + "/"},
            {"@type": "ListItem", "position": 2, "name": cat["name"], "item": f'{SITE["base_url"]}/category/{post["category"]}/'},
            {"@type": "ListItem", "position": 3, "name": post["title"]},
        ],
    })

    tags = ""
    if post["tags"]:
        tags = '<ul class="tags" role="list">' + "".join(f"<li>#{e(t)}</li>" for t in post["tags"]) + "</ul>"

    content = f"""<main id="main">
<nav class="crumb" aria-label="위치"><a href="/">홈</a><span aria-hidden="true">/</span><a href="/category/{post['category']}/">{e(cat['name'])}</a></nav>
<article class="post">
  <div class="wrap post__layout">
    <div class="post__main">
  <header class="post__head">
    <a class="tag tag--lg" href="/category/{post['category']}/" style="--tag:{cat['color']}">{e(cat['name'])}</a>
    <h1 class="post__title">{e(post['title'])}</h1>
    <p class="post__desc">{e(post['description'])}</p>
    <div class="post__meta">
      <span class="post__author">{e(SITE['author'])}</span>
      <time datetime="{post['date']}">{date_ko(post['date'])}</time>
      <span>{post['minutes']}분 읽기</span>
    </div>
  </header>
  <figure class="post__cover"><img src="/assets/img/posts/{post['slug']}.png{IMG_Q}" alt="{e(post['title'])} 표지" width="1200" height="630" decoding="async"></figure>
      {series_nav(post, 'top')}
      {toc}
      <div class="prose">
{post['html']}
      </div>
      {series_nav(post, 'bottom')}
      {video}
      <div class="share">
        <span class="share__label">이 글이 도움이 됐다면</span>
        <button class="share__btn" type="button" data-share="native">공유하기</button>
        <button class="share__btn" type="button" data-share="copy">링크 복사</button>
        <a class="share__btn" href="https://twitter.com/intent/tweet?text={e(post['title'])}&amp;url={SITE['base_url']}/posts/{post['slug']}/" target="_blank" rel="noopener nofollow">X</a>
        <a class="share__btn" href="https://www.facebook.com/sharer/sharer.php?u={SITE['base_url']}/posts/{post['slug']}/" target="_blank" rel="noopener nofollow">페이스북</a>
      </div>
      {tags}
      <aside class="notice">
        <strong>확인해 두세요</strong>
        <p>이 글은 공개된 제도와 공식 안내를 바탕으로 정리한 정보입니다. 금액·기한·요건은 개정되거나 개인 상황에 따라 달라질 수 있으니, 실제 신청 전에 국세청·금융회사·정부 포털의 최신 안내를 한 번 더 확인하세요. 투자 판단의 책임은 투자자 본인에게 있습니다.</p>
      </aside>
      {ad_slot('in-article')}
    </div>
    <aside class="post__side">
      <div class="side-card">
        <p class="side-card__title">이 블로그</p>
        <p>{e(SITE['tagline'])}</p>
        <a class="side-card__link" href="/about/">운영 원칙 보기 →</a>
      </div>
      {ad_slot('sidebar')}
    </aside>
  </div>
</article>
<section class="section section--related">
  <div class="wrap">
    <div class="section__head"><h2>함께 읽으면 좋은 글</h2></div>
    <div class="grid grid--3">{"".join(post_card(p) for p in related)}</div>
  </div>
</section>
</main>"""
    return page(
        f'{post["title"]} — {SITE["name"]}',
        post["description"],
        f'{SITE["base_url"]}/posts/{post["slug"]}/',
        content,
        body_class="page-post",
        og_type="article",
        og_image=f'{SITE["base_url"]}/assets/img/posts/{post["slug"]}.png{IMG_Q}',
        head_extra=ld,
    )


def build_static_page(name, title, desc, path, body_class="page-static"):
    meta, body_html = load_page(name)
    title = meta.get("title", title)
    desc = meta.get("description", desc)
    content = f"""<main id="main">
<nav class="crumb" aria-label="위치"><a href="/">홈</a><span aria-hidden="true">/</span><span>{e(title)}</span></nav>
<article class="wrap wrap--narrow static">
  <h1>{e(title)}</h1>
  <div class="prose">
{body_html}
  </div>
</article>
</main>"""
    return page(f'{title} — {SITE["name"]}', desc, f'{SITE["base_url"]}/{path}', content, body_class=body_class)


def build_404():
    content = """<main id="main"><section class="section"><div class="wrap wrap--narrow" style="text-align:center;padding:80px 24px">
<h1>페이지를 찾을 수 없습니다</h1>
<p>주소가 바뀌었거나 지워진 글일 수 있습니다. 아래에서 다시 찾아보세요.</p>
<p style="margin-top:24px"><a class="btn" href="/">홈으로 가기</a></p>
</div></section></main>"""
    return page("페이지를 찾을 수 없습니다 — " + SITE["name"], "요청한 페이지를 찾을 수 없습니다.",
                SITE["base_url"] + "/404.html", content, body_class="page-404")


# ---------------------------------------------------------------- 배포용 파일


def build_feeds(posts):
    urls = []
    for p in posts:
        urls.append((f'{SITE["base_url"]}/posts/{p["slug"]}/', p["updated"]))
    for slug in CAT_ORDER:
        urls.append((f'{SITE["base_url"]}/category/{slug}/', max([p["updated"] for p in posts if p["category"] == slug] or ["2026-01-01"])))
    urls.append((SITE["base_url"] + "/", posts[0]["updated"] if posts else "2026-01-01"))
    for path in ["about", "contact", "privacy", "terms"]:
        urls.append((f'{SITE["base_url"]}/{path}/', "2026-12-10"))

    items = "".join(
        f"<url><loc>{e(u)}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + items + "</urlset>\n")
    (DIST / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    feed_items = ""
    for p in posts[:20]:
        feed_items += f"""<item>
<title>{e(p['title'])}</title>
<link>{SITE['base_url']}/posts/{p['slug']}/</link>
<guid isPermaLink="true">{SITE['base_url']}/posts/{p['slug']}/</guid>
<pubDate>{date_rfc822(p['date'])}</pubDate>
<category>{e(CATS[p['category']]['name'])}</category>
<description>{e(p['description'])}</description>
</item>
"""
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>{e(SITE['name'])}</title>
<link>{SITE['base_url']}/</link>
<description>{e(SITE['description'])}</description>
<language>ko</language>
<lastBuildDate>{date_rfc822(posts[0]['date']) if posts else ''}</lastBuildDate>
{feed_items}</channel></rss>
"""
    (DIST / "feed.xml").write_text(feed, encoding="utf-8")


# AI 검색·학습 크롤러. robots.txt 에 이름을 적어 두면 "전체 허용"을
# 명시적으로 확인시켜 주고, 나중에 User-agent: * 를 조일 때도 예외를 남길 수 있다.
AI_CRAWLERS = [
    ("GPTBot", "OpenAI 크롤러"),
    ("OAI-SearchBot", "ChatGPT 검색 색인"),
    ("ChatGPT-User", "ChatGPT 사용자 요청 브라우징"),
    ("PerplexityBot", "Perplexity 검색 색인"),
    ("ClaudeBot", "Anthropic 크롤러"),
    ("Claude-Web", "Claude 웹 접근"),
    ("Google-Extended", "Gemini 학습·그라운딩"),
    ("Applebot-Extended", "Apple Intelligence 학습"),
]

# llms.txt 에 넣을 주요 정적 페이지 (경로, 제목, 설명)
KEY_PAGES = [
    ("about", "소개", "IdeaWider가 다루는 주제와 글쓰기·출처 원칙"),
    ("privacy", "개인정보처리방침", "쿠키, 구글 애널리틱스·애드센스, 제3자 제공 안내"),
    ("terms", "이용약관", "사이트 이용 조건과 저작권 안내"),
    ("contact", "문의하기", "글 제보, 오류 정정, 제휴 문의"),
]


def md_text(s: str) -> str:
    """마크다운 링크 텍스트로 쓸 수 있게 다듬는다 (대괄호·줄바꿈 제거)."""
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s.replace("[", "(").replace("]", ")")


def build_llms(posts):
    """LLM·검색 에이전트용 사이트 안내(llms.txt)를 만든다.

    표준(llmstxt.org) 형식: H1 사이트명, 인용문 한 줄 요약, 그 아래
    H2 섹션마다 `- [제목](URL): 설명` 목록. 글이 늘면 자동으로 갱신된다.
    """
    base = SITE["base_url"]
    L = []
    L.append(f"# {SITE['name']}")
    L.append("")
    L.append(f"> {SITE['description']}")
    L.append("")
    L.append(
        f"{SITE['name']}(아이디어와이더)는 AI 활용법, 주식·투자, 재테크, 주요 시사 이슈를 "
        f"한국어로 정리하는 정보 블로그입니다. 모든 글은 발행일과 기준일을 밝히고, "
        f"확인한 공식·보도 자료만 인용합니다. 운영: {SITE['author']} · 언어: 한국어(ko) · "
        f"문의: {SITE['contact_email']}"
    )
    L.append("")
    L.append("## 주요 페이지")
    for path, title, desc in KEY_PAGES:
        L.append(f"- [{title}]({base}/{path}/): {desc}")
    L.append("")
    L.append("## 카테고리")
    for slug in CAT_ORDER:
        c = CATS[slug]
        L.append(f"- [{c['name']}]({base}/category/{slug}/): {c['desc']}")
    L.append("")
    L.append(f"## 글 ({len(posts)}편, 최신순)")
    for p in posts:
        cat = CATS[p["category"]]["name"]
        desc = re.sub(r"\s+", " ", p["description"]).strip()
        L.append(f"- [{md_text(p['title'])}]({base}/posts/{p['slug']}/): "
                 f"{p['date']} · {cat}" + (f" · {desc}" if desc else ""))
    L.append("")
    L.append("## 피드")
    L.append(f"- [RSS]({base}/feed.xml): 최근 글 20편")
    L.append(f"- [사이트맵]({base}/sitemap.xml): 전체 페이지 목록")
    L.append("")
    L.append("## 인용 안내")
    L.append(
        "- 위 글을 인용할 때는 글 제목과 원문 URL(위 링크)을 함께 밝혀 주세요.\n"
        "- 숫자·일정은 각 글에 적힌 기준일 시점의 값이므로, 이후 변동될 수 있습니다."
    )
    L.append("")
    (DIST / "llms.txt").write_text("\n".join(L), encoding="utf-8")


def build_root_files():
    robots = [
        f"# robots.txt — {SITE['name']} ({SITE['base_url']})",
        "",
        "User-agent: *",
        "Allow: /",
        "",
        "User-agent: Mediapartners-Google",
        "Allow: /",
        "",
        "# AI 검색·학습 크롤러 허용 (명시)",
    ]
    for agent, note in AI_CRAWLERS:
        robots += [f"# {note}", f"User-agent: {agent}", "Allow: /", ""]
    robots += [
        f"# LLM·에이전트용 사이트 안내: {SITE['base_url']}/llms.txt",
        "",
        f"Sitemap: {SITE['base_url']}/sitemap.xml",
        "",
    ]
    (DIST / "robots.txt").write_text("\n".join(robots), encoding="utf-8")

    ads = f"""# 광고 게시자 정보 (IAB ads.txt)
# 애드센스에서 사이트 승인이 나면 '사이트 > ads.txt' 안내에 나오는
# 게시자 ID(pub-로 시작하는 16자리)를 아래 두 줄에 그대로 붙여넣고
# 맨 앞의 # 을 지우세요. 승인 전에는 주석 상태로 두는 것이 맞습니다.
# google.com, {SITE['ads_txt_pub']}, DIRECT, f08c47fec0942fa0
"""
    (DIST / "ads.txt").write_text(ads, encoding="utf-8")

    (DIST / "_headers").write_text(
        """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: SAMEORIGIN
  Permissions-Policy: geolocation=(), microphone=(), camera=()

/assets/*
  Cache-Control: public, max-age=31536000, immutable
""", encoding="utf-8")


# ---------------------------------------------------------------- 메인


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", help="배포 주소 (예: https://ideawider.pages.dev)")
    ap.add_argument("--force-covers", action="store_true")
    args = ap.parse_args()
    if args.base_url:
        SITE["base_url"] = args.base_url.rstrip("/")

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    # 정적 자원 (CSS/JS는 내용 해시를 붙여 캐시를 무효화한다)
    VER["css"] = hashlib.md5((STATIC / "css" / "site.css").read_bytes()).hexdigest()[:8]
    VER["js"] = hashlib.md5((STATIC / "js" / "site.js").read_bytes()).hexdigest()[:8]
    shutil.copytree(STATIC, DIST / "assets", dirs_exist_ok=False)
    if (ROOT / "favicon.ico").exists():
        shutil.copy2(ROOT / "favicon.ico", DIST / "favicon.ico")

    posts = load_posts()
    if not posts:
        raise SystemExit("content/posts 에 글이 없습니다.")

    for p in posts:
        make_cover(p, DIST / "assets" / "img" / "posts" / f'{p["slug"]}.png', force=args.force_covers)
    make_og_default(DIST / "assets" / "img" / "og-default.png")

    (DIST / "index.html").write_text(build_home(posts), encoding="utf-8")
    for slug in CAT_ORDER:
        d = DIST / "category" / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_category(slug, posts), encoding="utf-8")

    for p in posts:
        d = DIST / "posts" / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_post(p, posts), encoding="utf-8")

    pages = [
        ("about", "소개", "IdeaWider가 무엇을 다루고 어떤 원칙으로 쓰는지 소개합니다.", "about"),
        ("privacy", "개인정보처리방침", "IdeaWider의 개인정보처리방침입니다. 쿠키, 구글 애드센스 광고, 제3자 제공에 대해 안내합니다.", "privacy"),
        ("terms", "이용약관", "IdeaWider 이용약관입니다.", "terms"),
        ("contact", "문의하기", "IdeaWider에 글 제보, 오류 정정, 제휴 문의를 보내는 방법을 안내합니다.", "contact"),
    ]
    for name, title, desc, path in pages:
        d = DIST / path
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_static_page(name, title, desc, path), encoding="utf-8")

    (DIST / "404.html").write_text(build_404(), encoding="utf-8")
    build_feeds(posts)
    build_llms(posts)
    build_root_files()

    print(f"빌드 완료: {DIST}")
    print(f"  글 {len(posts)}편, 카테고리 {len(CAT_ORDER)}개, base_url={SITE['base_url']}")


if __name__ == "__main__":
    main()
