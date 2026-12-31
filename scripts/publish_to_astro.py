#!/usr/bin/env python3
"""Frikiteam-docs -> frikiteam-astro/src/content/posts (sustituye a wordpress_sync.py).

El Markdown de docs es la fuente del contenido, salvo que la página tenga texto propio en `blog/` (ver blog/README.md); el .md del artículo en Astro es el registro
editorial: ahí viven la serie, la fecha de publicación y la URL. El script nunca las pisa en un
artículo que ya existe: solo refresca título, extracto, etiquetas, fecha de actualización y cuerpo.

    python scripts/publish_to_astro.py                 # informe, no escribe nada
    python scripts/publish_to_astro.py --write         # actualiza los existentes y crea los nuevos
    python scripts/publish_to_astro.py --out /tmp/gen  # artículos en otra carpeta (para comparar); las imágenes van igualmente al public/ de Astro

Un artículo nuevo necesita serie (la propone el mapa category -> serie, o `--serie ruta=serie`)
y sale 2 días después de la última entrada de la cola, a las 09:00 de Madrid. Para otro día,
`--fecha ruta=AAAA-MM-DD` (también a las 09:00 de Madrid).

`--write` se niega a escribir si un artículo nuevo pisaría a otro o si un artículo se ha quedado sin su página
de docs (renombrada, borrada o con el frontmatter ilegible): hay que corregir `source:` en el artículo.
"""
import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

import markdown
import yaml
from markdown.extensions.toc import slugify, unique

DOCS_ROOT = Path(__file__).resolve().parent.parent
ASTRO_ROOT = DOCS_ROOT.parent / 'frikiteam-astro'
BLOG_ROOT = DOCS_ROOT / 'blog'  # textos escritos para el blog; ver blog/README.md

# Páginas de navegación o meta sin valor como artículo (las mismas que excluía wordpress_sync.py).
NO_ARTICULO = {f'docs/{n}.md' for n in ('about', 'privacy', 'glossary', 'quickstart', 'troubleshooting', 'tags')}

# `category` de docs -> serie. Solo las que lo son casi siempre; el resto exige elegirla.
CATEGORY_SERIE = {
    'Redes': 'networking', 'Inteligencia Artificial': 'ia-local', 'Ciberseguridad': 'devsecops',
    'Gestión de Identidad': 'devsecops', 'Almacenamiento': 'almacenamiento',
    'Copias de Seguridad': 'almacenamiento', 'DevOps': 'automatizacion', 'Monitoreo': 'observabilidad',
    'Virtualización': 'virtualizacion', 'Cloud Computing': 'virtualizacion', 'Desarrollo': 'desarrollo',
    'Bases de Datos': 'sistemas',
}  # Contenedores (contenedores o kubernetes), General y Linux: a mano

# Borradores a propósito: cidr_notation se funde con VLSM antes de publicarse (ver docs/servidor/CLAUDE.md).
EXCLUIR = {
    'docs/doc/networking/cidr_notation.md',
    # Páginas técnicas del OnePlus 7T: en el blog solo va el relato, que las enlaza.
    'docs/doc/android/oneplus7t_adb_sin_pantalla.md',
    'docs/doc/android/oneplus7t_recovery_adb_root.md',
    'docs/doc/android/oneplus7t_ajustes_24x7.md',
    # Guía técnica del iPad 6: en el blog solo va el relato, que la enlaza.
    'docs/doc/linux/ipad6_orchard_omarchy.md',
}

MADRID = ZoneInfo('Europe/Madrid')
STEP_DAYS = 2

_RAW_LINE = re.compile(r'^[ \t]*\{%-?\s*(?:end)?raw\s*-?%\}[ \t]*\n?', re.M)
_RAW = re.compile(r'\{%-?\s*(?:end)?raw\s*-?%\}')
_FENCE = re.compile(r'^(\s*)(`{3,}|~{3,})(.*)$')
_ADMON = re.compile(r'^!!!\s+(\S+)(?:\s+"(.*)")?\s*$')
_HEAD = re.compile(r'^(#{2,4})\s+(.+?)\s*#*\s*$')


