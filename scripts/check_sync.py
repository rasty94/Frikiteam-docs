#!/usr/bin/env python3
"""
Script para detectar y gestionar sincronización entre documentación ES y EN.

Funciones:
- Detectar archivos ES más recientes que sus versiones EN
- Añadir notas de "TRADUCCIÓN PENDIENTE" en archivos EN desactualizados
- Limpiar notas obsoletas cuando la traducción está al día
- Reportar estado de sincronización

Uso:
    python scripts/check_sync.py [--fix] [--verbose]
"""

import os
import sys
import re
from datetime import datetime
from pathlib import Path
import argparse


def get_file_modification_time(file_path):
    """Obtiene la fecha de modificación de un archivo."""
    try:
        return datetime.fromtimestamp(os.path.getmtime(file_path))
    except OSError:
        return None


def extract_updated_date(file_path):
    """Extrae la fecha 'updated' del frontmatter YAML."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Buscar frontmatter YAML
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if not frontmatter_match:
            return None

        frontmatter = frontmatter_match.group(1)

        # Buscar campo 'updated'
        updated_match = re.search(r'^updated:\s*(\d{4}-\d{2}-\d{2})', frontmatter, re.MULTILINE)
        if updated_match:
            date_str = updated_match.group(1)
            return datetime.strptime(date_str, '%Y-%m-%d')

        return None
    except Exception as e:
        print(f"Error leyendo {file_path}: {e}")
        return None


def has_translation_pending_note(file_path):
    """Verifica si un archivo EN tiene nota de traducción pendiente."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            return '🚧 TRANSLATION PENDING' in content
    except Exception:
        return False


def add_translation_pending_note(file_path, es_updated_date):
    """Añade nota de traducción pendiente a un archivo EN."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Si ya tiene la nota, actualizar la fecha
        if '🚧 TRANSLATION PENDING' in content:
            # Actualizar fecha en nota existente
            new_note = f"🚧 **TRANSLATION PENDING** - Last updated in Spanish: {es_updated_date.strftime('%Y-%m-%d')}\n"
            content = re.sub(r'🚧 \*\*TRANSLATION PENDING\*\* - Last updated in Spanish: \d{4}-\d{2}-\d{2}\n', new_note, content)
        else:
            # Añadir nota al principio del archivo (después del título si existe)
            lines = content.split('\n')
            insert_index = 0

            # Buscar el final del frontmatter o el título
            for i, line in enumerate(lines):
                if line.startswith('# '):  # Título principal
                    insert_index = i + 1
                    break
                elif line == '---' and i > 0:  # Fin del frontmatter
                    insert_index = i + 1
                    break

            # Insertar nota
            new_note = f"\n🚧 **TRANSLATION PENDING** - Last updated in Spanish: {es_updated_date.strftime('%Y-%m-%d')}\n"
            lines.insert(insert_index, new_note)
            content = '\n'.join(lines)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return True
    except Exception as e:
        print(f"Error añadiendo nota a {file_path}: {e}")
        return False


def remove_translation_pending_note(file_path):
    """Remueve nota de traducción pendiente si la traducción está al día."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Remover la nota
        content = re.sub(r'\n🚧 \*\*TRANSLATION PENDING\*\* - Last updated in Spanish: \d{4}-\d{2}-\d{2}\n', '\n', content)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return True
    except Exception as e:
        print(f"Error removiendo nota de {file_path}: {e}")
        return False


# Umbral de diferencia de tamaño entre gemelas ES/EN. Por encima de esto, una de
# las dos está incompleta: traducción a medias, o contenido que solo existe en un
# idioma. El backlog se cerró el 2026-09-03, así que con --strict esto ya falla.
UMBRAL_ASIMETRIA = 0.40


def medir_asimetria(es_file, en_file):
    """Devuelve (líneas_es, líneas_en, ratio) o None si están dentro del umbral."""
    try:
        es_n = sum(1 for _ in open(es_file, encoding='utf-8'))
        en_n = sum(1 for _ in open(en_file, encoding='utf-8'))
    except OSError:
        return None
    mayor = max(es_n, en_n)
    if mayor == 0:
        return None
    ratio = abs(es_n - en_n) / mayor
    return (es_n, en_n, ratio) if ratio > UMBRAL_ASIMETRIA else None


