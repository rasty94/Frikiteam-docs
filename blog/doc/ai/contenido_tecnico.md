---
title: "Notas de versión desde tus commits con un modelo local"
description: "Del git log a un borrador de changelog con Ollama, sin sobrescribir tu historial y con una revisión que cace lo que el modelo añade de su cosecha."
updated: 2026-12-26
---

Toca publicar una versión y el changelog está sin escribir. Los cambios están en los commits, redactados para quien programa, con su «fix typo» y su «ahora sí». Pasarlos a algo que entienda un usuario es un trabajo aburrido que un modelo de lenguaje puede dejar a medio hacer.

A medio hacer es la idea: el borrador lo escribe él y la versión la firmas tú.

## El borrador

Con [Ollama](https://ollama.com/) instalado y un modelo descargado (`ollama pull gemma3`), desde la raíz del repositorio:

```bash
ultima=$(git describe --tags --abbrev=0)

{
  echo "Escribe en español las notas de versión a partir de estos commits."
  echo "Agrupa en Novedades, Correcciones y Cambios que rompen compatibilidad."
  echo "No añadas nada que no esté en la lista. Omite los cambios internos."
  echo
  git log "$ultima"..HEAD --no-merges --pretty='- %s'
} | ollama run gemma3 > CHANGELOG.borrador.md
```

`git describe` busca la última etiqueta; si el repositorio no tiene ninguna, fallará, y tendrás que indicar a mano desde qué commit empezar. La salida va a un fichero aparte a propósito. Redirigir a `CHANGELOG.md` con `>` borraría todo lo anterior.

Con muchos commits, el texto puede no caber en el contexto del modelo, que en equipos con poca memoria de GPU es de [4.000 tokens](https://docs.ollama.com/context-length). Genera las notas más a menudo o parte la lista.

## La revisión es el trabajo

Compara el borrador con el `git log` antes de copiar nada. Busca tres cosas: mejoras que nadie ha hecho («se ha optimizado el rendimiento» es un clásico de relleno), cambios que faltan y, lo más serio, un cambio incompatible metido entre las correcciones.

El modelo solo ve el asunto de cada commit. Si un commit dice «refactor auth» y en realidad obliga a todos a volver a entrar, no tiene forma de saberlo. Eso lo arregla el hábito de marcarlo en el mensaje, por ejemplo con el `!` de [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/), mejor que un prompt más largo.

## Dónde parar

Es tentador meter esto en el pipeline y que haga commit del changelog solo. No lo haría: publicar texto que nadie ha leído, con tu nombre de proyecto encima, sale mal tarde o temprano. Si quieres automatizarlo, que el pipeline deje el borrador como artefacto o abra un pull request, y que alguien lo apruebe.

La misma receta vale para docstrings o para un README inicial, con la misma condición. El modelo describe bien lo que tiene delante y rellena con suposiciones lo que no, y las dos cosas suenan igual.

El script no está probado con un modelo real; la primera vez, úsalo sobre una versión ya publicada y compara con lo que escribiste entonces.

## Para seguir

La [página sobre generación de contenido](https://docs.frikiteam.es/doc/ai/contenido_tecnico/) tiene ejemplos en Python para docstrings, README y resúmenes. Para afinar las instrucciones, [prompt engineering](prompt_engineering.md).
