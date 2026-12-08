#!/usr/bin/env python3
"""
Builds the guidetothai website into the _site/ folder.

    python3 build.py            -> builds _site/
    python3 build.py --serve    -> builds and serves on http://localhost:8000

Content lives in content/:
  pages/<lang>/<slug>.html   service pages (HTML with a small YAML header)
  posts/<date>-<slug>.<lang>.md   blog articles (Markdown with a YAML header)
  partials/                  menu, footer and booking band per language
  data/                      translations (i18n.yml) and the Our Work gallery
"""
import datetime as dt
import html
import json
import math
import os
import re
import shutil
import sys

import markdown
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(ROOT, 'content')
OUT = os.path.join(ROOT, '_site')
LANGS = ['en', 'ar', 'th']
PREFIX = {'en': '', 'ar': '/ar', 'th': '/th'}
HREFLANG = {'en': 'en', 'ar': 'ar', 'th': 'th'}

SITE = yaml.safe_load(open(os.path.join(ROOT, 'site.yml'), encoding='utf-8'))
I18N = yaml.safe_load(open(os.path.join(C, 'data', 'i18n.yml'), encoding='utf-8'))
WORK = yaml.safe_load(open(os.path.join(C, 'data', 'our-work.yml'), encoding='utf-8'))
BASE = (SITE.get('base_path') or '').rstrip('/')
SITE_URL = SITE['site_url'].rstrip('/')
IMAGES = SITE.get('images', {})
WA = 'https://wa.me/' + str(SITE['whatsapp'])
TODAY = dt.date.today().isoformat()


def esc(s):
    return html.escape(str(s), quote=True)


def img(key):
    """Image key from site.yml -> URL (or pass a path/URL straight through)."""
    if not key:
        return IMAGES.get('hero-bangkok')
    return IMAGES.get(key, key)


def abs_url(path):
    if path.startswith('http'):
        return path
    return SITE_URL + BASE + path


def read(path):
    return open(path, encoding='utf-8').read()


def split_front(text):
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', text, re.S)
    if not m:
        return {}, text
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def partial(name, lang):
    return read(os.path.join(C, 'partials', '%s.%s.html' % (name, lang)))


def lang_path(lang, rest):
    """rest is '/' or '/medical/' -> language specific path."""
    return (PREFIX[lang] + rest) if rest != '/' else (PREFIX[lang] + '/' if lang != 'en' else '/')


def lang_switch(lang, alternates):
    links = []
    for l in LANGS:
        href = alternates.get(l) or lang_path(l, '/')
        cls = ' class="on"' if l == lang else ''
        links.append('<a href="%s" hreflang="%s" lang="%s"%s>%s</a>' % (href, l, l, cls, esc(I18N[l]['short'])))
    return '<nav class="gt-lang" aria-label="Language">%s</nav>' % ''.join(links)


WA_SVG = ('<svg width="30" height="30" viewBox="0 0 24 24" fill="#fff" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.6-4-4.7-4.2-.1-.2-1.1-1.5-1.1-2.9s.7-2.1 1-2.4c.3-.3.6-.3.8-.3h.6c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.4c-.1.1-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1.1c.2-.3.4-.2.7-.1l2 1c.3.1.5.2.5.3.1.2.1.7-.1 1.3z"/></svg>')

ORG = {
    "@type": "TravelAgency",
    "@id": SITE_URL + "/#org",
    "name": "guidetothai",
    "legalName": SITE['company'],
    "url": SITE_URL + "/",
    "logo": SITE_URL + "/assets/img/logo.webp",
    "image": SITE_URL + "/assets/img/logo.webp",
    "telephone": "+" + str(SITE['whatsapp']),
    "foundingDate": str(SITE['founded']),
    "areaServed": "TH",
    "address": {"@type": "PostalAddress", "streetAddress": "351 Phatthanakan 39 Alley", "addressLocality": "Suan Luang, Bangkok", "postalCode": "10250", "addressCountry": "TH"},
    "knowsLanguage": ["ar", "en", "th"],
    "sameAs": ["https://instagram.com/" + SITE['instagram'], "https://www.tiktok.com/@" + SITE['tiktok']],
}


