# IdeaWider — AI·주식·재테크 정보 블로그

AI 활용, 주식·투자, 연금·ISA 세액공제·지원금 정보를 다루는 **정적 블로그**입니다.
빌드 결과물(`dist/`)을 그대로 커밋해 두기 때문에 Cloudflare Pages에서 프레임워크 없이 바로 서빙됩니다.
서버비 0원, 빌드 실패 위험 0에 가깝게 설계했습니다.

- 운영 주소: https://ideawider.pages.dev
- 저장소: https://github.com/vocalstars/money-tips-blog

## 구조

```
build.py                 # 사이트 생성기 (파이썬 표준 라이브러리 + Pillow 선택)
site.json                # 사이트 이름, 소개, 연락 이메일, 카테고리, 광고 ID
content/
  posts/*.md             # 글 (front matter + 마크다운)
  pages/*.md             # 소개 / 개인정보처리방침 / 이용약관 / 문의
static/                  # CSS, JS, favicon, apple-touch-icon
dist/                    # 빌드 결과물 (커밋 대상 — 이 폴더가 배포되는 폴더)
```

## 빌드

```bash
python3 build.py                                  # dist/ 생성
python3 build.py --base-url https://내도메인.com   # 도메인 바꿀 때
python3 build.py --force-covers                   # 표지 이미지 다시 생성
```

`build.py`는 글마다 1200×630 표지 이미지를 `dist/assets/img/posts/<slug>.png`로 만듭니다.
Pillow가 없으면 이미지 생성만 건너뜁니다.

**글을 추가한 뒤에는 반드시 `python3 build.py`를 다시 돌리고 `dist/`까지 함께 커밋하세요.**
(Cloudflare Pages가 `dist/`를 그대로 올리기 때문에, 빌드를 안 돌리면 새 글이 배포되지 않습니다.)

## 글 쓰는 법

`content/posts/`에 `.md` 파일을 추가합니다.

```markdown
---
title: "글 제목"
slug: "url-slug"
category: money           # ai | stock | money
date: 2026-12-10
updated: 2026-12-10
description: "검색 결과에 나갈 1~2문장 요약 (80~150자)"
tags: [연금저축, 세액공제]
youtube: ""               # 유튜브 영상 ID (예: dQw4w9WgXcQ) — 비우면 영상 영역이 나오지 않습니다
shorts: ""                # 쇼츠 ID — 9:16 비율로 들어갑니다
featured: false
series: "01. 주식시장과 주가의 원리"   # 시리즈 이름 — 비우면 일반 글
series_order: 1                       # 시리즈 안에서의 회차 (1부터)
series_total: 10                      # 시리즈 전체 편수 (선택)
---

본문은 마크다운입니다. `## 소제목`은 자동으로 목차에 들어갑니다.
```

`series`를 채우면 같은 값을 가진 글끼리 `series_order` 순으로 묶여, 글 상단(표지와 목차 사이)과 본문 하단(참고 및 출처 아래)에 시리즈 박스가 붙습니다. 박스에는 시리즈명, 현재 회차(`1 / 10`), 발행된 글 목록(현재 글 강조), 이전 편·다음 편 버튼이 들어가고, 다음 편이 아직 없으면 "다음 편 준비 중"으로 표시됩니다. `series`가 없는 글은 지금까지와 똑같이 렌더링됩니다.

본문에서 지원하는 문법: `##`/`###` 제목, 문단, `-`/`1.` 목록, `| 표 |`, `>` 인용, `---`, 코드블록, `**굵게**`, `[링크](주소)`.

카테고리는 `site.json`의 `categories`에서 정합니다. 지금은 `ai`(AI 활용) · `stock`(주식·투자) · `money`(재테크·인사이트) · `issue`(이슈·시사) 네 축이고, 여기에 항목을 추가하면 메뉴·홈·카테고리 페이지·표지 색·사이트맵·RSS에 자동 반영됩니다.

`## 자주 묻는 질문` 아래에 `### 질문`을 쓰면 자동으로 접이식 FAQ가 되고, 구글 FAQ 구조화 데이터(FAQPage)도 함께 생성됩니다.

### 유튜브·쇼츠 연결

글 front matter의 `youtube:`에 영상 ID만 넣으면 본문 아래에 16:9 임베드가,
`shorts:`에 넣으면 9:16 쇼츠 임베드가 들어갑니다. 임베드는 `youtube-nocookie.com` 도메인을 씁니다.
영상 설명란에는 글 주소를, 글에는 영상 ID를 넣으면 서로 유입이 됩니다.

## 애드센스 신청 순서

1. 사이트가 정상 접속되는지 확인 (홈, 글, 소개, 개인정보처리방침, 문의)
2. `site.json`의 `adsense_client` 값을 실제 게시자 ID로 교체
   (`build.py`의 `AD_SLOT` 주석 안내대로 광고 단위 `<ins>` 코드도 함께 넣으면 됩니다)
3. `dist/ads.txt`의 주석을 풀고 `pub-...` 값을 실제 게시자 ID로 교체 후 재빌드
4. 애드센스에서 사이트 추가 → 소유 확인(애드센스가 주는 `googleXXXX.html` 파일을 `dist/`에 넣거나,
   `<head>`에 확인 스크립트 삽입) → 심사 요청
5. 승인 전에는 광고 코드를 넣지 않아도 됩니다. 광고 자리는 빈 여백으로 확보되어 있습니다.

## 배포 (Cloudflare Pages)

- 프로젝트: `ideawider` (저장소 `vocalstars/money-tips-blog`의 `main` 브랜치에 연결)
- Production branch: `main`
- Framework preset: **None**
- Build command: *(비움)*
- Build output directory: **dist**

`main`에 push하면 자동으로 다시 배포됩니다.

## 검증 체크리스트

- [ ] `/`, `/posts/<slug>/`, `/category/<slug>/`, `/about/`, `/privacy/`, `/contact/`, `/terms/` 200 응답
- [ ] `/sitemap.xml`, `/robots.txt`, `/ads.txt`, `/feed.xml` 200 응답
- [ ] 모바일 화면에서 표가 가로로 넘치지 않고 스크롤되는지
- [ ] 다크 모드 전환 후 새로고침해도 유지되는지
- [ ] 공유 버튼(링크 복사) 동작
- [ ] 문의 폼이 메일 앱을 여는지
