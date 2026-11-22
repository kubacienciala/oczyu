#!/usr/bin/env python3
"""Generuje poradniki SEO (strony poza menu) z narzedzia/poradniki.txt.

Każdy artykuł trafia do <adres>/index.html, więc działa pod https://oczyu.pl/<adres>/.
Strony nie są linkowane w menu – tylko w sitemap.xml i wzajemnie („Przeczytaj też”).
Uruchom: python3 narzedzia/poradniki.py
"""
import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://oczyu.pl'
TODAY = datetime.date.today().isoformat()
APP_STORE = 'https://apps.apple.com/app/apple-store/id6826382880?pt=127340820&mt=8&ct='

TRANS = str.maketrans('ąćęłńóśźżĄĆĘŁŃÓŚŹŻ', 'acelnoszzACELNOSZZ')

# Karty pracy (karty/karta-pracy-<id>.pdf) – opisy jak na stronie /karty-pracy.
KARTY = {
    'o-czy-u': ('Ó czy u?', 'Ó wymienne, -ów, u na początku i w -uje. Słowa: stół, góra, mucha, król, ulica…'),
    'rz-czy-z': ('Rz czy ż?', 'Rz wymienne, rz po p b t d k g, -arz i -erz. Słowa: morze, żaba, drzewo, nóżka, lekarz…'),
    'h-czy-ch': ('H czy ch?', 'Ch na końcu, ch wymienne na sz, h na ż. Słowa: herbata, dach, chomik, mucha, hulajnoga…'),
    'wielka-czy-mala': ('Wielka czy mała litera?', 'Imiona, miasta, kraje, dni i miesiące. Słowa: Ola, Kraków, kot, Wisła, sobota…'),
    'o-czy-u-czesc-2': ('Ó czy u – część 2', 'Ó niewymienne, -ówka, -uszek i -uje. Słowa: róg, sól, dół, próba, główka…'),
    'rz-czy-z-czesc-2': ('Rz czy ż – część 2', 'Rz wymienne na r, -arz, ż wymienne na g i z. Słowa: brzeg, drzwi, górze, gorzki, jeziorze…'),
    'h-czy-ch-czesc-2': ('H czy ch – część 2', 'Ch na końcu i wymienne na sz, h do zapamiętania. Słowa: hałas, hasło, helikopter, hełm, hokej…'),
    'polak-czy-polski': ('Polak czy polski?', 'Kraje, miasta, mieszkańcy i języki. Słowa: Polak, polski, Francja, francuski, Anglik…'),
}


def e(s):
    return html.escape(s, quote=True)


def slugify(word):
    s = word.translate(TRANS).lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def word_pages():
    """Słowa, które mają własną stronę w słowniczku „Jak się pisze?”."""
    with open(os.path.join(ROOT, 'narzedzia', 'slowa.json'), encoding='utf-8') as f:
        words = json.load(f)['words']
    out = {}
    for w in words:
        slug = slugify(w['full'])
        if os.path.exists(os.path.join(ROOT, 'jak-sie-pisze', slug + '.html')):
            out[w['full'].lower()] = slug
    return out


WORDS = word_pages()


def link_word(word):
    slug = WORDS.get(word.lower())
    if slug:
        return f'<a href="../jak-sie-pisze/{slug}">{e(word)}</a>'
    return e(word)


def list_item(text):
    """Punkt listy; pojedyncze słowo (albo „stół – stoły”) dostaje link do słowniczka."""
    m = re.fullmatch(r'([\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+)(\s+–\s+.+?)?([;.]?)', text)
    if m:
        return link_word(m.group(1)) + e(m.group(2) or '') + e(m.group(3))
    return e(text)


def parse(path):
    arts, cur = [], None
    with open(path, encoding='utf-8') as f:
        for raw in f:
            line = raw.rstrip('\n')
            if line.startswith('#') and not line.startswith('##'):
                continue
            if line.startswith('=== '):
                cur = {'slug': line[4:].strip(), 'meta': {}, 'lines': []}
                arts.append(cur)
                continue
            if cur is None:
                continue
            m = re.match(r'^(title|description|h1|og|ct): (.*)$', line)
            if m and not cur['lines']:
                cur['meta'][m.group(1)] = m.group(2).strip()
                continue
            if line.strip():
                cur['lines'].append(line.strip())
    return arts


