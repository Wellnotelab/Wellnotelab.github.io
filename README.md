# WellNote Lab (`wellnotelab.github.io`)

성분·함량·기준으로 읽는 영양제 · 스킨케어 · 헤어케어 비교 매거진의 정적 사이트입니다.
Python 표준 라이브러리만으로 동작하는 자체 생성기(`build.py`)로 `content/ko/*.md` · `content/en/*.md` 를
`dist/` HTML 로 빌드하고, GitHub Actions 가 GitHub Pages 로 배포합니다.

- 한국어 홈: `/` · 영어 홈: `/en/`
- 한국어 글: `/ko/<slug>/` · 영어 글: `/en/<slug>/`
- 카테고리: `/ko/category/<slug>/`, `/en/category/<slug>/`

## 글을 올리는 도구(피클 등)가 지킬 것

- `ads/ads.json` 은 관리자 화면이 저장하는 파일입니다. 손대거나 지우지 마세요. 광고는 글이 아니라 이 파일에서 정합니다.
- 작업 전에 항상 `git pull origin main` 을 먼저 하고, `main` 에만 푸시하세요. 강제 푸시(`-f`)는 하지 마세요.
- `main` 에 푸시하면 GitHub Actions 가 빌드해 `gh-pages` 에 올립니다. `gh-pages` 에 직접 푸시할 필요가 없습니다.
- 글 중간 광고 자리는 본문에 `<!-- AD_SLOT -->` 한 줄로 표시합니다. 없으면 가운데 소제목 앞에 자동으로 들어갑니다.

## 폴더 구조

```
wellnotelab-blog/
├── build.py                 # 정적 사이트 생성기 (표준 라이브러리만 사용)
├── site.config.json         # 사이트 URL · 브랜드 · AdSense · 검색 인증 키
├── content/
│   ├── ko/*.md              # 한국어 글/페이지 (front matter + Markdown)
│   └── en/*.md              # 영어 글/페이지
├── templates/               # base / home / post / page / category / notfound / admin
├── static/assets/           # dist/assets 로 그대로 복사 (css, js, img)
├── tools/
│   ├── make_og_images.py    # OG 미리보기 이미지 생성 (선택, Pillow 필요)
│   └── verify.py            # 빌드 결과 검증 (링크·hreflang·JSON-LD·sitemap·RSS)
├── .github/workflows/pages.yml
└── dist/                    # 빌드 결과 (git 추적 제외, Actions 가 생성)
```

## 로컬 빌드 & 검증

```bash
cd wellnotelab-blog
python3 build.py          # dist/ 재생성
python3 tools/verify.py   # 링크·hreflang·canonical·JSON-LD·sitemap·RSS 검증
# 로컬 미리보기
python3 -m http.server 8000 -d dist
```

## 글 추가하기

`content/ko/` 또는 `content/en/` 에 `.md` 파일을 만들고 상단에 front matter 를 적습니다.

```markdown
---
title: "글 제목"
description: "검색 결과에 보일 1~2문장 요약 (meta description)"
date: 2026-12-30
updated: 2026-12-30
category: supplement-comparisons   # safety-timing | skin-hair
tags: ["태그1", "태그2"]
affiliate: true                    # 본문에 쿠팡·아마존 링크를 직접 넣었을 때 고지문 표시
slug: magnesium-types-comparison   # URL 경로 (/ko/<slug>/)
translationKey: magnesium-types-comparison  # ko↔en 짝 연결
lang: ko
type: post                         # post | page
featured: true                     # 홈 추천 카드
cover_label: "Mg"                  # 카드 커버 큰 글자
cover_sub: "Magnesium · 24.305"    # 카드 커버 작은 글자
---
```

본문 Markdown 에서 쓸 수 있는 것:

- 표준 제목(`##`, `###`), 목록, 표, 인용, 링크, 굵게/기울임, 코드
- 콜아웃: `> [!SUMMARY]`, `> [!NOTE]`, `> [!WARNING]` 뒤에 목록/문장
- 글 중간 광고 자리: `<!-- AD_SLOT -->` (예전 `COUPANG_SLOT`·`AMAZON_SLOT` 도 같은 뜻). 빌드할 때 고른 광고로 바뀝니다.

## 다국어 (6개 언어 · 확장 가능)

`site.config.json` 의 `languages` 배열(`["ko", "en", "tr", "ar", "th", "bg"]`)이 단일 기준입니다.
언어를 추가하려면 (1) `languages` 에 코드 추가, (2) `build.py` 의 `STRINGS`·`CALLOUT_LABELS` 에 UI 문자열 추가,
(3) `content/<lang>/` 에 글·about 작성, (4) 필요 시 `site.config.json` 카테고리 번역 추가 후 `python3 build.py`.

