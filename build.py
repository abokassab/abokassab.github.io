#!/usr/bin/env python3
"""Builds the static site from content/ and data/ (run by GitHub Actions)."""
import json, os, re, glob, datetime, html
import markdown, yaml
ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
BASE = 'https://abokassab.github.io/'
def rd(f): return open(f, encoding='utf-8').read()
def wr(f, s): open(f, 'w', encoding='utf-8').write(s)
def js(f): return json.loads(rd(f))
E = html.escape
S = js('data/settings.json')
def intl(n):
    n = re.sub(r'\D', '', n)
    return '20' + n.lstrip('0') if n.startswith('0') else n
TOK = {'wa_local': S['whatsapp'], 'wa_intl': intl(S['whatsapp']), 'call_local': S['phone'],
       'call_intl': intl(S['phone']), 'tagline': S.get('tagline', '')}
def T(s):
    for k, v in TOK.items(): s = s.replace('{{' + k + '}}', v)
    return s
def tpl(n): return rd('templates/' + n)
HEADER, CTA, FOOTER, ICON = tpl('header.html'), tpl('cta.html'), tpl('footer.html'), tpl('art-icon.html')
WA_SVG = re.findall(r'<svg.*?</svg>', HEADER, re.S)[1]
def md(s): return markdown.markdown(s or '', extensions=['extra', 'sane_lists'])
def head(title, desc, fname, extra='', og='website'):
    url = BASE if fname == 'index.html' else BASE + fname
    full = f'{title} | أبو كساب'
    return (f'<!doctype html>\n<html lang="ar" dir="rtl">\n<head>\n<meta charset="utf-8">\n'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{E(full)}</title>\n'
        f'<meta name="description" content="{E(desc, quote=True)}">\n<link rel="canonical" href="{url}">\n'
        f'<meta name="theme-color" content="#0f2742">\n<meta property="og:type" content="{og}"><meta property="og:locale" content="ar_EG">\n'
        f'<meta property="og:title" content="{E(full, quote=True)}"><meta property="og:description" content="{E(desc, quote=True)}"><meta property="og:url" content="{url}">\n'
        f'<meta name="twitter:card" content="summary">\n<link rel="icon" href="favicon.svg" type="image/svg+xml">\n'
        f'<link rel="stylesheet" href="style.css">\n{extra}\n</head>\n<body>\n')
