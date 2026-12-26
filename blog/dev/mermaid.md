---
title: "Cazar un diagrama Mermaid roto antes de que lo vea un lector"
description: "MkDocs compila sin quejarse aunque un diagrama tenga un error de sintaxis. Cómo renderizarlos todos con mermaid-cli, en local y en GitHub Actions."
updated: 2026-12-26
---

Añades un diagrama, `mkdocs build` termina en verde y publicas. Días después alguien abre la página y en su sitio hay un bloque de error. Un paréntesis sin comillas basta, porque MkDocs no comprueba la sintaxis de Mermaid: el diagrama se dibuja después, en el navegador.

Para enterarte antes hay que dibujarlo tú. Eso hace [`mermaid-cli`](https://github.com/mermaid-js/mermaid-cli), con su comando `mmdc`: si puede generar la imagen, la sintaxis vale.

## Un diagrama

```bash
npm install -g @mermaid-js/mermaid-cli@12
mmdc -i diagrama.mmd -o diagrama.svg
```

Fija la versión mayor. Una nueva puede aceptar una sintaxis distinta, y prefieres enterarte cuando tú decidas actualizar. Ten presente también que la versión de Mermaid que usa tu tema en el navegador puede no ser la misma que la de `mmdc`.

## Todo el repositorio

En el de Frikiteam, el script `validate_mermaid.sh` recorre `docs/`, saca cada bloque Mermaid de cada página y se lo pasa a `mmdc`. Al primero que falla, dice en qué fichero está y termina con error.

```bash
./validate_mermaid.sh
```

Tiene una trampa que conviene conocer antes de fiarse: si `mmdc` no está instalado, el script avisa, se salta la validación y termina bien. Un verde en tu equipo puede querer decir que no se ha comprobado nada. Lee la salida.

En la integración continua se instala la herramienta justo antes de validar, en cada *push* y *pull request* a `main`:

```yaml
- run: npm install -g @mermaid-js/mermaid-cli@12
- name: Validate Mermaid diagrams
  run: ./validate_mermaid.sh
```

Ese trabajo se marca en rojo si un diagrama está roto, pero aquí no frena el despliegue. Si quieres que lo frene, haz que el despliegue dependa de él.

## Cuando falla

La causa habitual es un carácter reservado dentro de un nodo. Pon la etiqueta entre comillas, `A["API (v2)"]`, y suele bastar.

Si `mmdc` ni siquiera arranca en un contenedor o en CI, lo que falla es Chromium. El repositorio le pasa `-p puppeteer-config.json` con `--no-sandbox`. Úsalo solo para renderizar tus propios diagramas en un entorno desechable, porque desactiva una protección del navegador.

Los fragmentos para un solo diagrama están contrastados con la documentación, sin probar; el script y el trabajo de CI son los de este repositorio.

## Para seguir

La [página de Mermaid de la documentación](https://docs.frikiteam.es/dev/mermaid/) tiene el detalle del script y algunos consejos para que los diagramas sigan siendo legibles.