def pdf_block(ids):
    cards = []
    for k in ids:
        name, desc = KARTY[k]
        cards.append(f'''      <div class="pdf-card">
        <a href="../karty/{k}"><img src="../karty/karta-pracy-{k}.jpg" width="560" height="792" loading="lazy" alt="Podgląd: karta pracy {e(name)}"></a>
        <div>
          <p class="pdf-kicker">Karta pracy do druku · PDF</p>
          <h3><a href="../karty/{k}">{e(name)}</a></h3>
          <p>{e(desc)}</p>
          <a class="btn small" href="../karty/karta-pracy-{k}.pdf" download>Pobierz PDF</a>
        </div>
      </div>''')
    intro = ''
    if len(ids) > 1:
        intro = ('    <p class="pdf-intro">Gotowe do druku: każda karta ma 3 strony A4 – ćwiczenia, dyktando z rysunkiem '
                 'i odpowiedzi dla dorosłego. <a href="../karty-pracy">Wszystkie karty pracy</a></p>\n')
    cls = 'pdf-cards' + (' many' if len(ids) > 1 else '')
    return f'{intro}    <div class="{cls}">\n' + '\n'.join(cards) + '\n    </div>'


PLAY = 'https://play.google.com/store/apps/details?id=pl.oczyu.gra&utm_source='


def store_badges(ct):
    return (f'<div class="stores-badges">'
            f'<a href="{e(APP_STORE + ct)}"><img src="../assets/badges/app-store-pl.svg" alt="Pobierz w App Store" width="132" height="44"></a>'
            f'<a href="{e(PLAY + ct)}"><img src="../assets/badges/google-play-pl.webp" alt="Pobierz z Google Play" width="148" height="44"></a>'
            f'</div>')


def app_block(ct):
    return f'''    <aside class="app-cta">
      <img src="../assets/sowka.png" width="96" height="96" alt="" loading="lazy">
      <div>
        <h3>Pobierz aplikację „Ó czy U?”</h3>
        <p>Dziecko przeciąga słowa do koszyków „ó” i „u”, „rz” i „ż”, „h” i „ch”, lektor czyta każde słowo, a trudne słowa wracają w powtórkach. Ponad 170 słów na mapie krain, bez reklam i bez zbierania danych. Na iPhone’a, iPada i Androida.</p>
        {store_badges(ct)}
      </div>
    </aside>'''


def graj_block(ct):
    return f'''    <aside class="app-cta">
      <img src="../assets/sowka.png" width="96" height="96" alt="" loading="lazy">
      <div>
        <h3>Gra ortograficzna na telefon i tablet: „Ó czy U?”</h3>
        <p>Dziecko przeciąga słowa do właściwych koszyków, lektor czyta każde słowo, a po każdym błędzie Sówka mówi regułę. Bez reklam, bez zakładania konta i bez zbierania danych.</p>
        {store_badges(ct)}
      </div>
    </aside>'''


def render_body(a):
    out, faq, in_list, in_faq, q = [], [], False, False, None
    ct = a['meta'].get('ct', 'poradnik')

    def close_list():
        nonlocal in_list
        if in_list:
            out.append('    </ul>')
            in_list = False

    for line in a['lines']:
        if line.startswith('* '):
            if not in_list:
                out.append('    <ul>')
                in_list = True
            out.append(f'      <li>{list_item(line[2:])}</li>')
            continue
        close_list()
        if in_faq and q is not None:
            faq.append((q, line))
            out.append(f'    <h3>{e(q)}</h3>\n    <p>{e(line)}</p>')
            q = None
            continue
        if line.startswith('## '):
            title = line[3:]
            in_faq = title.startswith('Najczęściej zadawane pytania')
            out.append(f'    <h2>{e(title)}</h2>')
        elif line.startswith('### '):
            out.append(f'    <h3>{e(line[4:])}</h3>')
        elif line.startswith('?? '):
            q = line[3:]
        elif line.startswith('[pdf '):
            out.append(pdf_block(line[5:-1].split()))
        elif line == '[app]':
            out.append(app_block(ct))
        elif line == '[graj]':
            out.append(graj_block(ct))
        else:
            out.append(f'    <p>{e(line)}</p>')
    close_list()
    return '\n'.join(out), faq