# ---------- conversión del cuerpo ----------

def _inline_html(text):
    # `### 1. Instalar` no es una lista: escapar el inicio para que el conversor no lo tome por una.
    text = re.sub(r'^(\d+)([.)])', r'\1\\\2', text)
    text = re.sub(r'^([-+*>])(\s)', r'\\\1\2', text)
    return re.sub(r'^<p>(.*)</p>$', r'\1', markdown.markdown(text), flags=re.S)


def _heading(level, text, ids):
    inner = _inline_html(text)
    plain = html.unescape(re.sub(r'<[^>]+>', '', inner))
    # Mismo identificador que daba python-markdown a WordPress: sin tildes y con `_1` si se repite.
    # Los índices del propio documento (`[x](#que-es)`) enlazan con él, y el de Astro conserva las tildes.
    return f'<h{level} id="{unique(slugify(plain, "-"), ids)}">{inner}</h{level}>'


def _alt(state):
    """Texto alternativo de un diagrama: la sección en la que está, que es lo que lo describe."""
    h, word = state.get('heading') or '', 'Diagram' if state.get('lang') == 'en' else 'Diagrama'
    return h if h.lower().startswith(word.lower()) else f'{word}: {h}' if h else word


_IMG = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)\)(\{[^}]*\})?')


def _images(line, image):
    """Imágenes locales a public/img; y `{width=50%}` (attr_list de MkDocs), que Markdown a secas dejaría como texto."""
    def one(m):
        alt, src, attrs = m.group(1), image(m.group(2)), m.group(3)
        if not attrs:
            return f'![{alt}]({src})'
        css = [f'{k}:{v if v.endswith("%") or not v.isdigit() else v + "px"}'
               for k, v in re.findall(r'\b(width|height)\s*=\s*"?([\w.%]+)"?', attrs)]
        return f'<img src="{src}" alt="{html.escape(alt)}"' + (f' style="{";".join(css)}"' if css else '') + '>'
    return _IMG.sub(one, line)


# Emojis al principio de un título («🎯 Introducción»): en la web de docs son estilo de la casa; en el blog suenan a plantilla.
_EMOJI = re.compile(r'^\s*(?:[\U0001F000-\U0001FAFF←-⇿⌀-➿⬀-⯿][️‍]*)+\s*')


def _blocks(lines, ids, diagram, image, state):
    out, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        fence = _FENCE.match(line)
        if fence:
            mark, info = fence.group(2), fence.group(3).strip()
            j = i + 1
            while j < n and not (re.match(rf'^\s*{re.escape(mark[0])}{{{len(mark)},}}\s*$', lines[j])):
                j += 1
            block = lines[i:j + 1]
            code = '\n'.join(block[1:-1]) if j < n else '\n'.join(block[1:])
            fig = diagram(code) if info.split(' ')[0] == 'mermaid' else None
            if fig:  # (ruta, ancho, alto): tamaño lógico contra el salto de maquetación; el enlace, para ampliarlo en móvil
                src, w, h = fig
                out.append(f'<a href="{src}"><img src="{src}" alt="{html.escape(_alt(state))}" width="{w}" height="{h}"></a>')
            else:
                out += block
            i = j + 1
            continue
        adm = _ADMON.match(line)
        if adm:
            j = i + 1
            while j < n and (lines[j].strip() == '' or lines[j].startswith('    ')):
                j += 1
            body = lines[i + 1:j]
            while body and not body[-1].strip():
                body.pop()
            kind = adm.group(1)
            title = kind.capitalize() if adm.group(2) is None else adm.group(2)
            out += [f'<div class="admonition {kind}">']
            if title:
                out += [f'<p class="admonition-title">{re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(title, quote=False))}</p>']  # dentro de HTML, `x` no es código
            out += ['', *_blocks([b[4:] if b.startswith('    ') else '' for b in body], ids, diagram, image, state), '', '</div>', '']  # sin esa línea en blanco, el <div> se traga lo que sigue
            i = j
            continue
        head = _HEAD.match(line)
        if head and re.fullmatch(r'tabla de contenidos?|table of contents', _EMOJI.sub('', head.group(2)).strip(), re.I):
            # El índice a mano del documento: el blog ya pinta el suyo («En este artículo») y saldrían dos.
            i += 1
            while i < n and not _HEAD.match(lines[i]):
                i += 1
            continue
        if head:
            h = _heading(len(head.group(1)), _EMOJI.sub('', head.group(2)), ids)
            state['heading'] = html.unescape(re.sub(r'<[^>]+>', '', h))
            out += ['', h, '']
        else:
            out.append(_images(line, image))
        i += 1
    return out