def ld(o): return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>\n'
def crumbs_ld(items):
    return ld({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': BASE + u} for i, (n, u) in enumerate(items)]})
def btns():
    return (f'<div class="btns"><a class="btn fill" href="https://wa.me/{{{{wa_intl}}}}">{WA_SVG} اطلب عرض سعر</a>'
            f'<a class="btn ghost" href="tel:+{{{{call_intl}}}}">{re.findall(r"<svg.*?</svg>", tpl("cta.html"), re.S)[1]} {{{{call_local}}}}</a></div>')
def figs(imgs):
    out = ''
    for i in imgs or []:
        src = (i.get('image') or '').lstrip('/')
        if not src: continue
        cap = i.get('caption') or ''
        out += (f'<figure class="ph"><img src="{E(src, quote=True)}" alt="{E(i.get("alt") or "", quote=True)}" loading="lazy" decoding="async">'
                + (f'<figcaption>{E(cap)}</figcaption>' if cap else '') + '</figure>')
    return out
def write(fname, doc):
    wr(fname, T(doc))
def phero(crumb, title, intro, extra_cls='', after=''):
    return (f'<section class="phero{extra_cls}"><div class="wrap"><div class="crumbs"><a href="index.html">الرئيسية</a> / {crumb}</div>'
            f'<h1>{E(title)}</h1>{after or ("<p>" + E(intro) + "</p>" if intro else "")}\n{btns() if not after else ""}</div></section>\n')
# ---- articles
arts = []
for f in sorted(glob.glob('content/articles/*.md')):
    raw = rd(f)
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', raw, re.S)
    if not m: continue
    fm = yaml.safe_load(m.group(1)) or {}
    slug = re.sub(r'[^a-z0-9-]', '', str(fm.get('slug') or os.path.basename(f)[:-3]).lower()) or os.path.basename(f)[:-3]
    d = fm.get('date'); d = d.isoformat()[:10] if hasattr(d, 'isoformat') else str(d or datetime.date.today())
    arts.append({'slug': slug, 'title': str(fm.get('title', slug)), 'desc': str(fm.get('description', '')), 'date': d, 'body': m.group(2),
                 'draft': bool(fm.get('draft'))})
arts = [a for a in arts if not a['draft']]
arts.sort(key=lambda a: (a['date'], a['slug']), reverse=True)
def card(a):
    return (f'<a class="card art" href="{a["slug"]}.html"><span class="ic">{ICON}</span><h3>{E(a["title"])}</h3>'
            f'<p>{E(a["desc"])}</p><span class="more">اقرأ المقال ←</span></a>')
for a in arts:
    fn = a['slug'] + '.html'
    related = [x for x in arts if x is not a][:4]
    rel = ('<div class="related"><h3>اقرأ أيضاً</h3><ul>' + ''.join(f'<li><a href="{x["slug"]}.html">{E(x["title"])}</a></li>' for x in related) + '</ul></div>') if related else ''
    extra = crumbs_ld([('الرئيسية', 'index.html'), ('المقالات', 'blog.html'), (a['title'], fn)]) + ld({
        '@context': 'https://schema.org', '@type': 'Article', 'headline': a['title'], 'description': a['desc'], 'inLanguage': 'ar',
        'datePublished': a['date'], 'dateModified': a['date'], 'author': {'@type': 'Organization', 'name': 'أبو كساب'},
        'publisher': {'@type': 'Organization', 'name': 'أبو كساب'}, 'mainEntityOfPage': BASE + fn})
    doc = (head(a['title'], a['desc'], fn, extra) + HEADER + '\n'
           + f'<section class="phero sm"><div class="wrap"><div class="crumbs"><a href="index.html">الرئيسية</a> / <a href="blog.html">المقالات</a></div><h1>{E(a["title"])}</h1><p class="meta">{a["date"]}</p></div></section>\n'
           + f'<section class="sec"><div class="wrap narrow prose">{md(a["body"])}{rel}</div></section>' + CTA + '\n' + FOOTER)
    write(fn, doc)
# ---- blog
bd = js('data/blog.json') if os.path.exists('data/blog.json') else {}
write('blog.html', head('مقالات عن النقل والتغليف', 'مقالات عملية عن تجهيز النقل واختيار الكراتين وتغليف الأغراض الهشة ونقل الأثاث.', 'blog.html', crumbs_ld([('الرئيسية', 'index.html'), ('المقالات', 'blog.html')]))
      + HEADER + '\n' + phero('المقالات', 'المقالات', 'نصائح عملية قبل النقل وأثناءه وبعده.')
      + '<section class="sec"><div class="wrap"><div class="grid">' + ''.join(card(a) for a in arts) + '</div></div></section>' + CTA + '\n' + FOOTER)
# ---- service pages
SERVICES = {'moving': 'خدمة نقل الأثاث', 'packing-boxes': 'كراتين تغليف للبيع', 'shipping': 'شحن لجميع المحافظات'}
for slug in SERVICES:
    d = js(f'data/{slug}.json'); fn = slug + '.html'
    extra = crumbs_ld([('الرئيسية', 'index.html'), (d['title'], fn)]) + (tpl(f'ld-{slug}.html') if os.path.exists(f'templates/ld-{slug}.html') else '')
    write(fn, head(d['seo_title'], d['description'], fn, extra) + HEADER + '\n' + phero(E(d['title']), d['title'], d.get('intro'))
          + f'<section class="sec"><div class="wrap narrow prose">{figs(d.get("images"))}{md(d.get("body"))}</div></section>' + CTA + '\n' + FOOTER)
# ---- areas
d = js('data/areas.json')
write('areas.html', head(d['seo_title'], d['description'], 'areas.html', crumbs_ld([('الرئيسية', 'index.html'), (d['title'], 'areas.html')])) + HEADER + '\n'
      + phero(E(d['title']), d['title'], d.get('intro'))
      + f'<section class="sec"><div class="wrap narrow"><p class="lead">{E(d.get("lead", ""))}</p><ul class="govs">' + ''.join(f'<li>{E(g["name"])}</li>' for g in d['governorates'] if g.get('name')) + '</ul></div></section>' + CTA + '\n' + FOOTER)
# ---- contact
d = js('data/contact.json')
cards = [(f'https://wa.me/{{{{wa_intl}}}}', 'واتساب لطلب عرض سعر', '{{wa_local}}', 'افتح المحادثة ←'),
         ('tel:+{{call_intl}}', 'اتصال هاتفي', '{{call_local}}', 'اتصل الآن ←'),
         ('https://wa.me/{{call_intl}}', 'واتساب الرقم الثاني', '{{call_local}}', 'افتح المحادثة ←')]
svgs = re.findall(r'<svg.*?</svg>', tpl('cta.html'), re.S)
cc = ''.join(f'<a class="card" href="{h}"><span class="ic">{svgs[0 if i != 1 else 1]}</span><h3>{t}</h3><p>{p}</p><span class="more">{m}</span></a>\n' for i, (h, t, p, m) in enumerate(cards))
write('contact.html', head(d['seo_title'], d['description'], 'contact.html', crumbs_ld([('الرئيسية', 'index.html'), ('تواصل', 'contact.html')])) + HEADER + '\n'
      + phero('تواصل', d['title'], d.get('intro'))
      + f'<section class="sec"><div class="wrap"><div class="grid">\n{cc}</div>\n<div class="narrow prose" style="margin-top:40px">{md(d.get("body"))}</div></div></section>' + FOOTER)
# ---- home
d = js('data/home.json')
steps = ('<section class="sec alt"><div class="wrap"><h2>كيف تتم العملية</h2><div class="steps">\n'
 '<div class="step"><b>1</b><h3>تواصل معنا</h3><p>راسلنا على واتساب بالمحافظة ونوع الخدمة.</p></div>\n'
 '<div class="step"><b>2</b><h3>نتفق على التفاصيل</h3><p>نحدد معك المطلوب والموعد والسعر قبل التنفيذ.</p></div>\n'
 '<div class="step"><b>3</b><h3>التنفيذ</h3><p>نقل الأثاث أو تجهيز الكراتين وشحنها لعنوانك.</p></div></div></div></section>\n')
orig_home = rd('templates/home-services.html')
gal = figs(d.get('gallery'))
gal_sec = (f'<section class="sec"><div class="wrap"><h2>صور توضيحية</h2><p class="lead">صور عامة توضّح الخدمات، وليست من أعمال الشركة.</p><div class="gal">{gal}</div></div></section>\n') if gal else ''
tests = [t for t in d.get('testimonials') or [] if t.get('text')]
if tests:
    rev = ('<section class="sec alt"><div class="wrap"><h2>آراء العملاء</h2><div class="grid">' + ''.join(
        f'<div class="card"><p>“{E(t["text"])}”</p><h3>{E(t.get("name", ""))}</h3></div>' for t in tests) + '</div></div></section>\n')
else:
    rev = f'<section class="sec alt"><div class="wrap narrow"><h2>آراء العملاء</h2><p>{E(d.get("reviews_empty_text", ""))}</p></div></section>\n'
faq = ''.join(f'<details><summary>{E(x["q"])}</summary><p>{E(x["a"])}</p></details>' for x in d.get('faq') or [])
faq_sec = f'<section class="sec alt"><div class="wrap narrow"><h2>أسئلة شائعة</h2>{faq}</div></section>\n' if faq else ''
latest = ('<section class="sec"><div class="wrap"><h2>من المقالات</h2><p class="lead">نصائح عملية قبل النقل وأثناءه.</p><div class="grid">' + ''.join(card(a) for a in arts[:3])
          + '</div><p style="margin-top:24px"><a class="btn ghost dark" href="blog.html">كل المقالات</a></p></div></section>\n')
hero = (f'<section class="hero"><div class="wrap heroin"><div class="ht">\n<span class="pill">{E(d["pill"])}</span>\n<h1>{E(d["title"])} <em>{E(d["title_em"])}</em></h1>\n<p>{E(d["intro"])}</p>\n'
        f'<div class="btns"><a class="btn fill" href="https://wa.me/{{{{wa_intl}}}}">{WA_SVG} اطلب عرض سعر</a><a class="btn ghost" href="tel:+{{{{call_intl}}}}">{svgs[1]} اتصل الآن</a></div></div>\n'
        + tpl('hero-visual.html') + '</section>\n')
write('index.html', head(d['seo_title'], d['description'], 'index.html') + HEADER + '\n' + hero + orig_home + steps + latest + gal_sec + rev + faq_sec + CTA + '\n' + FOOTER)
# ---- 404
wr('404.html', T(tpl('404.html')))
# ---- sitemap
today = datetime.date.today().isoformat()
urls = [('', today)] + [(p + '.html', today) for p in ['moving', 'packing-boxes', 'shipping', 'areas', 'contact', 'blog']] + [(a['slug'] + '.html', a['date']) for a in arts]
wr('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
   + ''.join(f'<url><loc>{BASE}{u}</loc><lastmod>{m}</lastmod></url>\n' for u, m in urls) + '</urlset>\n')
print('built', len(arts), 'articles')
