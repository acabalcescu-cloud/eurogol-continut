#!/usr/bin/env python3
"""Găsește rezumatul video OFICIAL al unui meci pe YouTube.

Folosire:
  python3 unelte/video.py "Echipa A" "Echipa B" [scor, ex. 2-1] [--data AAAA-LL-ZZ]

Caută pe YouTube, apoi verifică fiecare clip prin oEmbed: canalul trebuie să fie în lista
oficială de mai jos, iar titlul să conțină ambele echipe (și scorul, dacă e dat).
Afișează JSON: {"video": url, "video_sursa": canal, "titlu": ...} sau {} dacă nu găsește.

Regula redacției: doar clipuri oficiale (televiziuni cu drepturi, ligi, competiții, cluburi).
Fără fani, fără Shorts, fără reîncărcări. Coperta articolului rămâne cea generată de noi;
thumbnailul YouTube apare doar în playerul încorporat.
"""
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

# CBS Sports Golazo - Europe exclus (28.12.2026): clipuri blocate în România.
# CBS Sports Golazo (SUA) și beIN SPORTS USA sunt excluse (28.12.2026): clipuri blocate în România.
# NBC Sports e exclus (27.12.2026): clipurile nu sunt disponibile în România.
# Canalele LaLiga sunt excluse (21.12.2026): LaLiga blochează afișarea clipurilor pe eurogol.ro.
# Canale oficiale (numele exact întors de oEmbed „author_name”, comparat fără diacritice și majuscule).
OFICIALE = {
    # România
    'digi sport', 'digisport', 'digi sport romania', 'prima sport', 'primasport', 'orange sport',
    'liga profesionista de fotbal', 'lpf', 'frf', 'frf tv', 'echipa nationala de fotbal a romaniei',
    'fcsb', 'fc fcsb', 'cfr 1907 cluj', 'cfr cluj', 'universitatea craiova', 'fc universitatea craiova', 'fc rapid 1923',
    'rapid bucuresti', 'fc dinamo bucuresti', 'dinamo bucuresti', 'fc u craiova 1948', 'farul constanta', 'fc farul constanta',
    'u cluj', 'universitatea cluj', 'petrolul ploiesti', 'sepsi osk', 'fc botosani', 'uta arad', 'otelul galati',
    'antena sport', 'pro tv', 'protv',
    # Competiții și ligi
    'uefa', 'uefa champions league', 'uefa europa league', 'uefa conference league', 'fifa',
    'premier league', 'serie a', 'lega serie a', 'bundesliga', 'ligue 1',
    'ligue 1 mcdonalds', 'ligue 1 uber eats', 'conmebol', 'conmebol libertadores', 'conmebol sudamericana',
    # Federații naționale (Europa)
    'federation francaise de football', 'england', 'figc azzurri e azzurre', 'royal belgian football association',
    'turkiye futbol federasyonu', 'scotland national team', 'ofb', 'öfb', 'dfb-team', 'dfb', 'onsoranje', 'knvb', 'seleccion espanola de futbol (sefutbol)',
    'sefutbol', 'fpf', 'portugal', 'hns', 'hrvatski nogometni savez', 'faw', 'cymru football', 'fa of ireland', 'laczy nas pilka', 'laczy nas pilka tv', 'fudbalski savez srbije',
    'brasileirao', 'liga profesional de futbol', 'liga portugal', 'eredivisie', 'super lig', 'trendyol super lig',
    # Televiziuni cu drepturi
    'dazn', 'dazn football', 'dazn italia', 'dazn espana', 'sky sports', 'sky sport', 'bt sport', 'tnt sports',
    'espn', 'espn fc', 'beinsports', 'bein sports', 'canal+ sport', 'movistar plus+', 'sport tv',
    'eleven sports', 'ge tv', 'globo esporte', 'corinthians tv', 'bein sports turkiye', 'tnt sports brasil', 'santostv', 'flamengo tv', 'tv cruzeiro | cruzeiro esporte clube', 'tyc sports', 'espn brasil', 'cazetv',
}


# Canale verificate după adresă (numele „Superliga” e folosit și de canale străine sau neoficiale).
OFICIALE_URL = {
    '@superligaromaniei',   # Superliga România – canalul oficial al ligii (rezumate „… | REZUMAT”)
    '@digisportoficial', '@primasporttv', '@orangesportromania',
    # Competiții, federații și televiziuni (verificate după adresă, 17.12.2026)
    '@ligue1', '@theefl', '@rfefutbol',
    # Canalele oficiale ale cluburilor
    '@arsenal', '@realmadrid', '@liverpoolfc', '@acmilan', '@inter', '@juventus', '@fcbarcelona',
    '@atleticodemadrid', '@avfcofficial', '@leedsunited', '@sunderlandafc', '@brentfordfc', '@sevillafc',
    '@deportivoalaves1921', '@ogcnice', '@fcnantes',
}


def oficial(o):
    url = (o.get('author_url') or '').lower().rstrip('/')
    if url.rsplit('/', 1)[-1] in OFICIALE_URL:
        return True
    return plat(o.get('author_name', '')) in OFICIALE


