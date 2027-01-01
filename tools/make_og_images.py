#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate 1200x630 Open Graph / social preview images for WellNote Lab.

This is an optional local asset tool: it needs Pillow (PIL) and the Noto CJK
fonts, but build.py itself has zero third-party dependencies. The generated
PNGs are committed under static/assets/img/og/ so the site build never needs
to run this script.

Usage:
    python3 tools/make_og_images.py
"""

import json
import shutil
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "static" / "assets" / "img" / "og"
OUT_DIR.mkdir(parents=True, exist_ok=True)

_cfg = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))
SITE_HOST = _cfg.get("custom_domain") or urlparse(_cfg.get("site_url", "")).netloc or "wellnotelab.github.io"

W, H = 1200, 630
BG = (251, 250, 246)
GREEN = (20, 84, 76)
GREEN_DARK = (13, 56, 50)
TEAL = (47, 156, 139)
MINT = (143, 201, 186)
INK = (22, 32, 30)
MUTED = (102, 115, 111)
GOLD = (180, 133, 58)
SAND_BG = (95, 69, 26)

CJK_SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
CJK_SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
LATIN_SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
LATIN_SERIF_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
LATIN_SANS_REGULAR = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            trial = (current + " " + word).strip()
            if draw.textlength(trial, font=fnt) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def draw_lines(draw, lines, fnt, x, y, fill, line_height, bold_stroke=0):
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill, stroke_width=bold_stroke, stroke_fill=fill)
        y += line_height
    return y


def make_card(
    filename: str,
    label: str,
    label_sub: str,
    eyebrow: str,
    title: str,
    subtitle: str,
    panel_color=GREEN,
    panel_dark=GREEN_DARK,
    serif_font=CJK_SERIF,
    title_size=64,
    kicker: str = "WELLNOTE LAB",
    sub_font=CJK_SANS,
    label_size: int = 150,
):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Left panel (drawn on its own layer so decorative rings are clipped to the panel)
    panel_w = 420
    panel = Image.new("RGB", (panel_w, H), panel_color)
    pd = ImageDraw.Draw(panel)
    for r, width in ((230, 2), (300, 2), (370, 2)):
        pd.ellipse(
            [panel_w - 30 - r, H - 80 - r, panel_w - 30 + r, H - 80 + r],
            outline=panel_dark,
            width=width,
        )
    pd.ellipse([panel_w - 140, -140, panel_w + 90, 90], outline=panel_dark, width=2)
    img.paste(panel, (0, 0))
    d = ImageDraw.Draw(img)

    f_kicker = font(LATIN_SANS_BOLD, 22)
    d.text((48, 48), kicker, font=f_kicker, fill=MINT)

    f_label = font(serif_font, label_size)
    d.text((42, 128), label, font=f_label, fill=(255, 255, 255), stroke_width=1, stroke_fill=(255, 255, 255))
    f_sub = font(sub_font, 24)
    d.text((52, 372), label_sub, font=f_sub, fill=(214, 232, 226))

    # Small rule + site url at panel bottom
    d.rectangle([52, H - 92, 112, H - 88], fill=MINT)
    f_url = font(LATIN_SANS_BOLD, 21)
    d.text((52, H - 74), SITE_HOST, font=f_url, fill=(196, 220, 212))

    # Right side
    rx = panel_w + 66
    rw = W - rx - 58
    f_eye = font(CJK_SANS, 25)
    d.text((rx, 70), eyebrow.upper(), font=f_eye, fill=GOLD)
    d.rectangle([rx, 110, rx + 54, 114], fill=TEAL)

    f_title = font(serif_font, title_size)
    title_lines = wrap(d, title, f_title, rw)
    line_height = int(title_size * 1.34)
    y = 142
    y = draw_lines(d, title_lines, f_title, rx, y, INK, line_height, bold_stroke=1 if serif_font == CJK_SERIF else 0)

    if subtitle:
        f_subtitle = font(sub_font, 28)
        sub_lines = wrap(d, subtitle, f_subtitle, rw)
        y += 14
        draw_lines(d, sub_lines, f_subtitle, rx, y, MUTED, 42)

    # Bottom accent
    d.rectangle([rx, H - 88, rx + 90, H - 84], fill=GOLD)
    img.save(OUT_DIR / filename, "PNG", optimize=True)
    print("wrote", OUT_DIR / filename)


def main():
    make_card(
        "default-ko.png",
        label="WN",
        label_sub="웰노트랩 · WellNote Lab",
        eyebrow="성분 · 함량 · 기준",
        title="성분과 함량,\n기준으로 읽는\n건강 노트",
        subtitle="영양제 · 스킨케어 · 헤어케어 성분 비교",
    )
    make_card(
        "default-en.png",
        label="WN",
        label_sub="WellNote Lab",
        eyebrow="Ingredient · Dose · Standard",
        title="Read the label.\nCompare the dose.",
        subtitle="Plain-English supplement & skincare comparisons",
        serif_font=LATIN_SERIF_BOLD,
        title_size=62,
    )
    make_card(
        "magnesium-types-comparison-ko.png",
        label="Mg",
        label_sub="Magnesium · 24.305",
        eyebrow="영양제 성분 비교",
        title="마그네슘 종류 비교",
        subtitle="산화 · 구연산 · 글리시네이트, 라벨에서 '진짜 함량'과 형태 읽기",
        title_size=70,
    )
    make_card(
        "magnesium-types-comparison-en.png",
        label="Mg",
        label_sub="Magnesium · 24.305",
        eyebrow="Supplement Comparisons",
        title="Magnesium: Oxide vs Citrate vs Glycinate",
        subtitle="What the label actually tells you",
        serif_font=LATIN_SERIF_BOLD,
        title_size=58,
    )
    make_card(
        "rtg-omega-3-vs-regular-ko.png",
        label="Ω3",
        label_sub="Omega-3 · TG · EE · rTG",
        eyebrow="영양제 성분 비교",
        title="rTG 오메가3 vs 일반 오메가3",
        subtitle="TG · EE · rTG 형태와 라벨에서 EPA·DHA 진짜 함량 읽기",
        title_size=62,
    )
    make_card(
        "rtg-omega-3-vs-regular-en.png",
        label="Ω3",
        label_sub="Omega-3 · TG · EE · rTG",
        eyebrow="Supplement Comparisons",
        title="rTG Omega-3 vs. Regular Fish Oil",
        subtitle="TG, EE, and rTG forms — and the real EPA + DHA dose",
        serif_font=LATIN_SERIF_BOLD,
        title_size=54,
    )
    make_card(
        "supplement-timing-empty-stomach-vs-with-food-ko.png",
        label="24h",
        label_sub="공복 · 식후 · 간격",
        eyebrow="복용법·안전 체크",
        title="영양제 공복 vs 식후 복용 시간표",
        subtitle="지용성·수용성 구분과 함께 먹으면 주의할 조합",
        title_size=58,
    )
    make_card(
        "supplement-timing-empty-stomach-vs-with-food-en.png",
        label="24h",
        label_sub="Empty stomach · With food",
        eyebrow="Safety & Timing",
        title="Supplement Timing: Empty Stomach vs. With Food",
        subtitle="Fat- vs. water-soluble vitamins, and what to keep apart",
        serif_font=LATIN_SERIF_BOLD,
        title_size=50,
    )
    make_card(
        "niacinamide-vs-vitamin-c-order-ko.png",
        label="B3+C",
        label_sub="나이아신아마이드 · 비타민C",
        eyebrow="스킨·헤어케어 성분",
        title="나이아신아마이드 vs 비타민C 세럼",
        subtitle="같이 써도 될까 — 사용 순서·농도·pH 기준",
        title_size=58,
    )
    make_card(
        "niacinamide-vs-vitamin-c-order-en.png",
        label="B3+C",
        label_sub="Niacinamide · Vitamin C",
        eyebrow="Skin & Hair Ingredients",
        title="Niacinamide vs. Vitamin C Serum",
        subtitle="Can you layer them? Order, concentration, and pH",
        serif_font=LATIN_SERIF_BOLD,
        title_size=50,
    )
    make_card(
        "retinol-beginner-strength-and-sandwich-routine-ko.png",
        label="A",
        label_sub="레티놀 · 초보자 가이드",
        eyebrow="스킨·헤어케어 성분",
        title="레티놀 초보자 함량 선택법과 샌드위치 루틴",
        subtitle="레티노이드 단계 · 0.01–0.1% 시작법 · 주 1–2회에서 매일까지",
        title_size=48,
    )
    make_card(
        "retinol-beginner-strength-and-sandwich-routine-en.png",
        label="A",
        label_sub="Retinol · Beginner Guide",
        eyebrow="Skin & Hair Ingredients",
        title="Retinol for Beginners: Strength & the Sandwich Routine",
        subtitle="The retinoid ladder, 0.01–0.1% start, and building up to nightly",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "mineral-vs-chemical-vs-hybrid-sunscreen-ko.png",
        label="SPF",
        label_sub="무기자차 · 유기자차 · 혼합자차",
        eyebrow="스킨·헤어케어 성분",
        title="무기자차 vs 유기자차 vs 혼합자차",
        subtitle="산화아연·이산화티타늄 차이 · SPF·PA 읽는 법 · 백탁과 재도포",
        title_size=48,
    )
    make_card(
        "mineral-vs-chemical-vs-hybrid-sunscreen-en.png",
        label="SPF",
        label_sub="Mineral · Chemical · Hybrid",
        eyebrow="Skin & Hair Ingredients",
        title="Mineral vs. Chemical vs. Hybrid Sunscreen",
        subtitle="Zinc oxide, titanium dioxide, SPF & PA, white cast, reapplication",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "vitamin-d3-and-k2-why-paired-and-dosage-ko.png",
        label="D3+K2",
        label_sub="비타민 D3 · K2 MK-7",
        eyebrow="영양제 성분 비교",
        title="비타민 D3 + K2, 왜 같이 먹고 얼마나?",
        subtitle="MK-7 반감기 · 권장량과 상한섭취량 · 식사 지방 · 와파린 주의",
        title_size=50,
        label_size=116,
    )
    make_card(
        "vitamin-d3-and-k2-why-paired-and-dosage-en.png",
        label="D3+K2",
        label_sub="Vitamin D3 · K2 MK-7",
        eyebrow="Supplement Comparisons",
        title="Vitamin D3 + K2: Why Paired, How Much to Take",
        subtitle="D2 vs D3, MK-7 half-life, intakes and upper limits, warfarin warning",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
        label_size=116,
    )
    make_card(
        "supplements-you-should-not-take-together-ko.png",
        label="2h",
        label_sub="칼슘 · 철분 · 아연 · 마그네슘",
        eyebrow="복용법·안전 체크",
        title="같이 먹으면 안 되는 영양제 조합",
        subtitle="2시간 간격 · 아연과 구리 · 철분과 커피 · 처방약 주의",
        title_size=52,
    )
    make_card(
        "supplements-you-should-not-take-together-en.png",
        label="2h",
        label_sub="Calcium · Iron · Zinc",
        eyebrow="Safety & Timing",
        title="Supplements You Should Not Take Together",
        subtitle="2-hour spacing, zinc & copper, iron & coffee, medication tips",
        serif_font=LATIN_SERIF_BOLD,
        title_size=48,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "probiotics-cfu-guarantee-coating-and-timing-ko.png",
        label="CFU",
        label_sub="프로바이오틱스 · 장용 코팅",
        eyebrow="영양제 성분 비교",
        title="유산균 투입균수 vs 보장균수, 장용 코팅과 복용 타이밍",
        subtitle="1억~100억 CFU · 위산 생존율 · 식전·식후 · 항생제 2시간 · 균주별 근거",
        title_size=46,
        label_size=122,
    )
    make_card(
        "probiotics-cfu-guarantee-coating-and-timing-en.png",
        label="CFU",
        label_sub="Probiotics · Enteric coating · Timing",
        eyebrow="Supplement Comparisons",
        title="Probiotics: Time-of-Manufacture vs Guaranteed CFU",
        subtitle="Enteric coating, meals, antibiotic spacing, strain evidence",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
        label_size=122,
    )
    make_card(
        "hair-loss-shampoo-ingredients-biotin-caffeine-minoxidil-ko.png",
        label="5%",
        label_sub="비오틴 · 카페인 · 미녹시딜",
        eyebrow="스킨·헤어케어 성분",
        title="탈모 샴푸 성분 비교: 비오틴·카페인·미녹시딜",
        subtitle="2–3분 대 4시간 · 성분별 임상 근거 · 식약처 기능성 기준 · 비오틴 검사 간섭",
        title_size=48,
        label_size=138,
    )
    make_card(
        "hair-loss-shampoo-ingredients-biotin-caffeine-minoxidil-en.png",
        label="5%",
        label_sub="Biotin · Caffeine · Minoxidil",
        eyebrow="Skin & Hair Ingredients",
        title="Hair-Loss Shampoo Ingredients Compared",
        subtitle="2–3 min vs 4 hours, biotin, caffeine, salicylic acid, niacinamide, minoxidil",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "iron-supplement-absorption-heme-vs-non-heme-coffee-timing-ko.png",
        label="Fe",
        label_sub="헴철 · 비헴철 · 흡수 타이밍",
        eyebrow="복용 시간과 안전",
        title="철분제 흡수율 높이는 법: 헴철 vs 비헴철",
        subtitle="비타민C 2–5배 · 커피 39%·차 64%·칼슘 50–60% ↓ · 격일 복용 · 레보티록신 4시간",
        title_size=46,
        label_size=128,
    )
    make_card(
        "iron-supplement-absorption-heme-vs-non-heme-coffee-timing-en.png",
        label="Fe",
        label_sub="Heme vs Non-heme · Absorption Timing",
        eyebrow="Safety & Timing",
        title="How to Absorb More Iron from Supplements",
        subtitle="Vitamin C 2–5×, coffee 39%, tea 64%, calcium 50–60% lower; alternate-day dosing; levothyroxine 4 h",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
        sub_font=LATIN_SANS_REGULAR,
        label_size=128,
    )
    make_card(
        "low-molecular-weight-collagen-peptides-dalton-guide-ko.png",
        label="Da",
        label_sub="콜라겐 펩타이드 · 분자량 · 근거",
        eyebrow="영양제 성분 비교",
        title="저분자 콜라겐 분자량 비교: 피쉬 vs 동물성",
        subtitle="300 kDa → 2–6 kDa → 300 Da · 비타민C · 식약처 인정 · 메타분석의 한계",
        title_size=46,
        label_size=138,
    )
    make_card(
        "low-molecular-weight-collagen-peptides-dalton-guide-en.png",
        label="Da",
        label_sub="Collagen Peptides · Dalton · Evidence",
        eyebrow="Supplement Comparisons",
        title="Collagen Peptides by Dalton: Fish vs Bovine",
        subtitle="300 kDa → 2–6 kDa → 300 Da, vitamin C, MFDS doses, limits of meta-analyses",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "zinc-and-copper-balance-upper-limit-and-timing-ko.png",
        label="Zn",
        label_sub="아연 · 구리 · 흡수 타이밍",
        eyebrow="복용 시간과 안전",
        title="아연 장기 복용: 상한과 구리 균형",
        subtitle="성인 상한 40 mg · 구리 10 mg · 공복 메스꺼움 · 철 25 mg·항생제 간격",
        title_size=46,
        label_size=138,
    )
    make_card(
        "zinc-and-copper-balance-upper-limit-and-timing-en.png",
        label="Zn",
        label_sub="Zinc · Copper · Absorption Timing",
        eyebrow="Safety & Timing",
        title="Zinc and Copper Balance: Upper Limit and Timing",
        subtitle="Adult UL 40 mg · copper 10 mg · empty-stomach nausea · iron 25 mg & antibiotic gaps",
        serif_font=LATIN_SERIF_BOLD,
        title_size=42,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "ceramides-vs-hyaluronic-acid-vs-panthenol-winter-barrier-ko.png",
        label="B5",
        label_sub="세라마이드 · 히알루론산 · 판테놀",
        eyebrow="피부와 모발",
        title="세라마이드 vs 히알루론산 vs 판테놀",
        subtitle="겉을 막는 연고·크림 · 젖은 피부에 즉시 · 무향 선택 · 겨울 각질엔 레티놀 줄이기",
        title_size=44,
        label_size=138,
    )
    make_card(
        "ceramides-vs-hyaluronic-acid-vs-panthenol-winter-barrier-en.png",
        label="B5",
        label_sub="Ceramides · Hyaluronic Acid · Panthenol",
        eyebrow="Skin & Hair",
        title="Ceramides vs Hyaluronic Acid vs Panthenol",
        subtitle="Cream or ointment over lotion · apply to damp skin · fragrance-free · cut actives in winter",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "coq10-ubiquinone-vs-ubiquinol-absorption-and-statin-guide-ko.png",
        label="Q10",
        label_sub="유비퀴논 · 유비퀴놀 · Q10",
        eyebrow="영양제 성분 비교",
        title="코엔자임Q10: 유비퀴논 vs 유비퀴놀",
        subtitle="결정 분산이 흡수율을 가른다 · 식사 중 복용 · 스타틴 근육통 근거",
        title_size=42,
        label_size=120,
    )
    make_card(
        "coq10-ubiquinone-vs-ubiquinol-absorption-and-statin-guide-en.png",
        label="Q10",
        label_sub="Ubiquinone · Ubiquinol · Q10",
        eyebrow="Supplement Comparisons",
        title="CoQ10: Ubiquinone vs Ubiquinol",
        subtitle="Crystal dispersion decides absorption · take with a meal · statin muscle evidence",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "calcium-carbonate-vs-citrate-absorption-and-split-dosing-ko.png",
        label="Ca",
        label_sub="탄산칼슘 · 구연산칼슘 · 분할",
        eyebrow="복용 시간과 안전",
        title="칼슘: 탄산 vs 구연산",
        subtitle="원소 칼슘 40% vs 21% · 위산 의존성 · 1회 500 mg 이하 분할",
        title_size=52,
        label_size=138,
    )
    make_card(
        "calcium-carbonate-vs-citrate-absorption-and-split-dosing-en.png",
        label="Ca",
        label_sub="Calcium Carbonate · Citrate",
        eyebrow="Safety & Timing",
        title="Calcium: Carbonate vs Citrate",
        subtitle="Elemental calcium 40% vs 21% · stomach acid · 500 mg or less per dose",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "aha-vs-bha-vs-pha-exfoliation-guide-by-skin-type-ko.png",
        label="AHA",
        label_sub="AHA · BHA · PHA 각질 케어",
        eyebrow="피부와 모발",
        title="AHA vs BHA vs PHA",
        subtitle="수용성·지용성·저자극 차이 · 피부 타입별 선택 · 자외선 민감도 +18%",
        title_size=52,
        label_size=120,
    )
    make_card(
        "aha-vs-bha-vs-pha-exfoliation-guide-by-skin-type-en.png",
        label="AHA",
        label_sub="AHA · BHA · PHA Exfoliation",
        eyebrow="Skin & Hair",
        title="AHA vs BHA vs PHA",
        subtitle="Water- vs oil-soluble vs gentle · choose by skin type · UV sensitivity +18%",
        serif_font=LATIN_SERIF_BOLD,
        title_size=52,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "vitamin-b12-cyanocobalamin-vs-methylcobalamin-and-medications-ko.png",
        label="B12",
        label_sub="시아노 vs 메틸코발라민",
        eyebrow="복용 시간과 안전",
        title="비타민B12: 시아노 vs 메틸코발라민",
        subtitle="성인 2.4 mcg · 고령자 결핍 3~43% · PPI·메트포르민 주의",
        title_size=40,
        label_size=120,
    )
    make_card(
        "vitamin-b12-cyanocobalamin-vs-methylcobalamin-and-medications-en.png",
        label="B12",
        label_sub="Cyanocobalamin vs Methylcobalamin",
        eyebrow="Safety & Timing",
        title="Vitamin B12: Cyano- vs Methylcobalamin",
        subtitle="Adults 2.4 mcg · 3–43% of older adults deficient · PPI & metformin cautions",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )


def main_extra_languages():
    """Right-to-left / non-Latin scripts without installed fonts reuse the
    English card; Latin-script languages get their own localised card."""
    make_card(
        "default-tr.png",
        label="WN",
        label_sub="WellNote Lab",
        eyebrow="İçerik · Doz · Standart",
        title="Etiketi okuyun.\nDozu karşılaştırın.",
        subtitle="Takviye ve cilt bakımı içerikleri, sade bir dille",
        serif_font=LATIN_SERIF_BOLD,
        title_size=60,
    )
    make_card(
        "magnesium-types-comparison-tr.png",
        label="Mg",
        label_sub="Magnezyum · 24,305",
        eyebrow="Takviye Karşılaştırmaları",
        title="Magnezyum: Oksit, Sitrat, Glisinat",
        subtitle="Etiket aslında ne söylüyor",
        serif_font=LATIN_SERIF_BOLD,
        title_size=54,
    )
    make_card(
        "default-bg.png",
        label="WN",
        label_sub="WellNote Lab",
        eyebrow="Съставка · Доза · Стандарт",
        title="Прочетете етикета.\nСравнете дозата.",
        subtitle="Добавки и грижа за кожата на разбираем език",
        serif_font=LATIN_SERIF_BOLD,
        title_size=58,
    )
    make_card(
        "magnesium-types-comparison-bg.png",
        label="Mg",
        label_sub="Магнезий · 24,305",
        eyebrow="Сравнения на добавки",
        title="Магнезий: оксид, цитрат, глицинат",
        subtitle="Какво всъщност казва етикетът",
        serif_font=LATIN_SERIF_BOLD,
        title_size=52,
    )
    make_card(
        "rtg-omega-3-vs-regular-tr.png",
        label="Ω3",
        label_sub="Omega-3 · TG · EE · rTG",
        eyebrow="Takviye Karşılaştırmaları",
        title="rTG Omega-3 mü, normal balık yağı mı?",
        subtitle="TG, EE ve rTG formları ve etiketteki gerçek EPA + DHA",
        serif_font=LATIN_SERIF_BOLD,
        title_size=48,
    )
    make_card(
        "rtg-omega-3-vs-regular-bg.png",
        label="Ω3",
        label_sub="Омега-3 · TG · EE · rTG",
        eyebrow="Сравнения на добавки",
        title="rTG омега-3 или обикновено рибено масло",
        subtitle="Форми TG, EE, rTG и реалното EPA + DHA на етикета",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
    )
    make_card(
        "supplement-timing-empty-stomach-vs-with-food-tr.png",
        label="24h",
        label_sub="Aç karnına · Yemekle · Ara",
        eyebrow="Güvenlik ve Zamanlama",
        title="Takviye zamanlaması: aç karnına mı, tok mu?",
        subtitle="Yağda ve suda çözünen vitaminler, ayrı tutulacak kombinasyonlar",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "supplement-timing-empty-stomach-vs-with-food-bg.png",
        label="24h",
        label_sub="Празен стомах · С храна",
        eyebrow="Безопасност и време",
        title="Кога да приемаме добавки: на празен стомах или с храна?",
        subtitle="Мастно- и водноразтворими витамини и какво да разделяме",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
    )
    make_card(
        "niacinamide-vs-vitamin-c-order-tr.png",
        label="B3+C",
        label_sub="Niasinamid · C Vitamini",
        eyebrow="Cilt ve Saç İçerikleri",
        title="Niasinamid mi, C vitamini serumu mu?",
        subtitle="Birlikte kullanılır mı — sıra, konsantrasyon ve pH",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "niacinamide-vs-vitamin-c-order-bg.png",
        label="B3+C",
        label_sub="Ниацинамид · Витамин C",
        eyebrow="Съставки за кожа и коса",
        title="Ниацинамид или серум с витамин C?",
        subtitle="Могат ли заедно — ред, концентрация и pH",
        serif_font=LATIN_SERIF_BOLD,
        title_size=42,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "retinol-beginner-strength-and-sandwich-routine-tr.png",
        label="A",
        label_sub="Retinol · Yeni Başlayanlar",
        eyebrow="Yüz ve Saç",
        title="Retinole yeni başlayanlar: doz ve sandviç rutini",
        subtitle="Retinoid basamağı, 0.01–0.1% başlangıç ve her geceye geçiş",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "retinol-beginner-strength-and-sandwich-routine-bg.png",
        label="A",
        label_sub="Ретинол · За начинаещи",
        eyebrow="Съставки за кожа и коса",
        title="Ретинол за начинаещи: концентрация и сандвич рутина",
        subtitle="Стълбицата на ретиноидите, старт 0.01–0.1% и до всяка вечер",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "mineral-vs-chemical-vs-hybrid-sunscreen-tr.png",
        label="SPF",
        label_sub="Mineral · Kimyasal · Hibrit",
        eyebrow="Cilt ve Saç İçerikleri",
        title="Mineral, kimyasal ve hibrit güneş kremi",
        subtitle="Çinko oksit, SPF–PA okuma, beyaz iz ve yeniden sürme",
        serif_font=LATIN_SERIF_BOLD,
        title_size=42,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "mineral-vs-chemical-vs-hybrid-sunscreen-bg.png",
        label="SPF",
        label_sub="Минерален · Химичен · Хибриден",
        eyebrow="Съставки за кожа и коса",
        title="Минерален, химичен или хибриден слънцезащитен крем",
        subtitle="Цинков оксид, SPF–PA, бял отпечатък и обновяване",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "vitamin-d3-and-k2-why-paired-and-dosage-tr.png",
        label="D3+K2",
        label_sub="D Vitamini · K2 MK-7",
        eyebrow="TAKVIYE KARSILASTIRMALARI",
        title="D3 + K2: neden birlikte, ne kadar alınmalı?",
        subtitle="MK-7 yarı ömrü, doz ve üst sınır, yağlı öğün, varfarin uyarısı",
        serif_font=LATIN_SERIF_BOLD,
        title_size=42,
        sub_font=LATIN_SANS_REGULAR,
        label_size=116,
    )
    make_card(
        "vitamin-d3-and-k2-why-paired-and-dosage-bg.png",
        label="D3+K2",
        label_sub="Витамин D3 · K2 MK-7",
        eyebrow="Сравнения на добавки",
        title="Витамин D3 + K2: защо заедно и колко?",
        subtitle="Полуживот на MK-7, дози и горен предел, мазна храна, варфарин",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
        label_size=116,
    )
    make_card(
        "supplements-you-should-not-take-together-tr.png",
        label="2h",
        label_sub="Kalsiyum · Demir · Çinko",
        eyebrow="GUVENLIK VE ZAMANLAMA",
        title="Birlikte alınmaması gereken takviyeler",
        subtitle="2 saat ara, çinko–bakır, demir–kahve, reçeteli ilaç uyarısı",
        serif_font=LATIN_SERIF_BOLD,
        title_size=42,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "supplements-you-should-not-take-together-bg.png",
        label="2h",
        label_sub="Калций · Желязо · Цинк",
        eyebrow="Безопасност и време",
        title="Добавки, които не се приемат заедно",
        subtitle="2 часа интервал, цинк–мед, желязо–кафе, предписани лекарства",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
    )
    make_card(
        "probiotics-cfu-guarantee-coating-and-timing-tr.png",
        label="CFU",
        label_sub="Probiyotik · Enterik kaplama · Zamanlama",
        eyebrow="Takviye karşılaştırmaları",
        title="Probiyotikte üretim CFU'su mu, garanti CFU mu?",
        subtitle="Enterik kaplama, öğün, antibiyotik aralığı, suş kanıtları",
        serif_font=LATIN_SERIF_BOLD,
        title_size=42,
        sub_font=LATIN_SANS_REGULAR,
        label_size=122,
    )
    make_card(
        "probiotics-cfu-guarantee-coating-and-timing-bg.png",
        label="CFU",
        label_sub="Пробиотици · Чревно покритие · Време",
        eyebrow="Сравнения на добавки",
        title="Пробиотици: CFU при производство или гарантирано CFU?",
        subtitle="Чревно покритие, хранене, антибиотици, данни по щамове",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=122,
    )
    make_card(
        "hair-loss-shampoo-ingredients-biotin-caffeine-minoxidil-tr.png",
        label="5%",
        label_sub="Biyotin · Kafein · Minoksidil",
        eyebrow="Cilt ve saç içerikleri",
        title="Saç dökülmesine karşı şampuan içerikleri",
        subtitle="2–3 dakika ile 4 saat arasındaki fark; biyotin, kafein, minoksidil kanıtı",
        serif_font=LATIN_SERIF_BOLD,
        title_size=42,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "hair-loss-shampoo-ingredients-biotin-caffeine-minoxidil-bg.png",
        label="5%",
        label_sub="Биотин · Кофеин · Миноксидил",
        eyebrow="Съставки за кожа и коса",
        title="Съставки на шампоани при косопад: какво има доказателства?",
        subtitle="2–3 мин срещу 4 часа, биотин, кофеин, салицилова киселина, миноксидил",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "iron-supplement-absorption-heme-vs-non-heme-coffee-timing-tr.png",
        label="Fe",
        label_sub="Hem vs Non-hem · Emilim zamanlaması",
        eyebrow="Güvenlik ve zamanlama",
        title="Demir takviyesinin emilimini artırma",
        subtitle="C vitamini 2–5× · kahve %39, çay %64, kalsiyum %50–60 ↓ · gün aşırı · levotiroksin 4 saat",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
        label_size=128,
    )
    make_card(
        "iron-supplement-absorption-heme-vs-non-heme-coffee-timing-bg.png",
        label="Fe",
        label_sub="Хемово · нехемово · време",
        eyebrow="Безопасност и време",
        title="Как да подобрим усвояването на желязо",
        subtitle="Витамин C 2–5× · кафе 39%, чай 64%, калций 50–60% ↓ · през ден · левотироксин 4 ч",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=128,
    )
    make_card(
        "low-molecular-weight-collagen-peptides-dalton-guide-tr.png",
        label="Da",
        label_sub="Kolajen peptitleri · Dalton · Kanıt",
        eyebrow="Takviye karşılaştırmaları",
        title="Kolajen peptitlerinde molekül ağırlığı",
        subtitle="300 kDa → 2–6 kDa → 300 Da · C vitamini · MFDS · meta-analiz sınırları",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "low-molecular-weight-collagen-peptides-dalton-guide-bg.png",
        label="Da",
        label_sub="Колагенови пептиди · долтони · доказателства",
        eyebrow="Сравнения на добавки",
        title="Колагенови пептиди по долтони: риба срещу говеждо",
        subtitle="300 kDa → 2–6 kDa → 300 Da · витамин C · MFDS · граници на метаанализите",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "zinc-and-copper-balance-upper-limit-and-timing-tr.png",
        label="Zn",
        label_sub="Çinko · Bakır · Emilim zamanlaması",
        eyebrow="Güvenlik ve zamanlama",
        title="Çinko ve bakır dengesi: üst sınır ve zamanlama",
        subtitle="Yetişkin üst sınırı 40 mg · bakır 10 mg · aç karnına bulantı · demir 25 mg ve antibiyotik aralığı",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "zinc-and-copper-balance-upper-limit-and-timing-bg.png",
        label="Zn",
        label_sub="Цинк · мед · време на усвояване",
        eyebrow="Безопасност и време",
        title="Цинк и мед: горна граница и време",
        subtitle="Горна граница при възрастни 40 mg · мед 10 mg · гадене на празен стомах · желязо 25 mg и антибиотици",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "ceramides-vs-hyaluronic-acid-vs-panthenol-winter-barrier-tr.png",
        label="B5",
        label_sub="Seramit · Hyalüronik asit · Pantenol",
        eyebrow="Cilt ve saç",
        title="Seramit, hyalüronik asit ve pantenol",
        subtitle="Losyon yerine krem veya merhem · nemli cilde hemen · parfümsüz · kışın aktifleri azaltın",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "ceramides-vs-hyaluronic-acid-vs-panthenol-winter-barrier-bg.png",
        label="B5",
        label_sub="Церамид · хиалуронова киселина · пантенол",
        eyebrow="Грижа за кожа и коса",
        title="Церамид, хиалуронова киселина и пантенол",
        subtitle="Крем или мехлем вместо лосион · веднага върху влажна кожа · без аромат · по-малко активни съставки през зимата",
        serif_font=LATIN_SERIF_BOLD,
        title_size=34,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "coq10-ubiquinone-vs-ubiquinol-absorption-and-statin-guide-tr.png",
        label="Q10",
        label_sub="Ubikinon · Ubikinol · Q10",
        eyebrow="Takviye Karşılaştırmaları",
        title="Koenzim Q10: Ubikinon mu Ubikinol mü?",
        subtitle="Kristal dispersiyon emilimi belirler · yemekle birlikte · statin kas ağrısı kanıtları",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "coq10-ubiquinone-vs-ubiquinol-absorption-and-statin-guide-bg.png",
        label="Q10",
        label_sub="Убихинон · убихинол · Q10",
        eyebrow="Сравнения на добавки",
        title="Коензим Q10: убихинон срещу убихинол",
        subtitle="Кристалната дисперсия определя усвояването · с храна · мускулни болки при статини",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "calcium-carbonate-vs-citrate-absorption-and-split-dosing-tr.png",
        label="Ca",
        label_sub="Karbonat · sitrat · bölünmüş",
        eyebrow="Güvenlik ve zamanlama",
        title="Kalsiyum: karbonat mı sitrat mı?",
        subtitle="Elementel kalsiyum %40 vs %21 · mide asidi · tek seferde 500 mg'a kadar",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "calcium-carbonate-vs-citrate-absorption-and-split-dosing-bg.png",
        label="Ca",
        label_sub="Карбонат · цитрат · дози",
        eyebrow="Безопасност и време",
        title="Калций: карбонат срещу цитрат",
        subtitle="Елементарен калций 40% vs 21% · стомашна киселина · до 500 mg на приема",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=138,
    )
    make_card(
        "aha-vs-bha-vs-pha-exfoliation-guide-by-skin-type-tr.png",
        label="AHA",
        label_sub="AHA · BHA · PHA peeling",
        eyebrow="Cilt ve saç",
        title="AHA vs BHA vs PHA",
        subtitle="Suda/yağda çözünür ve nazik · cilt tipine göre seçim · UV duyarlılığı +18%",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "aha-vs-bha-vs-pha-exfoliation-guide-by-skin-type-bg.png",
        label="AHA",
        label_sub="AHA · BHA · PHA ексфолиация",
        eyebrow="Грижа за кожа и коса",
        title="AHA vs BHA vs PHA",
        subtitle="Водо- и мазноразтворими и меки · според типа кожа · UV чувствителност +18%",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "vitamin-b12-cyanocobalamin-vs-methylcobalamin-and-medications-tr.png",
        label="B12",
        label_sub="Siyano · metil · ilaçlar",
        eyebrow="Güvenlik ve zamanlama",
        title="B12: siyano- mu metilkobalamin mi?",
        subtitle="Yetişkin 2,4 mcg · yaşlılarda %3–43 eksiklik · PPI ve metformin uyarısı",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "vitamin-b12-cyanocobalamin-vs-methylcobalamin-and-medications-bg.png",
        label="B12",
        label_sub="Циано- vs метилкобаламин",
        eyebrow="Безопасност и време",
        title="Витамин B12: циано- срещу метилкобаламин",
        subtitle="Възрастни 2,4 mcg · 3–43% от възрастните с дефицит · PPI и метформин",
        serif_font=LATIN_SERIF_BOLD,
        title_size=34,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "lutein-zeaxanthin-5-to-1-ratio-and-areds2-evidence-ko.png",
        label="L+Z",
        label_sub="루테인 · 지아잔틴 · AREDS2",
        eyebrow="영양제 성분 비교",
        title="루테인 10 mg + 지아잔틴 2 mg",
        subtitle="왜 5:1 비율인가 · AREDS2 4,203명 · 베타카로틴 제외 이유 · 위험 26% 감소",
        title_size=44,
        label_size=120,
    )
    make_card(
        "lutein-zeaxanthin-5-to-1-ratio-and-areds2-evidence-en.png",
        label="L+Z",
        label_sub="Lutein · Zeaxanthin · AREDS2",
        eyebrow="Supplement Comparisons",
        title="Lutein 10 mg + Zeaxanthin 2 mg",
        subtitle="Why 5:1? · AREDS2 (4,203 people) · Why beta-carotene was removed · 26% lower risk",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "lutein-zeaxanthin-5-to-1-ratio-and-areds2-evidence-tr.png",
        label="L+Z",
        label_sub="Lutein · Zeaksantin · AREDS2",
        eyebrow="Besin takviyeleri",
        title="Lutein 10 mg + Zeaksantin 2 mg",
        subtitle="Neden 5:1? · AREDS2 (4.203 kişi) · Beta-karoten neden çıkarıldı · %26 daha düşük risk",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "lutein-zeaxanthin-5-to-1-ratio-and-areds2-evidence-bg.png",
        label="L+Z",
        label_sub="Лутеин · Зеаксантин · AREDS2",
        eyebrow="Сравнения на добавки",
        title="Лутеин 10 mg + Зеаксантин 2 mg",
        subtitle="Защо 5:1? · AREDS2 (4 203 души) · Защо без бета-каротин · 26% по-нисък риск",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "melatonin-vs-l-theanine-dose-timing-and-label-safety-ko.png",
        label="Mel",
        label_sub="멜라토닌 · L-테아닌 · 라벨",
        eyebrow="복용 시간과 안전",
        title="멜라토닌 vs L-테아닌",
        subtitle="수면 위상 vs 이완 · 라벨 불일치 71% · 어린이 응급실 11,000건 · 복용 후 8시간 운전 주의",
        title_size=48,
        label_size=120,
    )
    make_card(
        "melatonin-vs-l-theanine-dose-timing-and-label-safety-en.png",
        label="Mel",
        label_sub="Melatonin · L-Theanine · Labels",
        eyebrow="Safety & Timing",
        title="Melatonin vs L-Theanine",
        subtitle="Sleep phase vs relaxation · 71% off-label content · 11,000 child ED visits · No driving for 8 h",
        serif_font=LATIN_SERIF_BOLD,
        title_size=48,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "melatonin-vs-l-theanine-dose-timing-and-label-safety-tr.png",
        label="Mel",
        label_sub="Melatonin · L-Teanin · Etiket",
        eyebrow="Güvenlik ve zamanlama",
        title="Melatonin mi L-Teanin mi?",
        subtitle="Uyku fazı · etiket uyuşmazlığı %71 · çocuklarda 11.000 acil başvurusu · 8 saat araç kullanmayın",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "melatonin-vs-l-theanine-dose-timing-and-label-safety-bg.png",
        label="Mel",
        label_sub="Мелатонин · L-теанин · Етикет",
        eyebrow="Безопасност и време",
        title="Мелатонин срещу L-теанин",
        subtitle="Фаза на съня · 71% несъответствие · 11 000 детски спешни случая · 8 часа без шофиране",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "azelaic-acid-vs-tranexamic-acid-pigmentation-and-redness-ko.png",
        label="AzA",
        label_sub="아젤라익애씨드 · 트라넥삼산",
        eyebrow="피부와 모발",
        title="아젤라익애씨드 vs 트라넥삼산",
        subtitle="권고등급 A·LOE 1 · 임산부 안전 · 경구는 오프라벨 · 재발 가능성",
        title_size=44,
        label_size=120,
    )
    make_card(
        "azelaic-acid-vs-tranexamic-acid-pigmentation-and-redness-en.png",
        label="AzA",
        label_sub="Azelaic Acid · Tranexamic Acid",
        eyebrow="Skin & Hair",
        title="Azelaic Acid vs Tranexamic Acid",
        subtitle="Grade A · LOE 1 · Safe in pregnancy · Oral TXA is off-label · Relapse risk",
        serif_font=LATIN_SERIF_BOLD,
        title_size=40,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "azelaic-acid-vs-tranexamic-acid-pigmentation-and-redness-tr.png",
        label="AzA",
        label_sub="Azelaik asit · Traneksamik asit",
        eyebrow="Cilt ve saç",
        title="Azelaik asit mi traneksamik asit mi?",
        subtitle="A düzeyi kanıt · gebelikte güvenli · oral TXA endikasyon dışı · nüks",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "azelaic-acid-vs-tranexamic-acid-pigmentation-and-redness-bg.png",
        label="AzA",
        label_sub="Азелаинова · Транексамова",
        eyebrow="Кожа и коса",
        title="Азелаинова срещу транексамова киселина",
        subtitle="Степен A · LOE 1 · Безопасна при бременност · Оралният TXA е извън показания · Рецидив",
        serif_font=LATIN_SERIF_BOLD,
        title_size=28,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "creatine-monohydrate-vs-hcl-loading-and-kidney-safety-ko.png",
        label="Cr",
        label_sub="크레아틴 모노하이드레이트 · HCl",
        eyebrow="영양제 성분 비교",
        title="크레아틴 모노하이드레이트 vs HCL",
        subtitle="크레아틴 88% vs 78% · 로딩 20 g 5~7일 · 수분 저류 1~2 kg · 2025 신장 메타분석",
        title_size=42,
        label_size=120,
    )
    make_card(
        "creatine-monohydrate-vs-hcl-loading-and-kidney-safety-en.png",
        label="Cr",
        label_sub="Creatine Monohydrate · HCl",
        eyebrow="Supplement Comparisons",
        title="Creatine Monohydrate vs HCl",
        subtitle="88% vs 78% creatine · Load 20 g for 5–7 days · 1–2 kg water weight · 2025 kidney meta-analysis",
        serif_font=LATIN_SERIF_BOLD,
        title_size=42,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "creatine-monohydrate-vs-hcl-loading-and-kidney-safety-tr.png",
        label="Cr",
        label_sub="Kreatin monohidrat · HCl",
        eyebrow="Besin takviyeleri",
        title="Kreatin monohidrat mı HCl mi?",
        subtitle="%88 vs %78 kreatin · 5–7 gün 20 g yükleme · 1–2 kg su ağırlığı · 2025 böbrek meta-analizi",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "creatine-monohydrate-vs-hcl-loading-and-kidney-safety-bg.png",
        label="Cr",
        label_sub="Креатин монохидрат · HCl",
        eyebrow="Сравнения на добавки",
        title="Креатин монохидрат срещу HCl",
        subtitle="88% срещу 78% креатин · Натоварване 20 g за 5–7 дни · 1–2 kg вода · 2025 бъбречен метаанализ",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "bakuchiol-vs-retinol-clinical-evidence-and-sensitive-skin-ko.png",
        label="BR",
        label_sub="바쿠치올 · 레티놀 · 민감성 피부",
        eyebrow="피부와 모발",
        title="바쿠치올 vs 레티놀",
        subtitle="0.5% 12주 RCT 44명 · 임상 등급 개선 59% vs 44% · 각질·따가움은 레티놀 더 많음 · 연구의 한계",
        title_size=46,
        label_size=120,
    )
    make_card(
        "bakuchiol-vs-retinol-clinical-evidence-and-sensitive-skin-en.png",
        label="BR",
        label_sub="Bakuchiol · Retinol",
        eyebrow="Skin & Hair",
        title="Bakuchiol vs Retinol",
        subtitle="0.5% 12-week RCT in 44 adults · 59% vs 44% improved hyperpigmentation · More scaling with retinol · Study limits",
        serif_font=LATIN_SERIF_BOLD,
        title_size=46,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "bakuchiol-vs-retinol-clinical-evidence-and-sensitive-skin-tr.png",
        label="BR",
        label_sub="Bakuçiol · Retinol · Hassas cilt",
        eyebrow="Cilt ve saç",
        title="Bakuçiol mü retinol mü?",
        subtitle="12 haftalık RCT, 44 kişi · %59 vs %44 hiperpigmentasyon iyileşmesi · Retinolde daha çok pullanma · Çalışmanın sınırları",
        serif_font=LATIN_SERIF_BOLD,
        title_size=38,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "bakuchiol-vs-retinol-clinical-evidence-and-sensitive-skin-bg.png",
        label="BR",
        label_sub="Бакучиол · Ретинол",
        eyebrow="Кожа и коса",
        title="Бакучиол срещу ретинол",
        subtitle="12-седмично RCT, 44 души · 59% срещу 44% подобрение на хиперпигментация · Повече лющене с ретинол · Ограничения",
        serif_font=LATIN_SERIF_BOLD,
        title_size=34,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "folic-acid-vs-l-methylfolate-5-mthf-mthfr-guide-ko.png",
        label="B9",
        label_sub="엽산 · L-메틸엽산(5-MTHF)",
        eyebrow="복용 시간과 안전",
        title="엽산 vs L-메틸엽산(5-MTHF)",
        subtitle="TT 유전형 혈중 엽산 약 16% 낮음 · 400 mcg 엽산은 유전형 무관하게 효과 · NTD 예방 입증은 엽산만 · 검사 권고 없음",
        title_size=40,
        label_size=120,
    )
    make_card(
        "folic-acid-vs-l-methylfolate-5-mthf-mthfr-guide-en.png",
        label="B9",
        label_sub="Folic Acid · L-Methylfolate",
        eyebrow="Safety & Timing",
        title="Folic Acid vs 5-MTHF",
        subtitle="TT genotype: ~16% lower blood folate · 400 mcg folic acid works regardless of genotype · Only folic acid proven to prevent NTDs",
        serif_font=LATIN_SERIF_BOLD,
        title_size=44,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "folic-acid-vs-l-methylfolate-5-mthf-mthfr-guide-tr.png",
        label="B9",
        label_sub="Folik asit · L-Metilfolat",
        eyebrow="Güvenlik ve zamanlama",
        title="Folik asit mi 5-MTHF mi?",
        subtitle="TT genotipinde kan folatı ~%16 düşük · 400 mcg folik asit genotipten bağımsız etkili · NTD önlemede kanıt yalnız folik asitte",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "folic-acid-vs-l-methylfolate-5-mthf-mthfr-guide-bg.png",
        label="B9",
        label_sub="Фолиева киселина · 5-MTHF",
        eyebrow="Безопасност и време",
        title="Фолиева киселина срещу 5-MTHF",
        subtitle="TT генотип: кръвен фолат ~16% по-нисък · 400 mcg фолиева киселина действа независимо от генотипа · Само фолиевата киселина е доказана срещу NTD",
        serif_font=LATIN_SERIF_BOLD,
        title_size=30,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "vitamin-c-ascorbic-acid-vs-ester-c-vs-liposomal-guide-ko.png",
        label="VC",
        label_sub="비타민C · 에스터C · 리포소말",
        eyebrow="영양제 성분 비교",
        title="비타민C — 아스코르브산 vs 에스터C vs 리포소말",
        subtitle="30~180 mg 흡수율 70~90% · 1 g 이상 50% 미만 · 성인 상한 2,000 mg · 에스터C 우위 근거 부족 · 일반 아스코르브산으로 충분",
        title_size=34,
        label_size=120,
    )
    make_card(
        "vitamin-c-ascorbic-acid-vs-ester-c-vs-liposomal-guide-en.png",
        label="VC",
        label_sub="Vitamin C · Ester-C · Liposomal",
        eyebrow="Supplement Comparisons",
        title="Vitamin C: Ascorbic Acid vs Ester-C vs Liposomal",
        subtitle="30–180 mg: 70–90% absorbed · >1 g: under 50% · Adult UL 2,000 mg · No clear Ester-C advantage · Plain ascorbic acid is enough for most",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "vitamin-c-ascorbic-acid-vs-ester-c-vs-liposomal-guide-tr.png",
        label="VC",
        label_sub="C vitamini · Ester-C · Lipozom",
        eyebrow="Besin takviyeleri",
        title="C vitamini: askorbik asit vs Ester-C vs lipozomal",
        subtitle="30–180 mg'da emilim %70–90 · 1 g üzeri %50 altı · Yetişkin üst sınırı 2000 mg · Ester-C üstünlüğü kanıtlanmadı · Çoğu kişiye düz askorbik asit yeter",
        serif_font=LATIN_SERIF_BOLD,
        title_size=30,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "vitamin-c-ascorbic-acid-vs-ester-c-vs-liposomal-guide-bg.png",
        label="VC",
        label_sub="Витамин C · Естер-C",
        eyebrow="Сравнения на добавки",
        title="Витамин C: аскорбинова киселина, Естер-C, липозомен",
        subtitle="30–180 mg: усвояване 70–90% · над 1 g: под 50% · Горна граница 2000 mg · Естер-C без ясно превъзходство · Обикновената аскорбинова киселина стига",
        serif_font=LATIN_SERIF_BOLD,
        title_size=28,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "ashwagandha-cortisol-evidence-liver-thyroid-and-safety-ko.png",
        label="AS",
        label_sub="아슈와간다 · 코르티솔 · 안전성",
        eyebrow="복용 시간과 안전",
        title="아슈와간다 — 코르티솔 근거, 간·갑상선, 안전성",
        subtitle="6~8주 RCT, 240~1,250 mg 추출물 · 3개월까지 내약성 양호 · 장기 안전성 미확인 · 드문 급성 간손상 · T3·T4 상승, TSH 하락 · 임신·수유 피함",
        title_size=34,
        label_size=120,
    )
    make_card(
        "ashwagandha-cortisol-evidence-liver-thyroid-and-safety-en.png",
        label="AS",
        label_sub="Ashwagandha · Cortisol · Safety",
        eyebrow="Safety & Timing",
        title="Ashwagandha: Cortisol Evidence, Liver, Thyroid, Safety",
        subtitle="6–8 week RCTs, 240–1,250 mg extract · Well tolerated up to ~3 months · Long-term safety unknown · Rare acute liver injury · T3/T4 up, TSH down · Avoid in pregnancy",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "ashwagandha-cortisol-evidence-liver-thyroid-and-safety-tr.png",
        label="AS",
        label_sub="Ashwagandha · Kortizol",
        eyebrow="Güvenlik ve zamanlama",
        title="Ashwagandha: kortizol kanıtı, karaciğer, tiroid",
        subtitle="6–8 haftalık RKÇ'ler, 240–1250 mg ekstre · 3 aya kadar iyi tolere · Uzun vadeli güvenlik bilinmiyor · Nadir akut karaciğer hasarı · T3/T4 yükselir, TSH düşer",
        serif_font=LATIN_SERIF_BOLD,
        title_size=32,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "ashwagandha-cortisol-evidence-liver-thyroid-and-safety-bg.png",
        label="AS",
        label_sub="Ашваганда · Кортизол",
        eyebrow="Безопасност и време",
        title="Ашваганда: кортизол, черен дроб, щитовидна жлеза",
        subtitle="6–8 седмици РКИ, 240–1250 mg екстракт · Поносима до ~3 месеца · Дългосрочната безопасност е неизвестна · Рядко остро чернодробно увреждане · T3/T4 нагоре, TSH надолу",
        serif_font=LATIN_SERIF_BOLD,
        title_size=26,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "copper-peptide-ghk-cu-vs-matrixyl-vs-argireline-guide-ko.png",
        label="PP",
        label_sub="구리 펩타이드 · 마트리실",
        eyebrow="피부와 모발",
        title="펩타이드 — GHK-Cu vs 마트리실 vs 아르지렐린",
        subtitle="GHK-Cu 운반 펩타이드 · Pal-GHK·Matrixyl 3000 신호 펩타이드 · 아르지렐린은 보툴리눔 독소와 동등하지 않음 · 경피 투과 제한 · 임상 근거는 작고 제형 의존",
        title_size=32,
        label_size=120,
    )
    make_card(
        "copper-peptide-ghk-cu-vs-matrixyl-vs-argireline-guide-en.png",
        label="PP",
        label_sub="GHK-Cu · Matrixyl · Argireline",
        eyebrow="Skin & Hair",
        title="Peptides: GHK-Cu vs Matrixyl vs Argireline",
        subtitle="GHK-Cu carrier peptide · Pal-GHK & Matrixyl 3000 signal peptides · Argireline is not equivalent to botulinum toxin · Skin permeation limits · Small trials, formulation-specific",
        serif_font=LATIN_SERIF_BOLD,
        title_size=36,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "copper-peptide-ghk-cu-vs-matrixyl-vs-argireline-guide-tr.png",
        label="PP",
        label_sub="Bakır peptit · Matrixyl",
        eyebrow="Cilt ve saç",
        title="Peptitler: GHK-Cu vs Matrixyl vs Argireline",
        subtitle="GHK-Cu taşıyıcı peptit · Pal-GHK ve Matrixyl 3000 sinyal peptitleri · Argireline botulinum toksinine eşdeğer değil · Deri geçişi sınırlı · Küçük ve formülasyona özgü çalışmalar",
        serif_font=LATIN_SERIF_BOLD,
        title_size=32,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "copper-peptide-ghk-cu-vs-matrixyl-vs-argireline-guide-bg.png",
        label="PP",
        label_sub="Меден пептид · Matrixyl",
        eyebrow="Кожа и коса",
        title="Пептиди: GHK-Cu срещу Matrixyl и Argireline",
        subtitle="GHK-Cu — преносен пептид · Pal-GHK и Matrixyl 3000 — сигнални пептиди · Argireline не е еквивалент на ботулинов токсин · Ограничено проникване през кожата · Малки проучвания",
        serif_font=LATIN_SERIF_BOLD,
        title_size=26,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "glutathione-oral-sublingual-liposomal-vs-nac-evidence-ko.png",
        label="GT",
        label_sub="글루타티온 · NAC · 흡수 형태",
        eyebrow="영양제 성분 비교",
        title="글루타티온 vs NAC — 경구·설하·리포소말",
        subtitle="경구 GSH 250~1,000 mg 6개월 RCT(n=54) · 적혈구·혈장 30~35% 상승 · 설하 450 mg 교차시험(n=20) · 리포소말 1개월 파일럿(n=12) · 표본 작고 장기 근거 부족",
        title_size=32,
        label_size=120,
    )
    make_card(
        "glutathione-oral-sublingual-liposomal-vs-nac-evidence-en.png",
        label="GT",
        label_sub="Glutathione · NAC · Oral Forms",
        eyebrow="Supplement Comparisons",
        title="Glutathione vs NAC: Oral, Sublingual, Liposomal",
        subtitle="Oral GSH 250–1,000 mg, 6-month RCT (n=54) · Erythrocytes & plasma +30–35% · Sublingual 450 mg crossover (n=20) · Liposomal 1-month pilot (n=12) · Small samples, long-term data lacking",
        serif_font=LATIN_SERIF_BOLD,
        title_size=34,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "glutathione-oral-sublingual-liposomal-vs-nac-evidence-tr.png",
        label="GT",
        label_sub="Glutatyon · NAC · Formlar",
        eyebrow="Besin takviyeleri",
        title="Glutatyon mu NAC mı: oral, dil altı, lipozomal",
        subtitle="Oral GSH 250–1000 mg, 6 aylık RKÇ (n=54) · Eritrosit ve plazmada %30–35 artış · Dil altı 450 mg çapraz çalışma (n=20) · Lipozomal 1 aylık pilot (n=12) · Küçük örneklem",
        serif_font=LATIN_SERIF_BOLD,
        title_size=30,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "glutathione-oral-sublingual-liposomal-vs-nac-evidence-bg.png",
        label="GT",
        label_sub="Глутатион · NAC · Форми",
        eyebrow="Сравнения на добавки",
        title="Глутатион срещу NAC: перорално, подезично, липозомно",
        subtitle="Перорален GSH 250–1000 mg, 6-месечно РКИ (n=54) · Еритроцити и плазма +30–35% · Подезично 450 mg кръстосано (n=20) · Липозомно 1-месечен пилот (n=12)",
        serif_font=LATIN_SERIF_BOLD,
        title_size=25,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "berberine-blood-sugar-evidence-metformin-and-safety-ko.png",
        label="BB",
        label_sub="베르베린 · 혈당 · 메트포르민",
        eyebrow="복용 시간과 안전",
        title="베르베린 — 혈당 근거, 메트포르민, 안전성",
        subtitle="2021 리뷰 46개 연구(4,158명) · 공복혈당 개선 가능성 · 임상 용량 200–1,000 mg 2–3회 · 최대 1.5 g/일 6개월 · 임신·수유·신생아 금지 · 메트포르민 2시간 전 주의",
        title_size=32,
        label_size=120,
    )
    make_card(
        "berberine-blood-sugar-evidence-metformin-and-safety-en.png",
        label="BB",
        label_sub="Berberine · Blood Sugar",
        eyebrow="Safety & Timing",
        title="Berberine: Blood Sugar, Metformin, Safety",
        subtitle="2021 review, 46 studies (4,158 people) · Possible lower fasting glucose · Clinical 200–1,000 mg 2–3×/day · Up to 1.5 g/day, 6 months · No in pregnancy, breastfeeding, newborns · Metformin timing caution",
        serif_font=LATIN_SERIF_BOLD,
        title_size=34,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "berberine-blood-sugar-evidence-metformin-and-safety-tr.png",
        label="BB",
        label_sub="Berberin · Kan şekeri",
        eyebrow="Güvenlik ve zamanlama",
        title="Berberin: kan şekeri, metformin, güvenlik",
        subtitle="2021 derlemesi, 46 çalışma (4.158 kişi) · Açlık kan şekerinde düşüş olasılığı · 200–1.000 mg günde 2–3 kez · 6 aya kadar 1,5 g/gün · Gebelik, emzirme, yenidoğanda yasak · Metformin zamanlamasına dikkat",
        serif_font=LATIN_SERIF_BOLD,
        title_size=30,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "berberine-blood-sugar-evidence-metformin-and-safety-bg.png",
        label="BB",
        label_sub="Берберин · Кръвна захар",
        eyebrow="Безопасност и време",
        title="Берберин: кръвна захар, метформин, безопасност",
        subtitle="Преглед 2021, 46 проучвания (4158 души) · Възможно понижение на кръвната захар · 200–1000 mg 2–3 пъти/ден · До 1,5 g/ден, 6 месеца · Забранен при бременност, кърмене, новородени · Внимание с метформин",
        serif_font=LATIN_SERIF_BOLD,
        title_size=25,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "selenium-brazil-nuts-thyroid-and-upper-limit-guide-ko.png",
        label="Se",
        label_sub="셀레늄 · 브라질너트 · 상한량",
        eyebrow="영양제 성분 비교",
        title="셀레늄 — 브라질너트, 갑상선, 상한량",
        subtitle="성인 RDA 55 mcg · 브라질너트 1온스(6–8알) 544 mcg · 1알 68–91 mcg · 미국 UL 400, EFSA 255 mcg · 자가면역 갑상선염 RCT 효과 없음 · 과다 시 탈모·손톱 부서짐",
        title_size=32,
        label_size=120,
    )
    make_card(
        "selenium-brazil-nuts-thyroid-and-upper-limit-guide-en.png",
        label="Se",
        label_sub="Selenium · Brazil Nuts · UL",
        eyebrow="Supplement Comparisons",
        title="Selenium: Brazil Nuts, Thyroid, Upper Limit",
        subtitle="Adult RDA 55 mcg · Brazil nuts 1 oz (6–8) 544 mcg · 68–91 mcg per nut · US UL 400 vs EFSA 255 mcg · No thyroid benefit in autoimmune thyroiditis RCTs · Excess: hair loss, brittle nails",
        serif_font=LATIN_SERIF_BOLD,
        title_size=32,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "selenium-brazil-nuts-thyroid-and-upper-limit-guide-tr.png",
        label="Se",
        label_sub="Selenyum · Brezilya cevizi",
        eyebrow="Besin takviyeleri",
        title="Selenyum: Brezilya cevizi, tiroid, üst sınır",
        subtitle="Yetişkin RDA 55 mcg · Brezilya cevizi 1 ons (6–8) 544 mcg · Ceviz başına 68–91 mcg · ABD UL 400, EFSA 255 mcg · Otoimmün tiroidit RKÇ'lerinde fayda yok · Fazlası: saç dökülmesi, tırnak kırılması",
        serif_font=LATIN_SERIF_BOLD,
        title_size=30,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "selenium-brazil-nuts-thyroid-and-upper-limit-guide-bg.png",
        label="Se",
        label_sub="Селен · Бразилски орех",
        eyebrow="Сравнения на добавки",
        title="Селен: бразилски орех, щитовидна жлеза, горна граница",
        subtitle="RDA 55 mcg · Бразилски орех 1 унция (6–8) 544 mcg · 68–91 mcg на ядка · САЩ UL 400, EFSA 255 mcg · Без полза при автоимунен тиреоидит · Излишък: косопад, чупливи нокти",
        serif_font=LATIN_SERIF_BOLD,
        title_size=26,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "eczema-moisturizers-urea-vs-oatmeal-vs-ceramide-guide-ko.png",
        label="EC",
        label_sub="요소 · 오트밀 · 세라마이드",
        eyebrow="피부와 모발",
        title="아토피 보습 — 요소 vs 오트밀 vs 세라마이드",
        subtitle="요소 5% 크림 1차(재발 지연) · 글리세린 15·20% 대안 · 세라마이드 연구 5개 중 3개 TEWL 차이 없음 · 콜로이달 오트밀 진정·가려움 · 바셀린 밀폐 · 목욕 직후 촉촉할 때",
        title_size=30,
        label_size=120,
    )
    make_card(
        "eczema-moisturizers-urea-vs-oatmeal-vs-ceramide-guide-en.png",
        label="EC",
        label_sub="Urea · Oatmeal · Ceramide",
        eyebrow="Skin & Hair",
        title="Eczema Moisturizers: Urea vs Oatmeal vs Ceramide",
        subtitle="5% urea cream primary (delays relapses) · 15–20% glycerol alternatives · 3 of 5 small ceramide studies: no TEWL difference · Colloidal oatmeal soothes · Petrolatum occlusive · Apply right after bathing",
        serif_font=LATIN_SERIF_BOLD,
        title_size=30,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "eczema-moisturizers-urea-vs-oatmeal-vs-ceramide-guide-tr.png",
        label="EC",
        label_sub="Üre · Yulaf · Seramid",
        eyebrow="Cilt ve saç",
        title="Egzama nemlendiricileri: üre vs yulaf vs seramid",
        subtitle="%5 üre kremi birincil (relapsları geciktirir) · %15–20 gliserin alternatif · 5 küçük seramid çalışmasının 3'ünde TEWL farkı yok · Kolloidal yulaf yatıştırır · Petrolatum okluzif · Banyodan hemen sonra",
        serif_font=LATIN_SERIF_BOLD,
        title_size=28,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    make_card(
        "eczema-moisturizers-urea-vs-oatmeal-vs-ceramide-guide-bg.png",
        label="EC",
        label_sub="Урея · Овес · Керамид",
        eyebrow="Кожа и коса",
        title="Овлажнители при екзема: урея, овес или керамид",
        subtitle="5% урея крем основен (забавя рецидиви) · 15–20% глицерол алтернативи · 3 от 5 малки керамидни проучвания без разлика в TEWL · Колоиден овес успокоява · Петролатум окулзивен · Веднага след баня",
        serif_font=LATIN_SERIF_BOLD,
        title_size=24,
        sub_font=LATIN_SANS_REGULAR,
        label_size=120,
    )
    # Arabic and Thai have no installed display font for Pillow: reuse the English card.
    shutil.copyfile(OUT_DIR / "default-en.png", OUT_DIR / "default-ar.png")
    shutil.copyfile(OUT_DIR / "default-en.png", OUT_DIR / "default-th.png")
    shutil.copyfile(
        OUT_DIR / "magnesium-types-comparison-en.png",
        OUT_DIR / "magnesium-types-comparison-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "magnesium-types-comparison-en.png",
        OUT_DIR / "magnesium-types-comparison-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "rtg-omega-3-vs-regular-en.png",
        OUT_DIR / "rtg-omega-3-vs-regular-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "rtg-omega-3-vs-regular-en.png",
        OUT_DIR / "rtg-omega-3-vs-regular-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "supplement-timing-empty-stomach-vs-with-food-en.png",
        OUT_DIR / "supplement-timing-empty-stomach-vs-with-food-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "supplement-timing-empty-stomach-vs-with-food-en.png",
        OUT_DIR / "supplement-timing-empty-stomach-vs-with-food-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "niacinamide-vs-vitamin-c-order-en.png",
        OUT_DIR / "niacinamide-vs-vitamin-c-order-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "niacinamide-vs-vitamin-c-order-en.png",
        OUT_DIR / "niacinamide-vs-vitamin-c-order-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "retinol-beginner-strength-and-sandwich-routine-en.png",
        OUT_DIR / "retinol-beginner-strength-and-sandwich-routine-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "retinol-beginner-strength-and-sandwich-routine-en.png",
        OUT_DIR / "retinol-beginner-strength-and-sandwich-routine-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "mineral-vs-chemical-vs-hybrid-sunscreen-en.png",
        OUT_DIR / "mineral-vs-chemical-vs-hybrid-sunscreen-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "mineral-vs-chemical-vs-hybrid-sunscreen-en.png",
        OUT_DIR / "mineral-vs-chemical-vs-hybrid-sunscreen-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "vitamin-d3-and-k2-why-paired-and-dosage-en.png",
        OUT_DIR / "vitamin-d3-and-k2-why-paired-and-dosage-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "vitamin-d3-and-k2-why-paired-and-dosage-en.png",
        OUT_DIR / "vitamin-d3-and-k2-why-paired-and-dosage-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "supplements-you-should-not-take-together-en.png",
        OUT_DIR / "supplements-you-should-not-take-together-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "supplements-you-should-not-take-together-en.png",
        OUT_DIR / "supplements-you-should-not-take-together-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "probiotics-cfu-guarantee-coating-and-timing-en.png",
        OUT_DIR / "probiotics-cfu-guarantee-coating-and-timing-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "probiotics-cfu-guarantee-coating-and-timing-en.png",
        OUT_DIR / "probiotics-cfu-guarantee-coating-and-timing-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "hair-loss-shampoo-ingredients-biotin-caffeine-minoxidil-en.png",
        OUT_DIR / "hair-loss-shampoo-ingredients-biotin-caffeine-minoxidil-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "hair-loss-shampoo-ingredients-biotin-caffeine-minoxidil-en.png",
        OUT_DIR / "hair-loss-shampoo-ingredients-biotin-caffeine-minoxidil-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "iron-supplement-absorption-heme-vs-non-heme-coffee-timing-en.png",
        OUT_DIR / "iron-supplement-absorption-heme-vs-non-heme-coffee-timing-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "iron-supplement-absorption-heme-vs-non-heme-coffee-timing-en.png",
        OUT_DIR / "iron-supplement-absorption-heme-vs-non-heme-coffee-timing-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "low-molecular-weight-collagen-peptides-dalton-guide-en.png",
        OUT_DIR / "low-molecular-weight-collagen-peptides-dalton-guide-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "low-molecular-weight-collagen-peptides-dalton-guide-en.png",
        OUT_DIR / "low-molecular-weight-collagen-peptides-dalton-guide-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "zinc-and-copper-balance-upper-limit-and-timing-en.png",
        OUT_DIR / "zinc-and-copper-balance-upper-limit-and-timing-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "zinc-and-copper-balance-upper-limit-and-timing-en.png",
        OUT_DIR / "zinc-and-copper-balance-upper-limit-and-timing-th.png",
    )
    shutil.copyfile(
        OUT_DIR / "ceramides-vs-hyaluronic-acid-vs-panthenol-winter-barrier-en.png",
        OUT_DIR / "ceramides-vs-hyaluronic-acid-vs-panthenol-winter-barrier-ar.png",
    )
    shutil.copyfile(
        OUT_DIR / "ceramides-vs-hyaluronic-acid-vs-panthenol-winter-barrier-en.png",
        OUT_DIR / "ceramides-vs-hyaluronic-acid-vs-panthenol-winter-barrier-th.png",
    )
    for _slug in (
        "coq10-ubiquinone-vs-ubiquinol-absorption-and-statin-guide",
        "calcium-carbonate-vs-citrate-absorption-and-split-dosing",
        "aha-vs-bha-vs-pha-exfoliation-guide-by-skin-type",
        "vitamin-b12-cyanocobalamin-vs-methylcobalamin-and-medications",
        "lutein-zeaxanthin-5-to-1-ratio-and-areds2-evidence",
        "melatonin-vs-l-theanine-dose-timing-and-label-safety",
        "azelaic-acid-vs-tranexamic-acid-pigmentation-and-redness",
        "creatine-monohydrate-vs-hcl-loading-and-kidney-safety",
        "bakuchiol-vs-retinol-clinical-evidence-and-sensitive-skin",
        "folic-acid-vs-l-methylfolate-5-mthf-mthfr-guide",
        "vitamin-c-ascorbic-acid-vs-ester-c-vs-liposomal-guide",
        "ashwagandha-cortisol-evidence-liver-thyroid-and-safety",
        "copper-peptide-ghk-cu-vs-matrixyl-vs-argireline-guide",
        "glutathione-oral-sublingual-liposomal-vs-nac-evidence",
        "berberine-blood-sugar-evidence-metformin-and-safety",
        "selenium-brazil-nuts-thyroid-and-upper-limit-guide",
        "eczema-moisturizers-urea-vs-oatmeal-vs-ceramide-guide",
    ):
        for _code in ("ar", "th"):
            shutil.copyfile(OUT_DIR / f"{_slug}-en.png", OUT_DIR / f"{_slug}-{_code}.png")
    print("copied en cards for ar/th")


if __name__ == "__main__":
    main()
    main_extra_languages()
