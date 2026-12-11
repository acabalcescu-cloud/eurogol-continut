"""Motorul AI al redacției pe Mac Studio, comun pentru Poveștile Științei, EuroGol și Fotbal Românesc.

Același fișier stă în mac/ în toate cele trei depozite. Fiecare rutină își alege motorul din
~/.config/redactie/motor.json (o singură configurație pentru toate site-urile):

  "local"  – IMPLICIT (decizia lui George, 11.12.2026): modelul din Ollama, pe Mac. Nu consumă din abonamentul Claude.
             Tot ce scrie rămâne CIORNĂ în WordPress, nimic pe Facebook/Instagram, până publică George
             (cu "publicare_directa_local": true, articolele se publică după regulile obișnuite ale rutinei).
  "claude" – abonamentul Claude. Doar când George decide explicit, pentru o rutină anume.
  "auto"   – Claude, iar la limita abonamentului trece pe modelul local. Nefolosit implicit.
  "oprit"  – rutina nu pornește AI-ul.

Fără fișier, toate rutinele sunt "local". Abonamentul nu se atinge niciodată fără o schimbare explicită în fișier.
Exemplu complet: mac/motor.exemplu.json.
Starea: `python3 mac/motor.py` arată motorul fiecărei rutine și dacă abonamentul e acum la limită.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

DIR = os.path.expanduser('~/.config/redactie')
CONFIG = os.path.join(DIR, 'motor.json')
LIMITA = os.path.join(DIR, 'limita-claude.txt')      # până când e abonamentul la limită (ISO), scris automat
JURNAL = os.path.join(DIR, 'motor.log')
IMPLICIT = {
    'implicit': 'local',
    'publicare_directa_local': False,
    'ollama': 'http://localhost:11434',
    'model_local': 'qwen3.5:27b-q4_K_M',
    'pauza_limita_ore': 3,
    'rutine': {},
}
# Mesajele lui `claude -p` când abonamentul nu mai permite rulări (limita de 5 ore sau cea săptămânală).
SEMNE_LIMITA = re.compile(
    r"usage limit|hit your (usage |weekly )?limit|limit reached|limit will reset|reached your .{0,20}limit|"
    r"out of (extra )?usage|credit balance is too low|rate[_ ]limit", re.I)
ORA_RESET = re.compile(r'resets?\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', re.I)

CIORNE_GENERIC = """

## MODEL LOCAL – TOTUL RĂMÂNE CIORNĂ (are prioritate față de tot ce scrie mai sus)
Rulezi pe un model AI local, care poate greși fapte și cifre. De aceea:
- Fiecare articol NOU se salvează cu "status": "draft" (ciornă), fără "programat". George îl citește și îl publică din WordPress.
- NU modifica articole deja publicate (nimic în „actualizate” din index.json); o corectură necesară o scrii în raport.
- NU apela endpointuri care postează pe Facebook/Instagram sau schimbă prima pagină (slider, fixat, hero, reposteaza).
- Căutarea web (WebSearch) nu există aici: caută cu Google News RSS
  (curl -sL "https://news.google.com/rss/search?q=<termeni>+when:1d&hl=ro&gl=RO&ceid=RO:ro") și deschide articolele cu
  python3 unelte/citeste.py <url> (sau curl -sL), dacă unealta există în depozit.
- Fiecare cifră, dată, scor și citat trebuie să apară exact așa într-o sursă pe care ai deschis-o în această rulare.
  Ce nu poți verifica, nu scrii. Nu scrie două articole despre același subiect (verifică index.json și ultimele 3 zile).
- În raportul final: lista ciornelor (titlu și id), ca George să știe ce are de citit.
"""

CAUTARE_LOCALA = """

## MODEL LOCAL – CĂUTAREA ȘI FAPTELE
- Căutarea web (WebSearch) nu există aici: caută cu Google News RSS
  (curl -sL "https://news.google.com/rss/search?q=<termeni>+when:1d&hl=ro&gl=RO&ceid=RO:ro") și deschide articolele cu
  python3 unelte/citeste.py <url> (sau curl -sL), dacă unealta există în depozit.
- Fiecare cifră, dată, scor și citat trebuie să apară exact așa într-o sursă pe care ai deschis-o în această rulare.
  Ce nu poți verifica, nu scrii. Nu scrie două articole despre același subiect (verifică index.json și ultimele 3 zile).