def plat(s):
    s = unicodedata.normalize('NFKD', s or '')
    return re.sub(r'\s+', ' ', ''.join(c for c in s if not unicodedata.combining(c)).lower()).strip()


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'en'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


UNITATI = {'second': 1 / 86400, 'minute': 1 / 1440, 'hour': 1 / 24, 'day': 1, 'week': 7, 'month': 30, 'year': 365,
           's': 1 / 86400, 'min': 1 / 1440, 'h': 1 / 24, 'd': 1, 'w': 7, 'mo': 30, 'y': 365}


def vechime(text):
    """„11d ago” / „3 weeks ago” → zile (aproximativ); None dacă nu se poate citi."""
    m = re.match(r'(?:Streamed )?(\d+)\s*([a-z]+?)s?\b', (text or '').strip().lower())
    if not m:
        return None
    u = UNITATI.get(m.group(2)) or UNITATI.get(m.group(2).rstrip('s'))
    return int(m.group(1)) * u if u is not None else None


def cauta(q, n=12):
    """Lista [(id, vechime_în_zile sau None)] din căutarea YouTube."""
    html = get('https://www.youtube.com/results?search_query=' + urllib.parse.quote(q))
    rez, vazute = [], set()
    for m in re.finditer(r'"videoRenderer":\{"videoId":"([A-Za-z0-9_-]{11})"(.{0,6000}?)"publishedTimeText":\{"simpleText":"([^"]+)"', html):
        if m.group(1) not in vazute and '"videoRenderer"' not in m.group(2):
            vazute.add(m.group(1))
            rez.append((m.group(1), vechime(m.group(3))))
    for m in re.finditer(r'"videoId":"([A-Za-z0-9_-]{11})"', html):
        if m.group(1) not in vazute:
            vazute.add(m.group(1))
            rez.append((m.group(1), None))
    return rez[:n]


def oembed(vid):
    try:
        return json.loads(get('https://www.youtube.com/oembed?format=json&url=' +
                              urllib.parse.quote('https://www.youtube.com/watch?v=' + vid)))
    except Exception:
        return None


def cuvinte_echipa(nume):
    """Cuvintele distinctive ale unei echipe (fără FC, CS, AFC etc.)."""
    stop = {'fc', 'cs', 'afc', 'sc', 'cf', 'ac', 'as', 'sv', 'fk', 'sk', 'cfr', 'u', 'de', 'la', 'club', 'real', 'city', 'united'}
    w = [x for x in re.split(r'[^a-z0-9]+', plat(nume)) if len(x) > 2 and x not in stop]
    return w or [plat(nume)]


CUVINTE_REZUMAT = ('highlight', 'rezumat', 'resumen', 'melhores momentos', 'gols', 'goluri', 'golurile', 'goals', 'sintesi',
                   'all goals', 'extended', 'resume', 'tore', 'samenvatting', 'ozet', 'özet')


def potriveste(titlu, a, b, scor):
    t = plat(titlu)
    if '#shorts' in t or 'shorts' in t.split():
        return False
    if not any(plat(c) in t for c in CUVINTE_REZUMAT):  # doar rezumate, nu emisiuni de analiză sau reacții
        return False
    for e in (a, b):
        if not any(w in t for w in cuvinte_echipa(e)):
            return False
    if scor:
        x, y = re.split(r'[-:]', scor)
        if not re.search(rf'\b{x}\s*[-:]\s*{y}\b|\b{y}\s*[-:]\s*{x}\b', t):
            return False
    return True


def gaseste(a, b, scor=None, data=None):
    """Clipul trebuie să fie recent: publicat după meci (dacă se dă --data) sau în ultimele 21 de zile."""
    import datetime
    if data:
        zile_meci = (datetime.date.today() - datetime.date.fromisoformat(data)).days
        lim_min, lim_max = max(zile_meci - 15, -1), zile_meci + 2
    else:
        lim_min, lim_max = -1, 21
    cereri = [f'{a} {b} rezumat', f'{a} - {b} {scor or ""} highlights', f'{a} {b} goluri']
    vazute = set()
    for q in cereri:
        try:
            ids = cauta(q)
        except Exception:
            continue
        for vid, zile in ids:
            if vid in vazute:
                continue
            if zile is None or not (lim_min <= zile <= lim_max):
                continue
            vazute.add(vid)
            o = oembed(vid)
            if not o:
                continue
            canal = o.get('author_name', '')
            if not oficial(o):
                continue
            if potriveste(o.get('title', ''), a, b, scor):
                return {'video': 'https://www.youtube.com/watch?v=' + vid, 'video_sursa': canal, 'titlu': o.get('title', '')}
    return {}


if __name__ == '__main__':
    arg = [x for x in sys.argv[1:] if not x.startswith('--')]
    data = None
    if '--data' in sys.argv:
        data = sys.argv[sys.argv.index('--data') + 1]
        arg = [x for x in arg if x != data]
    if len(arg) < 2:
        sys.exit(__doc__)
    print(json.dumps(gaseste(arg[0], arg[1], arg[2] if len(arg) > 2 else None, data), ensure_ascii=False))
