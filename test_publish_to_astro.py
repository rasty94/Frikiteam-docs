"""Comprobaciones de scripts/publish_to_astro.py. Cada caso salió de un fallo real al comparar con el flujo anterior."""
import re
import sys
from pathlib import Path

sys.path.insert(0, 'scripts')
from publish_to_astro import Diagrams, Images, at_nine, convert_body, wp_slug, _inline_html, blog_version, reading_min, split_frontmatter  # noqa: E402

no_diagram = lambda code: None


def body(text, title='Título'):
    return convert_body(text, title, no_diagram)


def test_admonicion():
    out = body('!!! warning "Ojo"\n    Cuidado con esto.\n\n    - uno\n    - dos\n\nSiguiente párrafo.\n')
    assert '<div class="admonition warning">\n<p class="admonition-title">Ojo</p>\n\nCuidado con esto.' in out
    assert '- uno\n- dos\n\n</div>\n\nSiguiente párrafo.' in out


def test_blanco_tras_admonicion():
    # Sin la línea en blanco tras </div>, el HTML se traga la tabla, el diagrama o el bloque de código que sigue.
    for sig in ('| a | b |\n|---|---|\n| 1 | 2 |', '```bash\nls\n```'):
        assert '</div>\n\n' + sig.split('\n')[0] in body(f'!!! note "N"\n    texto\n\n{sig}\n')


def test_admonicion_sin_titulo_y_con_titulo_vacio():
    assert 'admonition-title">Tip<' in body('!!! tip\n    x\n')
    assert 'admonition-title' not in body('!!! tip ""\n    x\n')
    assert 'admonition-title">Antes de tocar <code>sshd_config</code></p>' in body('!!! warning "Antes de tocar `sshd_config`"\n    x\n')


def test_codigo_no_se_toca():
    code = '```python\n!!! note "no"\n## no es un título\n```\n'
    assert body(code) == code


def test_titulo_inicial_se_quita_siempre():
    assert body('# Otro título distinto\n\nTexto\n') == 'Texto\n'


def test_encabezados_con_id_sin_tildes_y_repetidos():
    out = body('## Qué instalar y para qué\n\n## Uso\n\n## Uso\n')
    assert '<h2 id="que-instalar-y-para-que">Qué instalar y para qué</h2>' in out
    assert '<h2 id="uso">Uso</h2>' in out and '<h2 id="uso_1">Uso</h2>' in out


def test_encabezado_numerado_no_es_lista():
    assert _inline_html('1. Actualizaciones y Parches') == '1. Actualizaciones y Parches'
    assert '<ol>' not in body('### 1. Actualizaciones\n')


def test_raw_de_jinja():
    assert body('{% raw %}\n```yaml\na: {{ b }}\n```\n{% endraw %}\n') == '```yaml\na: {{ b }}\n```\n'


def test_mermaid_con_y_sin_imagen():
    fence = '```mermaid\ngraph TD\n  A-->B\n```\n'
    assert body(fence) == fence  # sin imagen disponible el bloque queda como estaba
    fig = lambda code: ('/d.png', 392, 150)
    # tamaño lógico (contra el salto de maquetación) y enlace al PNG para ampliarlo en móvil
    assert convert_body(fence, 'T', fig) == '<a href="/d.png"><img src="/d.png" alt="Diagrama: T" width="392" height="150"></a>\n'
    # el texto alternativo es la sección en la que está el diagrama, también dentro de una admonición
    out = convert_body('## Arquitectura de Ceph\n\n' + fence + '\n!!! note "N"\n    ' + fence.replace('\n', '\n    ').rstrip() + '\n', 'T', fig)
    assert out.count('alt="Diagrama: Arquitectura de Ceph"') == 2
    assert 'alt="Diagrama de flujo"' in convert_body('## Diagrama de flujo\n\n' + fence, 'T', fig)  # sin repetir la palabra
    assert 'alt="Diagrama: &quot;A&quot; &amp; B"' in convert_body('## "A" & B\n\n' + fence, 'T', fig)


def test_diagramas_a_escala():
    import shutil, tempfile
    from pathlib import Path
    from PIL import Image
    tmp = Path(tempfile.mkdtemp())
    (tmp / 'src' / 'content' / 'posts').mkdir(parents=True)
    d = Diagrams(tmp, render=False)
    assert d('graph TD') is None and len(d.missing) == 1  # sin mmdc ni imagen previa, no hay imagen
    name = d.missing[0]
    assert name.endswith('.webp')
    Image.new('RGBA', (1568, 601)).save(d.dir / name, 'WEBP', lossless=True)
    assert d('graph TD') == (f'/diagrams/{name}', 784, 300)  # la mitad: va a escala 2 (601/2 redondea a 300)
    # la escala es parte de la clave: cambiarla da otro nombre, y la imagen anterior se regenera
    d.SCALE = 3
    assert d('graph TD') is None and d.missing[-1] != name
    # prune borra lo que ya no enlaza ningún artículo (diagramas PNG de antes, imágenes viejas) y deja lo enlazado
    for old in (d.dir / 'mermaid-otro.png', tmp / 'public' / 'img' / 'post' / 'viejo.png', tmp / 'public' / 'img' / 'post' / 'a.webp'):
        old.parent.mkdir(parents=True, exist_ok=True)
        old.write_bytes(b'x')
    (tmp / 'src' / 'content' / 'posts' / 'a.md').write_text(f'<img src="/diagrams/{name}"> ![](/img/post/a.webp)')
    assert d.prune() == 2 and (d.dir / name).exists() and (tmp / 'public' / 'img' / 'post' / 'a.webp').exists()
    shutil.rmtree(tmp)