"""


def _jurnal(text):
    try:
        os.makedirs(DIR, exist_ok=True)
        with open(JURNAL, 'a', encoding='utf-8') as f:
            f.write(f'{dt.datetime.now():%Y-%m-%d %H:%M} {text}\n')
    except OSError:
        pass


def config():
    cfg = json.loads(json.dumps(IMPLICIT))
    try:
        with open(CONFIG, encoding='utf-8') as f:
            cfg.update({k: v for k, v in json.load(f).items() if not k.startswith('_')})
    except (OSError, ValueError):
        pass
    return cfg


def motor(rutina, cfg=None):
    """'claude', 'local', 'auto' sau 'oprit' pentru rutina dată (ex. 'ps.trio', 'eg.stiri', 'fr.liga2')."""
    cfg = cfg or config()
    m = cfg.get('rutine', {}).get(rutina) or cfg.get('rutine', {}).get(rutina.split('.')[0] + '.*') or cfg.get('implicit', 'auto')
    return m if m in ('claude', 'local', 'auto', 'oprit') else 'local'


def limita_pana_la():
    try:
        with open(LIMITA, encoding='utf-8') as f:
            t = dt.datetime.fromisoformat(f.read().strip())
        return t if t > dt.datetime.now() else None
    except (OSError, ValueError):
        return None


def e_limita(text):
    return bool(SEMNE_LIMITA.search(text or ''))


def noteaza_limita(text, cfg):
    """Ține minte până când e abonamentul la limită: ora de resetare din mesaj sau, altfel, câteva ore."""
    acum = dt.datetime.now()
    pana = acum + dt.timedelta(hours=float(cfg.get('pauza_limita_ore', 3)))
    m = ORA_RESET.search(text or '')
    if m:
        ora, minut, ampm = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or '').lower()
        if ampm == 'pm' and ora < 12:
            ora += 12
        if ampm == 'am' and ora == 12:
            ora = 0
        if ora < 24:
            t = acum.replace(hour=ora, minute=minut, second=0, microsecond=0)
            if t <= acum:
                t += dt.timedelta(days=1)
            pana = t + dt.timedelta(minutes=5)
    os.makedirs(DIR, exist_ok=True)
    with open(LIMITA, 'w', encoding='utf-8') as f:
        f.write(pana.isoformat(timespec='minutes'))
    _jurnal(f'Abonamentul Claude e la limită până la {pana:%d.%m %H:%M}; rutinele „auto” trec pe modelul local.')
    return pana


def _cu_caffeinate(comanda):
    # Mac-ul nu adoarme cât lucrează agentul.
    if sys.platform == 'darwin' and os.path.exists('/usr/bin/caffeinate') and comanda[:1] != ['/usr/bin/caffeinate']:
        return ['/usr/bin/caffeinate', '-i'] + list(comanda)
    return list(comanda)


def _env_baza():
    env = dict(os.environ)
    # În `claude -p`, sub-agenții porniți în fundal mor când agentul principal își încheie răspunsul.
    env['CLAUDE_CODE_DISABLE_BACKGROUND_TASKS'] = '1'
    return env


_AJUTOR = None


def _optiuni_claude():
    """Opțiunile pe care le cunoaște `claude` instalat pe Mac (versiunile vechi nu le au pe toate)."""
    global _AJUTOR
    if _AJUTOR is None:
        try:
            _AJUTOR = subprocess.run(['claude', '--help'], capture_output=True, text=True, timeout=30).stdout or ''
        except (OSError, subprocess.SubprocessError):
            _AJUTOR = ''
    return _AJUTOR


def _optiuni_suple(comanda):
    """Pentru modelul local: doar uneltele rutinei, fără servere MCP, skill-uri și comenzi.
    Instrucțiunile trimise modelului scad mult, deci fiecare pas al agentului e mult mai rapid."""
    ajutor, extra = _optiuni_claude(), []
    if '--tools' in ajutor and '--tools' not in comanda and '--allowedTools' in comanda:
        nume, i = [], comanda.index('--allowedTools') + 1
        while i < len(comanda) and not comanda[i].startswith('--'):
            for t in comanda[i].replace(',', ' ').split():
                t = t.split('(')[0].strip()
                if t and t != 'WebSearch' and t not in nume:
                    nume.append(t)
            i += 1
        if nume:
            extra += ['--tools', ','.join(nume)]
    if '--strict-mcp-config' in ajutor and '--strict-mcp-config' not in comanda:
        extra.append('--strict-mcp-config')
    if '--disable-slash-commands' in ajutor and '--disable-slash-commands' not in comanda:
        extra.append('--disable-slash-commands')
    return extra


def pregateste_local(comanda, model, server, ciorne):
    """Aceeași comandă `claude -p ...`, dar cu modelul din Ollama (Claude Code vorbește cu Ollama direct)."""
    comanda = list(comanda)
    if '-p' in comanda and ciorne:
        i = comanda.index('-p') + 1
        if i < len(comanda) and 'MODEL LOCAL – TOTUL RĂMÂNE CIORNĂ' not in comanda[i]:
            comanda[i] = comanda[i] + ciorne
    comanda = [c for c in comanda if c != 'WebSearch']  # serviciu Anthropic, nu există local
    if '--model' not in comanda:
        comanda += ['--model', model]
    comanda += _optiuni_suple(comanda)
    env = _env_baza()
    env['ANTHROPIC_BASE_URL'] = server.rstrip('/')
    env['ANTHROPIC_AUTH_TOKEN'] = 'ollama'
    env['ANTHROPIC_API_KEY'] = ''
    for k in ('ANTHROPIC_MODEL', 'ANTHROPIC_DEFAULT_OPUS_MODEL', 'ANTHROPIC_DEFAULT_SONNET_MODEL',
              'ANTHROPIC_DEFAULT_HAIKU_MODEL', 'ANTHROPIC_SMALL_FAST_MODEL', 'CLAUDE_CODE_SUBAGENT_MODEL'):
        env[k] = model
    env['CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC'] = '1'
    return _cu_caffeinate(comanda), env


def _executa(comanda, env, cwd, timeout):
    try:
        r = subprocess.run(comanda, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return (r.stdout or r.stderr or '').strip()
    except subprocess.TimeoutExpired:
        return f'Timp depășit ({timeout // 60} minute), rularea a fost oprită.'
    except OSError as e:
        return f'Eroare la pornire: {e}'


def ollama_merge(server):
    try:
        r = subprocess.run(['curl', '-s', '--max-time', '5', server.rstrip('/') + '/api/version'], capture_output=True, text=True)
        return r.returncode == 0 and 'version' in r.stdout
    except OSError:
        return False


def ruleaza(comanda, rutina, cwd, timeout=3600, ciorne=CIORNE_GENERIC, model_fortat=''):
    """Rulează comanda `claude -p ...` cu motorul rutinei. Întoarce (raport, motor_folosit).
    model_fortat: rulează pe modelul local dat, indiferent de configurație (ex. comutarea veche .stare-mac/model-local.txt)."""
    cfg = config()
    m = 'local' if model_fortat else motor(rutina, cfg)
    model = model_fortat or cfg.get('model_local') or IMPLICIT['model_local']
    server = cfg.get('ollama') or IMPLICIT['ollama']
    if m == 'oprit':
        _jurnal(f'{rutina}: motor oprit din configurație.')
        return 'Nimic nou (motor oprit din ~/.config/redactie/motor.json)', 'oprit'
    if m == 'auto' and limita_pana_la():
        m = 'local'
    if m in ('claude', 'auto'):
        raport = _executa(_cu_caffeinate(comanda), _env_baza(), cwd, timeout)
        prima = raport.splitlines()[0] if raport else ''
        if not e_limita(prima if len(raport) > 400 else raport):
            return raport, 'claude'
        pana = noteaza_limita(raport, cfg)
        if m == 'claude':
            return raport, 'claude'
        _jurnal(f'{rutina}: limita abonamentului, refac rularea cu modelul local {model}.')
    if not ollama_merge(server):
        _jurnal(f'{rutina}: Ollama nu răspunde la {server}; rularea locală nu a pornit.')
        return f'Eroare: modelul local nu răspunde ({server}). Pornește Ollama.', 'local'
    if cfg.get('publicare_directa_local'):
        ciorne = CAUTARE_LOCALA
    comanda_l, env = pregateste_local(comanda, model, server, ciorne)
    _jurnal(f'{rutina}: rulez cu modelul local {model}.')
    return _executa(comanda_l, env, cwd, timeout), 'local'


if __name__ == '__main__':
    cfg = config()
    print('Configurația:', CONFIG if os.path.exists(CONFIG) else '(lipsește, toate rutinele sunt "local")')
    print('Model local:', cfg['model_local'], 'la', cfg['ollama'], '–', 'răspunde' if ollama_merge(cfg['ollama']) else 'NU RĂSPUNDE')
    pana = limita_pana_la()
    print('Abonamentul Claude:', f'la limită până la {pana:%d.%m %H:%M}' if pana else 'disponibil')
    print('Implicit:', cfg['implicit'], '| articolele modelului local:',
          'publicate direct' if cfg.get('publicare_directa_local') else 'ciorne în WordPress')
    for r, v in sorted(cfg.get('rutine', {}).items()):
        print(f'  {r:<16} {v}')