# Una gemela EN puede tener la fecha y el tamaño correctos y seguir con el cuerpo
# en español: es lo que pasa cuando se copia la ES y solo se traduce el
# frontmatter. Se detecta contando palabras vacías de cada idioma en la prosa
# (sin bloques de código). Una página EN real queda por debajo del 0,10; las 17
# que se encontraron el 2026-10-11 estaban entre 0,42 y 1,00.
UMBRAL_IDIOMA = 0.30
_VACIAS_ES = set('el la los las de del que en y para con por una un es se no lo como más pero sus al este esta son también cuando hay puede'.split())
_VACIAS_EN = set('the of and to in is for with that on as are this be it you by can not when your from'.split())


def medir_espanol(en_file):
    """Proporción de palabras vacías españolas en la prosa de una página EN, o None si es corta."""
    try:
        texto = open(en_file, encoding='utf-8').read()
    except OSError:
        return None
    if texto.startswith('---'):
        texto = texto.split('---', 2)[-1]
    texto = re.sub(r'```.*?```', '', texto, flags=re.S)
    palabras = re.findall(r'[a-záéíóúñ]+', texto.lower())
    if len(palabras) < 50:
        return None
    es = sum(p in _VACIAS_ES for p in palabras)
    en = sum(p in _VACIAS_EN for p in palabras)
    return es / max(1, es + en)


def check_sync_status(es_docs_path, en_docs_path, fix=False, verbose=False):
    """Verifica el estado de sincronización entre ES y EN."""
    out_of_sync = []
    up_to_date = []
    errors = []
    asimetricos = []
    sin_traducir = []

    # Recorrer archivos ES
    for es_file in Path(es_docs_path).rglob('*.md'):
        # Ignorar archivos de blog e índices
        if 'blog' in str(es_file) or 'index.md' in str(es_file) or en_docs_path in es_file.parents:
            continue

        # Construir ruta correspondiente en EN
        relative_path = es_file.relative_to(es_docs_path)
        en_file = en_docs_path / relative_path

        if not en_file.exists():
            errors.append(f"Falta la gemela EN: {en_file}")
            continue

        # Aviso de asimetría de contenido (independiente de las fechas)
        asim = medir_asimetria(es_file, en_file)
        if asim:
            asimetricos.append((es_file, en_file, *asim))

        ratio_es = medir_espanol(en_file)
        if ratio_es is not None and ratio_es > UMBRAL_IDIOMA:
            sin_traducir.append((en_file, ratio_es))

        # Comparar fechas de actualización
        es_updated = extract_updated_date(es_file)
        en_updated = extract_updated_date(en_file)

        if es_updated is None:
            if verbose:
                print(f"⚠️  Archivo ES sin fecha updated: {es_file}")
            continue

        if en_updated is None:
            # EN no tiene fecha updated, verificar si tiene nota de traducción pendiente
            has_note = has_translation_pending_note(en_file)
            if not has_note:
                out_of_sync.append((es_file, en_file, es_updated, None, "EN sin fecha updated"))
                if fix:
                    success = add_translation_pending_note(en_file, es_updated)
                    if success:
                        print(f"✅ Añadida nota de traducción pendiente: {en_file}")
                    else:
                        errors.append(f"Error añadiendo nota: {en_file}")
            else:
                out_of_sync.append((es_file, en_file, es_updated, None, "EN tiene nota pendiente"))
        elif es_updated > en_updated:
            # ES es más reciente
            has_note = has_translation_pending_note(en_file)
            if not has_note:
                out_of_sync.append((es_file, en_file, es_updated, en_updated, "ES más reciente"))
                if fix:
                    success = add_translation_pending_note(en_file, es_updated)
                    if success:
                        print(f"✅ Añadida nota de traducción pendiente: {en_file}")
                    else:
                        errors.append(f"Error añadiendo nota: {en_file}")
            else:
                out_of_sync.append((es_file, en_file, es_updated, en_updated, "ES más reciente (nota existe)"))
        else:
            # Están sincronizados
            has_note = has_translation_pending_note(en_file)
            if has_note:
                up_to_date.append((es_file, en_file, es_updated, en_updated, "Sincronizado pero nota pendiente"))
                if fix:
                    success = remove_translation_pending_note(en_file)
                    if success:
                        print(f"✅ Removida nota obsoleta: {en_file}")
                    else:
                        errors.append(f"Error removiendo nota: {en_file}")
            else:
                up_to_date.append((es_file, en_file, es_updated, en_updated, "Sincronizado"))

    return out_of_sync, up_to_date, errors, asimetricos, sin_traducir