def convert_body(text, title, diagram=lambda code: None, image=lambda src: src, lang='es'):
    text = _RAW.sub('', _RAW_LINE.sub('', text))
    text = re.sub(r'\A\s*# .+\n+', '', text)  # el título de la página: la plantilla de Astro pinta el suyo
    body = '\n'.join(_blocks(text.split('\n'), set(), diagram, image, {'heading': title, 'lang': lang}))
    return re.sub(r'\n{3,}', '\n\n', body).strip('\n') + '\n'


# ---------- metadatos ----------

def _plain(s):
    s = html.unescape(str(s)).replace('–', '-').replace('—', '-').replace('’', "'").replace('“', '"').replace('”', '"')
    return re.sub(r'\s+', ' ', s).strip().lower()


def wp_slug(title):
    """sanitize_title de WordPress: sin tildes, `&` fuera, el resto de símbolos a guiones."""
    s = unicodedata.normalize('NFKD', html.unescape(title)).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9\s-]', '', re.sub(r'[/.]', ' ', s.replace('&', ' ')))
    return re.sub(r'[\s-]+', '-', s).strip('-')


def split_frontmatter(text):
    m = re.match(r'---\n(.*?)\n---\n?', text, re.S)
    if not m:
        return {}, text
    try:
        return yaml.safe_load(m.group(1)) or {}, text[m.end():]
    except yaml.YAMLError:
        return {}, text[m.end():]


def blog_version(rel, meta, body):
    """Texto propio del blog (`blog/doc/x.md`, `blog/en/doc/x.md`) si existe; si no, la página de docs tal cual.
    Manda en título, descripción, `updated` y cuerpo. Sus enlaces relativos e imágenes parten de la página de docs."""
    path = BLOG_ROOT / rel.removeprefix('docs/')
    if not path.is_file():
        return meta, body
    own, text = split_frontmatter(path.read_text(encoding='utf-8'))
    if not own.get('title') or not own.get('description'):
        sys.exit(f'{path}: falta `title` o `description`, o el frontmatter es ilegible')
    code = re.findall(r'```.*?```', text, re.S)
    words = len(re.sub(r'```.*?```', '', text, flags=re.S).split())
    minutes = max(1, round(words / 150 + sum(c.count('\n') - 1 for c in code) * 5 / 60))
    return {**meta, **own, 'estimated_time': f'{minutes} min'}, text


def _iso(d):
    if isinstance(d, datetime):  # YAML lee `2026-09-27T07:00:00Z` como datetime
        d = d.astimezone(timezone.utc) if d.tzinfo else d
        return d.strftime('%Y-%m-%dT%H:%M:%SZ')
    return f'{d}T00:00:00Z' if d else None


def reading_min(meta):
    """Minutos de `estimated_time` de docs («14 min» -> 14): una sola cifra de lectura en docs y en el blog."""
    m = re.match(r'\s*(\d+)', str(meta.get('estimated_time') or ''))
    return int(m.group(1)) if m else None


