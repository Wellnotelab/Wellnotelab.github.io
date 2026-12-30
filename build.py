#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WellNote Lab static site generator.

Zero third-party dependencies (Python 3.10+ standard library only), so it runs
the same locally and in GitHub Actions without `pip install`.

Usage:
    python3 build.py

What it does
------------
1. Reads site.config.json (site_url is the single place to switch domains).
2. Reads content/<lang>/*.md (Markdown with a simple front matter block).
3. Renders semantic, responsive HTML pages into dist/:
      /                      Korean home
      /en/                   English home
      /ko/<slug>/            Korean post / page
      /en/<slug>/            English post / page
      /ko/category/<cat>/    Korean topic page
      /en/category/<cat>/    English topic page
      /admin/                noindex entrance to the Google-login operator page
      404.html
4. Generates sitemap.xml, robots.txt, rss.xml, en/rss.xml, ads.txt, CNAME (optional).
5. Copies static/assets/** into dist/assets/**.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote, urlparse
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "site.config.json"
CONTENT_DIR = ROOT / "content"
TEMPLATES_DIR = ROOT / "templates"
STATIC_DIR = ROOT / "static"
DIST_DIR = ROOT / "dist"

KST = timezone(timedelta(hours=9))

# ---------------------------------------------------------------------------
# Locale strings (UI chrome). Content lives in content/<lang>/*.md.
# ---------------------------------------------------------------------------

STRINGS: dict[str, dict] = {
    "ko": {
        "html_lang": "ko",
        "og_locale": "ko_KR",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — 성분·함량·기준으로 읽는 영양제·스킨케어 노트",
        "home_og_title": "WellNote Lab — 성분과 함량, 기준으로 읽는 건강 노트",
        "home_desc": "영양제·스킨케어·헤어케어 제품을 과장 없이 성분·함량·기준으로 정리합니다. 라벨에서 무엇을 봐야 하는지, 그 숫자가 무엇과 비교되는 숫자인지 함께 확인하세요.",
        "brand_sub": "성분·함량·기준으로 읽는 건강 노트",
        "skip": "본문으로 건너뛰기",
        "primary_nav": "주요 메뉴",
        "home": "홈",
        "about": "소개",
        "breadcrumb": "현재 위치",
        "hero_eyebrow": "WellNote Lab · 웰노트랩",
        "hero_title": "성분과 함량, 기준으로 읽는 <span class=\"nowrap\">건강 노트</span>",
        "hero_desc": "영양제·스킨케어·헤어케어 제품을 과장 없이 성분·함량·기준으로 정리합니다. 라벨에서 무엇을 봐야 하는지, 그 숫자가 무엇과 비교되는 숫자인지 함께 확인하세요.",
        "hero_cta": "1호 글 읽기",
        "hero_cta2": "웰노트랩 소개",
        "hero_points_aria": "편집 원칙",
        "hero_points": [
            "1차 자료(NIH ODS · 식약처 · 보건복지부) 직접 확인",
            "과장·치료 표현 없이 성분·함량 기준 정리",
            "제휴·광고와 편집 분리",
        ],
        "featured": "추천 글",
        "featured_sub": "먼저 읽어볼 가이드",
        "latest": "최신 글",
        "latest_sub": "새로 올라온 글",
        "categories": "주제별로 찾기",
        "categories_sub": "세 가지 주제로 정리합니다",
        "reading_time": "{n}분 읽기",
        "updated": "수정",
        "byline": "웰노트랩 편집팀",
        "toc": "이 글의 목차",
        "tags": "태그",
        "affiliate_label": "제휴 고지",
        "affiliate_text": "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
        "affiliate_extra": "일부 링크는 제휴 링크이며, 구매 시 사이트가 일정 수수료를 받을 수 있습니다. 제휴 여부가 글의 결론에 영향을 주지 않습니다.",
        "post_disclaimer": "이 글은 일반적인 성분·영양 정보를 정리한 것이며, 질병의 진단·치료·예방을 대체할 수 없습니다. 질환이 있거나 약을 복용 중이라면 의사·약사와 상담하세요.",
        "footer_disclaimer": "웰노트랩의 모든 콘텐츠는 성분·함량·기준 정보를 정리한 것으로 의학적 진단·치료·예방을 대체할 수 없습니다. 건강기능식품은 질병의 예방 및 치료를 위한 의약품이 아닙니다. 복용 전 전문가와 상담하세요.",
        "footer_desc": "성분·함량·기준으로 읽는 영양제·스킨케어·헤어케어 노트. 1차 자료를 직접 확인하고 과장 없이 정리합니다.",
        "footer_explore": "주제",
        "footer_site": "사이트",
        "note_eyebrow": "편집 원칙",
        "note_title": "광고와 편집은 분리되어 있습니다",
        "note_desc": "1차 자료를 확인하고 확인·수정일을 남깁니다. 제휴 링크가 있어도 기준과 결론은 같습니다.",
        "note_cta": "소개 · 편집 원칙 보기",
        "category_eyebrow": "주제",
        "article_count": "글 {n}개",
        "empty_category": "이 주제의 글을 준비 중입니다. 곧 관련 글을 올릴 예정입니다.",
        "not_found_title": "페이지를 찾을 수 없습니다",
        "not_found_desc": "주소가 바뀌었거나 다른 곳으로 이동된 글일 수 있습니다. 홈으로 돌아가 다른 글을 찾아보세요.",
        "not_found_cta": "한국어 홈으로",
        "lang_switch_aria": "언어 선택",
        "lang_switch_label": "KO",
        "lang_native": "한국어",
        "dir": "ltr",
        "alt_home_label": "English",
        "read": "읽기",
        "more": "목록으로",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "광고",
    },
    "en": {
        "html_lang": "en",
        "og_locale": "en_US",
        "og_locale_alt": "ko_KR",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — Supplements & Skincare, Read by Ingredient and Dose",
        "home_og_title": "WellNote Lab — Read the label. Compare the dose.",
        "home_desc": "Plain-English comparisons of supplements, skincare, and hair-care ingredients: what to look for on the label, what the numbers mean, and which reference value they should be compared against.",
        "brand_sub": "Supplements & skincare, read by ingredient and dose",
        "skip": "Skip to content",
        "primary_nav": "Primary navigation",
        "home": "Home",
        "about": "About",
        "breadcrumb": "Breadcrumb",
        "hero_eyebrow": "WellNote Lab · 웰노트랩",
        "hero_title": "Supplements and skincare, read by ingredient, dose, and standard",
        "hero_desc": "Plain-English comparisons of supplements, skincare, and hair-care ingredients. We point to the line on the label that matters and the reference number it should be compared against.",
        "hero_cta": "Read the first guide",
        "hero_cta2": "About WellNote Lab",
        "hero_points_aria": "Editorial principles",
        "hero_points": [
            "Primary sources (NIH ODS, MFDS, peer-reviewed studies) checked directly",
            "No hype, no treatment claims — just ingredient and dose facts",
            "Affiliate links and editorial kept separate",
        ],
        "featured": "Featured guide",
        "featured_sub": "Start here",
        "latest": "Latest",
        "latest_sub": "Newly published",
        "categories": "Browse by topic",
        "categories_sub": "Three topics, one standard",
        "reading_time": "{n} min read",
        "updated": "Updated",
        "byline": "WellNote Lab Editorial",
        "toc": "In this guide",
        "tags": "Tags",
        "affiliate_label": "Affiliate disclosure",
        "affiliate_text": "As an Amazon Associate I earn from qualifying purchases.",
        "affiliate_extra": "Some links are affiliate links, and the site may earn a commission if you buy through them. Commissions do not change our conclusions.",
        "post_disclaimer": "This article is general information about ingredients and nutrition. It is not medical advice and does not replace diagnosis or treatment. Talk with your doctor or pharmacist if you have a condition or take medication.",
        "footer_disclaimer": "All WellNote Lab content is general information about ingredients, amounts, and reference standards. It is not medical advice and does not diagnose, treat, or prevent any condition. Dietary supplements are not medicines; consult a professional before use.",
        "footer_desc": "Supplements, skincare, and hair care read by ingredient, dose, and standard. Primary sources checked directly, no hype.",
        "footer_explore": "Topics",
        "footer_site": "Site",
        "note_eyebrow": "Editorial policy",
        "note_title": "Advertising and editorial stay separate",
        "note_desc": "We check primary sources and record the date. Affiliate links never change the standard or the conclusion.",
        "note_cta": "About & editorial policy",
        "category_eyebrow": "Topic",
        "article_count": "{n} article(s)",
        "empty_category": "Articles on this topic are on the way.",
        "not_found_title": "Page not found",
        "not_found_desc": "The address may have changed or the article may have moved. Head back home to find another guide.",
        "not_found_cta": "English home",
        "lang_switch_aria": "Choose language",
        "lang_switch_label": "EN",
        "lang_native": "English",
        "dir": "ltr",
        "alt_home_label": "한국어",
        "read": "Read",
        "more": "more",
        "back_arrow": "←",
        "rss_alt_label": "한국어",
        "ad_label": "Advertisement",
    },
    "tr": {
        "html_lang": "tr",
        "dir": "ltr",
        "lang_native": "Türkçe",
        "og_locale": "tr_TR",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — Takviye ve cilt bakımını içerik, doz ve standarda göre okuyun",
        "home_og_title": "WellNote Lab — Etiketi okuyun. Dozu karşılaştırın.",
        "home_desc": "Takviyeler, cilt bakımı ve saç bakımı içeriklerinin sade dille karşılaştırmaları: etikette neye bakmalı, sayılar ne anlama geliyor ve hangi referans değerle karşılaştırılmalı.",
        "brand_sub": "İçerik, doz ve standarda göre takviye ve cilt bakımı",
        "skip": "İçeriğe geç",
        "primary_nav": "Ana menü",
        "home": "Ana sayfa",
        "about": "Hakkında",
        "breadcrumb": "Sayfa yolu",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Takviye ve cilt bakımını içerik, doz ve standarda göre okuyun",
        "hero_desc": "Takviyeler, cilt bakımı ve saç bakımı içeriklerini sade bir dille karşılaştırıyoruz. Etiketteki önemli satırı ve karşılaştırılması gereken referans sayıyı gösteriyoruz.",
        "hero_cta": "İlk rehberi okuyun",
        "hero_cta2": "WellNote Lab hakkında",
        "hero_points_aria": "Editöryel ilkeler",
        "hero_points": [
            "Birincil kaynaklar (NIH ODS, resmi kurumlar, hakemli çalışmalar) doğrudan kontrol edilir",
            "Abartı ve tedavi iddiası yok — yalnızca içerik ve doz bilgisi",
            "Satış ortaklığı bağlantıları ile editöryel içerik ayrı tutulur",
        ],
        "featured": "Öne çıkan rehber",
        "featured_sub": "Buradan başlayın",
        "latest": "En yeni",
        "latest_sub": "Yeni yayınlananlar",
        "categories": "Konuya göre göz atın",
        "categories_sub": "Üç konu, tek ölçüt",
        "reading_time": "{n} dk okuma",
        "updated": "Güncellendi",
        "byline": "WellNote Lab Editör Ekibi",
        "toc": "Bu rehberde",
        "tags": "Etiketler",
        "affiliate_label": "Satış ortaklığı bildirimi",
        "affiliate_text": "Bu sayfadaki bazı bağlantılar satış ortaklığı bağlantısı olabilir; bu bağlantılar üzerinden yapılan alışverişlerden site komisyon kazanabilir.",
        "affiliate_extra": "Komisyonlar yazının ölçütlerini ve sonuçlarını değiştirmez.",
        "post_disclaimer": "Bu yazı içerik ve beslenme hakkında genel bilgidir. Tıbbi tavsiye değildir; tanı veya tedavinin yerini almaz. Bir rahatsızlığınız varsa veya ilaç kullanıyorsanız doktorunuza ya da eczacınıza danışın.",
        "footer_disclaimer": "WellNote Lab içeriklerinin tamamı içerik, miktar ve referans standartlar hakkında genel bilgidir. Tıbbi tavsiye değildir; hiçbir durumu teşhis, tedavi veya önlemez. Takviyeler ilaç değildir; kullanmadan önce bir sağlık uzmanına danışın.",
        "footer_desc": "Takviye, cilt ve saç bakımını içerik, doz ve standarda göre okuyan notlar. Birincil kaynaklar doğrudan kontrol edilir, abartı yok.",
        "footer_explore": "Konular",
        "footer_site": "Site",
        "note_eyebrow": "Editöryel politika",
        "note_title": "Reklam ve editöryel içerik ayrıdır",
        "note_desc": "Birincil kaynakları kontrol eder ve tarihi kaydederiz. Satış ortaklığı bağlantıları ölçütü veya sonucu asla değiştirmez.",
        "note_cta": "Hakkında ve editöryel ilkeler",
        "category_eyebrow": "Konu",
        "article_count": "{n} yazı",
        "empty_category": "Bu konudaki yazılar hazırlanıyor.",
        "not_found_title": "Sayfa bulunamadı",
        "not_found_desc": "Adres değişmiş veya yazı başka bir yere taşınmış olabilir. Ana sayfaya dönüp başka bir rehbere göz atın.",
        "not_found_cta": "Türkçe ana sayfa",
        "lang_switch_aria": "Dil seçin",
        "lang_switch_label": "TR",
        "alt_home_label": "English",
        "read": "Oku",
        "more": "tümü",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Reklam",
    },
    "ar": {
        "html_lang": "ar",
        "dir": "rtl",
        "lang_native": "العربية",
        "og_locale": "ar_AR",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — المكمّلات والعناية بالبشرة تُقرأ بالمكوّن والجرعة والمعيار",
        "home_og_title": "WellNote Lab — اقرأ البطاقة. قارن الجرعة.",
        "home_desc": "مقارنات واضحة للمكمّلات ومكوّنات العناية بالبشرة والشعر: ماذا تنظر إليه في البطاقة، وماذا تعني الأرقام، وأي قيمة مرجعية تُقارَن بها.",
        "brand_sub": "المكمّلات والعناية بالبشرة بالمكوّن والجرعة",
        "skip": "انتقل إلى المحتوى",
        "primary_nav": "التنقل الرئيسي",
        "home": "الرئيسية",
        "about": "عن الموقع",
        "breadcrumb": "مسار الصفحة",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "المكمّلات والعناية بالبشرة تُقرأ بالمكوّن والجرعة والمعيار",
        "hero_desc": "مقارنات واضحة للمكمّلات ومكوّنات العناية بالبشرة والشعر. نشير إلى السطر المهم في البطاقة وإلى الرقم المرجعي الذي يجب مقارنته به.",
        "hero_cta": "اقرأ الدليل الأول",
        "hero_cta2": "عن WellNote Lab",
        "hero_points_aria": "المبادئ التحريرية",
        "hero_points": [
            "التحقق المباشر من المصادر الأولية (NIH ODS، الجهات التنظيمية، الدراسات المحكّمة)",
            "بلا مبالغة ولا ادعاءات علاجية — حقائق المكوّن والجرعة فقط",
            "الفصل بين الروابط التسويقية والمحتوى التحريري",
        ],
        "featured": "الدليل المميّز",
        "featured_sub": "ابدأ من هنا",
        "latest": "الأحدث",
        "latest_sub": "مقالات نُشرت حديثًا",
        "categories": "تصفّح حسب الموضوع",
        "categories_sub": "ثلاثة مواضيع، معيار واحد",
        "reading_time": "قراءة {n} دقيقة",
        "updated": "حُدِّث",
        "byline": "هيئة تحرير WellNote Lab",
        "toc": "في هذا الدليل",
        "tags": "الوسوم",
        "affiliate_label": "إفصاح عن الروابط التسويقية",
        "affiliate_text": "قد تحتوي بعض الروابط في هذه الصفحة على روابط تسويق بالعمولة، وقد يتلقى الموقع عمولة عند الشراء عبرها.",
        "affiliate_extra": "لا تؤثر العمولات على معاييرنا ولا على استنتاجاتنا.",
        "post_disclaimer": "هذا المقال معلومات عامة عن المكوّنات والتغذية، وليس نصيحة طبية ولا يغني عن التشخيص أو العلاج. إذا كانت لديك حالة مرضية أو تتناول أدوية فاستشر طبيبك أو الصيدلي.",
        "footer_disclaimer": "جميع محتويات WellNote Lab معلومات عامة عن المكوّنات والكميات والمعايير المرجعية، وليست نصيحة طبية ولا تشخّص أو تعالج أو تمنع أي حالة. المكمّلات الغذائية ليست أدوية؛ استشر مختصًا قبل الاستخدام.",
        "footer_desc": "ملاحظات تقرأ المكمّلات والعناية بالبشرة والشعر بالمكوّن والجرعة والمعيار. مصادر أولية تُراجَع مباشرة، بلا مبالغة.",
        "footer_explore": "المواضيع",
        "footer_site": "الموقع",
        "note_eyebrow": "السياسة التحريرية",
        "note_title": "الإعلان والمحتوى التحريري منفصلان",
        "note_desc": "نتحقق من المصادر الأولية ونسجّل التاريخ. الروابط التسويقية لا تغيّر المعيار ولا النتيجة.",
        "note_cta": "عن الموقع وسياسة التحرير",
        "category_eyebrow": "موضوع",
        "article_count": "{n} مقال",
        "empty_category": "مقالات هذا الموضوع قيد الإعداد.",
        "not_found_title": "الصفحة غير موجودة",
        "not_found_desc": "قد يكون العنوان قد تغيّر أو نُقل المقال. عُد إلى الصفحة الرئيسية للعثور على دليل آخر.",
        "not_found_cta": "الصفحة الرئيسية",
        "lang_switch_aria": "اختر اللغة",
        "lang_switch_label": "AR",
        "alt_home_label": "English",
        "read": "اقرأ",
        "more": "القائمة الكاملة",
        "back_arrow": "→",
        "rss_alt_label": "English",
        "ad_label": "إعلان",
    },
    "th": {
        "html_lang": "th",
        "dir": "ltr",
        "lang_native": "ไทย",
        "og_locale": "th_TH",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — อ่านอาหารเสริมและสกินแคร์จากส่วนผสม ปริมาณ และเกณฑ์อ้างอิง",
        "home_og_title": "WellNote Lab — อ่านฉลากให้ขาด เทียบปริมาณให้เป็น",
        "home_desc": "บทความเปรียบเทียบอาหารเสริม สกินแคร์ และผลิตภัณฑ์ดูแลผมแบบเข้าใจง่าย: ฉลากบอกอะไร ตัวเลขหมายถึงอะไร และควรเทียบกับค่าใด",
        "brand_sub": "อาหารเสริมและสกินแคร์ อ่านจากส่วนผสมและปริมาณ",
        "skip": "ข้ามไปยังเนื้อหา",
        "primary_nav": "เมนูหลัก",
        "home": "หน้าแรก",
        "about": "เกี่ยวกับเรา",
        "breadcrumb": "เส้นทางหน้า",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "อาหารเสริมและสกินแคร์ อ่านจากส่วนผสม ปริมาณ และเกณฑ์อ้างอิง",
        "hero_desc": "เปรียบเทียบอาหารเสริม สกินแคร์ และผลิตภัณฑ์ดูแลผมด้วยภาษาที่ตรงไปตรงมา เราชี้บรรทัดสำคัญบนฉลากและค่าอ้างอิงที่ควรนำไปเทียบ",
        "hero_cta": "อ่านคู่มือแรก",
        "hero_cta2": "เกี่ยวกับ WellNote Lab",
        "hero_points_aria": "หลักการบรรณาธิการ",
        "hero_points": [
            "ตรวจแหล่งข้อมูลปฐมภูมิ (NIH ODS หน่วยงานกำกับดูแล และงานวิจัยที่ผ่านการพิจารณา) ด้วยตนเอง",
            "ไม่กล่าวเกินจริงและไม่อ้างการรักษา — ให้ข้อเท็จจริงเรื่องส่วนผสมและปริมาณ",
            "แยกโฆษณาและลิงก์พันธมิตรออกจากเนื้อหา",
        ],
        "featured": "คู่มือแนะนำ",
        "featured_sub": "เริ่มที่นี่",
        "latest": "ล่าสุด",
        "latest_sub": "บทความที่เพิ่งเผยแพร่",
        "categories": "เลือกดูตามหัวข้อ",
        "categories_sub": "สามหัวข้อ เกณฑ์เดียว",
        "reading_time": "อ่าน {n} นาที",
        "updated": "อัปเดต",
        "byline": "ทีมบรรณาธิการ WellNote Lab",
        "toc": "ในคู่มือนี้",
        "tags": "แท็ก",
        "affiliate_label": "แจ้งลิงก์พันธมิตร",
        "affiliate_text": "หน้าเหล่านี้อาจมีลิงก์พันธมิตร และเว็บไซต์อาจได้รับค่าคอมมิชชันเมื่อซื้อผ่านลิงก์นั้น",
        "affiliate_extra": "ค่าคอมมิชชันไม่ส่งผลต่อเกณฑ์หรือข้อสรุปของเรา",
        "post_disclaimer": "บทความนี้เป็นข้อมูลทั่วไปเรื่องส่วนผสมและโภชนาการ ไม่ใช่คำแนะนำทางการแพทย์และไม่ทดแทนการวินิจฉัยหรือการรักษา หากมีโรคประจำตัวหรือใช้ยา ควรปรึกษาแพทย์หรือเภสัชกร",
        "footer_disclaimer": "เนื้อหาทั้งหมดของ WellNote Lab เป็นข้อมูลทั่วไปเรื่องส่วนผสม ปริมาณ และเกณฑ์อ้างอิง ไม่ใช่คำแนะนำทางการแพทย์ และไม่ได้ใช้เพื่อวินิจฉัย รักษา หรือป้องกันโรค อาหารเสริมไม่ใช่ยา ปรึกษาผู้เชี่ยวชาญก่อนใช้",
        "footer_desc": "บันทึกที่อ่านอาหารเสริม สกินแคร์ และการดูแลผมจากส่วนผสม ปริมาณ และเกณฑ์อ้างอิง ตรวจแหล่งข้อมูลปฐมภูมิด้วยตนเอง ไม่กล่าวเกินจริง",
        "footer_explore": "หัวข้อ",
        "footer_site": "เว็บไซต์",
        "note_eyebrow": "นโยบายบรรณาธิการ",
        "note_title": "โฆษณาและเนื้อหาแยกจากกัน",
        "note_desc": "เราตรวจแหล่งข้อมูลปฐมภูมิและบันทึกวันที่ตรวจ ลิงก์พันธมิตรไม่เปลี่ยนเกณฑ์หรือข้อสรุป",
        "note_cta": "เกี่ยวกับเราและนโยบายบรรณาธิการ",
        "category_eyebrow": "หัวข้อ",
        "article_count": "{n} บทความ",
        "empty_category": "กำลังเตรียมบทความในหัวข้อนี้",
        "not_found_title": "ไม่พบหน้าที่ต้องการ",
        "not_found_desc": "ที่อยู่อาจเปลี่ยนไปหรือบทความถูกย้าย กลับไปหน้าแรกเพื่อค้นหาบทความอื่น",
        "not_found_cta": "หน้าแรกภาษาไทย",
        "lang_switch_aria": "เลือกภาษา",
        "lang_switch_label": "TH",
        "alt_home_label": "English",
        "read": "อ่าน",
        "more": "ทั้งหมด",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "โฆษณา",
    },
    "bg": {
        "html_lang": "bg",
        "dir": "ltr",
        "lang_native": "Български",
        "og_locale": "bg_BG",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — Добавки и грижа за кожата, четени по съставка, доза и стандарт",
        "home_og_title": "WellNote Lab — Прочетете етикета. Сравнете дозата.",
        "home_desc": "Разбираеми сравнения на добавки, грижа за кожата и косата: какво да гледате на етикета, какво означават числата и с коя референтна стойност да ги сравнявате.",
        "brand_sub": "Добавки и грижа за кожата по съставка и доза",
        "skip": "Към съдържанието",
        "primary_nav": "Основна навигация",
        "home": "Начало",
        "about": "За сайта",
        "breadcrumb": "Навигационна пътека",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Добавки и грижа за кожата по съставка, доза и стандарт",
        "hero_desc": "Разбираеми сравнения на добавки, грижа за кожата и косата. Посочваме реда на етикета, който има значение, и референтното число, с което да го сравните.",
        "hero_cta": "Прочетете първото ръководство",
        "hero_cta2": "За WellNote Lab",
        "hero_points_aria": "Редакционни принципи",
        "hero_points": [
            "Проверка на първични източници (NIH ODS, регулатори, рецензирани изследвания)",
            "Без преувеличения и лечебни обещания — само факти за съставката и дозата",
            "Партньорските връзки са отделени от редакционното съдържание",
        ],
        "featured": "Препоръчано ръководство",
        "featured_sub": "Започнете тук",
        "latest": "Най-ново",
        "latest_sub": "Ново публикувани",
        "categories": "Преглед по тема",
        "categories_sub": "Три теми, един стандарт",
        "reading_time": "{n} мин четене",
        "updated": "Обновено",
        "byline": "Редакция WellNote Lab",
        "toc": "В това ръководство",
        "tags": "Етикети",
        "affiliate_label": "Разкриване на партньорски връзки",
        "affiliate_text": "Някои връзки на тази страница може да са партньорски и сайтът може да получи комисиона при покупка през тях.",
        "affiliate_extra": "Комисионите не променят нашите критерии и изводи.",
        "post_disclaimer": "Тази статия е обща информация за съставки и хранене. Тя не е медицински съвет и не замества диагноза или лечение. Ако имате заболяване или приемате лекарства, консултирайте се с лекар или фармацевт.",
        "footer_disclaimer": "Цялото съдържание на WellNote Lab е обща информация за съставки, количества и референтни стандарти. То не е медицински съвет и не диагностицира, лекува или предотвратява заболявания. Добавките не са лекарства; преди употреба се консултирайте със специалист.",
        "footer_desc": "Бележки за добавки, грижа за кожата и косата по съставка, доза и стандарт. Първичните източници се проверяват директно, без преувеличения.",
        "footer_explore": "Теми",
        "footer_site": "Сайт",
        "note_eyebrow": "Редакционна политика",
        "note_title": "Рекламата и редакционното съдържание са отделни",
        "note_desc": "Проверяваме първични източници и записваме датата. Партньорските връзки никога не променят стандарта или извода.",
        "note_cta": "За сайта и редакционната политика",
        "category_eyebrow": "Тема",
        "article_count": "{n} статии",
        "empty_category": "Статии по тази тема предстоят.",
        "not_found_title": "Страницата не е намерена",
        "not_found_desc": "Адресът може да се е променил или статията да е преместена. Върнете се в началото, за да намерите друг материал.",
        "not_found_cta": "Начало на български",
        "lang_switch_aria": "Изберете език",
        "lang_switch_label": "BG",
        "alt_home_label": "English",
        "read": "Прочетете",
        "more": "всички",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Реклама",
    },
    "ru": {
        "html_lang": "ru",
        "dir": "ltr",
        "lang_native": "Русский",
        "og_locale": "ru_RU",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — добавки и уход за кожей, прочитанные по составу, дозе и стандарту",
        "home_og_title": "WellNote Lab — Прочитайте этикетку. Сравните дозу.",
        "home_desc": "Понятные сравнения добавок, средств для ухода за кожей и волосами: что искать на этикетке, что означают числа и с каким референтным значением их сравнивать.",
        "brand_sub": "Добавки и уход за кожей по составу и дозе",
        "skip": "Перейти к содержанию",
        "primary_nav": "Основная навигация",
        "home": "Главная",
        "about": "О сайте",
        "breadcrumb": "Навигационная цепочка",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Добавки и уход за кожей — по составу, дозе и стандарту",
        "hero_desc": "Понятные сравнения добавок, средств для ухода за кожей и волосами. Мы указываем на строку этикетки, которая имеет значение, и на референтное число, с которым её стоит сравнить.",
        "hero_cta": "Прочитать первое руководство",
        "hero_cta2": "О WellNote Lab",
        "hero_points_aria": "Редакционные принципы",
        "hero_points": [
            "Прямая проверка первоисточников (NIH ODS, регулирующие органы, рецензируемые исследования)",
            "Без преувеличений и лечебных обещаний — только факты о составе и дозе",
            "Партнёрские ссылки отделены от редакционного контента",
        ],
        "featured": "Рекомендуемое руководство",
        "featured_sub": "Начните здесь",
        "latest": "Новое",
        "latest_sub": "Недавно опубликованные",
        "categories": "По темам",
        "categories_sub": "Три темы, один стандарт",
        "reading_time": "{n} мин чтения",
        "updated": "Обновлено",
        "byline": "Редакция WellNote Lab",
        "toc": "В этом руководстве",
        "tags": "Теги",
        "affiliate_label": "Раскрытие партнёрских связей",
        "affiliate_text": "Некоторые ссылки на этой странице могут быть партнёрскими, и сайт может получить комиссию при покупке через них.",
        "affiliate_extra": "Комиссии не меняют наши критерии и выводы.",
        "post_disclaimer": "Эта статья — общая информация о составе и питании. Она не является медицинским советом и не заменяет диагностику или лечение. Если у вас есть заболевание или вы принимаете лекарства, поговорите с врачом или фармацевтом.",
        "footer_disclaimer": "Весь контент WellNote Lab — общая информация о составе, количествах и референтных стандартах. Она не является медицинским советом и не диагностирует, не лечит и не предотвращает заболевания. Добавки не являются лекарствами; перед употреблением проконсультируйтесь со специалистом.",
        "footer_desc": "Заметки о добавках и уходе за кожей и волосами по составу, дозе и стандарту. Первоисточники проверяются напрямую, без преувеличений.",
        "footer_explore": "Темы",
        "footer_site": "Сайт",
        "note_eyebrow": "Редакционная политика",
        "note_title": "Реклама и редакция разделены",
        "note_desc": "Мы проверяем первоисточники и фиксируем дату. Партнёрские ссылки никогда не меняют стандарт или вывод.",
        "note_cta": "О сайте и редакционной политике",
        "category_eyebrow": "Тема",
        "article_count": "{n} статей",
        "empty_category": "Статьи по этой теме скоро появятся.",
        "not_found_title": "Страница не найдена",
        "not_found_desc": "Адрес мог измениться, или статья была перемещена. Вернитесь на главную, чтобы найти другое руководство.",
        "not_found_cta": "Главная страница",
        "lang_switch_aria": "Выберите язык",
        "lang_switch_label": "RU",
        "alt_home_label": "English",
        "read": "Читать",
        "more": "все",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Реклама",
    },
    "de": {
        "html_lang": "de",
        "dir": "ltr",
        "lang_native": "Deutsch",
        "og_locale": "de_DE",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — Nahrungsergänzung und Hautpflege, gelesen nach Inhaltsstoff, Dosis und Standard",
        "home_og_title": "WellNote Lab — Etikett lesen. Dosis vergleichen.",
        "home_desc": "Verständliche Vergleiche von Nahrungsergänzungsmitteln sowie Haut- und Haarpflege: worauf Sie auf dem Etikett achten sollten, was die Zahlen bedeuten und mit welchem Referenzwert sie verglichen werden.",
        "brand_sub": "Nahrungsergänzung und Hautpflege nach Inhaltsstoff und Dosis",
        "skip": "Zum Inhalt springen",
        "primary_nav": "Hauptnavigation",
        "home": "Startseite",
        "about": "Über uns",
        "breadcrumb": "Navigationspfad",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Nahrungsergänzung und Hautpflege — nach Inhaltsstoff, Dosis und Standard",
        "hero_desc": "Verständliche Vergleiche von Nahrungsergänzungsmitteln sowie Haut- und Haarpflege. Wir zeigen die Zeile auf dem Etikett, auf die es ankommt, und die Referenzzahl, mit der sie verglichen werden sollte.",
        "hero_cta": "Ersten Leitfaden lesen",
        "hero_cta2": "Über WellNote Lab",
        "hero_points_aria": "Redaktionelle Grundsätze",
        "hero_points": [
            "Primärquellen (NIH ODS, Aufsichtsbehörden, begutachtete Studien) direkt geprüft",
            "Keine Werbesprache, keine Behandlungsversprechen — nur Fakten zu Inhaltsstoff und Dosis",
            "Affiliate-Links und Redaktion bleiben getrennt",
        ],
        "featured": "Empfohlener Leitfaden",
        "featured_sub": "Hier beginnen",
        "latest": "Neueste",
        "latest_sub": "Neu veröffentlicht",
        "categories": "Nach Thema stöbern",
        "categories_sub": "Drei Themen, ein Standard",
        "reading_time": "{n} Min. Lesezeit",
        "updated": "Aktualisiert",
        "byline": "WellNote Lab Redaktion",
        "toc": "In diesem Leitfaden",
        "tags": "Schlagworte",
        "affiliate_label": "Affiliate-Hinweis",
        "affiliate_text": "Einige Links auf dieser Seite können Affiliate-Links sein, und die Website kann beim Kauf über sie eine Provision erhalten.",
        "affiliate_extra": "Provisionen ändern unsere Kriterien und Schlussfolgerungen nicht.",
        "post_disclaimer": "Dieser Artikel ist allgemeine Information über Inhaltsstoffe und Ernährung. Er ist keine medizinische Beratung und ersetzt keine Diagnose oder Behandlung. Wenn Sie eine Erkrankung haben oder Medikamente einnehmen, sprechen Sie mit Ihrer Ärztin, Ihrem Arzt oder Ihrer Apotheke.",
        "footer_disclaimer": "Alle Inhalte von WellNote Lab sind allgemeine Information über Inhaltsstoffe, Mengen und Referenzstandards. Sie sind keine medizinische Beratung und diagnostizieren, behandeln oder verhindern keine Erkrankungen. Nahrungsergänzungsmittel sind keine Arzneimittel; konsultieren Sie vor der Einnahme eine Fachperson.",
        "footer_desc": "Notizen zu Nahrungsergänzung sowie Haut- und Haarpflege nach Inhaltsstoff, Dosis und Standard. Primärquellen werden direkt geprüft, ohne Werbesprache.",
        "footer_explore": "Themen",
        "footer_site": "Website",
        "note_eyebrow": "Redaktionelle Leitlinien",
        "note_title": "Werbung und Redaktion bleiben getrennt",
        "note_desc": "Wir prüfen Primärquellen und halten das Datum fest. Affiliate-Links ändern nie den Standard oder die Schlussfolgerung.",
        "note_cta": "Über uns und redaktionelle Leitlinien",
        "category_eyebrow": "Thema",
        "article_count": "{n} Artikel",
        "empty_category": "Artikel zu diesem Thema sind in Vorbereitung.",
        "not_found_title": "Seite nicht gefunden",
        "not_found_desc": "Die Adresse könnte sich geändert haben oder der Artikel wurde verschoben. Gehen Sie zur Startseite zurück und suchen Sie einen anderen Leitfaden.",
        "not_found_cta": "Deutsche Startseite",
        "lang_switch_aria": "Sprache wählen",
        "lang_switch_label": "DE",
        "alt_home_label": "English",
        "read": "Lesen",
        "more": "alle",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Werbung",
    },
    "fr": {
        "html_lang": "fr",
        "dir": "ltr",
        "lang_native": "Français",
        "og_locale": "fr_FR",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — compléments et soins de la peau, lus par ingrédient, dose et standard",
        "home_og_title": "WellNote Lab — Lisez l'étiquette. Comparez la dose.",
        "home_desc": "Des comparatifs clairs de compléments et de soins de la peau et des cheveux : quoi regarder sur l'étiquette, ce que signifient les chiffres et à quelle valeur de référence les comparer.",
        "brand_sub": "Compléments et soins de la peau par ingrédient et par dose",
        "skip": "Aller au contenu",
        "primary_nav": "Navigation principale",
        "home": "Accueil",
        "about": "À propos",
        "breadcrumb": "Fil d'Ariane",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Compléments et soins de la peau, lus par ingrédient, dose et standard",
        "hero_desc": "Des comparatifs clairs de compléments et de soins de la peau et des cheveux. Nous indiquons la ligne de l'étiquette qui compte et le chiffre de référence auquel la comparer.",
        "hero_cta": "Lire le premier guide",
        "hero_cta2": "À propos de WellNote Lab",
        "hero_points_aria": "Principes éditoriaux",
        "hero_points": [
            "Sources primaires vérifiées directement (NIH ODS, autorités de réglementation, études évaluées par les pairs)",
            "Pas de surenchère, pas d'allégations de traitement — juste les faits sur l'ingrédient et la dose",
            "Liens d'affiliation et éditorial tenus séparés",
        ],
        "featured": "Guide à la une",
        "featured_sub": "Commencez ici",
        "latest": "Derniers articles",
        "latest_sub": "Nouvellement publiés",
        "categories": "Parcourir par thème",
        "categories_sub": "Trois thèmes, un même standard",
        "reading_time": "{n} min de lecture",
        "updated": "Mis à jour",
        "byline": "La rédaction WellNote Lab",
        "toc": "Dans ce guide",
        "tags": "Mots-clés",
        "affiliate_label": "Déclaration d'affiliation",
        "affiliate_text": "Certains liens sur cette page peuvent être des liens d'affiliation, et le site peut recevoir une commission si vous achetez par leur intermédiaire.",
        "affiliate_extra": "Les commissions ne changent pas nos critères ni nos conclusions.",
        "post_disclaimer": "Cet article est une information générale sur les ingrédients et la nutrition. Ce n'est pas un avis médical et cela ne remplace pas un diagnostic ou un traitement. Si vous avez une maladie ou prenez des médicaments, parlez-en à votre médecin ou à votre pharmacien.",
        "footer_disclaimer": "Tout le contenu de WellNote Lab est une information générale sur les ingrédients, les quantités et les standards de référence. Ce n'est pas un avis médical et cela ne diagnostique, ne traite ni ne prévient aucune maladie. Les compléments ne sont pas des médicaments ; consultez un professionnel avant utilisation.",
        "footer_desc": "Des notes qui lisent les compléments et les soins de la peau et des cheveux par ingrédient, dose et standard. Sources primaires vérifiées directement, sans surenchère.",
        "footer_explore": "Thèmes",
        "footer_site": "Site",
        "note_eyebrow": "Politique éditoriale",
        "note_title": "La publicité et l'éditorial restent séparés",
        "note_desc": "Nous vérifions les sources primaires et notons la date. Les liens d'affiliation ne changent jamais le standard ni la conclusion.",
        "note_cta": "À propos et politique éditoriale",
        "category_eyebrow": "Thème",
        "article_count": "{n} article(s)",
        "empty_category": "Les articles sur ce thème arrivent bientôt.",
        "not_found_title": "Page introuvable",
        "not_found_desc": "L'adresse a peut-être changé ou l'article a été déplacé. Revenez à l'accueil pour trouver un autre guide.",
        "not_found_cta": "Accueil en français",
        "lang_switch_aria": "Choisir la langue",
        "lang_switch_label": "FR",
        "alt_home_label": "English",
        "read": "Lire",
        "more": "tout",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Publicité",
    },
    "el": {
        "html_lang": "el",
        "dir": "ltr",
        "lang_native": "Ελληνικά",
        "og_locale": "el_GR",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — συμπληρώματα και περιποίηση δέρματος, διαβάζονται με συστατικό, δόση και πρότυπο",
        "home_og_title": "WellNote Lab — Διάβασε την ετικέτα. Σύγκρινε τη δόση.",
        "home_desc": "Κατανοητές συγκρίσεις συμπληρωμάτων και προϊόντων περιποίησης δέρματος και μαλλιών: τι να κοιτάς στην ετικέτα, τι σημαίνουν οι αριθμοί και με ποια τιμή αναφοράς να τους συγκρίνεις.",
        "brand_sub": "Συμπληρώματα και περιποίηση δέρματος με συστατικό και δόση",
        "skip": "Μετάβαση στο περιεχόμενο",
        "primary_nav": "Κύρια πλοήγηση",
        "home": "Αρχική",
        "about": "Σχετικά",
        "breadcrumb": "Διαδρομή",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Συμπληρώματα και περιποίηση δέρματος με συστατικό, δόση και πρότυπο",
        "hero_desc": "Κατανοητές συγκρίσεις συμπληρωμάτων και προϊόντων περιποίησης δέρματος και μαλλιών. Δείχνουμε τη γραμμή της ετικέτας που έχει σημασία και τον αριθμό αναφοράς με τον οποίο πρέπει να συγκριθεί.",
        "hero_cta": "Διάβασε τον πρώτο οδηγό",
        "hero_cta2": "Σχετικά με το WellNote Lab",
        "hero_points_aria": "Συντακτικές αρχές",
        "hero_points": [
            "Άμεσος έλεγχος πρωτογενών πηγών (NIH ODS, ρυθμιστικές αρχές, μελέτες με κριτική αναθεώρηση)",
            "Χωρίς υπερβολές και θεραπευτικούς ισχυρισμούς — μόνο γεγονότα για συστατικό και δόση",
            "Οι σύνδεσμοι συνεργασίας μένουν χωριστοί από τη σύνταξη",
        ],
        "featured": "Προτεινόμενος οδηγός",
        "featured_sub": "Ξεκίνα εδώ",
        "latest": "Πρόσφατα",
        "latest_sub": "Νέες δημοσιεύσεις",
        "categories": "Περιήγηση ανά θέμα",
        "categories_sub": "Τρία θέματα, ένα πρότυπο",
        "reading_time": "{n} λεπτά ανάγνωση",
        "updated": "Ενημερώθηκε",
        "byline": "Συντακτική ομάδα WellNote Lab",
        "toc": "Σε αυτόν τον οδηγό",
        "tags": "Ετικέτες",
        "affiliate_label": "Γνωστοποίηση συνεργασιών",
        "affiliate_text": "Ορισμένοι σύνδεσμοι σε αυτή τη σελίδα μπορεί να είναι σύνδεσμοι συνεργασίας και το site μπορεί να λάβει προμήθεια αν αγοράσεις μέσω αυτών.",
        "affiliate_extra": "Οι προμήθειες δεν αλλάζουν τα κριτήρια και τα συμπεράσματά μας.",
        "post_disclaimer": "Αυτό το άρθρο είναι γενική πληροφορία για συστατικά και διατροφή. Δεν είναι ιατρική συμβουλή και δεν αντικαθιστά τη διάγνωση ή τη θεραπεία. Αν έχεις κάποια πάθηση ή παίρνεις φάρμακα, μίλα με τον γιατρό ή τον φαρμακοποιό σου.",
        "footer_disclaimer": "Όλο το περιεχόμενο του WellNote Lab είναι γενική πληροφορία για συστατικά, ποσότητες και πρότυπα αναφοράς. Δεν είναι ιατρική συμβουλή και δεν διαγιγνώσκει, δεν θεραπεύει και δεν προλαμβάνει καμία πάθηση. Τα συμπληρώματα δεν είναι φάρμακα· συμβουλέψου έναν ειδικό πριν από τη χρήση.",
        "footer_desc": "Σημειώσεις που διαβάζουν συμπληρώματα και περιποίηση δέρματος και μαλλιών με συστατικό, δόση και πρότυπο. Οι πρωτογενείς πηγές ελέγχονται άμεσα, χωρίς υπερβολές.",
        "footer_explore": "Θέματα",
        "footer_site": "Ιστότοπος",
        "note_eyebrow": "Συντακτική πολιτική",
        "note_title": "Η διαφήμιση και η σύνταξη μένουν χωριστά",
        "note_desc": "Ελέγχουμε τις πρωτογενείς πηγές και καταγράφουμε την ημερομηνία. Οι σύνδεσμοι συνεργασίας δεν αλλάζουν ποτέ το πρότυπο ή το συμπέρασμα.",
        "note_cta": "Σχετικά και συντακτική πολιτική",
        "category_eyebrow": "Θέμα",
        "article_count": "{n} άρθρα",
        "empty_category": "Άρθρα για αυτό το θέμα έρχονται σύντομα.",
        "not_found_title": "Η σελίδα δεν βρέθηκε",
        "not_found_desc": "Η διεύθυνση μπορεί να άλλαξε ή το άρθρο να μετακινήθηκε. Επίστρεψε στην αρχική για να βρεις άλλον οδηγό.",
        "not_found_cta": "Ελληνική αρχική",
        "lang_switch_aria": "Επιλογή γλώσσας",
        "lang_switch_label": "EL",
        "alt_home_label": "English",
        "read": "Διάβασε",
        "more": "όλα",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Διαφήμιση",
    },
    "pl": {
        "html_lang": "pl",
        "dir": "ltr",
        "lang_native": "Polski",
        "og_locale": "pl_PL",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — suplementy i pielęgnacja skóry czytane przez składnik, dawkę i standard",
        "home_og_title": "WellNote Lab — Przeczytaj etykietę. Porównaj dawkę.",
        "home_desc": "Zrozumiałe porównania suplementów oraz pielęgnacji skóry i włosów: na co patrzeć na etykiecie, co oznaczają liczby i z jaką wartością referencyjną je porównywać.",
        "brand_sub": "Suplementy i pielęgnacja skóry przez składnik i dawkę",
        "skip": "Przejdź do treści",
        "primary_nav": "Nawigacja główna",
        "home": "Strona główna",
        "about": "O nas",
        "breadcrumb": "Ścieżka nawigacji",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Suplementy i pielęgnacja skóry przez składnik, dawkę i standard",
        "hero_desc": "Zrozumiałe porównania suplementów oraz pielęgnacji skóry i włosów. Wskazujemy wiersz etykiety, który ma znaczenie, i liczbę referencyjną, z którą warto go porównać.",
        "hero_cta": "Przeczytaj pierwszy przewodnik",
        "hero_cta2": "O WellNote Lab",
        "hero_points_aria": "Zasady redakcyjne",
        "hero_points": [
            "Bezpośrednie sprawdzanie źródeł pierwotnych (NIH ODS, urzędy regulacyjne, prace recenzowane)",
            "Bez przesady i obietnic leczenia — tylko fakty o składniku i dawce",
            "Linki partnerskie oddzielone od treści redakcyjnych",
        ],
        "featured": "Polecany przewodnik",
        "featured_sub": "Zacznij tutaj",
        "latest": "Najnowsze",
        "latest_sub": "Świeżo opublikowane",
        "categories": "Przeglądaj według tematu",
        "categories_sub": "Trzy tematy, jeden standard",
        "reading_time": "{n} min czytania",
        "updated": "Zaktualizowano",
        "byline": "Redakcja WellNote Lab",
        "toc": "W tym przewodniku",
        "tags": "Tagi",
        "affiliate_label": "Ujawnienie linków partnerskich",
        "affiliate_text": "Niektóre linki na tej stronie mogą być linkami partnerskimi, a serwis może otrzymać prowizję od zakupu przez nie.",
        "affiliate_extra": "Prowizje nie zmieniają naszych kryteriów ani wniosków.",
        "post_disclaimer": "Ten artykuł to ogólna informacja o składnikach i żywieniu. Nie jest poradą medyczną i nie zastępuje diagnozy ani leczenia. Jeśli masz chorobę lub przyjmujesz leki, porozmawiaj z lekarzem lub farmaceutą.",
        "footer_disclaimer": "Cała treść WellNote Lab to ogólna informacja o składnikach, ilościach i standardach odniesienia. Nie jest poradą medyczną i nie diagnozuje, nie leczy ani nie zapobiega żadnym schorzeniom. Suplementy nie są lekami; przed użyciem skonsultuj się ze specjalistą.",
        "footer_desc": "Notatki czytające suplementy oraz pielęgnację skóry i włosów przez składnik, dawkę i standard. Źródła pierwotne sprawdzane bezpośrednio, bez przesady.",
        "footer_explore": "Tematy",
        "footer_site": "Serwis",
        "note_eyebrow": "Polityka redakcyjna",
        "note_title": "Reklama i redakcja są oddzielone",
        "note_desc": "Sprawdzamy źródła pierwotne i zapisujemy datę. Linki partnerskie nigdy nie zmieniają standardu ani wniosku.",
        "note_cta": "O nas i polityka redakcyjna",
        "category_eyebrow": "Temat",
        "article_count": "{n} artykułów",
        "empty_category": "Artykuły na ten temat już wkrótce.",
        "not_found_title": "Nie znaleziono strony",
        "not_found_desc": "Adres mógł się zmienić lub artykuł został przeniesiony. Wróć na stronę główną, aby znaleźć inny przewodnik.",
        "not_found_cta": "Polska strona główna",
        "lang_switch_aria": "Wybierz język",
        "lang_switch_label": "PL",
        "alt_home_label": "English",
        "read": "Czytaj",
        "more": "wszystkie",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Reklama",
    },
    "ky": {
        "html_lang": "ky",
        "og_locale": "ky_KG",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — Кошумчалар жана тери камкордугу: ингредиент жана доза боюнча окуу",
        "home_og_title": "WellNote Lab — Этикетканы оку. Дозаны салыштыр.",
        "home_desc": "Кошумчалар, тери жана чач камкордугунун ингредиенттери боюнча түшүнүктүү салыштыруулар: этикеткадан эмнени кароо керек, сандар эмнени билдирет жана кайсы маалымдама маани менен салыштыруу керек.",
        "brand_sub": "Кошумчалар жана тери камкордугу: ингредиент жана доза боюнча",
        "skip": "Мазмунга өтүү",
        "primary_nav": "Негизги меню",
        "home": "Башкы бет",
        "about": "Сайт жөнүндө",
        "breadcrumb": "Учурдагы жер",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Кошумчалар жана тери камкордугу: ингредиент, доза жана стандарт боюнча",
        "hero_desc": "Кошумчалар, тери жана чач камкордугунун ингредиенттери боюнча түшүнүктүү салыштыруулар. Биз этикеткадагы маанилүү сапты жана аны менен салыштыруу керек болгон маалымдама санды көрсөтөбүз.",
        "hero_cta": "Биринчи жетектеме",
        "hero_cta2": "WellNote Lab жөнүндө",
        "hero_points_aria": "Редакциялык принциптер",
        "hero_points": [
            "Баштапкы булактар (NIH ODS, мамлекеттик органдар, рецензияланган изилдөөлөр) түз текшерилет",
            "Ашыкча мактабайбыз жана дарылоо убадасын бербейбиз — ингредиент менен дозанын фактылары гана",
            "Аффилиат шилтемелер менен редакциялык мазмун өз-өзүнчө кармалат",
        ],
        "featured": "Сунушталган жетектеме",
        "featured_sub": "Бул жерден баштаңыз",
        "latest": "Эң жаңы",
        "latest_sub": "Жаңы чыккандар",
        "categories": "Тема боюнча тандаңыз",
        "categories_sub": "Үч тема, бир стандарт",
        "reading_time": "{n} мүнөт окуу",
        "updated": "Жаңыланды",
        "byline": "WellNote Lab редакциясы",
        "toc": "Бул макаланын мазмуну",
        "tags": "Тегдер",
        "affiliate_label": "Аффилиат эскертүүсү",
        "affiliate_text": "Бул баракчадагы айрым шилтемелер аффилиаттык шилтемелер болушу мүмкүн; алар аркылуу сатып алсаңыз, сайт комиссия ала алат.",
        "affiliate_extra": "Комиссиялар биздин критерийлерге жана жыйынтыктарга таасир кылбайт.",
        "post_disclaimer": "Бул макала ингредиенттер жана азыктык жөнүндө жалпы маалымат. Ал медициналык кеңеш эмес жана диагноз коюуну же дарылоону алмаштырбайт. Оорусуңуз болсо же дары ичип жатсаңыз, дарыгер же фармацевт менен сүйлөшүңүз.",
        "footer_disclaimer": "WellNote Labдын бардык мазмуну ингредиенттер, өлчөмдөр жана маалымдама стандарттар жөнүндө жалпы маалымат. Ал медициналык кеңеш эмес жана эч бир ооруну аныктабайт, дарылабайт, алдын албайт. Тамак-аш кошумчалары дары эмес; колдонуудан мурун адис менен кеңешиңиз.",
        "footer_desc": "Кошумчалар, тери жана чач камкордугун ингредиент, доза жана стандарт боюнча окуган жазуулар. Баштапкы булактар түз текшерилет, ашыкча жок.",
        "footer_explore": "Темалар",
        "footer_site": "Сайт",
        "note_eyebrow": "Редакциялык саясат",
        "note_title": "Жарнак менен редакциялык мазмун бөлүнгөн",
        "note_desc": "Баштапкы булактарды текшерип, күнүн жазып коёбуз. Аффилиат шилтемелер стандартты да, жыйынтыкты да өзгөртпөйт.",
        "note_cta": "Сайт жөнүндө жана редакциялык саясат",
        "category_eyebrow": "Тема",
        "article_count": "{n} макала",
        "empty_category": "Бул тема боюнча макалалар даярдалып жатат.",
        "not_found_title": "Баракча табылган жок",
        "not_found_desc": "Дарек өзгөргөн же макала башка жерге жылган болушу мүмкүн. Башкы бетке кайтып, башка жетектемени табыңыз.",
        "not_found_cta": "Кыргыз тилиндеги башкы бет",
        "lang_switch_aria": "Тилди тандаңыз",
        "lang_switch_label": "KY",
        "lang_native": "Кыргызча",
        "dir": "ltr",
        "alt_home_label": "English",
        "read": "Окуу",
        "more": "баары",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Жарнак",
    },
    "ja": {
        "html_lang": "ja",
        "og_locale": "ja_JP",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — 成分・含有量・基準で読むサプリメント・スキンケアノート",
        "home_og_title": "WellNote Lab — 成分と含有量、基準から読む健康ノート",
        "home_desc": "サプリメント・スキンケア・ヘアケア製品を、誇張せずに成分・含有量・基準で整理します。ラベルのどこを見るべきか、その数字が何と比べる数字なのかを一緒に確認します。",
        "brand_sub": "成分・含有量・基準で読む健康ノート",
        "skip": "本文へスキップ",
        "primary_nav": "メインメニュー",
        "home": "ホーム",
        "about": "サイトについて",
        "breadcrumb": "現在の位置",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "成分と含有量、基準から読む健康ノート",
        "hero_desc": "サプリメント・スキンケア・ヘアケア製品を、誇張せずに成分・含有量・基準で整理します。ラベルのどこを見るべきか、その数字が何と比べる数字なのかを一緒に確認します。",
        "hero_cta": "最初のガイドを読む",
        "hero_cta2": "WellNote Lab について",
        "hero_points_aria": "編集方針",
        "hero_points": [
            "一次資料（NIH ODS・政府機関・査読論文）を直接確認",
            "誇張や治療表現を使わず、成分・含有量の基準で整理",
            "アフィリエイト・広告と編集を分離",
        ],
        "featured": "注目のガイド",
        "featured_sub": "まず読むガイド",
        "latest": "最新記事",
        "latest_sub": "新しく公開した記事",
        "categories": "テーマから探す",
        "categories_sub": "3つのテーマで整理",
        "reading_time": "{n}分で読めます",
        "updated": "更新",
        "byline": "WellNote Lab 編集部",
        "toc": "この記事の目次",
        "tags": "タグ",
        "affiliate_label": "アフィリエイト開示",
        "affiliate_text": "本ページの一部のリンクはアフィリエイトリンクであり、リンク経由で購入された場合にサイトが一定の手数料を受け取ることがあります。",
        "affiliate_extra": "手数料の有無は記事の基準や結論に影響しません。",
        "post_disclaimer": "この記事は成分・栄養に関する一般的な情報をまとめたもので、病気の診断・治療・予防の代わりにはなりません。持病がある方や薬を服用中の方は、医師・薬剤師に相談してください。",
        "footer_disclaimer": "WellNote Lab のすべてのコンテンツは成分・含有量・基準に関する一般的な情報であり、医学的な診断・治療・予防の代わりにはなりません。サプリメントは医薬品ではありません。使用前に専門家に相談してください。",
        "footer_desc": "成分・含有量・基準で読むサプリメント・スキンケア・ヘアケアノート。一次資料を直接確認し、誇張なくまとめます。",
        "footer_explore": "テーマ",
        "footer_site": "サイト",
        "note_eyebrow": "編集方針",
        "note_title": "広告と編集は分離されています",
        "note_desc": "一次資料を確認し、確認日・更新日を残します。アフィリエイトリンクがあっても基準と結論は変わりません。",
        "note_cta": "サイトについて・編集方針",
        "category_eyebrow": "テーマ",
        "article_count": "記事 {n} 件",
        "empty_category": "このテーマの記事を準備中です。もうすぐ公開します。",
        "not_found_title": "ページが見つかりません",
        "not_found_desc": "アドレスが変わったか、記事が移動した可能性があります。ホームに戻って他の記事を探してください。",
        "not_found_cta": "日本語ホームへ",
        "lang_switch_aria": "言語を選択",
        "lang_switch_label": "JA",
        "lang_native": "日本語",
        "dir": "ltr",
        "alt_home_label": "English",
        "read": "読む",
        "more": "一覧へ",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "広告",
    },
    "zh": {
        "html_lang": "zh",
        "og_locale": "zh_CN",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — 按成分、含量和标准读懂营养补充剂与护肤",
        "home_og_title": "WellNote Lab — 读懂标签，比较剂量",
        "home_desc": "用平实的语言比较营养补充剂、护肤和护发成分：标签上该看什么、这些数字是什么意思、应该和哪个参考值对照。",
        "brand_sub": "按成分与剂量读懂营养补充剂和护肤",
        "skip": "跳到正文",
        "primary_nav": "主导航",
        "home": "首页",
        "about": "关于",
        "breadcrumb": "当前位置",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "按成分、剂量和标准读懂营养补充剂与护肤",
        "hero_desc": "用平实的语言比较营养补充剂、护肤和护发成分。我们指出标签上真正重要的那一行，以及应该与之对照的参考数字。",
        "hero_cta": "阅读首篇指南",
        "hero_cta2": "关于 WellNote Lab",
        "hero_points_aria": "编辑原则",
        "hero_points": [
            "直接核对一手资料（NIH ODS、监管机构、同行评审研究）",
            "不夸大、不作疗效宣称——只讲成分和剂量事实",
            "联盟链接与编辑内容分开",
        ],
        "featured": "推荐指南",
        "featured_sub": "从这里开始",
        "latest": "最新",
        "latest_sub": "最新发布",
        "categories": "按主题浏览",
        "categories_sub": "三个主题，一套标准",
        "reading_time": "阅读约 {n} 分钟",
        "updated": "更新于",
        "byline": "WellNote Lab 编辑部",
        "toc": "本文目录",
        "tags": "标签",
        "affiliate_label": "联盟链接披露",
        "affiliate_text": "本页面的部分链接为联盟链接；通过链接购买时，网站可能获得一定比例的佣金。",
        "affiliate_extra": "佣金不会改变我们的标准和结论。",
        "post_disclaimer": "本文是有关成分与营养的一般信息，不构成医疗建议，也不能替代诊断或治疗。如有疾病或正在服药，请咨询医生或药师。",
        "footer_disclaimer": "WellNote Lab 的全部内容均为关于成分、含量和参考标准的一般信息，不构成医疗建议，也不能诊断、治疗或预防任何疾病。膳食补充剂不是药品，使用前请咨询专业人士。",
        "footer_desc": "按成分、剂量和标准读懂补充剂、护肤与护发。直接核对一手资料，不夸大。",
        "footer_explore": "主题",
        "footer_site": "网站",
        "note_eyebrow": "编辑方针",
        "note_title": "广告与编辑内容分开",
        "note_desc": "我们核对一手资料并记录日期。联盟链接绝不会改变标准或结论。",
        "note_cta": "关于与编辑方针",
        "category_eyebrow": "主题",
        "article_count": "{n} 篇文章",
        "empty_category": "该主题的文章正在准备中。",
        "not_found_title": "页面未找到",
        "not_found_desc": "地址可能已变更，或文章已移动。请返回首页查找其他指南。",
        "not_found_cta": "中文首页",
        "lang_switch_aria": "选择语言",
        "lang_switch_label": "ZH",
        "lang_native": "简体中文",
        "dir": "ltr",
        "alt_home_label": "English",
        "read": "阅读",
        "more": "全部",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "广告",
    },
    "es": {
        "html_lang": "es",
        "og_locale": "es_ES",
        "og_locale_alt": "en_US",
        "site_title_suffix": "WellNote Lab",
        "home_title": "WellNote Lab — Suplementos y cuidado de la piel, leídos por ingrediente y dosis",
        "home_og_title": "WellNote Lab — Lee la etiqueta. Compara la dosis.",
        "home_desc": "Comparaciones claras de suplementos y de ingredientes para el cuidado de la piel y el cabello: qué mirar en la etiqueta, qué significan los números y con qué valor de referencia compararlos.",
        "brand_sub": "Suplementos y cuidado de la piel, por ingrediente y dosis",
        "skip": "Saltar al contenido",
        "primary_nav": "Navegación principal",
        "home": "Inicio",
        "about": "Acerca de",
        "breadcrumb": "Ruta de navegación",
        "hero_eyebrow": "WellNote Lab",
        "hero_title": "Suplementos y cuidado de la piel, leídos por ingrediente, dosis y estándar",
        "hero_desc": "Comparaciones claras de suplementos y de ingredientes para el cuidado de la piel y el cabello. Señalamos la línea de la etiqueta que importa y el número de referencia con el que hay que compararla.",
        "hero_cta": "Leer la primera guía",
        "hero_cta2": "Acerca de WellNote Lab",
        "hero_points_aria": "Principios editoriales",
        "hero_points": [
            "Fuentes primarias (NIH ODS, reguladores, estudios revisados por pares) comprobadas directamente",
            "Sin exageraciones ni promesas de tratamiento: solo datos de ingrediente y dosis",
            "Los enlaces de afiliado y el contenido editorial se mantienen separados",
        ],
        "featured": "Guía destacada",
        "featured_sub": "Empieza aquí",
        "latest": "Lo más reciente",
        "latest_sub": "Recién publicado",
        "categories": "Ver por tema",
        "categories_sub": "Tres temas, un criterio",
        "reading_time": "{n} min de lectura",
        "updated": "Actualizado",
        "byline": "Equipo editorial de WellNote Lab",
        "toc": "En esta guía",
        "tags": "Etiquetas",
        "affiliate_label": "Divulgación de afiliados",
        "affiliate_text": "Algunos enlaces de esta página son enlaces de afiliado y el sitio puede recibir una comisión si compras a través de ellos.",
        "affiliate_extra": "Las comisiones no cambian nuestros criterios ni nuestras conclusiones.",
        "post_disclaimer": "Este artículo es información general sobre ingredientes y nutrición. No es consejo médico ni sustituye el diagnóstico o el tratamiento. Si tienes alguna condición o tomas medicación, habla con tu médico o farmacéutico.",
        "footer_disclaimer": "Todo el contenido de WellNote Lab es información general sobre ingredientes, cantidades y estándares de referencia. No es consejo médico ni diagnostica, trata o previene ninguna condición. Los suplementos dietéticos no son medicamentos; consulta a un profesional antes de usarlos.",
        "footer_desc": "Notas que leen los suplementos y el cuidado de la piel y el cabello por ingrediente, dosis y estándar. Fuentes primarias comprobadas directamente, sin exageraciones.",
        "footer_explore": "Temas",
        "footer_site": "Sitio",
        "note_eyebrow": "Política editorial",
        "note_title": "La publicidad y lo editorial se mantienen separados",
        "note_desc": "Comprobamos fuentes primarias y registramos la fecha. Los enlaces de afiliado nunca cambian el criterio ni la conclusión.",
        "note_cta": "Acerca de y política editorial",
        "category_eyebrow": "Tema",
        "article_count": "{n} artículo(s)",
        "empty_category": "Los artículos sobre este tema están en camino.",
        "not_found_title": "Página no encontrada",
        "not_found_desc": "Puede que la dirección haya cambiado o que el artículo se haya movido. Vuelve al inicio para encontrar otra guía.",
        "not_found_cta": "Inicio en español",
        "lang_switch_aria": "Elegir idioma",
        "lang_switch_label": "ES",
        "lang_native": "Español",
        "dir": "ltr",
        "alt_home_label": "English",
        "read": "Leer",
        "more": "todos",
        "back_arrow": "←",
        "rss_alt_label": "English",
        "ad_label": "Publicidad",
    },
}

CALLOUT_LABELS = {
    "ko": {"summary": "핵심 요약", "note": "참고", "warning": "주의", "tip": "핵심 요약"},
    "en": {"summary": "At a glance", "note": "Note", "warning": "Caution", "tip": "At a glance"},
    "tr": {"summary": "Kısaca", "note": "Not", "warning": "Dikkat", "tip": "Kısaca"},
    "ar": {"summary": "ملخص سريع", "note": "ملاحظة", "warning": "تحذير", "tip": "ملخص سريع"},
    "th": {"summary": "สรุปสั้น ๆ", "note": "หมายเหตุ", "warning": "ข้อควรระวัง", "tip": "สรุปสั้น ๆ"},
    "bg": {"summary": "Накратко", "note": "Бележка", "warning": "Внимание", "tip": "Накратко"},
    "ru": {"summary": "Коротко", "note": "Примечание", "warning": "Внимание", "tip": "Коротко"},
    "de": {"summary": "Auf einen Blick", "note": "Hinweis", "warning": "Vorsicht", "tip": "Auf einen Blick"},
    "fr": {"summary": "L'essentiel", "note": "Remarque", "warning": "Attention", "tip": "L'essentiel"},
    "el": {"summary": "Με μια ματιά", "note": "Σημείωση", "warning": "Προσοχή", "tip": "Με μια ματιά"},
    "pl": {"summary": "W skrócie", "note": "Uwaga", "warning": "Ostrożnie", "tip": "W skrócie"},
    "ky": {"summary": "Кыскача", "note": "Эскертүү", "warning": "Абайлаңыз", "tip": "Кыскача"},
    "ja": {"summary": "要点", "note": "注記", "warning": "注意", "tip": "要点"},
    "zh": {"summary": "要点速览", "note": "备注", "warning": "注意", "tip": "要点速览"},
    "es": {"summary": "En resumen", "note": "Nota", "warning": "Precaución", "tip": "En resumen"},
}

# Right-to-left languages (adds dir="rtl" to <html> and RTL CSS adjustments).
RTL_LANGS = {"ar", "he", "fa", "ur"}

# Localised month names for display dates (index 1..12).
MONTHS: dict[str, list[str]] = {
    "tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"],
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
    "th": ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"],
    "bg": ["януари", "февруари", "март", "април", "май", "юни", "юли", "август", "септември", "октомври", "ноември", "декември"],
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "el": ["Ιανουαρίου", "Φεβρουαρίου", "Μαρτίου", "Απριλίου", "Μαΐου", "Ιουνίου", "Ιουλίου", "Αυγούστου", "Σεπτεμβρίου", "Οκτωβρίου", "Νοεμβρίου", "Δεκεμβρίου"],
    "pl": ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"],
    "ky": ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"],
    "ja": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    "zh": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
}

# RFC 5646 language tags for RSS <language>.
RSS_LANG_CODES: dict[str, str] = {
    "ko": "ko-KR",
    "en": "en-US",
    "tr": "tr-TR",
    "ar": "ar",
    "th": "th-TH",
    "bg": "bg-BG",
    "ru": "ru-RU",
    "de": "de-DE",
    "fr": "fr-FR",
    "el": "el-GR",
    "pl": "pl-PL",
    "ky": "ky-KG",
    "ja": "ja-JP",
    "zh": "zh-CN",
    "es": "es-ES",
}

COVER_VARIANTS = ["", "card-cover--alt", "card-cover--sand"]

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as fh:
        cfg = json.load(fh)
    # Defaults for optional SEO keys so build.py never crashes on a partial config.
    for key in (
        "google_site_verification",
        "naver_site_verification",
        "bing_site_verification",
        "yandex_verification",
        "custom_domain",
    ):
        cfg.setdefault(key, "")
    cfg.setdefault("adsense", {})
    cfg["adsense"].setdefault("client", "")
    cfg["adsense"].setdefault("slots", {})
    cfg.setdefault("affiliate", {})
    return cfg


CFG = load_config()
SITE_URL = CFG["site_url"].rstrip("/")
_PARSED = urlparse(SITE_URL)
ORIGIN = f"{_PARSED.scheme}://{_PARSED.netloc}"
PREFIX = _PARSED.path.rstrip("/")  # "" for a root domain / user site
DEFAULT_LANG = CFG.get("default_lang", "ko")
LANGS: list[str] = list(CFG.get("languages", ["ko", "en"]))
CATEGORIES: list[dict] = CFG.get("categories", [])
CATEGORY_BY_SLUG = {c["slug"]: c for c in CATEGORIES}


def _asset_version() -> str:
    """Short cache-busting hash of the CSS/JS bundle (changes only when assets change)."""
    digest = hashlib.sha256()
    for rel in ("assets/css/style.css", "assets/js/site.js"):
        path = STATIC_DIR / rel
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()[:10]


ASSET_VER = _asset_version()


def ui_for(lang: str) -> dict:
    return STRINGS.get(lang, STRINGS[DEFAULT_LANG])


def href(path: str) -> str:
    """Root-relative href including any sub-path in site_url."""
    if not path.startswith("/"):
        path = "/" + path
    return f"{PREFIX}{path}"


def abs_url(path: str) -> str:
    if not path.startswith("/"):
        path = "/" + path
    return f"{ORIGIN}{PREFIX}{path}"


def home_path(lang: str) -> str:
    return "/" if lang == DEFAULT_LANG else f"/{lang}/"


def post_path(post: "Post") -> str:
    return f"/{post.lang}/{post.slug}/"


def category_path(lang: str, slug: str) -> str:
    return f"/{lang}/category/{slug}/"


def rss_path(lang: str) -> str:
    return "/rss.xml" if lang == DEFAULT_LANG else f"/{lang}/rss.xml"


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def esc(text: str) -> str:
    return html.escape(str(text), quote=False)


def attr(text: str) -> str:
    return html.escape(str(text), quote=True)


_TEMPLATE_CACHE: dict[str, str] = {}


def fill(template_name: str, mapping: dict) -> str:
    if template_name not in _TEMPLATE_CACHE:
        _TEMPLATE_CACHE[template_name] = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")

    def repl(match: re.Match) -> str:
        key = match.group(1)
        cur = mapping
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                raise KeyError(f"Template {template_name}: missing value for {{{{{key}}}}}")
        if isinstance(cur, (list, tuple)):
            return "\n".join(str(x) for x in cur)
        return str(cur)

    return re.sub(r"\{\{([\w.]+)\}\}", repl, _TEMPLATE_CACHE[template_name])


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def format_date_iso(iso: str, lang: str) -> str:
    try:
        dt = datetime.strptime(iso, "%Y-%m-%d")
    except ValueError:
        return iso
    if lang == "ko":
        return f"{dt.year}년 {dt.month}월 {dt.day}일"
    if lang in ("ja", "zh"):
        return f"{dt.year}年{dt.month}月{dt.day}日"
    if lang in MONTHS:
        return f"{dt.day} {MONTHS[lang][dt.month - 1]} {dt.year}"
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def strip_tags(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def format_datetime_rfc822(iso: str) -> str:
    dt = datetime.strptime(iso, "%Y-%m-%d").replace(hour=9, minute=0, tzinfo=KST)
    return format_datetime(dt)


# ---------------------------------------------------------------------------
# Front matter + Markdown
# ---------------------------------------------------------------------------


def parse_front_matter(text: str) -> tuple[dict, str]:
    text = text.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}, text
    lines = text.split("\n")
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return {}, text
    meta: dict = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key = key.strip()
        value = value.strip()
        if value.startswith("[") or value.startswith('"') or value.startswith("{"):
            try:
                meta[key] = json.loads(value)
                continue
            except json.JSONDecodeError:
                if value.startswith("[") and value.endswith("]"):
                    inner = value[1:-1].strip()
                    meta[key] = [v.strip().strip('"').strip("'") for v in inner.split(",") if v.strip()]
                    continue
                value = value.strip('"')
        if value.lower() in ("true", "false"):
            meta[key] = value.lower() == "true"
        else:
            meta[key] = value
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return meta, body


def heading_id(text: str) -> str:
    t = strip_tags(text).strip().lower()
    t = unicodedata.normalize("NFC", t)
    kept = []
    for ch in t:
        category = unicodedata.category(ch)
        if ch in " -_" or category[0] in ("L", "N", "M"):
            kept.append(ch)
    t = "".join(kept)
    t = re.sub(r"\s+", "-", t).strip("-")
    return t or "section"


INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
INLINE_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
RAW_INLINE_TAG_RE = re.compile(r"</?(?:sup|sub|br|strong|em)\b[^>]*>", re.I)
IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
ITALIC_RE = re.compile(r"(?<!\*)\*(?!\*)(?=\S)(.+?)(?<=\S)(?<!\*)\*(?!\*)")


def inline(text: str) -> str:
    stash: list[str] = []

    def keep(value: str) -> str:
        stash.append(value)
        return f"\x00{len(stash) - 1}\x00"

    text = INLINE_CODE_RE.sub(lambda m: keep("<code>" + esc(m.group(1)) + "</code>"), text)
    text = INLINE_COMMENT_RE.sub(lambda m: keep(m.group(0)), text)
    text = RAW_INLINE_TAG_RE.sub(lambda m: keep(m.group(0).lower()), text)

    text = esc(text)

    def img_repl(m: re.Match) -> str:
        alt = m.group(1)
        url = m.group(2)
        title = f' title="{m.group(3)}"' if m.group(3) else ""
        return f'<img src="{url}" alt="{alt}"{title} loading="lazy">'

    text = IMG_RE.sub(img_repl, text)

    def link_repl(m: re.Match) -> str:
        label, url, title = m.group(1), m.group(2), m.group(3)
        title_attr = f' title="{title}"' if title else ""
        if url.startswith(("http://", "https://", "mailto:")):
            return f'<a href="{url}"{title_attr} target="_blank" rel="noopener noreferrer">{label}</a>'
        return f'<a href="{url}"{title_attr}>{label}</a>'

    text = LINK_RE.sub(link_repl, text)
    text = BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = ITALIC_RE.sub(r"<em>\1</em>", text)

    def restore(s: str) -> str:
        for _ in range(4):
            if "\x00" not in s:
                break
            s = re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], s)
        return s

    return restore(text)


TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
HR_RE = re.compile(r"^(\*\*\*|---|___)\s*$")
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def is_table_start(lines: list[str], i: int) -> bool:
    return (
        i + 1 < len(lines)
        and "|" in lines[i]
        and bool(TABLE_SEP_RE.match(lines[i + 1].strip()))
    )


def _split_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [c.strip() for c in stripped.split("|")]


def _render_list_block(lines: list[str], start: int) -> tuple[str, int]:
    """Parse a flat or one-level-nested list block. Returns (html, next_index)."""
    n = len(lines)
    i = start
    first = LIST_RE.match(lines[i])
    base_indent = len(first.group(1))
    top_ordered = first.group(2)[0].isdigit()
    # items: list of {"text": str, "children": [(ordered, text)]}
    items: list[dict] = []
    while i < n:
        line = lines[i]
        if not line.strip():
            break
        m = LIST_RE.match(line)
        if m:
            indent = len(m.group(1))
            ordered = m.group(2)[0].isdigit()
            text = m.group(3).strip()
            if indent >= base_indent + 2 and items:
                items[-1]["children"].append((ordered, text))
            elif indent <= base_indent + 1 and ordered == top_ordered:
                items.append({"text": text, "children": []})
            elif indent <= base_indent and ordered != top_ordered:
                break
            else:
                # different indent / marker: treat as sibling continuation
                if items:
                    items[-1]["text"] += " " + text
                else:
                    items.append({"text": text, "children": []})
        elif line.startswith((" ", "\t")) and items:
            # continuation line for the previous item
            if items[-1]["children"]:
                o, t = items[-1]["children"][-1]
                items[-1]["children"][-1] = (o, t + " " + line.strip())
            else:
                items[-1]["text"] += " " + line.strip()
        else:
            break
        i += 1

    tag = "ol" if top_ordered else "ul"
    parts = [f"<{tag}>"]
    for item in items:
        parts.append("<li>" + inline(item["text"]))
        if item["children"]:
            child_ordered = item["children"][0][0]
            ctag = "ol" if child_ordered else "ul"
            parts.append(f"<{ctag}>")
            for _, ctext in item["children"]:
                parts.append("<li>" + inline(ctext) + "</li>")
            parts.append(f"</{ctag}>")
        parts.append("</li>")
    parts.append(f"</{tag}>")
    return "\n".join(parts), i


def markdown_to_html(
    md: str,
    lang: str = "ko",
    toc: list | None = None,
    used_ids: dict | None = None,
    collect_toc: bool = True,
) -> str:
    lines = md.replace("\r\n", "\n").split("\n")
    n = len(lines)
    i = 0
    out: list[str] = []
    if used_ids is None:
        used_ids = {}

    def make_id(raw: str) -> str:
        base = heading_id(raw)
        count = used_ids.get(base, 0) + 1
        used_ids[base] = count
        return base if count == 1 else f"{base}-{count}"

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            info = stripped[3:].strip().split(" ")[0]
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{attr(info)}"' if info else ""
            out.append(f"<pre><code{cls}>{esc(chr(10).join(buf))}</code></pre>")
            continue

        # Raw HTML comment block (used for COUPANG_SLOT / AMAZON_SLOT / ADSENSE markers)
        if stripped.startswith("<!--"):
            buf = [line]
            while "-->" not in buf[-1] and i + 1 < n:
                i += 1
                buf.append(lines[i])
            i += 1
            out.append("\n".join(buf).strip())
            continue

        # Heading
        m = HEADING_RE.match(stripped)
        if m:
            level = len(m.group(1))
            raw = m.group(2).strip()
            hid = make_id(raw)
            inner = inline(raw)
            out.append(f'<h{level} id="{hid}">{inner}</h{level}>')
            if collect_toc and toc is not None:
                toc.append({"level": level, "id": hid, "html": inner})
            i += 1
            continue

        # Horizontal rule
        if HR_RE.match(stripped):
            out.append("<hr>")
            i += 1
            continue

        # Table
        if is_table_start(lines, i):
            header = _split_row(lines[i])
            sep = _split_row(lines[i + 1])
            aligns = []
            for c in sep:
                if c.startswith(":") and c.endswith(":"):
                    aligns.append("center")
                elif c.endswith(":"):
                    aligns.append("right")
                elif c.startswith(":"):
                    aligns.append("left")
                else:
                    aligns.append("")
            while len(aligns) < len(header):
                aligns.append("")
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                cells = _split_row(lines[i])
                if len(cells) < len(header):
                    cells += [""] * (len(header) - len(cells))
                rows.append(cells[: len(header)])
                i += 1

            def cell_html(tag: str, text: str, align: str) -> str:
                style = f' style="text-align:{align}"' if align else ""
                return f"<{tag}{style}>{inline(text)}</{tag}>"

            table_parts = ['<div class="table-wrap"><table><thead><tr>']
            for idx, cell in enumerate(header):
                table_parts.append(cell_html("th", cell, aligns[idx] if idx < len(aligns) else ""))
            table_parts.append("</tr></thead><tbody>")
            for row in rows:
                table_parts.append("<tr>")
                for idx, cell in enumerate(row):
                    table_parts.append(cell_html("td", cell, aligns[idx] if idx < len(aligns) else ""))
                table_parts.append("</tr>")
            table_parts.append("</tbody></table></div>")
            out.append("".join(table_parts))
            continue

        # Blockquote / callout
        if stripped.startswith(">"):
            bq: list[str] = []
            while i < n and lines[i].lstrip().startswith(">"):
                bq.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            cm = re.match(r"^\[!(\w+)\]\s*(.*)$", bq[0].strip()) if bq else None
            if cm:
                kind = cm.group(1).lower()
                rest = bq[1:] if not cm.group(2).strip() else [cm.group(2)] + bq[1:]
                inner = markdown_to_html("\n".join(rest), lang=lang, collect_toc=False)
                cls = kind if kind in ("summary", "note", "warning") else "note"
                label = CALLOUT_LABELS.get(lang, CALLOUT_LABELS["en"]).get(kind, kind.title())
                out.append(
                    f'<div class="callout callout--{cls}"><p class="callout-title">{esc(label)}</p>{inner}</div>'
                )
            else:
                inner = markdown_to_html("\n".join(bq), lang=lang, collect_toc=False)
                out.append(f"<blockquote>{inner}</blockquote>")
            continue

        # List
        if LIST_RE.match(line):
            list_html, i = _render_list_block(lines, i)
            out.append(list_html)
            continue

        # Paragraph
        para = [stripped]
        i += 1
        while i < n:
            nxt = lines[i]
            if not nxt.strip():
                break
            if (
                HEADING_RE.match(nxt.strip())
                or HR_RE.match(nxt.strip())
                or nxt.lstrip().startswith(">")
                or nxt.strip().startswith("```")
                or nxt.strip().startswith("<!--")
                or LIST_RE.match(nxt)
                or is_table_start(lines, i)
            ):
                break
            para.append(nxt.strip())
            i += 1
        out.append("<p>" + inline(" ".join(para)) + "</p>")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# Content model
# ---------------------------------------------------------------------------


@dataclass
class Post:
    lang: str
    slug: str
    title: str
    description: str
    date: str
    updated: str
    category: str
    tags: list = field(default_factory=list)
    affiliate: bool = False
    translation_key: str = ""
    type: str = "post"
    featured: bool = False
    draft: bool = False
    body_md: str = ""
    source: str = ""
    html: str = ""
    toc: list = field(default_factory=list)
    reading_minutes: int = 1
    cover_label: str = "WN"
    cover_sub: str = ""
    word_count: int = 0


def reading_minutes(plain: str, lang: str) -> int:
    if lang in ("ko", "th", "ja", "zh"):
        # Character-based scripts (no space-delimited words): count CJK/Thai characters.
        chars = len(re.sub(r"\s", "", plain))
        per_min = {"ko": 500, "th": 700, "ja": 500, "zh": 450}.get(lang, 500)
        return max(1, round(chars / per_min))
    words = len(plain.split())
    return max(1, round(words / 220))


def load_posts() -> list[Post]:
    posts: list[Post] = []
    for lang in LANGS:
        folder = CONTENT_DIR / lang
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md")):
            raw = path.read_text(encoding="utf-8")
            meta, body = parse_front_matter(raw)
            if meta.get("draft") is True:
                continue
            slug = str(meta.get("slug") or path.stem)
            post = Post(
                lang=lang,
                slug=slug,
                title=str(meta.get("title", slug)),
                description=str(meta.get("description", "")),
                date=str(meta.get("date", "2026-01-01")),
                updated=str(meta.get("updated", meta.get("date", "2026-01-01"))),
                category=str(meta.get("category", "") or ""),
                tags=list(meta.get("tags", []) or []),
                affiliate=bool(meta.get("affiliate", False)),
                translation_key=str(meta.get("translationKey") or slug),
                type=str(meta.get("type", "post")),
                featured=bool(meta.get("featured", False)),
                draft=bool(meta.get("draft", False)),
                body_md=body,
                source=str(path.relative_to(ROOT)),
                cover_label=str(meta.get("cover_label") or "WN"),
                cover_sub=str(meta.get("cover_sub") or ""),
            )
            toc: list = []
            post.html = markdown_to_html(body, lang=lang, toc=toc, collect_toc=True)
            post.toc = toc
            plain = strip_tags(post.html)
            post.word_count = len(plain.split())
            post.reading_minutes = reading_minutes(plain, lang)
            posts.append(post)
    posts.sort(key=lambda p: (p.date, p.slug), reverse=True)
    return posts


POSTS = load_posts()
PAIRS: dict[str, dict[str, Post]] = {}
for _p in POSTS:
    PAIRS.setdefault(_p.translation_key, {})[_p.lang] = _p


def posts_for(lang: str, kind: str = "post") -> list[Post]:
    return [p for p in POSTS if p.lang == lang and p.type == kind]


def category_name(lang: str, slug: str) -> str:
    cat = CATEGORY_BY_SLUG.get(slug)
    if not cat:
        return slug
    return cat.get(lang, {}).get("name") or cat.get(DEFAULT_LANG, {}).get("name", slug)


def category_description(lang: str, slug: str) -> str:
    cat = CATEGORY_BY_SLUG.get(slug)
    if not cat:
        return ""
    return cat.get(lang, {}).get("description") or cat.get(DEFAULT_LANG, {}).get("description", "")


def category_index(slug: str) -> int:
    for idx, cat in enumerate(CATEGORIES):
        if cat["slug"] == slug:
            return idx
    return 0


def cover_variant(slug: str) -> str:
    return COVER_VARIANTS[category_index(slug) % len(COVER_VARIANTS)]


# ---------------------------------------------------------------------------
# SEO pieces
# ---------------------------------------------------------------------------


def verification_meta() -> str:
    rows = []
    mapping = [
        ("google_site_verification", "google-site-verification"),
        ("naver_site_verification", "naver-site-verification"),
        ("bing_site_verification", "msvalidate.01"),
        ("yandex_verification", "yandex-verification"),
    ]
    for cfg_key, meta_name in mapping:
        value = str(CFG.get(cfg_key, "")).strip()
        if value:
            rows.append(f'  <meta name="{meta_name}" content="{attr(value)}">')
    return "\n".join(rows)


def adsense_head(lang: str) -> str:
    if lang in ADSENSE_UNSUPPORTED:
        return ""
    client = str(CFG.get("adsense", {}).get("client", "")).strip()
    if not client:
        return "  <!-- ADSENSE_HEAD: site.config.json 의 adsense.client 에 \"ca-pub-...\" 값을 넣으면 AdSense 스크립트와 계정 확인 메타가 자동으로 추가됩니다. -->"
    return (
        f'  <meta name="google-adsense-account" content="{attr(client)}">\n'
        f'  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={attr(client)}" crossorigin="anonymous"></script>'
    )


def adsense_slot(lang: str, slot_name: str) -> str:
    if lang in ADSENSE_UNSUPPORTED:
        return ""
    client = str(CFG.get("adsense", {}).get("client", "")).strip()
    slots = CFG.get("adsense", {}).get("slots", {})
    slot_id = str(slots.get(slot_name, "")).strip()
    if client and slot_id:
        return (
            f'<div class="ad-slot" aria-label="{attr(ui_for(lang)["ad_label"])}">\n'
            f'<ins class="adsbygoogle" style="display:block" data-ad-client="{attr(client)}" '
            f'data-ad-slot="{attr(slot_id)}" data-ad-format="auto" data-full-width-responsive="true"></ins>\n'
            f'<script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>\n'
            f"</div>"
        )
    if lang == "ko":
        note = (
            "Google AdSense 광고 슬롯 자리입니다. site.config.json 의 adsense.client(\"ca-pub-...\")와 "
            f"adsense.slots.{slot_name} 에 광고 단위 ID를 입력하면 이 주석이 실제 광고 코드로 바뀝니다."
        )
    else:
        note = (
            "Google AdSense slot placeholder. Fill in adsense.client (\"ca-pub-...\") and "
            f"adsense.slots.{slot_name} in site.config.json to replace this comment with live ad code."
        )
    return (
        f"<!-- ADSENSE_SLOT: {slot_name} | {note}\n"
        '     <ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-XXXXXXXXXXXXXXXX" '
        'data-ad-slot="0000000000" data-ad-format="auto" data-full-width-responsive="true"></ins>\n'
        "     <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>\n"
        "-->"
    )


# ---------------------------------------------------------------------------
# Per-post, per-language ads (ads/ads.json is written by the operator page)
# ---------------------------------------------------------------------------

ADS_FILE = ROOT / "ads" / "ads.json"
# Google does not allow ad code on pages in a language it does not support.
ADSENSE_UNSUPPORTED = {"ky"}
AD_SLOTS = {"top": "adsense", "middle": "", "bottom": "adsense"}
AD_IMAGE_RE = re.compile(r"^data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=]+)$")
AD_MARKER_RE = re.compile(r"<!--\s*(?:AD|COUPANG|AMAZON)_SLOT\b.*?-->", re.S)
AFFILIATE_LINK_RE = re.compile(r"https?://(?:[\w-]+\.)*(?:coupang\.com|coupa\.ng|amzn\.to|amazon\.[a-z.]+)/", re.I)

AD_CTA = {
    "ko": "구매 페이지 보기", "en": "View product", "tr": "Ürünü gör", "ar": "عرض المنتج",
    "th": "ดูสินค้า", "bg": "Виж продукта", "ru": "Смотреть товар", "de": "Produkt ansehen",
    "fr": "Voir le produit", "el": "Δες το προϊόν", "pl": "Zobacz produkt", "ky": "Товарды көрүү",
    "ja": "商品を見る", "zh": "查看产品", "es": "Ver producto",
}

ATOMY_DISCLOSURE = {
    "ko": "이 글에는 애터미 제품 광고가 있습니다. 작성자는 애터미 회원이며, 이 링크로 구매가 이루어지면 수당을 받습니다.",
    "en": "This post contains ads for Atomy products. The author is an Atomy member and earns a commission when you buy through these links.",
    "tr": "Bu yazıda Atomy ürün reklamları vardır. Yazar bir Atomy üyesidir ve bu bağlantılardan yapılan alışverişlerden komisyon kazanır.",
    "ar": "تحتوي هذه المقالة على إعلانات لمنتجات Atomy. الكاتب عضو في Atomy ويحصل على عمولة عند الشراء عبر هذه الروابط.",
    "th": "บทความนี้มีโฆษณาผลิตภัณฑ์ Atomy ผู้เขียนเป็นสมาชิก Atomy และได้รับค่าคอมมิชชันเมื่อมีการซื้อผ่านลิงก์เหล่านี้",
    "bg": "Тази статия съдържа реклами на продукти на Atomy. Авторът е член на Atomy и получава комисиона при покупка през тези връзки.",
    "ru": "В этой статье есть реклама продукции Atomy. Автор является участником Atomy и получает комиссию за покупки по этим ссылкам.",
    "de": "Dieser Beitrag enthält Werbung für Atomy-Produkte. Der Autor ist Atomy-Mitglied und erhält eine Provision, wenn über diese Links gekauft wird.",
    "fr": "Cet article contient des publicités pour des produits Atomy. L'auteur est membre d'Atomy et perçoit une commission sur les achats effectués via ces liens.",
    "el": "Αυτό το άρθρο περιέχει διαφημίσεις προϊόντων Atomy. Ο συντάκτης είναι μέλος της Atomy και λαμβάνει προμήθεια για αγορές μέσω αυτών των συνδέσμων.",
    "pl": "Ten artykuł zawiera reklamy produktów Atomy. Autor jest członkiem Atomy i otrzymuje prowizję od zakupów dokonanych przez te linki.",
    "ky": "Бул макалада Atomy товарларынын жарнамасы бар. Автор Atomy мүчөсү жана бул шилтемелер аркылуу сатып алуудан комиссия алат.",
    "ja": "この記事にはアトミ製品の広告が含まれています。筆者はアトミ会員であり、これらのリンクから購入されると報酬を受け取ります。",
    "zh": "本文含有艾多美产品广告。作者是艾多美会员，通过这些链接购买时，作者会获得佣金。",
    "es": "Este artículo contiene anuncios de productos Atomy. El autor es miembro de Atomy y recibe una comisión por las compras realizadas a través de estos enlaces.",
}
COUPANG_DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
AMAZON_DISCLOSURE = "As an Amazon Associate I earn from qualifying purchases."


def load_ads() -> dict:
    data = json.loads(ADS_FILE.read_text(encoding="utf-8")) if ADS_FILE.is_file() else {}
    return {key: data.get(key) or empty for key, empty in (("products", []), ("defaults", {}), ("picks", {}))}


ADS = load_ads()
AD_PRODUCTS = {str(p.get("id")): p for p in ADS["products"]}


def ad_link(product: dict | None, lang: str) -> dict | None:
    link = ((product or {}).get("links") or {}).get(lang) or {}
    url = str(link.get("url") or "")
    return link if re.match(r"^https://[^\s]+\.[^\s]+", url) else None


def ad_usable(value: str | None, lang: str) -> bool:
    if value is None:
        return False
    if value == "adsense":
        return lang not in ADSENSE_UNSUPPORTED
    return value == "" or ad_link(AD_PRODUCTS.get(value), lang) is not None


def ad_choice(key: str, lang: str, slot: str) -> str:
    """Post pick, then the language default, then the built-in default.

    The operator page previews with the same order: change both together.
    """
    for source in ((ADS["picks"].get(key) or {}).get(lang), ADS["defaults"].get(lang), AD_SLOTS):
        value = (source or {}).get(slot)
        if ad_usable(value, lang):
            return value
    return ""


def ad_image_src(product: dict) -> str:
    m = AD_IMAGE_RE.match(str(product.get("image") or ""))
    if not m:
        return ""
    raw = base64.b64decode(m.group(2))
    name = f"{hashlib.sha256(raw).hexdigest()[:16]}.{m.group(1).replace('jpeg', 'jpg')}"
    target = DIST_DIR / "assets" / "img" / "ads" / name
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    return f"{PREFIX}/assets/img/ads/{name}"


def ad_html(value: str, lang: str, slot: str) -> str:
    if value == "adsense":
        return adsense_slot(lang, f"in_article_{slot}")
    product = AD_PRODUCTS.get(value)
    link = ad_link(product, lang)
    if not link:
        return ""
    title = str(link.get("title") or product.get("name") or "")
    src = ad_image_src(product)
    image = f'<img src="{attr(src)}" alt="" width="104" height="104" loading="lazy">' if src else ""
    return (
        f'<a class="ad-card{"" if src else " ad-card--text"}" href="{attr(link["url"])}" target="_blank" rel="sponsored nofollow noopener">{image}'
        f'<span class="ad-card-body"><span class="ad-card-tag">{esc(ui_for(lang)["ad_label"])}</span>'
        f'<span class="ad-card-title">{esc(title)}</span>'
        f'<span class="ad-card-cta">{esc(AD_CTA.get(lang, AD_CTA["en"]))}</span></span></a>'
    )


def insert_middle_ad(body_html: str, ad: str) -> str:
    """Put the ad at the first slot marker, else before the h2 nearest the middle."""
    marker = AD_MARKER_RE.search(body_html)
    if marker:
        head, tail = body_html[: marker.start()], body_html[marker.end():]
        return head + ad + AD_MARKER_RE.sub("", tail)
    if not ad:
        return body_html
    heads = [m.start() for m in re.finditer(r"<h2\b", body_html)][1:]
    if not heads:
        return body_html + "\n" + ad
    at = min(heads, key=lambda pos: abs(pos - len(body_html) // 2))
    return body_html[:at] + ad + "\n" + body_html[at:]


def ad_generic_text(lang: str) -> str:
    if lang == "ko":
        return "이 글에는 광고 링크가 있으며, 구매가 이루어지면 작성자가 수수료를 받습니다."
    if lang == "en":
        return "This page contains ad links, and the author earns a commission when you buy through them."
    return ui_for(lang)["affiliate_text"]


def ad_disclosures(values: list[str], lang: str) -> list[str]:
    generic = ad_generic_text(lang)
    texts: list[str] = []
    for value in values:
        provider = (AD_PRODUCTS.get(value) or {}).get("provider")
        if not ad_link(AD_PRODUCTS.get(value), lang):
            continue
        if provider == "atomy":
            texts.append(ATOMY_DISCLOSURE.get(lang, ATOMY_DISCLOSURE["en"]))
        elif provider == "coupang":
            texts += [COUPANG_DISCLOSURE] if lang == "ko" else [generic, COUPANG_DISCLOSURE]
        elif provider == "amazon":
            texts += [AMAZON_DISCLOSURE] if lang == "en" else [generic, AMAZON_DISCLOSURE]
        else:
            texts.append(generic)
    return list(dict.fromkeys(texts))


def operator_data() -> dict:
    """Public post titles and ad wording that the operator page previews with."""
    def clip(text: str, size: int) -> str:
        return text if len(text) <= size else text[:size].rstrip() + "…"

    raw = ADS_FILE.read_bytes() if ADS_FILE.is_file() else b""
    posts: dict[str, dict] = {}
    for p in POSTS:
        if p.type != "post":
            continue
        entry = posts.setdefault(p.translation_key, {"key": p.translation_key, "date": p.date, "text": {}})
        paras = [strip_tags(x).strip() for x in re.findall(r"<p>(.*?)</p>", p.html, re.S)]
        paras = [x for x in paras if x]
        entry["text"][p.lang] = {
            "title": p.title,
            "path": post_path(p),
            "intro": clip(paras[0] if paras else p.description, 220),
            "body": clip(paras[len(paras) // 2] if paras else "", 180),
        }
    slots = CFG.get("adsense", {}).get("slots", {})
    return {
        "site_url": abs_url("/").rstrip("/"),
        # Git blob id of ads.json: tells the operator page which save is live.
        "ads_sha": hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest(),
        "adsense": {k: bool(CFG["adsense"].get("client") and slots.get(f"in_article_{k}")) for k in AD_SLOTS},
        "no_adsense": sorted(ADSENSE_UNSUPPORTED),
        "langs": {
            l: {
                "ad": ui_for(l)["ad_label"],
                "cta": AD_CTA.get(l, AD_CTA["en"]),
                "atomy": ATOMY_DISCLOSURE.get(l, ATOMY_DISCLOSURE["en"]),
                "generic": ad_generic_text(l),
            }
            for l in LANGS
        },
        "coupang": COUPANG_DISCLOSURE,
        "amazon": AMAZON_DISCLOSURE,
        "posts": list(posts.values()),
    }


def hreflang_tags(paths: dict[str, str]) -> str:
    lines = []
    for lang in LANGS:
        if lang in paths:
            lines.append(
                f'  <link rel="alternate" hreflang="{lang}" href="{attr(abs_url(paths[lang]))}">'
            )
    if DEFAULT_LANG in paths:
        lines.append(
            f'  <link rel="alternate" hreflang="x-default" href="{attr(abs_url(paths[DEFAULT_LANG]))}">'
        )
    return "\n".join(lines)


def jsonld_script(blocks: list[dict]) -> str:
    scripts = []
    for block in blocks:
        payload = json.dumps(block, ensure_ascii=False, indent=2).replace("</", "<\\/")
        scripts.append(f'  <script type="application/ld+json">\n{payload}\n  </script>')
    return "\n".join(scripts)


def organization_block() -> dict:
    logo_path = "/assets/img/og/default-ko.png"
    return {
        "@type": "Organization",
        "@id": abs_url("/#organization"),
        "name": "WellNote Lab",
        "alternateName": "웰노트랩",
        "url": abs_url("/"),
        "logo": {"@type": "ImageObject", "url": abs_url(logo_path)},
    }


def website_block(lang: str) -> dict:
    ui = ui_for(lang)
    return {
        "@type": "WebSite",
        "@id": abs_url("/#website"),
        "name": "WellNote Lab",
        "alternateName": "웰노트랩",
        "url": abs_url(home_path(lang)),
        "description": ui["home_desc"],
        "inLanguage": lang,
        "publisher": {"@id": abs_url("/#organization")},
    }


def breadcrumb_block(lang: str, items: list[tuple[str, str]]) -> dict:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "name": name,
                "item": abs_url(path),
            }
            for idx, (name, path) in enumerate(items)
        ],
    }


OG_FALLBACK_LANGS = ["ko", "en"]


def og_image_for(lang: str, slug: str | None = None) -> str | None:
    """Pick an OG card: slug-language → default-language → en fallback."""
    order: list[str] = [lang]
    for fb in OG_FALLBACK_LANGS + ([DEFAULT_LANG] if DEFAULT_LANG not in OG_FALLBACK_LANGS else []):
        if fb not in order:
            order.append(fb)
    candidates = []
    if slug:
        candidates.extend(f"assets/img/og/{slug}-{code}.png" for code in order)
    candidates.extend(f"assets/img/og/default-{code}.png" for code in order)
    for rel in candidates:
        if (STATIC_DIR / rel).is_file():
            return href("/" + rel)
    return None


# ---------------------------------------------------------------------------
# Shared page chrome
# ---------------------------------------------------------------------------


def nav_links(lang: str, active: str) -> str:
    ui = ui_for(lang)
    links = [
        (
            f'<a class="nav-link{" is-active" if active == "home" else ""}" href="{attr(href(home_path(lang)))}">{esc(ui["home"])}</a>'
        )
    ]
    for cat in CATEGORIES:
        slug = cat["slug"]
        is_active = active == f"cat:{slug}"
        links.append(
            f'<a class="nav-link{" is-active" if is_active else ""}" href="{attr(href(category_path(lang, slug)))}">'
            f'{esc(cat.get(lang, {}).get("name", slug))}</a>'
        )
    links.append(
        f'<a class="nav-link{" is-active" if active == "about" else ""}" href="{attr(href(f"/{lang}/about/"))}">{esc(ui["about"])}</a>'
    )
    return "\n".join("        " + link for link in links)


def footer_cat_links(lang: str) -> str:
    rows = []
    for cat in CATEGORIES:
        slug = cat["slug"]
        rows.append(
            f'          <li><a href="{attr(href(category_path(lang, slug)))}">{esc(cat.get(lang, {}).get("name", slug))}</a></li>'
        )
    return "\n".join(rows)


def footer_site_links(lang: str) -> str:
    ui = ui_for(lang)
    alt_lang = next((l for l in LANGS if l != lang), lang)
    rows = [
        f'          <li><a href="{attr(href(f"/{lang}/about/"))}">{esc(ui["about"])}</a></li>',
        f'          <li><a href="{attr(href(rss_path(lang)))}">RSS ({esc(lang.upper())})</a></li>',
        f'          <li><a href="{attr(href("/sitemap.xml"))}">Sitemap</a></li>',
        f'          <li><a href="{attr(href("/robots.txt"))}">robots.txt</a></li>',
    ]
    return "\n".join(rows)


def lang_switcher_html(lang: str, alternates: dict[str, str] | None) -> str:
    """Language dropdown with one link per configured language.

    Scalable to any number of languages: the <details> menu scrolls vertically
    in CSS, so adding languages to site.config.json needs no template change.
    """
    alternates = alternates or {}
    rows = []
    for code in LANGS:
        ui_code = ui_for(code)
        target = alternates.get(code) or home_path(code)
        is_current = code == lang
        current_attr = ' aria-current="true"' if is_current else ""
        cls = "lang-option is-current" if is_current else "lang-option"
        rows.append(
            f'          <li><a class="{cls}" href="{attr(href(target))}" hreflang="{attr(code)}" lang="{attr(code)}" '
            f'data-lang="{attr(code)}"{current_attr}><span class="lang-option-name">{esc(ui_code.get("lang_native", code))}</span>'
            f'<span class="lang-option-code">{esc(code.upper())}</span></a></li>'
        )
    return "\n".join(rows)


def og_locale_alternates(lang: str) -> str:
    rows = []
    for code in LANGS:
        if code == lang:
            continue
        rows.append(f'  <meta property="og:locale:alternate" content="{attr(ui_for(code)["og_locale"])}">')
    return "\n".join(rows)


def lang_redirect_script() -> str:
    """Tiny inline script for the root home only: sends visitors to the page
    matching their saved choice or browser language; falls back to English.

    The supported-language list and paths come from site.config.json at build
    time, so new languages are picked up automatically.
    """
    en_lang = "en" if "en" in LANGS else (LANGS[1] if len(LANGS) > 1 else DEFAULT_LANG)
    config = {
        "langs": list(LANGS),
        "default": DEFAULT_LANG,
        "home": {code: href(home_path(code)) for code in LANGS},
        "fallback": href(home_path(en_lang)),
        "storeKey": "wellnote_lang",
    }
    payload = json.dumps(config, ensure_ascii=False).replace("</", "<\\/")
    js = (
        "(function(){try{"
        f"var C={payload};"
        "var ua=navigator.userAgent||'';"
        "if(/bot|crawl|spider|slurp|yeti|daumoa|bingbot|yandex|duckduck|baiduspider|facebookexternalhit|lighthouse/i.test(ua))return;"
        "var pick=null,saved=null;"
        "try{saved=localStorage.getItem(C.storeKey);}catch(e){}"
        "if(saved&&C.langs.indexOf(saved)!==-1){pick=saved;}"
        "else{"
        "var prefs=(navigator.languages&&navigator.languages.length)?navigator.languages:[navigator.language||''];"
        "for(var i=0;i<prefs.length;i++){var c=String(prefs[i]||'').toLowerCase().slice(0,2);"
        "if(C.langs.indexOf(c)!==-1){pick=c;break;}}"
        "if(!pick)pick=" + json.dumps(en_lang) + ";"
        "}"
        "if(pick&&pick!==C.default){location.replace(C.home[pick]||C.fallback);}"
        "}catch(e){}})();"
    )
    return '  <script data-wellnote-lang-redirect>' + js + "</script>"


def render_page(
    *,
    lang: str,
    path: str,
    title: str,
    description: str,
    content: str,
    jsonld: list[dict],
    og_type: str = "website",
    og_title: str | None = None,
    og_image: str | None = None,
    hreflang_map: dict[str, str] | None = None,
    alternates: dict[str, str] | None = None,
    active: str = "",
    robots: str = "index,follow,max-snippet:-1,max-image-preview:large",
    body_class: str = "",
    lang_redirect: bool = False,
) -> str:
    ui = ui_for(lang)
    if hreflang_map is None:
        hreflang_map = alternates if alternates else {lang: path}
    if alternates is None:
        alternates = dict(hreflang_map)
    image = og_image if og_image is not None else og_image_for(lang)
    og_image_tags = ""
    twitter_image_tag = ""
    if image:
        og_image_tags = (
            f'  <meta property="og:image" content="{attr(abs_url(image))}">\n'
            f'  <meta property="og:image:width" content="1200">\n'
            f'  <meta property="og:image:height" content="630">\n'
            f'  <meta property="og:image:alt" content="{attr(og_title or title)}">'
        )
        twitter_image_tag = f'  <meta name="twitter:image" content="{attr(abs_url(image))}">'
    canonical = abs_url(path)
    footer_alt_lang = "ko" if lang == "en" and "ko" in LANGS else ("en" if "en" in LANGS and lang != "en" else DEFAULT_LANG)
    rss_alt_lang = "en" if lang != "en" and "en" in LANGS else DEFAULT_LANG
    mapping = {
        "html_lang": ui["html_lang"],
        "html_dir": ' dir="rtl"' if ui.get("dir") == "rtl" or lang in RTL_LANGS else "",
        "title": title,
        "description": description,
        "canonical": canonical,
        "hreflang_links": hreflang_tags(hreflang_map),
        "robots": robots,
        "site_name": "WellNote Lab",
        "og_locale": ui["og_locale"],
        "og_locale_alternates": og_locale_alternates(lang),
        "og_type": og_type,
        "og_title": og_title or title,
        "og_image_tags": og_image_tags,
        "twitter_image_tag": twitter_image_tag,
        "rss_url": abs_url(rss_path(lang)),
        "rss_alt_url": abs_url(rss_path(rss_alt_lang)),
        "rss_alt_label": ui_for(rss_alt_lang).get("lang_native", rss_alt_lang.upper()),
        "lang_redirect_script": lang_redirect_script() if lang_redirect else "",
        "prefix": PREFIX,
        "asset_ver": ASSET_VER,
        "adsense_head": adsense_head(lang),
        "verification_meta": verification_meta(),
        "jsonld": jsonld_script(jsonld),
        "body_class": body_class,
        "ui": ui,
        "home_href": href(home_path(lang)),
        "brand_sub": ui["brand_sub"],
        "nav_links": nav_links(lang, active),
        "lang_switch_aria": ui["lang_switch_aria"],
        "lang_switch_label": ui["lang_switch_label"],
        "lang_switch_options": lang_switcher_html(lang, alternates),
        "content": content,
        "footer_desc": ui["footer_desc"],
        "footer_cat_links": footer_cat_links(lang),
        "footer_site_links": footer_site_links(lang),
        "footer_disclaimer": ui["footer_disclaimer"],
        "year": str(datetime.now(KST).year),
        "sitemap_url": abs_url("/sitemap.xml"),
        "alt_home_href": href(home_path(footer_alt_lang)),
        "alt_lang": footer_alt_lang,
        "alt_home_label": "한국어" if footer_alt_lang == "ko" else "English",
        "footer_admin_label": "관리자" if lang == DEFAULT_LANG else "Admin",
        "verification_meta_placeholder": "",
    }
    return fill("base.html", mapping)


# ---------------------------------------------------------------------------
# Cards / partials
# ---------------------------------------------------------------------------


def post_card_html(post: Post, lang: str) -> str:
    ui = ui_for(lang)
    if not post.category:
        cat_label = "WellNote Lab"
    else:
        cat_label = category_name(lang, post.category)
    cover = f'<div class="card-cover {cover_variant(post.category)}">'
    cover += f'<div class="cover-top"><span>{esc(cat_label)}</span></div>'
    cover += f'<div class="cover-label">{esc(post.cover_label)}</div>'
    if post.cover_sub:
        cover += f'<div class="cover-sub">{esc(post.cover_sub)}</div>'
    cover += "</div>"
    badge = f'<span class="badge">{esc(cat_label)}</span>' if post.category else ""
    return (
        f'      <a class="post-card" href="{attr(href(post_path(post)))}">\n'
        f"        {cover}\n"
        f'        <div class="post-card-body">\n'
        f"          {badge}\n"
        f'          <h3 class="post-card-title">{esc(post.title)}</h3>\n'
        f'          <p class="post-card-desc">{esc(post.description)}</p>\n'
        f'          <div class="card-meta"><time datetime="{attr(post.date)}">{esc(format_date_iso(post.date, lang))}</time>'
        f'<span aria-hidden="true">·</span><span>{esc(ui["reading_time"].format(n=post.reading_minutes))}</span></div>\n'
        f"        </div>\n"
        f"      </a>"
    )


def featured_card_html(post: Post, lang: str) -> str:
    ui = ui_for(lang)
    cat_label = category_name(lang, post.category) if post.category else "WellNote Lab"
    cover = f'<div class="card-cover {cover_variant(post.category)}">'
    cover += f'<div class="cover-top"><span>{esc(cat_label)}</span><span>Featured</span></div>'
    cover += f'<div class="cover-label">{esc(post.cover_label)}</div>'
    if post.cover_sub:
        cover += f'<div class="cover-sub">{esc(post.cover_sub)}</div>'
    cover += "</div>"
    badge = f'<span class="badge">{esc(cat_label)}</span>' if post.category else ""
    return (
        f'<a class="featured-card" href="{attr(href(post_path(post)))}">\n'
        f"  {cover}\n"
        f'  <div class="featured-body">\n'
        f"    {badge}\n"
        f'    <h3 class="featured-title">{esc(post.title)}</h3>\n'
        f'    <p class="featured-desc">{esc(post.description)}</p>\n'
        f'    <div class="featured-meta"><time datetime="{attr(post.date)}">{esc(format_date_iso(post.date, lang))}</time>'
        f'<span aria-hidden="true">·</span><span>{esc(ui["reading_time"].format(n=post.reading_minutes))}</span></div>\n'
        f"  </div>\n"
        f"</a>"
    )


def category_cards_html(lang: str) -> str:
    ui = ui_for(lang)
    cards = []
    for idx, cat in enumerate(CATEGORIES):
        slug = cat["slug"]
        count = len([p for p in POSTS if p.lang == lang and p.type == "post" and p.category == slug])
        cards.append(
            f'      <a class="category-card" href="{attr(href(category_path(lang, slug)))}">\n'
            f'        <span class="category-index">{idx + 1:02d}</span>\n'
            f"        <h3>{esc(cat.get(lang, {}).get('name', slug))}</h3>\n"
            f"        <p>{esc(cat.get(lang, {}).get('description', ''))}</p>\n"
            f'        <span class="category-count">{esc(ui["article_count"].format(n=count))}</span>\n'
            f"      </a>"
        )
    return "\n".join(cards)


# ---------------------------------------------------------------------------
# Page renderers
# ---------------------------------------------------------------------------


def build_home(lang: str) -> str:
    ui = ui_for(lang)
    posts = posts_for(lang, "post")
    featured = next((p for p in posts if p.featured), posts[0] if posts else None)
    rest = [p for p in posts if p is not featured]

    if featured:
        featured_section = (
            '<section class="section">\n'
            '  <div class="container">\n'
            f'    <div class="section-head"><h2>{esc(ui["featured"])}</h2><p>{esc(ui["featured_sub"])}</p></div>\n'
            f"    {featured_card_html(featured, lang)}\n"
            "  </div>\n"
            "</section>"
        )
        hero_cta_href = href(post_path(featured))
    else:
        featured_section = ""
        hero_cta_href = href(f"/{lang}/about/")

    if rest:
        cards = "\n".join(post_card_html(p, lang) for p in rest)
        latest_section = (
            '<section class="section section--tint">\n'
            '  <div class="container">\n'
            f'    <div class="section-head"><h2>{esc(ui["latest"])}</h2><p>{esc(ui["latest_sub"])}</p></div>\n'
            f'    <div class="post-grid">\n{cards}\n    </div>\n'
            "  </div>\n"
            "</section>"
        )
    else:
        latest_section = ""

    points = "\n".join(f"      <li>{esc(pt)}</li>" for pt in ui["hero_points"])
    content = fill(
        "home.html",
        {
            "ui": ui,
            "hero_eyebrow": ui["hero_eyebrow"],
            "hero_title": ui["hero_title"],
            "hero_desc": ui["hero_desc"],
            "hero_cta": ui["hero_cta"],
            "hero_cta_href": hero_cta_href,
            "hero_cta2": ui["hero_cta2"],
            "about_href": href(f"/{lang}/about/"),
            "hero_points": points,
            "featured_section": featured_section,
            "adsense_home": adsense_slot(lang, "home_inline"),
            "latest_section": latest_section,
            "category_cards": category_cards_html(lang),
        },
    )

    hreflang_map = {l: home_path(l) for l in LANGS}
    latest_mod = max([p.updated for p in posts], default="2026-12-30")
    website = website_block(lang)
    website["@context"] = "https://schema.org"
    organization = organization_block()
    organization["@context"] = "https://schema.org"
    item_list = {
        "@type": "ItemList",
        "@context": "https://schema.org",
        "name": ui["featured"] + " / " + ui["latest"],
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "url": abs_url(post_path(p)),
                "name": p.title,
            }
            for idx, p in enumerate(posts[:20])
        ],
    }
    return render_page(
        lang=lang,
        path=home_path(lang),
        title=ui["home_title"],
        description=ui["home_desc"],
        content=content,
        jsonld=[website, organization, item_list],
        og_type="website",
        og_title=ui["home_og_title"],
        hreflang_map=hreflang_map,
        alternates=hreflang_map,
        active="home",
        body_class="page-home",
        lang_redirect=(lang == DEFAULT_LANG),
    )


def breadcrumb_html(items: list[tuple[str, str | None]]) -> str:
    parts = []
    for idx, (name, path) in enumerate(items):
        if path is None:
            parts.append(f'<span aria-current="page">{esc(name)}</span>')
        else:
            parts.append(f'<a href="{attr(href(path))}">{esc(name)}</a>')
        if idx < len(items) - 1:
            parts.append('<span class="sep" aria-hidden="true">/</span>')
    return "\n        ".join(parts)


def toc_html(toc: list[dict], lang: str) -> str:
    ui = ui_for(lang)
    h2_count = sum(1 for t in toc if t["level"] == 2)
    entries = [t for t in toc if t["level"] == 2 or (t["level"] == 3 and h2_count < 3)]
    if not entries:
        return ""
    rows = []
    for item in entries:
        cls = "toc-link toc-link--sub" if item["level"] == 3 else "toc-link"
        rows.append(f'        <li><a class="{cls}" href="#{attr(item["id"])}">{item["html"]}</a></li>')
    return (
        '<aside class="post-aside">\n'
        f'  <nav class="toc" aria-label="{attr(ui["toc"])}">\n'
        f'    <p class="toc-title">{esc(ui["toc"])}</p>\n'
        '    <ul class="toc-list">\n'
        + "\n".join(rows)
        + "\n    </ul>\n  </nav>\n</aside>"
    )


def affiliate_disclosure_html(post: Post, lang: str, ads: list[str]) -> str:
    """Disclose what the page really carries: the chosen ads and links in the text."""
    ui = ui_for(lang)
    texts = ad_disclosures(ads, lang)
    if post.affiliate and AFFILIATE_LINK_RE.search(post.html):
        texts = list(dict.fromkeys(texts + [ui["affiliate_text"]]))
    if not texts:
        return ""
    text = " ".join(texts)
    extra = ui.get("affiliate_extra", "")
    extra_html = f' <span class="affiliate-extra">{esc(extra)}</span>' if extra else ""
    return (
        '<div class="affiliate-disclosure">\n'
        '  <div class="container">\n'
        f"    <p><strong>{esc(ui['affiliate_label'])}</strong> <span>{esc(text)}</span>{extra_html}</p>\n"
        "  </div>\n"
        "</div>"
    )


def build_post(post: Post) -> str:
    lang = post.lang
    ui = ui_for(lang)
    path = post_path(post)
    alternates = {
        l: post_path(alt_post)
        for l, alt_post in PAIRS.get(post.translation_key, {}).items()
        if alt_post.type == post.type
    }
    hreflang_map = dict(alternates)

    cat_name = category_name(lang, post.category) if post.category else ui["home"]
    cat_href = href(category_path(lang, post.category)) if post.category else href(home_path(lang))
    crumbs = [(ui["home"], home_path(lang))]
    if post.category:
        crumbs.append((cat_name, category_path(lang, post.category)))
    crumbs.append((post.title, None))

    updated_html = ""
    if post.updated and post.updated != post.date:
        updated_html = (
            f'<span class="meta-dot" aria-hidden="true">·</span>'
            f'<span>{esc(ui["updated"])} <time datetime="{attr(post.updated)}">{esc(format_date_iso(post.updated, lang))}</time></span>'
        )

    tags_html = ""
    if post.tags:
        tags = "".join(f'<span class="tag">#{esc(t)}</span>' for t in post.tags)
        tags_html = f'<div class="tags"><span class="tags-label">{esc(ui["tags"])}</span>{tags}</div>'

    ads = {slot: ad_choice(post.translation_key, lang, slot) for slot in AD_SLOTS}

    content = fill(
        "post.html",
        {
            "ui": ui,
            "breadcrumb_html": breadcrumb_html(crumbs),
            "category_href": cat_href,
            "category_name": cat_name,
            "reading_time": ui["reading_time"].format(n=post.reading_minutes),
            "title": esc(post.title),
            "description": esc(post.description),
            "byline": esc(ui["byline"]),
            "date_iso": attr(post.date),
            "date_display": esc(format_date_iso(post.date, lang)),
            "updated_html": updated_html,
            "affiliate_disclosure": affiliate_disclosure_html(post, lang, list(ads.values())),
            "toc_html": toc_html(post.toc, lang),
            "ad_top": ad_html(ads["top"], lang, "top"),
            "content_html": insert_middle_ad(post.html, ad_html(ads["middle"], lang, "middle")),
            "ad_bottom": ad_html(ads["bottom"], lang, "bottom"),
            "tags_html": tags_html,
            "home_href": href(home_path(lang)),
            "back_arrow": ui.get("back_arrow", "←"),
        },
    )

    og_image = og_image_for(lang, post.slug)
    article = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post.title,
        "description": post.description,
        "inLanguage": lang,
        "datePublished": f"{post.date}T09:00:00+09:00",
        "dateModified": f"{post.updated}T09:00:00+09:00",
        "author": {"@type": "Organization", "name": "WellNote Lab", "url": abs_url("/")},
        "publisher": organization_block(),
        "mainEntityOfPage": {"@type": "WebPage", "@id": abs_url(path)},
        "isPartOf": {"@type": "WebSite", "name": "WellNote Lab", "url": abs_url(home_path(lang))},
        "articleSection": cat_name if post.category else "WellNote Lab",
        "keywords": ", ".join(post.tags) if post.tags else "",
        "wordCount": post.word_count,
        "url": abs_url(path),
    }
    if og_image:
        article["image"] = [abs_url(og_image)]
    breadcrumbs = {
        "@context": "https://schema.org",
        **breadcrumb_block(lang, [(name, p or path) for name, p in crumbs]),
    }
    return render_page(
        lang=lang,
        path=path,
        title=f"{post.title} | WellNote Lab",
        description=post.description,
        content=content,
        jsonld=[article, breadcrumbs],
        og_type="article",
        og_title=post.title,
        og_image=og_image,
        hreflang_map=hreflang_map,
        alternates=alternates,
        active=f"cat:{post.category}" if post.category else "",
        robots="index,follow,max-snippet:-1,max-image-preview:large",
        body_class="page-post",
    )


def build_page(post: Post) -> str:
    """Static page such as About / Privacy (type: page)."""
    lang = post.lang
    ui = ui_for(lang)
    path = post_path(post)
    alternates = {
        l: post_path(alt_post)
        for l, alt_post in PAIRS.get(post.translation_key, {}).items()
        if alt_post.type == post.type
    }
    hreflang_map = dict(alternates)

    crumbs = [(ui["home"], home_path(lang)), (post.title, None)]
    content = fill(
        "page.html",
        {
            "ui": ui,
            "breadcrumb_html": breadcrumb_html(crumbs),
            "title": esc(post.title),
            "description": esc(post.description),
            "updated_iso": attr(post.updated),
            "updated_display": esc(format_date_iso(post.updated, lang)),
            "content_html": post.html,
        },
    )
    page_ld = {
        "@context": "https://schema.org",
        "@type": "AboutPage" if post.slug == "about" else "WebPage",
        "name": post.title,
        "description": post.description,
        "url": abs_url(path),
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "name": "WellNote Lab", "url": abs_url(home_path(lang))},
        "dateModified": f"{post.updated}T09:00:00+09:00",
    }
    breadcrumbs = {
        "@context": "https://schema.org",
        **breadcrumb_block(lang, [(name, p or path) for name, p in crumbs]),
    }
    return render_page(
        lang=lang,
        path=path,
        title=f"{post.title} | WellNote Lab",
        description=post.description,
        content=content,
        jsonld=[page_ld, breadcrumbs],
        og_type="website",
        og_title=post.title,
        hreflang_map=hreflang_map,
        alternates=alternates,
        active="about" if post.slug == "about" else "",
        body_class="page-page",
    )


def build_category(lang: str, cat: dict) -> tuple[str, bool]:
    ui = ui_for(lang)
    slug = cat["slug"]
    path = category_path(lang, slug)
    name = cat.get(lang, {}).get("name", slug)
    description = cat.get(lang, {}).get("description", "")
    posts = [p for p in posts_for(lang, "post") if p.category == slug]
    hreflang_map = {l: category_path(l, slug) for l in LANGS}

    if posts:
        cards = "\n".join(post_card_html(p, lang) for p in posts)
        list_html = f'<div class="post-grid">\n{cards}\n</div>'
    else:
        list_html = f'<div class="empty-state">{esc(ui["empty_category"])}</div>'

    crumbs = [(ui["home"], home_path(lang)), (name, None)]
    content = fill(
        "category.html",
        {
            "ui": ui,
            "breadcrumb_html": breadcrumb_html(crumbs),
            "eyebrow": f'{ui["category_eyebrow"]} · {len(posts)}',
            "category_name": esc(name),
            "category_description": esc(description),
            "list_html": list_html,
        },
    )
    collection = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": name,
        "description": description,
        "url": abs_url(path),
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "name": "WellNote Lab", "url": abs_url(home_path(lang))},
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "url": abs_url(post_path(p)),
                    "name": p.title,
                }
                for idx, p in enumerate(posts)
            ],
        },
    }
    breadcrumbs = {
        "@context": "https://schema.org",
        **breadcrumb_block(lang, [(n, p or path) for n, p in crumbs]),
    }
    robots = (
        "index,follow,max-snippet:-1,max-image-preview:large"
        if posts
        else "noindex,follow"
    )
    html_out = render_page(
        lang=lang,
        path=path,
        title=f"{name} | WellNote Lab",
        description=description or name,
        content=content,
        jsonld=[collection, breadcrumbs],
        og_type="website",
        og_title=f"{name} — WellNote Lab",
        hreflang_map=hreflang_map,
        alternates=hreflang_map,
        active=f"cat:{slug}",
        robots=robots,
        body_class="page-category",
    )
    return html_out, bool(posts)


def build_admin() -> str:
    """Build /admin/ — a noindex entrance to the operator page.

    This site and its repository are public, so nothing on /admin/ can be
    private. The operator page itself is a Google Apps Script web app that
    Google serves only to the owner's account; its URL is `admin_app_url` in
    site.config.json. Never put operator content back into this page.
    """
    app_url = str(CFG.get("admin_app_url", "")).strip()
    if app_url:
        chooser = "https://accounts.google.com/AccountChooser?continue=" + quote(app_url, safe="")
        gate = (
            '      <p class="admin-lead">운영자 본인의 구글 계정으로 로그인해야 열립니다.</p>\n'
            '      <div class="admin-actions">\n'
            f'        <a class="admin-btn admin-btn--primary" href="{attr(app_url)}" rel="noopener noreferrer">구글 로그인으로 열기</a>\n'
            f'        <a class="admin-btn" href="{attr(chooser)}" rel="noopener noreferrer">다른 구글 계정 선택</a>\n'
            "      </div>"
        )
    else:
        gate = '      <p class="admin-lead">관리자 페이지를 준비하고 있습니다.</p>'

    mapping = {
        "prefix": PREFIX,
        "asset_ver": ASSET_VER,
        "canonical": attr(abs_url("/admin/")),
        "home_href": attr(href(home_path(DEFAULT_LANG))),
        "gate": gate,
    }
    return fill("admin.html", mapping)


def build_404() -> str:
    lang = DEFAULT_LANG
    ui = ui_for(lang)
    alt_lang = "en" if (lang != "en" and "en" in LANGS) else DEFAULT_LANG
    content = fill(
        "notfound.html",
        {
            "ui": ui,
            "title": esc(ui["not_found_title"]),
            "desc": esc(ui["not_found_desc"]),
            "cta": esc(ui["not_found_cta"]),
            "home_href": href(home_path(lang)),
            "alt_home_href": href(home_path(alt_lang)),
            "alt_lang": alt_lang,
            "alt_cta": "English home" if alt_lang == "en" else ("한국어 홈" if alt_lang == "ko" else ui_for(alt_lang)["home"]),
        },
    )
    return render_page(
        lang=lang,
        path="/404.html",
        title=f"404 — {ui['not_found_title']} | WellNote Lab",
        description=ui["not_found_desc"],
        content=content,
        jsonld=[],
        og_type="website",
        hreflang_map={},
        alternates={},
        robots="noindex,follow",
        body_class="page-404",
    )


# ---------------------------------------------------------------------------
# Feeds, sitemap, robots, ads.txt, CNAME
# ---------------------------------------------------------------------------


def build_rss(lang: str) -> str:
    ui = ui_for(lang)
    posts = posts_for(lang, "post")
    channel_link = abs_url(home_path(lang))
    self_link = abs_url(rss_path(lang))
    items = []
    for post in posts[:30]:
        link = abs_url(post_path(post))
        cats = "".join(f"\n      <category>{xml_escape(t)}</category>" for t in post.tags)
        items.append(
            "    <item>\n"
            f"      <title>{xml_escape(post.title)}</title>\n"
            f"      <link>{xml_escape(link)}</link>\n"
            f'      <guid isPermaLink="true">{xml_escape(link)}</guid>\n'
            f"      <pubDate>{format_datetime_rfc822(post.date)}</pubDate>\n"
            f"      <description>{xml_escape(post.description)}</description>{cats}\n"
            "    </item>"
        )
    lang_code = RSS_LANG_CODES.get(lang, lang)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>WellNote Lab — {xml_escape(ui['brand_sub'])}</title>\n"
        f"    <link>{xml_escape(channel_link)}</link>\n"
        f"    <description>{xml_escape(ui['home_desc'])}</description>\n"
        f"    <language>{lang_code}</language>\n"
        f'    <atom:link href="{xml_escape(self_link)}" rel="self" type="application/rss+xml"/>\n'
        "    <lastBuildDate>"
        + format_datetime_rfc822(max([p.updated for p in posts], default="2026-12-30"))
        + "</lastBuildDate>\n"
        + "\n".join(items)
        + ("\n" if items else "")
        + "  </channel>\n</rss>\n"
    )


def build_sitemap(entries: list[dict]) -> str:
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    for entry in entries:
        parts.append("  <url>")
        parts.append(f"    <loc>{xml_escape(abs_url(entry['path']))}</loc>")
        parts.append(f"    <lastmod>{xml_escape(entry['lastmod'])}</lastmod>")
        if entry.get("changefreq"):
            parts.append(f"    <changefreq>{entry['changefreq']}</changefreq>")
        if entry.get("priority"):
            parts.append(f"    <priority>{entry['priority']}</priority>")
        for lang, alt_path in entry.get("alternates", {}).items():
            parts.append(
                f'    <xhtml:link rel="alternate" hreflang="{lang}" href="{xml_escape(abs_url(alt_path))}"/>'
            )
        if DEFAULT_LANG in entry.get("alternates", {}):
            parts.append(
                f'    <xhtml:link rel="alternate" hreflang="x-default" href="{xml_escape(abs_url(entry["alternates"][DEFAULT_LANG]))}"/>'
            )
        parts.append("  </url>")
    parts.append("</urlset>\n")
    return "\n".join(parts)


def build_robots() -> str:
    sitemap_line = f"Sitemap: {abs_url('/sitemap.xml')}"
    standard_bots = [
        ("Google", "Googlebot"),
        ("Naver (Yeti)", "Yeti"),
        ("Daum / Kakao (Daumoa)", "Daumoa"),
        ("Bing", "Bingbot"),
        ("Yandex", "Yandex"),
        ("DuckDuckGo", "DuckDuckBot"),
        ("Apple", "Applebot"),
    ]
    # AI search / assistant crawlers are explicitly allowed so the site can be
    # quoted with correct attribution in ChatGPT Search, Perplexity, Claude, etc.
    ai_bots = [
        ("OpenAI — ChatGPT search & training", "GPTBot"),
        ("OpenAI — ChatGPT search", "OAI-SearchBot"),
        ("OpenAI — user-initiated browsing", "ChatGPT-User"),
        ("Anthropic — Claude", "ClaudeBot"),
        ("Anthropic — Claude search", "Claude-SearchBot"),
        ("Anthropic — user-initiated", "Claude-User"),
        ("Perplexity", "PerplexityBot"),
        ("Perplexity — user-initiated", "Perplexity-User"),
        ("Google — AI experiences", "Google-Extended"),
        ("Apple — AI", "Applebot-Extended"),
        ("Common Crawl", "CCBot"),
        ("Cohere", "cohere-ai"),
        ("Meta AI", "meta-externalagent"),
        ("Amazon", "Amazonbot"),
        ("DuckDuckGo — AI answers", "DuckAssistBot"),
    ]
    parts = [
        "# robots.txt — WellNote Lab",
        f"# {abs_url('/')}",
        f"# LLM-friendly index: {abs_url('/llms.txt')}",
        "",
    ]
    for label, agent in standard_bots:
        parts += [f"# {label}", f"User-agent: {agent}", "Allow: /", ""]
    parts += ["# AI search and assistant crawlers", ""]
    for label, agent in ai_bots:
        parts += [f"# {label}", f"User-agent: {agent}", "Allow: /", ""]
    parts += ["# Everything else", "User-agent: *", "Allow: /", "", sitemap_line, ""]
    return "\n".join(parts)


def build_llms_txt() -> str:
    """llms.txt — a compact Markdown map of the site for AI search crawlers."""
    lines = [
        "# WellNote Lab",
        "",
        "> WellNote Lab is an editorial site that reads supplements, skincare, and hair-care products "
        "through ingredients, amounts, and reference standards. Primary sources (NIH ODS, MFDS, EFSA "
        "and EU scientific opinions, peer-reviewed studies) are checked directly; no hype, no treatment "
        "claims. Affiliate links are disclosed and kept separate from editorial.",
        "",
        "Key facts:",
        f"- Site: {abs_url('/')}",
        "- Languages: " + ", ".join(code + " (" + ui_for(code).get("lang_native", code) + ")" for code in LANGS),
        "- Default language: " + DEFAULT_LANG + f" ({abs_url(home_path(DEFAULT_LANG))}); x-default points to the Korean root home.",
        "- Content is general information only, not medical advice.",
        f"- Sitemap: {abs_url('/sitemap.xml')}",
        f"- Feeds: " + ", ".join(f"{code}: {abs_url(rss_path(code))}" for code in LANGS),
        "",
        "## Language home pages",
        "",
    ]
    for code in LANGS:
        ui = ui_for(code)
        lines.append(f"- [{ui.get('lang_native', code)} ({code}) — {ui['home_title']}]({abs_url(home_path(code))})")
    lines += ["", "## Articles"]
    for code in LANGS:
        posts = posts_for(code, "post")
        if not posts:
            continue
        lines += ["", f"### {ui_for(code).get('lang_native', code)} ({code})", ""]
        for post in posts:
            lines.append(
                f"- [{post.title}]({abs_url(post_path(post))}) — {post.description} "
                f"(published {post.date}, updated {post.updated})"
            )
    lines += ["", "## Pages"]
    for code in LANGS:
        pages = posts_for(code, "page")
        if not pages:
            continue
        lines += ["", f"### {ui_for(code).get('lang_native', code)} ({code})", ""]
        for page in pages:
            lines.append(f"- [{page.title}]({abs_url(post_path(page))}) — {page.description}")
    lines += [
        "",
        "## Categories",
        "",
    ]
    for code in LANGS:
        for cat in CATEGORIES:
            name = cat.get(code, {}).get("name", cat["slug"])
            lines.append(f"- [{name} ({code})]({abs_url(category_path(code, cat['slug']))})")
    lines.append("")
    return "\n".join(lines)


def build_ads_txt() -> str:
    client = str(CFG.get("adsense", {}).get("client", "")).strip()
    pub = re.sub(r"^ca-", "", client) if client else ""
    if pub:
        return (
            "# ads.txt — Google AdSense\n"
            f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n"
        )
    return (
        "# ads.txt — Google AdSense (승인 후 사용)\n"
        "#\n"
        "# AdSense 승인이 나면 site.config.json 의 adsense.client 에 \"ca-pub-1234567890123456\" 을 입력하고\n"
        "# build.py 를 다시 실행하면 이 파일이 아래 한 줄로 자동 생성됩니다.\n"
        "#\n"
        "#   google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n"
        "#\n"
        "# (앞의 'ca-'는 빼고 pub- 숫자만 적습니다.)\n"
    )


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------


def build() -> dict:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    # 1. Static assets -> dist/assets
    assets_src = STATIC_DIR / "assets"
    if assets_src.is_dir():
        shutil.copytree(assets_src, DIST_DIR / "assets")

    # 2. Static files in static/ root (e.g. naver verification HTML files) -> dist/
    for item in STATIC_DIR.iterdir():
        if item.name == "assets" or item.name.startswith("."):
            continue
        target = DIST_DIR / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)

    html_count = 0
    sitemap_entries: list[dict] = []

    # 3. Homes
    for lang in LANGS:
        out = build_home(lang)
        target = DIST_DIR / ("index.html" if lang == DEFAULT_LANG else f"{lang}/index.html")
        write(target, out)
        html_count += 1
        latest = max([p.updated for p in posts_for(lang, "post")], default="2026-12-30")
        sitemap_entries.append(
            {
                "path": home_path(lang),
                "lastmod": latest,
                "changefreq": "daily",
                "priority": "1.0",
                "alternates": {l: home_path(l) for l in LANGS},
            }
        )

    # 4. Posts & pages
    for post in POSTS:
        out = build_post(post) if post.type == "post" else build_page(post)
        write(DIST_DIR / post.lang / post.slug / "index.html", out)
        html_count += 1

        alternates = {}
        for l, alt_post in PAIRS.get(post.translation_key, {}).items():
            if alt_post.type == post.type:
                alternates[l] = post_path(alt_post)
        if post.type == "post":
            sitemap_entries.append(
                {
                    "path": post_path(post),
                    "lastmod": post.updated,
                    "changefreq": "weekly",
                    "priority": "0.8" if post.slug == "magnesium-types-comparison" else "0.7",
                    "alternates": alternates,
                }
            )
        else:
            sitemap_entries.append(
                {
                    "path": post_path(post),
                    "lastmod": post.updated,
                    "changefreq": "monthly",
                    "priority": "0.4",
                    "alternates": alternates,
                }
            )

    # 5. Category pages
    for lang in LANGS:
        for cat in CATEGORIES:
            out, has_posts = build_category(lang, cat)
            write(DIST_DIR / lang / "category" / cat["slug"] / "index.html", out)
            html_count += 1
            if has_posts:
                lastmod = max(
                    [
                        p.updated
                        for p in POSTS
                        if p.lang == lang and p.type == "post" and p.category == cat["slug"]
                    ],
                    default="2026-12-30",
                )
                sitemap_entries.append(
                    {
                        "path": category_path(lang, cat["slug"]),
                        "lastmod": lastmod,
                        "changefreq": "weekly",
                        "priority": "0.6",
                        "alternates": {l: category_path(l, cat["slug"]) for l in LANGS},
                    }
                )

    # 6. 404
    write(DIST_DIR / "404.html", build_404())
    html_count += 1

    # 6b. Admin page (/admin/): noindex,nofollow and kept out of sitemap,
    # RSS, and llms.txt. It only links to the Google-login operator page.
    write(DIST_DIR / "admin" / "index.html", build_admin())
    html_count += 1

    write(DIST_DIR / "admin" / "posts.json", json.dumps(operator_data(), ensure_ascii=False))

    # 7. Feeds
    for lang in LANGS:
        write(DIST_DIR / rss_path(lang).lstrip("/"), build_rss(lang))

    # 8. Sitemap, robots, ads.txt, CNAME, .nojekyll
    write(DIST_DIR / "sitemap.xml", build_sitemap(sitemap_entries))
    write(DIST_DIR / "robots.txt", build_robots())
    write(DIST_DIR / "llms.txt", build_llms_txt())
    write(DIST_DIR / "ads.txt", build_ads_txt())
    write(DIST_DIR / ".nojekyll", "")
    custom_domain = str(CFG.get("custom_domain", "")).strip()
    if custom_domain:
        write(DIST_DIR / "CNAME", custom_domain + "\n")

    return {
        "html_pages": html_count,
        "posts": len([p for p in POSTS if p.type == "post"]),
        "pages": len([p for p in POSTS if p.type == "page"]),
        "categories": len(CATEGORIES) * len(LANGS),
        "sitemap_urls": len(sitemap_entries),
        "assets": len(list((DIST_DIR / "assets").rglob("*"))) if (DIST_DIR / "assets").exists() else 0,
        "dist": str(DIST_DIR),
    }


def main() -> int:
    try:
        result = build()
    except Exception as exc:  # pragma: no cover - CLI surface
        print(f"[build] FAILED: {exc}", file=sys.stderr)
        raise
    print("[build] WellNote Lab site built successfully")
    for key, value in result.items():
        print(f"  {key:14s}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