def main():
    parser = argparse.ArgumentParser(description='Verificar sincronización ES/EN')
    parser.add_argument('--fix', action='store_true',
                        help='Aplicar correcciones automáticamente (añadir/remover notas)')
    parser.add_argument('--verbose', action='store_true',
                        help='Mostrar información detallada')
    parser.add_argument('--strict', action='store_true',
                        help='Salir con código 1 si hay desincronizados o errores')
    parser.add_argument('--es-path', type=str, default='docs',
                        help='Ruta a documentación ES (default: docs)')
    parser.add_argument('--en-path', type=str, default='docs/en',
                        help='Ruta a documentación EN (default: docs/en)')

    args = parser.parse_args()

    print("🔄 Verificando sincronización ES/EN...")
    print(f"   ES: {args.es_path}")
    print(f"   EN: {args.en_path}")
    print(f"   Modo fix: {'Sí' if args.fix else 'No'}")
    print()

    out_of_sync, up_to_date, errors, asimetricos, sin_traducir = check_sync_status(
        Path(args.es_path), Path(args.en_path), args.fix, args.verbose
    )

    if out_of_sync:
        print(f"📋 ARCHIVOS DESINCRONIZADOS ({len(out_of_sync)}):")
        print("=" * 80)
        for es_file, en_file, es_date, en_date, reason in out_of_sync:
            print(f"  ES: {es_file}")
            print(f"  EN: {en_file}")
            print(f"  Estado: {reason}")
            if es_date:
                print(f"  ES updated: {es_date.strftime('%Y-%m-%d')}")
            if en_date:
                print(f"  EN updated: {en_date.strftime('%Y-%m-%d')}")
            print()

    if up_to_date and args.verbose:
        print(f"✅ ARCHIVOS SINCRONIZADOS ({len(up_to_date)}):")
        print("=" * 80)
        for es_file, en_file, es_date, en_date, reason in up_to_date[:10]:  # Mostrar solo primeros 10
            print(f"  {es_file} - {reason}")
        if len(up_to_date) > 10:
            print(f"  ... y {len(up_to_date) - 10} más")
        print()

    if errors:
        print(f"❌ ERRORES ({len(errors)}):")
        print("=" * 80)
        for error in errors:
            print(f"  {error}")
        print()

    if asimetricos:
        print(f"⚠️  ASIMETRÍA DE CONTENIDO ({len(asimetricos)}):")
        print("=" * 80)
        print("   Las fechas coinciden pero el tamaño difiere más de un "
              f"{int(UMBRAL_ASIMETRIA * 100)}%: una de las dos está incompleta.")
        print("   Traduce el lado corto desde el largo; no amplíes los dos a la vez.")
        for es_file, en_file, es_n, en_n, ratio in sorted(asimetricos, key=lambda x: -x[4]):
            print(f"  {es_file}  ES:{es_n} EN:{en_n}  ({int(ratio * 100)}% de diferencia)")
        print()

    if sin_traducir:
        print(f"⚠️  EN CON EL CUERPO EN ESPAÑOL ({len(sin_traducir)}):")
        print("=" * 80)
        print("   Frontmatter y fechas correctos, pero la prosa sigue en español.")
        for en_file, ratio in sorted(sin_traducir, key=lambda x: -x[1]):
            print(f"  {en_file}  ({int(ratio * 100)}% de palabras vacías españolas)")
        print()

    print("=" * 80)
    print("📊 RESUMEN:")
    print(f"  - Desincronizados: {len(out_of_sync)}")
    print(f"  - Sincronizados: {len(up_to_date)}")
    print(f"  - Errores: {len(errors)}")
    print(f"  - Asimetría de contenido: {len(asimetricos)}")
    print(f"  - EN sin traducir: {len(sin_traducir)}")

    if out_of_sync and not args.fix:
        print("\n💡 Ejecuta con --fix para aplicar correcciones automáticamente")

    if args.strict and (out_of_sync or errors or asimetricos or sin_traducir):
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main() or 0)