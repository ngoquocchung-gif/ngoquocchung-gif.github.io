#!/usr/bin/env python3
"""Dựng trang web từ thư mục apps/ và lang/ ra thư mục dist/. Chạy: python3 build.py"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'dist'
APPS = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'apps'
E = html.escape
DOCS = ('privacy', 'terms')
SERVICES = {
    'admob': ('Google AdMob', 'https://policies.google.com/technologies/ads', 'admob_link', 'admob_data', 'admob_use'),
    'analytics': ('Google Firebase Analytics, Crashlytics', 'https://firebase.google.com/support/privacy', 'link_privacy', '@analytics_data', 'analytics_use'),
    'config': ('Google Firebase Remote Config', 'https://firebase.google.com/support/privacy', 'link_privacy', 'config_data', 'config_use'),
    'crash': ('Google Firebase Crashlytics', 'https://firebase.google.com/support/privacy', 'link_privacy', '@crash_data', '@crash_use'),
    'billing': ('Google Play Billing', 'https://policies.google.com/privacy', 'link_privacy', 'billing_data', 'billing_use'),
}
MONTHS = 'January February March April May June July August September October November December'.split()

problems = []
site = json.loads((ROOT / 'site.json').read_text('utf-8'))
LANGS = [l['code'] for l in site['languages']]
TAG = {l['code']: l['tag'] for l in site['languages']}
NAME = {l['code']: l['name'] for l in site['languages']}
DEF = site['default']
T = {c: json.loads((ROOT / 'lang' / f'{c}.json').read_text('utf-8')) for c in LANGS}
for c in LANGS:
    for part in ('ui', 'blocks'):
        miss = set(T[DEF][part]) - set(T[c][part])
        if miss:
            problems.append(f'lang/{c}.json thiếu: {", ".join(sorted(miss))}')
urls = []


def date(iso, c):
    y, m, d = iso.split('-')
    txt = f'{int(d)} {MONTHS[int(m) - 1]} {y}' if c == 'en' else f'{d}/{m}/{y}' if c == 'vi' else iso
    return f'<time datetime="{iso}">{txt}</time>'


def put(path, text):
    f = DIST / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding='utf-8')


def lang_menu(c, langs, href):
    items = ''.join(f'<li><a href="{href(x)}" lang="{TAG[x]}" hreflang="{TAG[x]}" data-lang="{x}"{" aria-current=true" if x == c else ""}>{NAME[x]}</a></li>' for x in langs)
    return f'<details class="lang"><summary><span class="vh">{E(T[c]["ui"]["language"])}: </span>{NAME[c]}</summary><ul>{items}</ul></details>'


def page(path, c, title, desc, body, menu='', auto=None, canonical=None, icon='/assets/site.svg', cls='', robots=True):
    ui = T[c]['ui']
    pick = ''
    if auto:
        pick = f'<script src="/assets/pick.js" data-base="{auto[0]}" data-langs="{" ".join(auto[1])}" data-default="{DEF}"></script>\n'
    canon = f'<link rel="canonical" href="{site["url"]}{canonical}">\n' if canonical else ''
    rtl = ' dir="rtl"' if c == 'ar' else ''
    put(path, f'''<!DOCTYPE html>
<html lang="{TAG[c]}"{rtl}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{pick}<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{'' if robots else '<meta name="robots" content="noindex">' + chr(10)}{canon}<link rel="icon" href="{icon}">
<link rel="stylesheet" href="/assets/style.css">
<script src="/assets/site.js" defer></script>
</head>
<body class="{cls}">
<header class="top"><a class="home" href="/{c}/">{E(site["name"])}</a>{menu}</header>
<main>
{body}
</main>
<footer><p>{E(ui["dev"])}: {E(site["name"])}</p><p>{E(ui["contact"])}: <a href="mailto:{site["email"]}">{site["email"]}</a></p></footer>
</body>
</html>
''')


def load_apps():
    out = []
    for d in sorted(APPS.iterdir()):
        if not d.is_dir() or d.name[0] in '._':
            continue
        s = d.name
        try:
            a = json.loads((d / 'app.json').read_text('utf-8'))
        except (OSError, ValueError) as e:
            problems.append(f'apps/{s}/app.json: {e}')
            continue
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', s) or s in LANGS or s in ('assets', 'home'):
            problems.append(f'apps/{s}: tên thư mục chỉ gồm a-z, 0-9, dấu gạch ngang và không trùng mã ngôn ngữ')
            continue
        for k in ('name', 'package', 'category', 'updated', 'effective'):
            if not a.get(k):
                problems.append(f'apps/{s}/app.json thiếu "{k}"')
        if a.get('category') not in site['categories']:
            problems.append(f'apps/{s}: danh mục "{a.get("category")}" không có trong site.json')
        a['slug'], a['dir'] = s, d
        a['listing'] = {}
        for c in LANGS:
            f = d / 'listing' / f'{c}.txt'
            if f.exists():
                t, tag, body = (f.read_text('utf-8').strip().split('\n\n', 2) + ['', ''])[:3]
                a['listing'][c] = (t.strip(), tag.strip(), body.strip())
        a['langs'] = [c for c in LANGS if c in a['listing']]
        if DEF not in a['langs']:
            problems.append(f'apps/{s}: bắt buộc có listing/{DEF}.txt')
            continue
        if not (d / 'icon.webp').exists():
            problems.append(f'apps/{s}: thiếu icon.webp')
        a['texts'] = {c: json.loads(f.read_text('utf-8')) for c in a['langs'] if (f := d / 'texts' / f'{c}.json').exists()}
        a['doc'] = {k: {} for k in DOCS}
        for k in DOCS:
            for c in a['langs']:
                f = d / k / f'{c}.html'
                if f.exists():
                    a['doc'][k][c] = f.read_text('utf-8').replace('{email}', site['email'])
                elif a.get(k):
                    a['doc'][k][c] = compose(a, k, c)
                else:
                    problems.append(f'apps/{s}: thiếu {k} cho ngôn ngữ "{c}"')
        out.append(a)
    return sorted(out, key=lambda x: x['name'].lower())


def compose(a, kind, c):
    own, sh, ui = a['texts'].get(c, {}), T[c]['blocks'], T[c]['ui']

    def g(key):
        src = own if key[0] == '@' else sh
        s = src.get(key.lstrip('@'))
        if s is None:
            problems.append(f'apps/{a["slug"]}: ngôn ngữ "{c}" thiếu đoạn "{key}"')
            return ''
        mail = f'<a href="mailto:{site["email"]}">{site["email"]}</a>'
        link = f'<a href="/{a["slug"]}/privacy/{c}/">{E(ui["privacy"])}</a>'
        for k, v in {'n': E(a['name']), 'm': mail, 'l': link, 'a': own.get('menu_ads', ''), 't': own.get('menu_profile', ''), 'c': own.get('menu_clear', ''), 'r': own.get('menu_restore', '')}.items():
            s = s.replace('{' + k + '}', v)
        return s

    o, n = [], 0
    for sec in a[kind]:
        if 'summary' in sec:
            lead = '' if sec.get('plain') else f'<b>{sh["summary"]}</b> '
            o.append(f'<div class="sum">{lead}{g(sec["summary"])}</div>')
            continue
        n += 1
        o.append(f'<h2>{n}. {g(sec["h"])}</h2>')
        if 'list' in sec:
            o.append('<ul>' + ''.join(f'<li>{g(k)}</li>' for k in sec['list']) + '</ul>')
        if 'table' in sec:
            rows = ''
            for k in sec['table']:
                own_s = (a.get('services') or {}).get(k)
                if own_s:
                    cell, dd, uu = E(own_s['name']), f'@{k}_data', f'@{k}_use'
                    if own_s.get('link'):
                        cell += f'<br><a href="{own_s["link"]}">{sh["link_privacy"]}</a>'
                elif k in SERVICES:
                    nm, ln, lt, dd, uu = SERVICES[k]
                    cell = f'{nm}<br><a href="{ln}">{sh[lt]}</a>'
                else:
                    problems.append(f'apps/{a["slug"]}: không biết dịch vụ "{k}"')
                    continue
                rows += f'<tr><td>{cell}</td><td>{g(dd)}</td><td>{g(uu)}</td></tr>'
            o.append(f'<table><tr><th>{sh["th_service"]}</th><th>{sh["th_data"]}</th><th>{sh["th_purpose"]}</th></tr>{rows}</table>')
        o += [f'<p>{g(k)}</p>' for k in sec.get('text', [])]
    return '\n'.join(o)


def tables(s):
    m = re.search(r'<tr><th>(.*?)</th><th>(.*?)</th><th>(.*?)</th></tr>', s, re.S)
    if not m:
        return s
    h = m.groups()
    s = s.replace(m[0], '<thead><tr>' + ''.join(f'<th scope="col">{x}</th>' for x in h) + '</tr></thead><tbody>', 1).replace('</table>', '</tbody></table>')
    return re.sub(r'<tr><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td></tr>', lambda k: f'<tr><th scope="row">{k[1]}</th><td data-h="{E(h[1])}">{k[2]}</td><td data-h="{E(h[2])}">{k[3]}</td></tr>', s, flags=re.S)


def listing(text):
    L = [x.strip() for x in text.split('\n')]
    o, ul = [], []

    def flush():
        if ul:
            o.append('<ul>' + ''.join(f'<li>{E(x)}</li>' for x in ul) + '</ul>')
            ul.clear()
    for i, x in enumerate(L):
        if x.startswith('•'):
            ul.append(x[1:].strip())
            continue
        flush()
        if not x:
            continue
        nxt = next((y for y in L[i + 1:] if y), '')
        if nxt.startswith('•') and len(x) < 90:
            o.append(f'<h2>{E(re.sub(r"^[^\w«“(]+", "", x))}</h2>')
        else:
            o.append(f'<p>{E(x)}</p>')
    flush()
    return '\n'.join(o)


def facts(a, c, doc=None):
    ui = T[c]['ui']
    nm = E(a['listing'][c][0] if doc is None else a['name'])
    if a.get('formerly'):
        nm += f' ({E(ui["formerly"].replace("{x}", a["formerly"]))})'
    rows = [(ui['app'], nm), (ui['appid'], E(a['package'])), (ui['dev'], E(site['name'])), (ui['contact'], f'<a href="mailto:{site["email"]}">{site["email"]}</a>')]
    if doc:
        rows.append((ui['updated'], date(a['updated'], c)) if doc == 'privacy' else (ui['effective'], date(a['effective'], c)))
    return '<dl class="facts">' + ''.join(f'<dt>{E(x)}</dt><dd>{y}</dd>' for x, y in rows) + '</dl>'


def build_app(a):
    s, langs = a['slug'], a['langs']
    icon = f'/{s}/icon.webp'
    (DIST / s).mkdir(parents=True, exist_ok=True)
    shutil.copy(a['dir'] / 'icon.webp', DIST / s / 'icon.webp')
    if (a['dir'] / 'shots').exists():
        shutil.copytree(a['dir'] / 'shots', DIST / s / 'shots', dirs_exist_ok=True)
    style = f'--app:{a.get("color") or "#17203f"};--appink:{a.get("ink") or "#fff"}'
    for c in langs:
        ui = T[c]['ui']
        t, tag, body = a['listing'][c]
        shots = sorted((a['dir'] / 'shots').glob(f'{c}-*.webp')) if (a['dir'] / 'shots').exists() else []
        strip = f'<div class="shots" tabindex="0" role="group" aria-label="{E(a["name"])}">' + ''.join(f'<img src="/{s}/shots/{f.name}" alt="" loading="lazy">' for f in shots) + '</div>' if shots else ''
        store = f'<a class="btn main" href="{E(a["store"])}">{E(ui["store"])}</a>' if a.get('store') else ''
        b = f'''<div class="hero" style="{style}"><div class="in"><img class="ic" src="{icon}" width="96" height="96" alt=""><div><h1>{E(t)}</h1><p>{E(tag)}</p></div></div></div>
<div class="cols"><div class="text">{strip}{listing(body)}</div>
<aside>{store}<a class="btn" href="/{s}/privacy/{c}/">{E(ui["privacy"])}</a><a class="btn" href="/{s}/terms/{c}/">{E(ui["terms"])}</a></aside>{facts(a, c)}</div>'''
        menu = lang_menu(c, langs, lambda x: f'/{s}/{x}/')
        page(f'{s}/{c}/index.html', c, t, tag, b, menu, canonical=f'/{s}/{c}/', icon=icon)
        urls.append((f'/{s}/{c}/', a['updated']))
        if c == DEF:
            page(f'{s}/index.html', c, t, tag, b, menu, auto=(f'/{s}/', langs), canonical=f'/{s}/{c}/', icon=icon)
        for k in DOCS:
            other = DOCS[1 - DOCS.index(k)]
            title = f'{a["name"]}: {ui[k]}'
            b = f'''<div class="bar" style="{style}"><a href="/{s}/{c}/"><img src="{icon}" width="48" height="48" alt="">{E(a["name"])}</a></div>
<article class="doc"><h1>{E(ui[k])}</h1>{facts(a, c, k)}
{tables(a["doc"][k].get(c, ""))}
<p class="next"><a href="/{s}/{other}/{c}/">{E(ui[other])}: {E(a["name"])}</a></p></article>'''
            left = re.findall(r'\{[a-z]+\}', b)
            if left:
                problems.append(f'apps/{s}/{k}/{c}: còn ký hiệu chưa thay {left[0]}')
            menu = lang_menu(c, langs, lambda x, k=k: f'/{s}/{k}/{x}/')
            page(f'{s}/{k}/{c}/index.html', c, title, title, b, menu, canonical=f'/{s}/{k}/{c}/', icon=icon)
            urls.append((f'/{s}/{k}/{c}/', a['updated']))
            if c == DEF:
                page(f'{s}/{k}/index.html', c, title, title, b, menu, auto=(f'/{s}/{k}/', langs), canonical=f'/{s}/{k}/{c}/', icon=icon)


def row(a, c):
    x = c if c in a['langs'] else DEF
    t, tag, _ = a['listing'][x]
    ui, s = T[c]['ui'], a['slug']
    lg = f' lang="{TAG[x]}"' if x != c else ''
    return f'<li><img src="/{s}/icon.webp" width="56" height="56" alt="" loading="lazy"><div><a class="nm" href="/{s}/{x}/"{lg}>{E(t)}</a><p{lg}>{E(tag)}</p><p class="ln"><a href="/{s}/privacy/{x}/">{E(ui["privacy"])}</a><a href="/{s}/terms/{x}/">{E(ui["terms"])}</a></p></div></li>'


def build_home(apps):
    used = [k for k in site['categories'] if any(a['category'] == k for a in apps)]
    n = site['per_page']
    for c in LANGS:
        ui = T[c]['ui']
        idx = []
        for a in apps:
            x = c if c in a['langs'] else DEF
            t, tag, body = a['listing'][x]
            idx.append([a['slug'], x, t, tag, a.get('formerly', ''), a['package'], ui[a['category']], body.split('\n')[0][:90]])
        put(f'assets/search/{c}.json', json.dumps(idx, ensure_ascii=False, separators=(',', ':')))
        for cat in [None] + used:
            sel = [a for a in apps if cat in (None, a['category'])]
            pages = max(1, -(-len(sel) // n))
            root = f'/{c}/' if cat is None else f'/{c}/{cat}/'
            for p in range(1, pages + 1):
                href = lambda q: root if q == 1 else f'{root}{q}/'
                chips = f'<a href="/{c}/"{" aria-current=page" if cat is None else ""}>{E(ui["all"])} <span>{len(apps)}</span></a>' + ''.join(f'<a href="/{c}/{k}/"{" aria-current=page" if cat == k else ""}>{E(ui[k])} <span>{sum(a["category"] == k for a in apps)}</span></a>' for k in used)
                nav = ''
                if pages > 1:
                    near = sorted({1, pages} | {q for q in range(p - 2, p + 3) if 1 <= q <= pages})
                    nums, last = '', 0
                    for q in near:
                        nums += ('<span>…</span>' if q - last > 1 else '') + f'<a href="{href(q)}"{" aria-current=page" if q == p else ""}>{q}</a>'
                        last = q
                    prev = f'<a rel="prev" href="{href(p - 1)}">{E(ui["prev"])}</a>' if p > 1 else ''
                    nxt = f'<a rel="next" href="{href(p + 1)}">{E(ui["next"])}</a>' if p < pages else ''
                    nav = f'<nav class="pages">{prev}{nums}{nxt}</nav>'
                b = f'''<div class="find"><div class="in"><h1>{E(ui["site"])}</h1>
<input id="q" type="search" autocomplete="off" placeholder="{E(ui["search"])}" aria-label="{E(ui["search"])}" data-src="/assets/search/{c}.json" data-p="{E(ui["privacy"])}" data-t="{E(ui["terms"])}"></div></div>
<div class="list"><nav class="chips">{chips}</nav>
<ul class="apps" id="apps">{"".join(row(a, c) for a in sel[(p - 1) * n:p * n])}</ul>
<p id="none" role="status" hidden>{E(ui["none"])}</p>{nav}</div>'''
                sub = '' if cat is None else cat + '/'
                menu = lang_menu(c, LANGS, lambda x: f'/{x}/{sub}')
                title = ui['site'] if cat is None else f'{ui[cat]}: {ui["site"]}'
                path = href(p)
                page(path.lstrip('/') + 'index.html', c, title, title, b, menu, canonical=path)
                urls.append((path, max((a['updated'] for a in apps), default='2026-01-01')))
                if c == DEF and cat is None and p == 1:
                    page('index.html', c, title, title, b, menu, auto=('/', LANGS), canonical=path)


def build_legacy(apps):
    old = [a for a in apps if a.get('legacy_anchors')]
    amap = json.dumps({x: a['slug'] for a in old for x in a['legacy_anchors']})
    for fn, k in (('privacy-policy.html', 'privacy'), ('terms-of-use.html', 'terms')):
        ui = T[DEF]['ui']
        cards = ''.join(f'<li><img src="/{a["slug"]}/icon.webp" width="56" height="56" alt=""><div><a class="nm" href="/{a["slug"]}/{k}/">{E(a["listing"][DEF][0])}</a><p class="ln">' + ''.join(f'<a href="/{a["slug"]}/{k}/{c}/" lang="{TAG[c]}">{NAME[c]}</a>' for c in a['langs']) + '</p></div></li>' for a in old)
        docs = ''.join(f'<article class="doc" id="{a["slug"]}"><h2 class="big">{E(ui[k])}: {E(a["listing"][DEF][0])}</h2>{facts(a, DEF, k)}{tables(a["doc"][k][DEF])}</article>' for a in old)
        b = f'''<script>(function(){{var m={amap},s=m[location.hash.slice(1)];if(s)location.replace('/'+s+'/{k}/')}})()</script>
<div class="find"><div class="in"><h1>{E(ui[k])}</h1><p>{E(ui["choose"])}<br><span lang="vi">{E(T["vi"]["ui"]["choose"]) if "vi" in T else ""}</span></p></div></div>
<div class="list"><ul class="apps">{cards}</ul></div>{docs}'''
        page(fn, DEF, f'{ui[k]}: ' + ', '.join(a['name'] for a in old), ui[k], b)


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / 'static', DIST)
    apps = load_apps()
    for a in apps:
        build_app(a)
    build_home(apps)
    build_legacy(apps)
    ui = T[DEF]['ui']
    nf = ''.join(f'<div class="nf" lang="{TAG[c]}" data-nf="{c}"{"" if c == DEF else " hidden"}><h1>{E(T[c]["ui"]["nf_title"])}</h1><p>{E(T[c]["ui"]["nf_text"])}</p><a class="btn main" href="/{c}/">{E(T[c]["ui"]["search"])}</a></div>' for c in LANGS)
    page('404.html', DEF, ui['nf_title'], ui['nf_title'], f'<div class="find"><div class="in">{nf}</div></div>', robots=False)
    for old, new in site.get('redirects', {}).items():
        put(old, f'<!DOCTYPE html>\n<html lang="{DEF}">\n<head>\n<meta charset="utf-8">\n<title>{E(site["name"])}</title>\n<link rel="canonical" href="{site["url"]}{new}">\n<meta http-equiv="refresh" content="0; url={new}">\n</head>\n<body><a href="{new}">{new}</a></body>\n</html>\n')
    chunk, maps = 40000, []
    for i in range(0, len(urls), chunk):
        fn = f'sitemap-{i // chunk + 1}.xml'
        maps.append(fn)
        put(fn, '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{site["url"]}{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in urls[i:i + chunk]) + '</urlset>\n')
    put('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<sitemap><loc>{site["url"]}/{m}</loc></sitemap>\n' for m in maps) + '</sitemapindex>\n')
    put('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {site["url"]}/sitemap.xml\n')
    files = [f for f in DIST.rglob('*') if f.is_file()]
    mb = sum(f.stat().st_size for f in files) / 1e6
    if mb > 900:
        problems.append(f'Trang web nặng {mb:.0f} MB, gần giới hạn 1.000 MB của GitHub Pages. Hãy giảm ảnh chụp màn hình.')
    if problems:
        print('KHÔNG đăng được, cần sửa:')
        for x in dict.fromkeys(problems):
            print(' -', x)
        sys.exit(1)
    print(f'Xong: {len(apps)} app, {len(files)} file, {mb:.1f} MB')


main()