- 홈: `/`(ko) · `/en/` · `/tr/` · `/ar/` · `/th/` · `/bg/`
- 글/페이지: `/<lang>/<slug>/`, 카테고리: `/<lang>/category/<slug>/`, 피드: `/<lang>/rss.xml`
- 아랍어(`ar`)는 `<html lang="ar" dir="rtl">` + CSS RTL 보정 적용
- 헤더 언어 전환기: `<details class="lang-switch">` 드롭다운(목록은 `languages` 로 자동 생성, 15개 이상이어도 스크롤)
- 루트 홈(`/`)만 브라우저 언어/저장 선택(`localStorage.wellnote_lang`)으로 자동 이동, 봇은 제외, 미지원 언어는 `/en/`
- `hreflang`(전 언어 + `x-default` → ko) · `og:locale:alternate` · sitemap `xhtml:link` 자동 생성
- `/llms.txt` (AI 검색용 마크다운 인덱스) 자동 생성, `robots.txt` 에 주요 검색봇·AI 크롤러 허용

## 도메인 설정 (한 곳에서 변경)

`site.config.json` 의 `site_url` 만 바꾸면 canonical · OG · hreflang · sitemap · RSS · 내부 링크가 모두 바뀝니다.

```json
{
  "site_url": "https://wellnote.semihlee.com",
  "custom_domain": "wellnote.semihlee.com"
}
```

- `custom_domain` 이 비어 있지 않으면 `dist/CNAME` 이 자동 생성됩니다.
- DNS 에 `wellnote.semihlee.com` → `CNAME wellnotelab.github.io.` 레코드를 추가하고,
  GitHub 저장소 **Settings → Pages → Custom domain** 에 입력하면 HTTPS 인증서가 자동 발급됩니다.

## GitHub Pages 배포

저장소는 **Public** 이어야 GitHub Pages 가 활성화됩니다 (Free 플랜 기준).

### 방법 A — 즉시 작동 (브랜치 배포, 가장 간단)

빌드 결과가 이미 `gh-pages` 브랜치 루트에 올라가 있습니다.

1. 저장소(`Wellnotelab/Wellnotelab.github.io`) → **Settings → General → Change repository visibility → Public**
2. **Settings → Pages → Build and deployment → Source**: `Deploy from a branch` → Branch: `gh-pages` / `(root)` → **Save**
3. 1~2분 뒤 `https://wellnotelab.github.io/` 접속

### 자동 배포

`main` 에 푸시하면 [`.github/workflows/pages.yml`](.github/workflows/pages.yml) 이 빌드와 검증을 하고 `gh-pages` 에 올립니다.
검증(`tools/verify.py`)에 실패하면 올리지 않으므로 사이트는 이전 상태로 남습니다.

## 수익화 설정

### Google AdSense

`site.config.json`:

```json
"adsense": {
  "client": "ca-pub-1234567890123456",
  "slots": {
    "in_article_top": "광고단위ID",
    "in_article_bottom": "광고단위ID",
    "home_inline": "광고단위ID"
  }
}
```

- `client` 를 채우면 `<head>` 에 AdSense 스크립트와 `google-adsense-account` 메타가 자동 추가되고,
  `ads.txt` 도 `google.com, pub-..., DIRECT, f08c47fec0942fa0` 한 줄로 자동 생성됩니다.
- 비어 있으면 본문 상단·하단·홈에 **주석 처리된 placeholder** 만 출력됩니다.
- AdSense 승인 후 **사이트 → ads.txt** 에서 상태를 확인하세요(반영까지 며칠 걸릴 수 있음).

### 글별 광고 (애터미 · 쿠팡 · 아마존 · 애드센스)

관리자 화면에서 제품과 나라별 링크를 등록하고, 글·언어·자리(위, 중간, 아래)마다 고릅니다. 저장하면 `ads/ads.json` 이 바뀝니다.

- 순서: 글에서 고른 광고 → 그 언어의 기본 광고 → 처음 설정(위·아래는 애드센스, 중간은 비움)
- 그 언어의 링크가 없는 제품은 건너뜁니다.
- 고지문은 실제로 나온 광고에 맞춰 자동으로 붙습니다.
- 키르기스어(`ky`)는 애드센스 지원 언어가 아니라서 애드센스 코드를 넣지 않습니다.
- `/admin/posts.json` 은 관리자 화면이 글 목록을 읽는 파일입니다(공개된 글 제목만 들어 있음).

## 검색엔진 등록 (Google · 네이버 · 다음 · Bing · Yandex)

사이트에는 이미 다음이 준비되어 있습니다.

