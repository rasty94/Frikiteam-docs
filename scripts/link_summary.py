#!/usr/bin/env python3
"""Resume el informe JSON de lychee en Markdown, separando enlaces rotos de los que no se han podido comprobar.

Sale con 1 si hay rotos o dominios que ya no existen, o si no se ha revisado ningún enlace.

Uso: python scripts/link_summary.py informe.json >> "$GITHUB_STEP_SUMMARY"
"""
import json
import socket
import sys
from functools import cache
from pathlib import Path
from urllib.parse import urlsplit

# El servidor no quiere contestar a un robot o está caído un rato: no prueba que el enlace esté roto.
UNVERIFIED = {401, 403, 408, 429}


@cache
def resolves(host):
    try:
        return bool(socket.getaddrinfo(host, 443))
    except OSError:
        return False


def classify(report):
    groups = {'Rotos': [], 'Dominio que no existe': [], 'Sin comprobar (401, 403, 429, 5xx, red o timeout)': []}
    broken, gone, unverified = groups.values()
    for key in ('error_map', 'timeout_map'):
        for path, entries in report[key].items():
            for e in entries:
                status = e['status']
                code = status.get('code')
                doubtful = key == 'timeout_map' or (code is not None and (code in UNVERIFIED or code >= 500))
                # Sin código no hubo respuesta: si el dominio existe, puede ser una caída de un rato.
                if code is None and not doubtful:
                    group = unverified if resolves(urlsplit(e['url']).hostname) else gone
                else:
                    group = unverified if doubtful else broken
                group.append(f'- `{path}:{e["span"]["line"]}` <{e["url"]}>: {status["text"]}')
    return groups


def main(path):
    report = json.loads(Path(path).read_text(encoding='utf-8'))
    checked = report['total'] - report['excludes'] - report['unsupported']
    groups = classify(report)
    print(f'## Enlaces externos\n\n{checked} revisados, {report["successful"]} correctos, {report["excludes"]} excluidos.\n')
    for title, lines in groups.items():
        print(f'### {title}: {len(lines)}\n')
        print('\n'.join(sorted(lines)) + '\n' if lines else '')
    if checked <= 0:
        print('**No se ha revisado ningún enlace: revisa la configuración.**')
        return 1
    broken, gone, _ = groups.values()
    return 1 if broken or gone else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