def layout(lang, path, title, description, body, alternates, image=None, jsonld=None, og_type='website'):
    t = I18N[lang]
    canonical = abs_url(path)
    alt_links = ''.join('<link rel="alternate" hreflang="%s" href="%s">' % (HREFLANG[l], esc(abs_url(p)))
                        for l, p in alternates.items())
    if 'en' in alternates:
        alt_links += '<link rel="alternate" hreflang="x-default" href="%s">' % esc(abs_url(alternates['en']))
    og_img = abs_url(img(image)) if image else SITE_URL + '/assets/img/og-logo.png'
    ld = [ORG] + (jsonld or [])
    ld_html = '<script type="application/ld+json">%s</script>' % json.dumps(
        {"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False)
    fonts = ('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800'
             + ('&family=Noto+Sans+Thai:wght@400;500;700;800' if lang == 'th' else '') + '&display=swap')
    doc = f'''<!doctype html>
<html lang="{t['html_lang']}" dir="{t['dir']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="only light">
<meta name="supported-color-schemes" content="light">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
{alt_links}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="guidetothai">
<meta property="og:locale" content="{t['locale']}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_img)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0b2482">
<link rel="icon" type="image/png" href="/assets/img/favicon.png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}">
<link rel="stylesheet" href="/assets/css/site.css">
{ld_html}
</head>
<body>
<a class="gt-skip" href="#main">{'تخطَّ إلى المحتوى' if lang == 'ar' else ('ข้ามไปยังเนื้อหา' if lang == 'th' else 'Skip to content')}</a>
{partial('nav', lang)}
<main id="main">
{body}
</main>
{partial('footer', lang)}
<a class="gt-wa" href="{WA}" target="_blank" rel="noopener" aria-label="WhatsApp">{WA_SVG}</a>
{lang_switch(lang, alternates)}
<script src="/assets/js/site.js" defer></script>
</body>
</html>
'''
    return doc


def finalize(doc):
    """Apply base_path to root-relative links when the site lives in a sub-folder."""
    if BASE:
        doc = re.sub(r'(href|src|action)="/(?!/)', r'\1="%s/' % BASE, doc)
        doc = doc.replace('url(/', 'url(%s/' % BASE)
    return doc


def write(path, doc):
    full = os.path.join(OUT, path.lstrip('/'))
    if path.endswith('/'):
        full = os.path.join(full, 'index.html')
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(finalize(doc))


SITEMAP = []  # (path, alternates, lastmod)



def partner_strip(lang):
    """Logo strip of partner hospitals for the home page (logo if allowed, else the name)."""
    data = yaml.safe_load(open(os.path.join(C, 'data', 'partners.yml'), encoding='utf-8'))
    head = {'en': 'Our partner hospitals', 'ar': 'مستشفياتنا الشريكة', 'th': 'โรงพยาบาลพันธมิตรของเรา'}[lang]
    items = ''
    for p in data['partners']:
        name = p[lang]['name']
        inner = ('<img src="%s" alt="%s" loading="lazy" decoding="async">' % (esc(p['logo']), esc(name))
                 if p.get('logo') else '<span>%s</span>' % esc(name))
        items += '<a class="gt-logo" href="%s#%s" title="%s">%s</a>' % (lang_path(lang, '/partners/'), esc(p['key']), esc(name), inner)
    return ('<section class="gt-logos"><div class="gt-wrap"><div class="gt-logos-h">%s</div>'
            '<div class="gt-logos-row">%s</div></div></section>' % (esc(head), items))

# ---------------------------------------------------------------- pages
def build_pages():
    slugs = sorted(os.listdir(os.path.join(C, 'pages', 'en')))
    for f in slugs:
        slug = f[:-5]
        rest = '/' if slug == 'index' else '/%s/' % slug
        alternates = {l: lang_path(l, rest) for l in LANGS if os.path.exists(os.path.join(C, 'pages', l, f))}
        for lang in alternates:
            meta, body = split_front(read(os.path.join(C, 'pages', lang, f)))
            body = body.replace('<!--cta-->', partial('cta', lang)).replace('<!--partner-logos-->', partner_strip(lang))
            pay = SITE.get('payments') or {}
            body = (body.replace('{{checkout_url}}', esc(pay.get('checkout_url', '') if pay.get('stripe_publishable_key') else ''))
                        .replace('{{stripe_pk}}', esc(pay.get('stripe_publishable_key', '')))
                        .replace('{{drivers_apply_url}}', esc((SITE.get('drivers') or {}).get('apply_url', '')))
                        .replace('{{whatsapp}}', esc(str(SITE['whatsapp']))))
            jsonld = []
            if slug != 'index':
                jsonld.append(breadcrumbs(lang, [(I18N[lang]['home'], lang_path(lang, '/')), (meta.get('title', '').split('|')[0].strip(), alternates[lang])]))
            else:
                jsonld.append({"@type": "WebSite", "name": "guidetothai", "url": abs_url(lang_path(lang, '/')), "inLanguage": lang})
            write(alternates[lang], layout(lang, alternates[lang], meta.get('title', 'guidetothai'), meta.get('description', ''),
                                           body, alternates, image=meta.get('image'), jsonld=jsonld))
        SITEMAP.append((alternates, TODAY))


def breadcrumbs(lang, items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": abs_url(p)} for i, (n, p) in enumerate(items)]}


# ---------------------------------------------------------------- our work
def build_work():
    rest = '/our-work/'
    alternates = {l: lang_path(l, rest) for l in LANGS}
    cat_name = {f['key']: f for f in WORK['filters']}
    for lang in LANGS:
        t = WORK['text'][lang]
        stats = ''.join('<div class="gt-stat"><div class="gt-stat-n">%s</div><div class="gt-stat-t">%s</div></div>' % (esc(s['n']), esc(s['t'])) for s in t['stats'])
        filters = '<button class="gt-filter on" data-f="all" aria-pressed="true">%s</button>' % esc(I18N[lang]['all'])
        filters += ''.join('<button class="gt-filter" data-f="%s" aria-pressed="false">%s</button>' % (f['key'], esc(f[lang])) for f in WORK['filters'])
        tiles = ''
        for it in WORK['items']:
            tx = it[lang]
            tiles += ('<figure class="gt-tile %s" data-cat="%s"><img src="%s" alt="%s" loading="lazy" decoding="async">'
                      '<figcaption><span class="gt-tile-cat">%s</span><h3 class="gt-tile-h">%s</h3><p class="gt-tile-p">%s</p></figcaption></figure>'
                      ) % (it.get('size', ''), it['cat'], esc(img(it['image'])), esc(tx['title']), esc(cat_name[it['cat']][lang]), esc(tx['title']), esc(tx['text']))
        ig = 'https://instagram.com/' + SITE['instagram']
        tt = 'https://www.tiktok.com/@' + SITE['tiktok']
        body = f'''<section class="gt-ph gt-ph-work" style="--hero:url('{esc(img("bangkok-night"))}')"><div class="gt-ph-inner"><div class="gt-pill">{esc(t['pill'])}</div><h1 class="gt-ph-h">{esc(t['h1'])}</h1><p class="gt-ph-p">{esc(t['lead'])}</p></div></section>
<div class="gt-wrap"><div class="gt-stats">{stats}</div></div>
<section class="gt-sec"><div class="gt-wrap"><div class="gt-head"><div class="gt-eyebrow">{esc(t['gallery_eyebrow'])}</div><h2 class="gt-h2">{esc(t['gallery_h'])}</h2></div>
<div class="gt-filters" role="group">{filters}</div>
<div class="gt-gallery">{tiles}</div></div></section>
<section class="gt-sec gt-sec-soft"><div class="gt-wrap" style="text-align:center"><div class="gt-head"><div class="gt-eyebrow">@{esc(SITE['instagram'])}</div><h2 class="gt-h2">{esc(t['follow_h'])}</h2><p class="gt-sub">{esc(t['follow_p'])}</p></div>
<div class="gt-follow"><a class="gt-social ig" href="{ig}" target="_blank" rel="noopener">Instagram @{esc(SITE['instagram'])}</a><a class="gt-social tt" href="{tt}" target="_blank" rel="noopener">TikTok @{esc(SITE['tiktok'])}</a></div></div></section>
{partial('cta', lang)}'''
        jsonld = [breadcrumbs(lang, [(I18N[lang]['home'], lang_path(lang, '/')), (t['pill'], alternates[lang])])]
        write(alternates[lang], layout(lang, alternates[lang], t['title'], t['description'], body, alternates,
                                       image='bangkok-night', jsonld=jsonld))
    SITEMAP.append((alternates, TODAY))


# ---------------------------------------------------------------- partners
def build_partners():
    from urllib.parse import quote
    data = yaml.safe_load(open(os.path.join(C, 'data', 'partners.yml'), encoding='utf-8'))
    rest = '/partners/'
    alternates = {l: lang_path(l, rest) for l in LANGS}
    pin = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
           '<path d="M12 22s7-6.1 7-12a7 7 0 0 0-14 0c0 5.9 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/></svg>')
    for lang in LANGS:
        t = data['text'][lang]
        cards = ''
        for p in data['partners']:
            x = p[lang]
            initials = p.get('initials') or ''.join(w[0] for w in p['en']['name'].split()[:2]).upper()
            mark = ('<img src="%s" alt="%s" loading="lazy" decoding="async">' % (esc(p['logo']), esc(x['name']))
                    if p.get('logo') else '<span>%s</span>' % esc(initials))
            badges = ''.join('<span class="gt-pt-badge">%s</span>' % esc(b) for b in p.get('badges', []))
            tags = ''.join('<li>%s</li>' % esc(tg) for tg in x.get('tags', []))
            wa = WA + '?text=' + quote(t['wa_msg'].replace('{name}', x['name']))
            if p.get('details'):
                second = '<a class="gt-pt-link" href="%s">%s</a>' % (lang_path(lang, p['details']), esc(t['more']))
            elif p.get('website'):
                second = '<a class="gt-pt-link" href="%s" target="_blank" rel="noopener">%s</a>' % (esc(p['website']), esc(t['site']))
            else:
                second = ''
            cards += f'''<article class="gt-pt" id="{esc(p['key'])}"><div class="gt-pt-top"><div class="gt-pt-mark">{mark}</div><div><div class="gt-pt-kind">{esc(x['kind'])}</div><h3 class="gt-pt-name">{esc(x['name'])}</h3><div class="gt-pt-badges">{badges}</div></div></div>
<p class="gt-pt-area">{pin}<span><b>{esc(t['area'])}:</b> {esc(x['area'])}</span></p>
<p class="gt-pt-about">{esc(x['about'])}</p>
<div class="gt-pt-known">{esc(t['known'])}</div><ul class="gt-pt-tags">{tags}</ul>
<div class="gt-pt-actions"><a class="gt-pt-btn" href="{esc(wa)}" target="_blank" rel="noopener">{esc(t['book'])}</a>{second}</div></article>'''
        why = ''.join('<div class="gt-step"><div class="gt-num">%d</div><h4 class="gt-h4">%s</h4><p class="gt-step-p">%s</p></div>' % (i + 1, esc(w['h']), esc(w['p']))
                      for i, w in enumerate(t['why']))
        body = f'''<section class="gt-ph gt-ph-med"><div class="gt-ph-inner"><div class="gt-pill">{esc(t['pill'])}</div><h1 class="gt-ph-h">{esc(t['h1'])}</h1><p class="gt-ph-p">{esc(t['lead'])}</p><a class="gt-btn" href="{WA}" target="_blank" rel="noopener">{esc(t['cta'])}</a></div></section>
<section class="gt-sec"><div class="gt-wrap"><div class="gt-head"><div class="gt-eyebrow">{esc(t['eyebrow'])}</div><h2 class="gt-h2">{esc(t['h2'])}</h2><p class="gt-sub">{esc(t['sub'])}</p></div>
<div class="gt-pt-grid">{cards}</div><p class="gt-note">{esc(t['note'])}</p></div></section>
<section class="gt-sec gt-sec-soft"><div class="gt-wrap"><div class="gt-head"><div class="gt-eyebrow">{esc(t['why_eyebrow'])}</div><h2 class="gt-h2">{esc(t['why_h'])}</h2></div><div class="gt-steps gt-pt-why">{why}</div></div></section>
{partial('cta', lang)}'''
        orgs = []
        for p in data['partners']:
            o = {"@type": "Hospital" if p['type'] == 'hospital' else "MedicalClinic", "name": p['en']['name'],
                 "address": {"@type": "PostalAddress", "addressLocality": "Bangkok", "addressCountry": "TH"}}
            if p.get('website'):
                o['url'] = p['website']
            orgs.append(o)
        jsonld = [breadcrumbs(lang, [(I18N[lang]['home'], lang_path(lang, '/')), (t['pill'], alternates[lang])]),
                  {"@type": "ItemList", "name": t['h2'], "itemListElement": [
                      {"@type": "ListItem", "position": i + 1, "item": o} for i, o in enumerate(orgs)]}]
        write(alternates[lang], layout(lang, alternates[lang], t['title'], t['description'], body, alternates,
                                       image='hospital-building', jsonld=jsonld))
    SITEMAP.append((alternates, TODAY))


# ---------------------------------------------------------------- team + online cards
def fmt_phone(d, local=False):
    d = str(d)
    rest = d[2:] if d.startswith('66') else d
    if local:
        return '0%s %s %s' % (rest[:2], rest[2:5], rest[5:])
    return '+66 %s %s %s' % (rest[:2], rest[2:5], rest[5:])


def qr_svg(url):
    import qrcode
    import qrcode.image.svg
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2,
                      image_factory=qrcode.image.svg.SvgPathImage)
    q.add_data(url)
    q.make(fit=True)
    svg = q.make_image().to_string(encoding='unicode')
    svg = re.sub(r'<\?xml[^>]*\?>', '', svg)
    return svg.replace('<svg ', '<svg role="img" aria-label="QR" class="gc-qr-svg" ', 1)


def surname_given(parts):
    """'Ahmed ... Al Harazi' or 'Ahmed ... Al-Sharmani' -> (surname, given names)."""
    if len(parts) > 2 and parts[-2].lower() == 'al':
        return ' '.join(parts[-2:]), ' '.join(parts[:-2])
    return parts[-1], ' '.join(parts[:-1])


def vcard(m):
    en = m['en']
    parts = en['name'].split()
    lines = ['BEGIN:VCARD', 'VERSION:3.0',
             'N:%s;%s;;;' % surname_given(parts),
             'FN:' + en['name'],
             'ORG:guidetothai - ' + SITE['company'].replace(',', '\\,'),
             'TITLE:' + en['role'].replace(',', '\\,'),
             'TEL;TYPE=CELL,VOICE:+' + str(m['phone'])]
    if str(m['whatsapp']) != str(m['phone']):
        lines.append('TEL;TYPE=WORK:+' + str(m['whatsapp']))
    if m.get('email'):
        lines.append('EMAIL;TYPE=WORK:' + m['email'])
    lines += ['URL:' + SITE_URL + '/', 'X-SOCIALPROFILE;TYPE=instagram:https://instagram.com/' + SITE['instagram'],
              'ADR;TYPE=WORK:;;351 Phatthanakan 39 Alley;Suan Luang;Bangkok;10250;Thailand', 'END:VCARD']
    return '\r\n'.join(lines) + '\r\n'


ICON = {
    'wa': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.6-4-4.7-4.2-.1-.2-1.1-1.5-1.1-2.9s.7-2.1 1-2.4c.3-.3.6-.3.8-.3h.6c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.4c-.1.1-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1.1c.2-.3.4-.2.7-.1l2 1c.3.1.5.2.5.3.1.2.1.7-.1 1.3z"/></svg>',
    'call': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>',
    'web': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/></svg>',
    'ig': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>',
    'save': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M19 8v6M22 11h-6"/></svg>',
    'card': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 10h6M6 14h4"/></svg>',
}


def build_team():
    data = yaml.safe_load(open(os.path.join(C, 'data', 'team.yml'), encoding='utf-8'))
    team = data['team']
    os.makedirs(os.path.join(OUT, 'card'), exist_ok=True)
    for m in team:
        open(os.path.join(OUT, 'card', m['slug'] + '.vcf'), 'w', encoding='utf-8', newline='').write(vcard(m))

    # team page
    rest = '/team/'
    alternates = {l: lang_path(l, rest) for l in LANGS}
    for lang in LANGS:
        t = data['text'][lang]
        cards = ''
        for m in team:
            x = m[lang]
            sub = '' if lang == 'en' else '<div class="gt-tm-en">%s</div>' % esc(m['en']['name'])
            av = ('<img src="%s" alt="%s" width="72" height="72" loading="lazy" decoding="async">' % (esc(m['photo']), esc(x['name']))
                  if m.get('photo') else esc(m['initials']))
            cards += f'''<article class="gt-tm"><div class="gt-tm-top"><div class="gt-tm-av">{av}</div><div><h3 class="gt-tm-name">{esc(x['name'])}</h3>{sub}<div class="gt-tm-role">{esc(x['role'])}</div></div></div>
<div class="gt-tm-actions"><a class="gt-tm-btn wa" href="https://wa.me/{esc(m['whatsapp'])}" target="_blank" rel="noopener">{ICON['wa']}<span>{esc(t['whatsapp'])}</span></a><a class="gt-tm-btn" href="tel:+{esc(m['phone'])}">{ICON['call']}<span class="gt-ltr">{esc(fmt_phone(m['phone']))}</span></a><a class="gt-tm-btn" href="{lang_path(lang, '/card/%s/' % m['slug'])}">{ICON['card']}<span>{esc(t['card'])}</span></a></div></article>'''
        body = f'''<section class="gt-ph gt-ph-work" style="--hero:url('{esc(img("bangkok-night"))}')"><div class="gt-ph-inner"><div class="gt-pill">{esc(t['pill'])}</div><h1 class="gt-ph-h">{esc(t['h1'])}</h1><p class="gt-ph-p">{esc(t['lead'])}</p></div></section>
<section class="gt-sec"><div class="gt-wrap"><div class="gt-head"><h2 class="gt-h2">{esc(t['h2'])}</h2></div><div class="gt-tm-grid">{cards}</div></div></section>
{partial('cta', lang)}'''
        people = [{"@type": "Person", "name": m['en']['name'], "jobTitle": m['en']['role'], "worksFor": {"@id": SITE_URL + "/#org"},
                   "url": abs_url('/card/%s/' % m['slug'])} for m in team]
        jsonld = [breadcrumbs(lang, [(I18N[lang]['home'], lang_path(lang, '/')), (t['pill'], alternates[lang])])] + people
        write(alternates[lang], layout(lang, alternates[lang], t['title'], t['description'], body, alternates,
                                       image='bangkok-night', jsonld=jsonld))
    SITEMAP.append((alternates, TODAY))

    # one online card per person and language (standalone page, not in the sitemap)
    for m in team:
        c_alt = {l: lang_path(l, '/card/%s/' % m['slug']) for l in LANGS}
        for lang in LANGS:
            t = data['text'][lang]
            T = I18N[lang]
            x = m[lang]
            url = abs_url(c_alt[lang])
            sub = '' if lang == 'en' else '<p class="gc-en">%s</p>' % esc(m['en']['name'])
            photo = ('<img class="gc-photo" src="%s" alt="%s" width="112" height="112">' % (esc(m['photo']), esc(x['name']))
                     if m.get('photo') else '')
            chips = ''.join('<span>%s</span>' % esc(s) for s in t['svc'])
            langs = ''.join('<a href="%s"%s>%s</a>' % (c_alt[l], ' class="on"' if l == lang else '', esc(I18N[l]['short'])) for l in LANGS)
            fonts = ('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800'
                     + ('&family=Noto+Sans+Thai:wght@400;500;700' if lang == 'th' else '') + '&display=swap')
            title = '%s | guidetothai' % x['name']
            desc = '%s · %s · guidetothai' % (x['name'], x['role'])
            doc = f'''<!doctype html>
<html lang="{T['html_lang']}" dir="{T['dir']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="noindex">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="profile">
<meta property="og:site_name" content="guidetothai">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{SITE_URL}/assets/img/og-logo.png">
<meta name="theme-color" content="#eef3fb" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0a1030" media="(prefers-color-scheme: dark)">
<link rel="icon" type="image/png" href="/assets/img/favicon.png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}">
<link rel="stylesheet" href="/assets/css/card.css">
</head>
<body class="gc-body gc-{lang}">
<main class="gc">
<header class="gc-hero"><a href="{lang_path(lang, '/')}"><picture><source srcset="/assets/img/logo-dark.webp" media="(prefers-color-scheme: dark)"><img src="/assets/img/logo.webp" alt="guidetothai" width="520" height="477"></picture></a></header>
<div class="gc-sun" aria-hidden="true"></div>
<section class="gc-who">{photo}<h1>{esc(x['name'])}</h1>{sub}<p class="gc-role">{esc(x['role'])}{'' if m.get('org') else ' <b>·</b> guidetothai'}</p></section>
<nav class="gc-acts">
<a class="gc-btn wa" href="https://wa.me/{esc(m['whatsapp'])}" target="_blank" rel="noopener">{ICON['wa']}<span>{esc(t['whatsapp'])}<small class="gt-ltr">{esc(fmt_phone(m['whatsapp']))}</small></span></a>
<a class="gc-btn" href="tel:+{esc(m['phone'])}">{ICON['call']}<span>{esc(t['call'])}<small class="gt-ltr">{esc(fmt_phone(m['phone'], local=True))}</small></span></a>
<a class="gc-btn" href="{lang_path(lang, '/')}">{ICON['web']}<span>Website<small>guidetothai.co</small></span></a>
<a class="gc-btn" href="https://instagram.com/{esc(SITE['instagram'])}" target="_blank" rel="noopener">{ICON['ig']}<span>Instagram<small>@{esc(SITE['instagram'])}</small></span></a>
<a class="gc-btn save" href="/card/{esc(m['slug'])}.vcf" download="{esc(m['slug'])}-guidetothai.vcf">{ICON['save']}<span>{esc(t['save'])}</span></a>
</nav>
<section class="gc-svc"><h2>{esc(t['services'])}</h2><div class="gc-chips">{chips}</div></section>
<section class="gc-qr">{qr_svg(url)}<p>{esc(t['scan'])}</p></section>
<footer class="gc-foot"><nav class="gc-lang">{langs}</nav><p>{esc(SITE['company'])} · Reg. {esc(SITE['registration'])}<br>351 Phatthanakan 39 Alley, Suan Luang, Bangkok 10250</p></footer>
</main>
</body>
</html>
'''
            write(c_alt[lang], doc)


# ---------------------------------------------------------------- blog
def load_posts():
    posts = []
    d = os.path.join(C, 'posts')
    for f in sorted(os.listdir(d)):
        m = re.match(r'^(\d{4}-\d{2}-\d{2})-(.+)\.(en|ar|th)\.md$', f)
        if not m:
            continue
        meta, md = split_front(read(os.path.join(d, f)))
        if meta.get('draft'):
            continue
        date = str(meta.get('date', m.group(1)))[:10]
        slug, lang = m.group(2), m.group(3)
        conv = markdown.Markdown(extensions=['extra', 'sane_lists', 'toc'])
        body = conv.convert(md)
        body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
        text = re.sub(r'<[^>]+>', ' ', body)
        if lang == 'th':
            minutes = max(1, math.ceil(len(re.sub(r'\s', '', text)) / 900))
        else:
            minutes = max(1, math.ceil(len(text.split()) / 200))
        posts.append(dict(meta, slug=slug, lang=lang, date=date, html=body, minutes=minutes,
                          path=lang_path(lang, '/blog/%s/' % slug)))
    posts.sort(key=lambda p: (p['date'], p.get('order', 0)), reverse=True)
    return posts


def fmt_date(d, lang):
    y, m, dd = [int(x) for x in d.split('-')]
    months = {
        'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
        'ar': ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'],
        'th': ['มกราคม', 'กุมภาพันธ์', 'มีนาคม', 'เมษายน', 'พฤษภาคม', 'มิถุนายน', 'กรกฎาคม', 'สิงหาคม', 'กันยายน', 'ตุลาคม', 'พฤศจิกายน', 'ธันวาคม'],
    }[lang]
    if lang == 'en':
        return '%d %s %d' % (dd, months[m - 1], y)
    if lang == 'th':
        return '%d %s %d' % (dd, months[m - 1], y + 543)
    return '%d %s %d' % (dd, months[m - 1], y)


def card(p, lang, feat=False):
    t = I18N[lang]
    cat = p.get('category', 'travel')
    return ('<a class="gt-post-card%s" href="%s" data-cat="%s"><img src="%s" alt="" loading="lazy" decoding="async">'
            '<div class="gt-post-b"><div class="gt-post-meta"><span class="gt-cat %s">%s</span><span>%s</span></div>'
            '<h3 class="gt-post-h">%s</h3><p class="gt-post-p">%s</p><span class="gt-post-more">%s</span></div></a>'
            ) % (' feat' if feat else '', p['path'], cat, esc(img(p.get('image'))), cat, esc(t['categories'].get(cat, cat)),
                 esc(fmt_date(p['date'], lang)), esc(p['title']), esc(p.get('description', '')), esc(t['read_more']))


def build_blog():
    posts = load_posts()
    by_slug = {}
    for p in posts:
        by_slug.setdefault(p['slug'], {})[p['lang']] = p
    rest = '/blog/'
    alternates = {l: lang_path(l, rest) for l in LANGS}
    for lang in LANGS:
        t = I18N[lang]
        mine = [p for p in posts if p['lang'] == lang]
        cats = []
        for p in mine:
            if p.get('category') not in cats:
                cats.append(p.get('category'))
        filt = '<div class="gt-filters"><button class="gt-filter gt-bfilter on" data-f="all">%s</button>%s</div>' % (
            esc(t['all']), ''.join('<button class="gt-filter gt-bfilter" data-f="%s">%s</button>' % (c, esc(t['categories'].get(c, c))) for c in cats))
        cards = ''.join(card(p, lang, feat=(i == 0)) for i, p in enumerate(mine))
        body = f'''<section class="gt-ph gt-ph-blog" style="--hero:url('{esc(img("bangkok-night"))}')"><div class="gt-ph-inner"><div class="gt-pill">{esc(t['blog_pill'])}</div><h1 class="gt-ph-h">{esc(t['blog_title'])}</h1><p class="gt-ph-p">{esc(t['blog_lead'])}</p></div></section>
<section class="gt-sec"><div class="gt-wrap">{filt}<div class="gt-posts">{cards}</div></div></section>
{partial('cta', lang)}'''
        jsonld = [{"@type": "Blog", "name": t['blog_title'], "url": abs_url(alternates[lang]), "inLanguage": lang,
                   "blogPost": [{"@type": "BlogPosting", "headline": p['title'], "url": abs_url(p['path']), "datePublished": p['date']} for p in mine]}]
        write(alternates[lang], layout(lang, alternates[lang], '%s | guidetothai' % t['blog_title'], t['blog_lead'], body,
                                       alternates, image='bangkok-night', jsonld=jsonld))
    SITEMAP.append((alternates, posts[0]['date'] if posts else TODAY))

    for slug, versions in by_slug.items():
        alternates = {l: versions[l]['path'] for l in LANGS if l in versions}
        for lang, p in versions.items():
            t = I18N[lang]
            cat = p.get('category', 'travel')
            sources = ''
            if p.get('sources'):
                sources = '<div class="gt-sources"><h4>%s</h4><ol>%s</ol></div>' % (esc(t['sources']), ''.join(
                    '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (esc(s['url']), esc(s['title'])) for s in p['sources']))
            related = [q for q in posts if q['lang'] == lang and q['slug'] != slug][:3]
            rel_html = ''
            if related:
                rel_html = '<section class="gt-sec gt-sec-soft"><div class="gt-wrap"><div class="gt-head"><h2 class="gt-h2">%s</h2></div><div class="gt-posts">%s</div></div></section>' % (
                    esc(t['related']), ''.join(card(q, lang) for q in related))
            body = f'''<article>
<section class="gt-ph gt-art-hero" style="background-image:linear-gradient(180deg,rgba(10,18,60,.35),rgba(8,14,48,.92)),url('{esc(img(p.get('image')))}')"><div class="gt-ph-inner">
<div class="gt-crumbs"><a href="{lang_path(lang, '/')}">{esc(t['home'])}</a> / <a href="{lang_path(lang, '/blog/')}">{esc(t['blog_pill'])}</a></div>
<h1 class="gt-ph-h">{esc(p['title'])}</h1>
<div class="gt-art-meta"><span class="gt-cat">{esc(t['categories'].get(cat, cat))}</span><time datetime="{p['date']}">{esc(fmt_date(p['date'], lang))}</time><span>· {p['minutes']} {esc(t['min_read'])}</span></div>
</div></section>
<div class="gt-article">{p['html']}</div>
<div class="gt-art-box">{sources}<p class="gt-disclaimer">{esc(t['disclaimer'])}</p></div>
<div class="gt-art-box"><div class="gt-help"><div><h4>{esc(t['need_help'])}</h4><p>{esc(t['need_help_p'])}</p></div><a class="gt-btn" href="{WA}" target="_blank" rel="noopener">{esc(t['wa_btn'])}</a></div>
<p style="margin-top:24px"><a class="gt-back" href="{lang_path(lang, '/blog/')}">{esc(t['back_to_blog'])}</a></p></div>
</article>
{rel_html}'''
            jsonld = [{
                "@type": "BlogPosting", "headline": p['title'], "description": p.get('description', ''),
                "image": abs_url(img(p.get('image'))), "datePublished": p['date'], "dateModified": str(p.get('updated', p['date'])),
                "inLanguage": lang, "mainEntityOfPage": abs_url(p['path']),
                "author": {"@type": "Organization", "name": "guidetothai", "url": SITE_URL + "/"},
                "publisher": {"@id": SITE_URL + "/#org"},
            }, breadcrumbs(lang, [(t['home'], lang_path(lang, '/')), (t['blog_pill'], lang_path(lang, '/blog/')), (p['title'], p['path'])])]
            write(p['path'], layout(lang, p['path'], '%s | guidetothai' % p['title'], p.get('description', ''), body,
                                    alternates, image=p.get('image'), jsonld=jsonld, og_type='article'))
        SITEMAP.append((alternates, max(str(v.get('updated', v['date'])) for v in versions.values())))


# ---------------------------------------------------------------- admin (driver review, not indexed)
def build_admin():
    cfg = SITE.get('drivers') or {}
    src = read(os.path.join(C, 'admin', 'drivers.html'))
    doc = (src.replace('{{supabase_url}}', esc(cfg.get('supabase_url', '')))
              .replace('{{supabase_anon_key}}', esc(cfg.get('supabase_anon_key', ''))))
    write('/admin/drivers/', doc)  # deliberately NOT added to SITEMAP


# ---------------------------------------------------------------- extras
def build_extras():
    for lang in LANGS:
        t = I18N[lang]
        body = '<section class="gt-404"><div><h1>404</h1><h2 class="gt-h2">%s</h2><p class="gt-sub">%s</p><p><a class="gt-btn" href="%s">%s</a></p></div></section>' % (
            esc(t['not_found_title']), esc(t['not_found_p']), lang_path(lang, '/'), esc(t['not_found_btn']))
        doc = layout(lang, lang_path(lang, '/404.html') if lang != 'en' else '/404.html', t['not_found_title'], t['not_found_p'], body,
                     {l: lang_path(l, '/') for l in LANGS})
        doc = doc.replace('<head>', '<head>\n<meta name="robots" content="noindex">', 1)
        write('/404.html' if lang == 'en' else PREFIX[lang] + '/404.html', doc)
    # sitemap with language alternates
    urls = []
    for alternates, lastmod in SITEMAP:
        alts = ''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (l, esc(abs_url(p))) for l, p in alternates.items())
        for l, p in alternates.items():
            urls.append('<url><loc>%s</loc><lastmod>%s</lastmod>%s</url>' % (esc(abs_url(p)), lastmod, alts))
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n%s\n</urlset>\n') % '\n'.join(urls)
    open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
    open(os.path.join(OUT, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: %s/sitemap.xml\n' % (SITE_URL + BASE))
    open(os.path.join(OUT, '.nojekyll'), 'w').write('')
    if SITE.get('custom_domain'):
        open(os.path.join(OUT, 'CNAME'), 'w').write(SITE['custom_domain'].strip() + '\n')


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(OUT, 'assets'))
    if BASE:
        css = os.path.join(OUT, 'assets', 'css', 'site.css')
        text = open(css, encoding='utf-8').read()
        open(css, 'w', encoding='utf-8').write(text.replace('url(/', 'url(%s/' % BASE))
    build_pages()
    build_work()
    build_partners()
    build_team()
    build_blog()
    build_admin()
    build_extras()
    n = sum(len(f) for _, _, f in os.walk(OUT))
    print('Built %d files into _site/' % n)
    if '--serve' in sys.argv:
        import http.server
        import functools
        os.chdir(OUT)
        print('Serving on http://localhost:8000')
        http.server.ThreadingHTTPServer(('', 8000), functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT)).serve_forever()


if __name__ == '__main__':
    main()