def test_imagenes_a_webp():
    import shutil, tempfile
    from pathlib import Path
    from PIL import Image
    import publish_to_astro as pta
    tmp = Path(tempfile.mkdtemp())
    docs = tmp / 'docs' / 'doc'
    docs.mkdir(parents=True)
    Image.new('RGB', (400, 300), 'white').save(docs / 'captura.png')
    (docs / 'anim.gif').write_bytes(b'GIF89a')
    old, pta.DOCS_ROOT = pta.DOCS_ROOT, tmp
    try:
        img = Images(tmp / 'astro', 'post', 'docs/doc/x.md')
        assert img('captura.png') == '/img/post/captura.webp'  # PNG -> WebP sin pérdida, pesa menos
        with Image.open(tmp / 'astro' / 'public' / 'img' / 'post' / 'captura.webp') as im:
            assert im.size == (400, 300)
        assert img('anim.gif') == '/img/post/anim.gif'  # GIF tal cual
        assert img('https://x/y.png') == 'https://x/y.png'
    finally:
        pta.DOCS_ROOT = old
        shutil.rmtree(tmp)


def test_valla_larga_con_otra_dentro():
    code = '````markdown\n```python\nx = 1\n```\n````\n'
    assert body(code) == code


def test_atributos_de_imagen():
    assert body('![Logo](a.png){width=50%}\n') == '<img src="a.png" alt="Logo" style="width:50%">\n'
    assert body('![Logo](a.png){ width="300" height=100 }\n') == '<img src="a.png" alt="Logo" style="width:300px;height:100px">\n'
    assert body('![Logo](a.png)\n') == '![Logo](a.png)\n'


def test_minutos_de_lectura_de_docs():
    assert reading_min({'estimated_time': '14 min'}) == 14
    assert reading_min({'estimated_time': 36}) == 36
    assert reading_min({}) is None and reading_min({'estimated_time': 'rápido'}) is None


def test_fecha_a_las_nueve_de_madrid():
    assert at_nine('2027-05-19') == '2027-05-19T07:00:00Z'  # verano: UTC+2
    assert at_nine('2027-01-10') == '2027-01-10T08:00:00Z'  # invierno: UTC+1


def test_slug_como_wordpress():
    assert wp_slug('Docker - Contenedores') == 'docker-contenedores'
    assert wp_slug('Terraform &amp; OpenTofu - Infraestructura como Código') == 'terraform-opentofu-infraestructura-como-codigo'
    assert wp_slug('¿Qué es VLSM?') == 'que-es-vlsm'
    assert wp_slug('MTU/MSS Values') == 'mtu-mss-values' and wp_slug('LLaMA.cpp: Compilación') == 'llama-cpp-compilacion'


def test_titulos_sin_emoji_y_sin_indice_a_mano():
    out = body('## 📋 Tabla de Contenidos\n\n- [Uso](#uso)\n\n## 🎯 Uso\n\nTexto\n\n### ⚠️ Ojo\n')
    assert 'Tabla' not in out and '- [Uso]' not in out
    assert '<h2 id="uso">Uso</h2>' in out and '<h3 id="ojo">Ojo</h3>' in out
    en = convert_body('## Table of Contents\n\n- [Use](#use)\n\n## Use\n\n```mermaid\ngraph LR\n```\n', 'T', lambda code: ('/d.png', 1, 1), lang='en')
    assert 'Table' not in en and 'alt="Diagram: Use"' in en


def test_textos_de_blog():
    assert blog_version('docs/no/existe.md', {'title': 'T'}, 'x') == ({'title': 'T'}, 'x')
    for p in Path('blog').rglob('*.md'):
        rel = p.relative_to('blog')
        if rel.name == 'README.md':
            continue
        doc, twin = Path('docs') / rel, Path('blog') / (rel.relative_to('en') if rel.parts[0] == 'en' else Path('en') / rel)
        assert doc.is_file(), f'{p}: no existe {doc}'
        assert twin.is_file(), f'{p}: falta su gemela {twin}'
        meta, text = split_frontmatter(p.read_text(encoding='utf-8'))
        assert meta.get('title') and meta.get('description') and meta.get('updated'), f'{p}: frontmatter incompleto'
        prose = re.sub(r'```.*?```', '', text, flags=re.S)
        for link in re.findall(r'\]\(([^)\s#]+)[^)]*\)', prose):
            if re.match(r'https?:|mailto:', link):
                continue
            assert not link.startswith('/'), f'{p}: enlace absoluto {link}; usa la ruta relativa de docs'
            target = (doc.parent / link).resolve()
            es = Path(str(target).replace('/docs/en/', '/docs/', 1))
            assert target.exists() or es.exists(), f'{p}: enlace roto {link}'
            assert target != doc.resolve(), f'{p}: se enlaza a sí mismo; usa https://docs.frikiteam.es/...'


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)} comprobaciones de publish_to_astro correctas')