def render_post(meta, body):
    """Frontmatter en el mismo formato que escribía export.mjs (cadenas JSON)."""
    j = lambda v: json.dumps('' if v is None else v, ensure_ascii=False)
    rows = [('title', j(meta['title']))]
    if meta.get('wpId'):
        rows.append(('wpId', str(meta['wpId'])))
    rows += [('source', j(meta['source'])), ('date', meta['date']), ('updated', meta['updated']),
             ('category', meta['category']), ('description', j(meta.get('description'))),
             ('image', j(meta.get('image'))), ('imageAlt', j(meta.get('imageAlt'))),
             ('tags', json.dumps(meta.get('tags') or [], ensure_ascii=False))]
    if meta.get('readingMin'):
        rows.append(('readingMin', str(meta['readingMin'])))
    return '---\n' + '\n'.join(f'{k}: {v}' for k, v in rows) + '\n---\n\n' + body


# ---------- diagramas ----------

class Diagrams:
    """mermaid -> WebP sin pérdida en public/diagrams/ con el tema del blog (mermaid-blog.json), a escala SCALE para
    pantallas densas. mmdc solo saca PNG: se convierte con Pillow (un 30 % del peso, mismos píxeles).
    El nombre sale del sha1 de formato, escala, tema y código: los ya generados se reutilizan, y cambiar cualquiera
    los regenera todos (`prune` borra luego los que ya no enlaza nadie)."""

    THEME = DOCS_ROOT / 'mermaid-blog.json'
    SCALE = 2

    def __init__(self, astro, render=True):
        self.dir, self.astro, self.render, self.missing = astro / 'public' / 'diagrams', astro, render, []
        self.theme = self.THEME.read_text(encoding='utf-8')

    def __call__(self, code):
        """(ruta, ancho, alto) con el tamaño lógico (píxeles / SCALE), o None si no hay imagen."""
        code = code.strip()
        key = f'fmt=webp\nscale={self.SCALE}\n' + self.theme + code
        name = f'mermaid-{hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]}.webp'
        target = self.dir / name
        if not target.exists():
            self.dir.mkdir(parents=True, exist_ok=True)
            if self.render:
                src, png = target.with_suffix('.mmd'), target.with_suffix('.png')
                src.write_text(code, encoding='utf-8')
                cmd = ['mmdc', '-i', str(src), '-o', str(png), '-b', 'transparent', '-c', str(self.THEME), '-s', str(self.SCALE)]
                if (DOCS_ROOT / 'puppeteer-config.json').exists():
                    cmd += ['-p', str(DOCS_ROOT / 'puppeteer-config.json')]
                try:
                    subprocess.run(cmd, check=True, capture_output=True, timeout=90, env=mmdc_env())
                    with Image.open(png) as im:
                        im.save(target, 'WEBP', lossless=True, method=6)
                except (subprocess.SubprocessError, FileNotFoundError, OSError) as e:
                    self.missing.append(name)
                    print(f'  Aviso: no se pudo renderizar {name}: {e}', file=sys.stderr)
                finally:
                    src.unlink(missing_ok=True)
                    png.unlink(missing_ok=True)
            else:
                self.missing.append(name)
        if not target.exists():
            return None  # sin imagen, el bloque mermaid queda como está
        with Image.open(target) as im:
            w, h = im.size
        return f'/diagrams/{name}', round(w / self.SCALE), round(h / self.SCALE)

    def prune(self):
        """Borra los diagramas (de otro formato, escala o tema) y las imágenes de public/img que ya no enlaza
        ningún artículo. Devuelve cuántos."""
        refs = ''.join(p.read_text(encoding='utf-8') for p in (self.astro / 'src' / 'content').rglob('*.md'))
        img = self.astro / 'public' / 'img'
        old = [p for p in self.dir.glob('mermaid-*.*') if p.suffix in ('.png', '.webp') and p.name not in refs]
        old += [p for p in img.rglob('*') if p.is_file() and f'/img/{p.relative_to(img).as_posix()}' not in refs]
        for p in old:
            p.unlink()
        return len(old)


