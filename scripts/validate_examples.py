#!/usr/bin/env python3
"""Valida los bloques de código de los .md que se le pasen: YAML (sintaxis; manifiestos de
Kubernetes con kubeconform) y bash/sh (shellcheck, solo errores).

Un fragmento incompleto a propósito se excluye con un comentario en la línea anterior:
    <!-- sin-validar: motivo -->

Uso: python scripts/validate_examples.py FICHERO.md...
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

K8S_VERSION = '1.38.0'
_FENCE = re.compile(r'^(\s*)(`{3,}|~{3,})\s*([\w+-]*)')
_SKIP = re.compile(r'^\s*<!--\s*sin-validar\b.*-->\s*$')
# `<nombre-del-pod>` es un hueco para el lector, no una redirección.
_PLACEHOLDER = re.compile(r'(?<!<)<[^\s<>=|&;()$](?:[^<>$();&|\n]*[^\s<>$();&|])?>')


def blocks(text):
    """(lenguaje, línea del .md anterior al código, código sin sangría, excluido)."""
    lines, i, previous = text.split('\n'), 0, ''
    while i < len(lines):
        fence = _FENCE.match(lines[i])
        if not fence:
            previous = lines[i] if lines[i].strip() else previous
            i += 1
            continue
        indent, mark, lang = fence.groups()
        end = re.compile(rf'^\s*{mark[0]}{{{len(mark)},}}\s*$')
        j = i + 1
        while j < len(lines) and not end.match(lines[j]):
            j += 1
        code = '\n'.join(l[len(indent):] if l.startswith(indent) else l.lstrip() for l in lines[i + 1:j])
        yield lang.lower(), i + 1, code + '\n', bool(_SKIP.match(previous))
        i, previous = j + 1, ''


def line_of(node, path):
    """Línea (desde 0) del nodo YAML que señala una ruta de kubeconform (`/spec/replicas`)."""
    line = node.start_mark.line
    for part in path.strip('/').split('/'):
        if isinstance(node, yaml.MappingNode):
            pair = next((p for p in node.value if p[0].value == part), None)
            if not pair:
                break
            line, node = pair[0].start_mark.line, pair[1]
        elif isinstance(node, yaml.SequenceNode) and part.isdigit() and int(part) < len(node.value):
            node = node.value[int(part)]
            line = node.start_mark.line
        else:
            break
    return line


def check_manifest(code, node):
    """[(línea dentro del bloque, mensaje)] de un documento con apiVersion y kind."""
    run = subprocess.run(
        ['kubeconform', '-strict', '-ignore-missing-schemas', '-kubernetes-version', K8S_VERSION,
         '-output', 'json', '-'],
        input=code[node.start_mark.index:node.end_mark.index], capture_output=True, text=True)
    try:
        resources = json.loads(run.stdout)['resources']
    except (ValueError, KeyError):
        sys.exit(f'kubeconform no ha respondido: {run.stdout}{run.stderr}')
    # Los índices de línea son los del bloque: `node` conserva sus marcas originales.
    return [(line_of(node, error.get('path', '')), f'kubeconform: {error.get("path", "")} {error["msg"]}')
            for r in resources if r['status'] in ('statusInvalid', 'statusError')
            for error in r.get('validationErrors') or [{'msg': r['msg']}]]


def check_yaml(code):
    if re.search(r'^\s*\{[{%]', code, re.M):  # plantilla de Helm o Jinja: no es YAML hasta renderizarla
        return []
    try:
        documents = list(yaml.compose_all(code, Loader=yaml.SafeLoader))
    except yaml.MarkedYAMLError as e:
        mark = e.problem_mark or e.context_mark
        return [(mark.line, f'yaml: {e.problem}')]
    except yaml.YAMLError as e:
        return [(0, f'yaml: {e}')]
    errors = []
    for node in documents:
        if isinstance(node, yaml.MappingNode) and {'apiVersion', 'kind'} <= {k.value for k, _ in node.value}:
            errors += check_manifest(code, node)
    return errors


def check_shell(code, shell):
    # SC1113/SC1128/SC2096: un `# /ruta/del/fichero` en la primera línea no es un shebang mal escrito.
    run = subprocess.run(['shellcheck', '--norc', '-S', 'error', '-e', 'SC1113,SC1128,SC2096', '-s', shell, '-f', 'json', '-'],
                         input=_PLACEHOLDER.sub('HUECO', code), capture_output=True, text=True)
    if run.returncode not in (0, 1):
        sys.exit(f'shellcheck ha fallado: {run.stderr}')
    return [(c['line'] - 1, f'SC{c["code"]}: {c["message"]}') for c in json.loads(run.stdout)]


def check_file(path):
    """(errores como (línea del .md, mensaje), bloques revisados, bloques excluidos)."""
    errors, checked, skipped = [], 0, 0
    for lang, start, code, skip in blocks(Path(path).read_text(encoding='utf-8')):
        if lang not in ('yaml', 'yml', 'bash', 'sh'):
            continue
        if skip:
            skipped += 1
            continue
        checked += 1
        found = check_yaml(code) if lang in ('yaml', 'yml') else check_shell(code, lang)
        errors += [(start + line + 1, message) for line, message in found]
    return errors, checked, skipped


def main(paths):
    total = checked = skipped = 0
    for path in paths:
        errors, c, s = check_file(path)
        checked, skipped, total = checked + c, skipped + s, total + len(errors)
        for line, message in errors:
            print(f'{path}:{line}: {message}')
    print(f'{len(paths)} ficheros, {checked} bloques revisados, {skipped} excluidos, {total} errores')
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