def page(a, others):
    m = a['meta']
    url = f"{SITE}/{a['slug']}/"
    body, faq = render_body(a)
    ld = [{
        '@context': 'https://schema.org', '@type': 'Article', 'headline': m['h1'],
        'description': m['description'], 'inLanguage': 'pl-PL', 'mainEntityOfPage': url,
        'image': f"{SITE}/{m['og']}", 'dateModified': TODAY,
        'author': {'@type': 'Person', 'name': 'Jakub Cienciała'},
        'publisher': {'@type': 'Organization', 'name': 'Ó czy U?', 'logo': f'{SITE}/assets/icon-512.png'},
    }]
    if faq:
        ld.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': ans}} for q, ans in faq]})
    jsonld = ''.join(f'  <script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in ld)
    more = ''.join(f'\n        <li><a href="../{o["slug"]}/">{e(o["meta"]["h1"].split(" – ")[0])}</a></li>' for o in others)
    return f'''<!doctype html>
<html lang="pl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(m['title'])}</title>
  <meta name="description" content="{e(m['description'])}">
  <meta property="og:title" content="{e(m['title'])}">
  <meta property="og:description" content="{e(m['description'])}">
  <meta property="og:image" content="{SITE}/{m['og']}">
  <meta property="og:type" content="article">
  <meta name="apple-itunes-app" content="app-id=6826382880">
  <meta name="theme-color" content="#8fdcff">
  <link rel="canonical" href="{url}">
  <link rel="icon" href="../assets/favicon.png">
  <link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
  <link rel="stylesheet" href="../assets/styles.css">
  <script src="/assets/analytics.js" defer></script>
{jsonld}</head>
<body>
  <header class="top">
    <div class="wrap">
      <a class="brand" href="../"><img src="../assets/icon-512.png" alt="">Ó czy U?</a>
      <nav class="nav" aria-label="Menu">
        <a href="../jak-sie-pisze/">Jak się pisze?</a>
        <a href="../karty-pracy">Karty pracy</a>
        <a href="../wsparcie" class="hide-sm">Pomoc</a>
        <a href="../polityka-prywatnosci" class="hide-sm">Prywatność</a>
      </nav>
    </div>
  </header>

  <main class="doc article">
    <h1>{e(m['h1'])}</h1>
{body}

    <nav class="read-more" aria-label="Przeczytaj też">
      <h2>Przeczytaj też</h2>
      <ul>{more}
        <li><a href="../karty-pracy">Karty pracy z ortografii do druku</a></li>
        <li><a href="../jak-sie-pisze/">Słowniczek „Jak się pisze?”</a></li>
      </ul>
    </nav>
  </main>

  <footer>
    <div class="wrap">
      <span>© 2026 Ó czy U? · Jakub Cienciała</span>
      <nav aria-label="Stopka">
        <a href="../jak-sie-pisze/">Jak się pisze?</a>
        <a href="../karty-pracy">Karty pracy</a>
        <a href="../wsparcie">Pomoc i kontakt</a>
        <a href="../polityka-prywatnosci">Polityka prywatności</a>
      </nav>
    </div>
  </footer>
  <script src="../assets/sklep.js"></script>
</body>
</html>
'''


def update_sitemap(slugs):
    path = os.path.join(ROOT, 'sitemap.xml')
    with open(path, encoding='utf-8') as f:
        xml = f.read()
    for s in slugs:
        xml = re.sub(r'\s*<url><loc>' + re.escape(f'{SITE}/{s}/') + r'</loc>[^\n]*</url>', '', xml)
    add = ''.join(f'\n  <url><loc>{SITE}/{s}/</loc><lastmod>{TODAY}</lastmod></url>' for s in slugs)
    xml = xml.replace('\n</urlset>', add + '\n</urlset>')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(xml)


def main():
    arts = parse(os.path.join(ROOT, 'narzedzia', 'poradniki.txt'))
    for a in arts:
        d = os.path.join(ROOT, a['slug'])
        os.makedirs(d, exist_ok=True)
        others = [o for o in arts if o is not a]
        with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(page(a, others))
    update_sitemap([a['slug'] for a in arts])
    print(f'Poradniki: {len(arts)} stron')


if __name__ == '__main__':
    main()
