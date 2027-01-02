#!/usr/bin/env python3
"""Prueba de scripts/validate_examples.py y scripts/link_summary.py. Necesita shellcheck y kubeconform (con red)."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'scripts'))
import link_summary
import validate_examples

PAGE = '''# x

```yaml
a: 1
b: [
```

!!! note
    ```yaml
    apiVersion: apps/v1
    kind: Deployment
    metadata: {name: x}
    spec:
      replicas: dos
      selector: {matchLabels: {a: b}}
      template: {metadata: {labels: {a: b}}, spec: {containers: [{name: c, image: i}]}}
    ---
    apiVersion: ejemplo.io/v1
    kind: SinEsquema
    ```

```yaml
{{- if .Values.x }}
a: 1
{{- end }}
```

```bash
# /etc/ruta.conf (con un comentario)
kubectl logs <nombre del pod> -n <ns>
cat <<EOF >salida
EOF
if true; then echo dos
```

<!-- sin-validar: fragmento -->
```bash
if
```

```sh
echo $sin_comillas_solo_es_aviso
```

```python
def (
```
'''


def examples():
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / 'x.md'
        page.write_text(PAGE, encoding='utf-8')
        errors, checked, skipped = validate_examples.check_file(page)
        assert (checked, skipped) == (5, 1), (checked, skipped)
        lines = [line for line, _ in errors]
        assert any(l == 6 and m.startswith('yaml:') for l, m in errors), errors  # el fin del bloque sin cerrar `[`
        assert any(l == 14 and m.startswith('kubeconform') for l, m in errors), errors
        assert any(22 <= l <= 34 and m.startswith('SC') for l, m in errors), errors
        assert all(l < 36 for l in lines), errors


def links():
    def run(report):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'r.json'
            path.write_text(json.dumps(report))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                return link_summary.main(path), out.getvalue()

    def entry(code):
        return {'url': f'https://x/{code}', 'status': {'text': str(code), 'code': code}, 'span': {'line': 1}}

    empty = {'total': 0, 'successful': 0, 'excludes': 0, 'unsupported': 0, 'error_map': {}, 'timeout_map': {}}
    assert run(empty)[0] == 1
    assert run({**empty, 'total': 3, 'excludes': 3})[0] == 1
    assert run({**empty, 'total': 1, 'successful': 1})[0] == 0
    doubtful = {**empty, 'total': 3, 'error_map': {'a.md': [entry(403), entry(429)]},
                'timeout_map': {'a.md': [{'url': 'https://x/t', 'status': {'text': 'Timeout'}, 'span': {'line': 2}}]}}
    code, out = run(doubtful)
    assert code == 0 and 'Rotos: 0' in out and 'timeout): 3' in out, out
    code, out = run({**empty, 'total': 1, 'error_map': {'a.md': [entry(404)]}})
    assert code == 1 and 'Rotos: 1' in out, out
    # Sin respuesta: solo cuenta como fallo si el dominio no existe.
    for url, want, title in (('https://x.invalid/', 1, 'no existe: 1'), ('https://localhost/', 0, 'timeout): 1')):
        code, out = run({**empty, 'total': 1, 'error_map': {'a.md': [{**entry(None), 'url': url}]}})
        assert code == want and title in out, out


if __name__ == '__main__':
    examples()
    links()
    print('OK')