MAC_CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def mmdc_env():
    """Entorno de mmdc. Si puppeteer no trae su Chromium (pasa en el Mac), usa el Chrome instalado."""
    import os
    env = dict(os.environ)
    if 'PUPPETEER_EXECUTABLE_PATH' not in env and Path(MAC_CHROME).exists():
        env['PUPPETEER_EXECUTABLE_PATH'] = MAC_CHROME
    return env


class Images:
    """Imágenes locales del Markdown -> public/img/<slug>/ (las remotas y las absolutas se dejan).
    PNG y JPEG se pasan a WebP (PNG sin pérdida, JPEG a calidad 82) si así pesan menos; GIF y SVG se copian tal cual."""

    WEBP = {'.png': dict(lossless=True, method=6), '.jpg': dict(quality=82, method=6), '.jpeg': dict(quality=82, method=6)}

    def __init__(self, astro, slug, source):
        self.astro, self.slug, self.base = astro, slug, (DOCS_ROOT / source).parent

    def __call__(self, src):
        if re.match(r'(https?:|data:|/)', src):
            return src
        path = (self.base / src.split('#')[0]).resolve()
        if not path.is_file():  # las páginas EN usan las imágenes de su gemela ES (MkDocs hace lo mismo)
            path = Path(str(path).replace(f'{DOCS_ROOT}/docs/en/', f'{DOCS_ROOT}/docs/', 1))
        if not path.is_file():
            print(f'  Aviso: imagen no encontrada en {self.slug}: {src}', file=sys.stderr)
            return src
        folder = self.astro / 'public' / 'img' / self.slug
        folder.mkdir(parents=True, exist_ok=True)
        opts = self.WEBP.get(path.suffix.lower())
        if opts:
            webp = folder / (path.stem + '.webp')
            if not webp.exists() or webp.stat().st_mtime < path.stat().st_mtime:
                with Image.open(path) as im:
                    im.save(webp, 'WEBP', **opts)
            if webp.stat().st_size < path.stat().st_size:
                return f'/img/{self.slug}/{webp.name}'
            webp.unlink()
        shutil.copy(path, folder / path.name)
        return f'/img/{self.slug}/{path.name}'


# ---------- el sitio ----------

def candidates():
    """Páginas de docs que son artículo, con su frontmatter y cuerpo."""
    for p in sorted((DOCS_ROOT / 'docs').rglob('*.md')):
        rel = p.relative_to(DOCS_ROOT).as_posix()
        if rel.startswith('docs/en/') or p.name == 'index.md' or rel in NO_ARTICULO or rel in EXCLUIR:
            continue
        meta, body = split_frontmatter(p.read_text(encoding='utf-8'))
        if meta.get('draft'):
            continue
        if not meta.get('title'):
            print(f'  SALTADA {rel}: sin título o frontmatter ilegible (¿un `:` sin comillas?)', file=sys.stderr)
            continue
        yield (rel, *blog_version(rel, meta, body))


def load_posts(astro, folder='posts'):
    posts = {}
    for p in sorted((astro / 'src' / 'content' / folder).glob('*.md')):
        meta, _ = split_frontmatter(p.read_text(encoding='utf-8'))
        posts[p.stem] = dict(meta, _file=p, date=_iso(meta.get('date')), updated=_iso(meta.get('updated')))
    return posts