- `robots.txt`: `Googlebot`, `Yeti`(네이버), `Daumoa`(다음), `Bingbot`, `Yandex`, `*` 허용 +
  `Sitemap: https://wellnotelab.github.io/sitemap.xml`
- `sitemap.xml`: 8개 URL (한/영 홈, 글 2개, 소개 2개, 카테고리 2개) + `xhtml:link` hreflang
- `rss.xml`(한국어), `en/rss.xml`(영어)
- JSON-LD: `WebSite`, `Organization`, `BlogPosting`(`Article` 계열), `BreadcrumbList`, `CollectionPage`

### 1) 인증 키 입력 → 다시 빌드

각 검색엔진에서 받은 인증 값을 `site.config.json` 에 넣고 `build.py` 를 다시 실행(또는 커밋·푸시)하면
`<head>` 에 해당 메타 태그가 자동으로 출력됩니다.

| 검색엔진 | `site.config.json` 키 | 출력되는 메타 태그 |
| --- | --- | --- |
| Google Search Console | `google_site_verification` | `<meta name="google-site-verification" ...>` |
| 네이버 서치어드바이저 | `naver_site_verification` | `<meta name="naver-site-verification" ...>` |
| Bing Webmaster Tools | `bing_site_verification` | `<meta name="msvalidate.01" ...>` |
| Yandex Webmaster | `yandex_verification` | `<meta name="yandex-verification" ...>` |

### 2) 각 검색엔진에서 할 일

- **Google Search Console** (https://search.google.com/search-console)
  1. URL 접두어 방식으로 `https://wellnotelab.github.io/` 추가
  2. 소유 확인 → HTML 태그(메타) 값 중 `content="..."` 부분을 `google_site_verification` 에 입력
  3. 색인 → Sitemaps 에 `sitemap.xml` 제출
- **네이버 서치어드바이저** (https://searchadvisor.naver.com)
  1. 웹마스터 도구 → 사이트 등록 → `https://wellnotelab.github.io/`
  2. 소유확인 → HTML 메타태그 값(content)을 `naver_site_verification` 에 입력
  3. 요청 → 사이트맵 제출 `https://wellnotelab.github.io/sitemap.xml`, RSS 제출 `https://wellnotelab.github.io/rss.xml`
  4. 수집 요청은 하루 1회(사이트맵 기준) 가능
- **다음 검색 등록** (https://register.search.daum.net)
  1. 사이트 등록 → `https://wellnotelab.github.io/` 입력
  2. 소유확인(안내에 따라 HTML 파일 또는 메타 태그) → 확인되면 사이트맵 제출
  3. `robots.txt` 에 `Daumoa` 허용과 Sitemap 이 이미 들어 있습니다.
- **Bing Webmaster Tools** (https://www.bing.com/webmasters)
  1. 사이트 추가 → 소유 확인 → 메타태그 값(content)을 `bing_site_verification` 에 입력
  2. Sitemaps 에 `sitemap.xml` 제출 (Google Search Console 가져오기 가능)
- **Yandex Webmaster** (https://webmaster.yandex.com)
  1. 사이트 추가 → HTML 메타태그 확인 → 값을 `yandex_verification` 에 입력
  2. Sitemap `sitemap.xml` 추가

> 참고: 네이버·다음은 동영상/블로그 콘텐츠 품질과 독창성을 중요하게 봅니다.
> 자체 블로그 글과 티스토리 글은 제목·도입부·문장을 서로 다르게 쓰세요(1호 글은 이미 그렇게 준비되어 있습니다).

### 3) `/admin/` 관리자 페이지

모든 페이지 푸터 맨 아래의 **`관리자`** 링크가 `/admin/` 으로 연결됩니다. 이 사이트와 저장소는 공개이므로
`/admin/` 에는 로그인 버튼만 있고, 검색엔진 링크 등 실제 내용은 Google Apps Script 웹 앱에 있습니다.

- 웹 앱은 **실행 계정: 나 / 액세스 권한: 나만** 으로 배포해, 구글이 소유자 계정에만 열어 줍니다.
- 웹 앱 주소(`https://script.google.com/macros/s/.../exec`)는 `site.config.json` 의 `admin_app_url` 에 넣습니다.
- `/admin/` 은 `noindex, nofollow` 이며 `sitemap.xml` · `rss.xml` · `llms.txt` 에 넣지 않습니다.
- 운영용 내용을 `templates/admin.html` 에 다시 넣지 마세요. 누구나 볼 수 있습니다.

## OG 이미지 재생성 (선택)

```bash
python3 tools/make_og_images.py   # Pillow + Noto CJK 폰트 필요 (로컬 전용, build.py 는 의존하지 않음)
```

출력물은 `static/assets/img/og/` 에 저장되어 저장소에 포함됩니다.