def next_slot(posts, extra=0):
    last = max(datetime.fromisoformat(m['date'].replace('Z', '+00:00')) for m in posts.values()).astimezone(MADRID)
    last = max(last, datetime.now(MADRID))  # con la cola agotada, nunca una fecha pasada
    day = (last + timedelta(days=STEP_DAYS * (extra + 1))).date()
    return datetime(day.year, day.month, day.day, 9, 0, tzinfo=MADRID).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def at_nine(day):
    """'AAAA-MM-DD' -> las 09:00 de Madrid de ese día, en UTC (07:00 o 08:00 según el horario)."""
    y, m, d = map(int, day.split('-'))
    return datetime(y, m, d, 9, 0, tzinfo=MADRID).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def english(astro, es):
    """La gemela EN de cada artículo ES: misma serie y misma fecha que la ES (sale el mismo día), y su propia URL,
    sacada de su título la primera vez y fija después (el emparejamiento es por `source`, no por el slug)."""
    posts = load_posts(astro, 'posts-en')
    by_source = {m['source']: s for s, m in posts.items()}
    cats = {c['slug']: c['en']['name'] for c in json.loads((astro / 'src/data/categories.json').read_text())}
    taken, out, seen = set(posts), [], set()
    for _, m, *_ in es:
        rel = 'docs/en/' + m['source'].removeprefix('docs/')
        path = DOCS_ROOT / rel
        if not path.exists():
            continue
        meta, body = split_frontmatter(path.read_text(encoding='utf-8'))
        if meta.get('draft') or not meta.get('title'):
            continue
        meta, body = blog_version(rel, meta, body)
        seen.add(rel)
        slug = by_source.get(rel)
        if not slug:
            slug = base = wp_slug(meta['title'])
            k = 2
            while slug in taken:
                slug, k = f'{base}-{k}', k + 1
            taken.add(slug)
        image = m.get('image') or ''
        alt = f'{cats.get(m["category"], m["category"])} series — Frikiteam' if 'frikiteam-serie-' in image else meta['title'] if image else ''
        out.append((slug, dict(title=meta['title'], source=rel, date=m['date'], updated=_iso(meta.get('updated')) or m['updated'],
                               category=m['category'], description=meta.get('description'), tags=meta.get('tags') or m.get('tags') or [],
                               image=image, imageAlt=alt, readingMin=reading_min(meta)), body))
    return out, [s for s, m in posts.items() if m['source'] not in seen]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--astro', type=Path, default=ASTRO_ROOT)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--out', type=Path)
    ap.add_argument('--serie', action='append', default=[], metavar='RUTA=SERIE')
    ap.add_argument('--fecha', action='append', default=[], metavar='RUTA=AAAA-MM-DD', help='día de salida de un artículo nuevo (09:00 Madrid)')
    ap.add_argument('--no-render', action='store_true', help='no ejecutar mmdc (los diagramas nuevos quedan sin imagen)')
    a = ap.parse_args()

    posts = load_posts(a.astro)
    by_source = {m['source']: s for s, m in posts.items() if m.get('source')}
    if not by_source:
        sys.exit('Ningún artículo tiene `source`.')
    series = dict(s.split('=', 1) for s in a.serie)
    fechas = dict(s.split('=', 1) for s in a.fecha)
    diagrams = Diagrams(a.astro, render=not a.no_render)
    outdir = a.out or a.astro / 'src' / 'content' / 'posts'
    upd, new, blocked, seen = [], [], [], set()

    for rel, meta, body in candidates():
        slug = by_source.get(rel)
        seen.add(rel)
        if slug:
            old = posts[slug]
            title = old['title'] if _plain(old['title']) == _plain(meta['title']) else meta['title']
            m = dict(old, title=title, source=rel, updated=_iso(meta.get('updated')) or old['updated'],
                     description=meta.get('description') or old.get('description'), tags=meta.get('tags') or [],
                     readingMin=reading_min(meta) or old.get('readingMin'))
            upd.append((slug, m, body))
            continue
        serie = series.get(rel) or CATEGORY_SERIE.get(meta.get('category'))
        if not serie:
            blocked.append((rel, meta.get('category')))
            continue
        slug = wp_slug(meta['title'])
        card = f'/wp-content/uploads/2026/09/frikiteam-serie-{serie}-1200x630.png'
        name = next((c['name'] for c in json.loads((a.astro / 'src/data/categories.json').read_text()) if c['slug'] == serie), serie)
        has_card = (a.astro / 'public' / card.lstrip('/')).exists()  # la serie `desarrollo` aún no tiene tarjeta
        m = dict(title=meta['title'], source=rel, date=at_nine(fechas[rel]) if rel in fechas else next_slot(posts, sum(n[3] not in fechas for n in new)), updated=_iso(meta.get('updated')),
                 category=serie, description=meta.get('description'), tags=meta.get('tags') or [],
                 image=card if has_card else '', imageAlt=f'Serie {name} — Frikiteam' if has_card else '',
                 readingMin=reading_min(meta))
        new.append((slug, m, body, rel))

    orphans = [s for s, m in posts.items() if not m.get('source')]
    gone = [s for s, m in posts.items() if m.get('source') and m['source'] not in seen]
    print(f'actualizar {len(upd)} · nuevos {len(new)} · sin serie {len(blocked)} · sin fuente en docs {len(orphans)} · fuente desaparecida {len(gone)}')
    for slug, m, _, rel in new:
        print(f'  NUEVO {rel} → {m["category"]}/{slug}, sale el {m["date"][:10]}')
    for rel, cat in blocked:
        print(f'  SIN SERIE {rel} (category: {cat}) → usa --serie {rel}=<serie>')
    for s in gone:
        print(f'  FUENTE DESAPARECIDA {s} ← {posts[s]["source"]}')
    en, en_gone = english(a.astro, upd + new)
    print(f'inglés: {len(en)} gemelos · sin gemela EN {len(upd) + len(new) - len(en)} · EN cuya fuente ya no está {len(en_gone)}')
    for s in en_gone:
        print(f'  EN HUÉRFANO posts-en/{s}.md')
    dias = Counter(m['date'][:10] for m in posts.values()) + Counter(m['date'][:10] for _, m, *_ in new)
    for slug, m, *_ in new:
        if dias[m['date'][:10]] > 1:
            print(f'  AVISO {slug}: el {m["date"][:10]} ya sale otro artículo')
    slugs = Counter(posts.keys()) + Counter(n[0] for n in new)
    errores = [f'{rel}: ya hay otro artículo con la URL «{slug}»; cambia el título, o `source:` si la página se ha renombrado' for slug, _, _, rel in new if slugs[slug] > 1]
    errores += [f'{s}: su página {m["source"]} no está; corrige `source:` o borra el artículo'
                for ps, gs in ((posts, gone), (load_posts(a.astro, 'posts-en'), en_gone)) for s in gs for m in [ps[s]]]
    errores += [f'{rel}: --serie y --fecha solo valen para un artículo nuevo (ruta como docs/doc/x.md)'
                for rel in sorted((series.keys() | fechas.keys()) - {n[3] for n in new} - {b[0] for b in blocked})]
    for e in errores:
        print(f'  ERROR {e}')
    if errores and a.write:
        sys.exit('No se ha escrito nada.')
    if not (a.write or a.out):
        return
    outdir.mkdir(parents=True, exist_ok=True)
    for slug, m, b, *_ in upd + new:
        body = convert_body(b, m['title'], diagrams, Images(a.astro, slug, m['source']))
        (outdir / f'{slug}.md').write_text(render_post(m, body), encoding='utf-8')
    en_dir = a.out / 'en' if a.out else a.astro / 'src' / 'content' / 'posts-en'
    en_dir.mkdir(parents=True, exist_ok=True)
    for slug, m, b in en:
        body = convert_body(b, m['title'], diagrams, Images(a.astro, slug, m['source']), lang='en')
        (en_dir / f'{slug}.md').write_text(render_post(m, body), encoding='utf-8')
    # con --out los artículos de Astro no cambian; si falló algún render (mmdc sin Chrome, --no-render), podar borraría imágenes buenas
    pruned = 0 if a.out or diagrams.missing else diagrams.prune()
    if diagrams.missing:
        print(f'AVISO: {len(diagrams.missing)} diagramas sin imagen; no se borra ninguna imagen. ¿mmdc encuentra Chrome? (PUPPETEER_EXECUTABLE_PATH)')
    print(f'escritos {len(upd) + len(new)} artículos ES y {len(en)} EN; diagramas sin imagen: {len(diagrams.missing)}; imágenes sin uso borradas: {pruned}')


if __name__ == '__main__':
    main()
