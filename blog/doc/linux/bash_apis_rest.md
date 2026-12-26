---
title: "curl y jq en cron: un script que falle cuando tiene que fallar"
description: "Comprobar el código HTTP, poner un límite de tiempo y salir con error: lo que separa un chequeo útil de uno que siempre dice que todo va bien."
updated: 2026-12-26
---

Pones en cron un `curl` que consulta el estado de un servicio y pasa la respuesta a `jq`. Durante semanas no dice nada, así que todo va bien. Un día descubres que la API llevaba tiempo devolviendo un error 500, que `jq` imprimía `null` al no encontrar el campo y que el script terminaba con un 0.

Escribir un script que consulte una API lleva un minuto. Que se entere de que algo ha fallado requiere tres o cuatro cosas más.

## Que se pare al primer error

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
```

`-e` corta cuando un comando falla y `-u` cuando usas una variable que no existe. La que más importa aquí es `pipefail`: sin ella, `curl ... | jq .` devuelve el estado de `jq`, y el fallo de `curl` se pierde. `-E` hace que un `trap ERR` valga también dentro de las funciones.

No es una red completa. `set -e` no actúa dentro de un `if` ni a la izquierda de `&&` o `||`, así que lo importante se comprueba a mano.

## Que distinga los tres finales posibles

Una petición puede no llegar, llegar y devolver un error, o ir bien. `curl` solo sale distinto de 0 en el primer caso: un 500 es para él una transferencia correcta. Hay que pedirle el código y mirarlo.

```bash
api_get() {
    local body status
    if ! body=$(curl -sS --max-time 10 -w $'\n%{http_code}' "$1"); then
        echo "error de red en $1" >&2
        return 1
    fi
    status=${body##*$'\n'}   # última línea
    body=${body%$'\n'*}      # el resto
    if [[ $status != 2* ]]; then
        echo "HTTP $status en $1: $body" >&2
        return 1
    fi
    printf '%s' "$body"
}
```

`--max-time` no es un adorno. Sin él, un servidor que acepta la conexión y no contesta puede dejar tu tarea colgada mucho rato, y una tarea colgada tampoco avisa.

Existe `--fail`, que es más corto, pero tira el cuerpo de la respuesta, que suele ser donde la API explica qué has hecho mal.

## Que no se crea un `null`

Un 200 tampoco garantiza que la respuesta diga lo que esperas. Con [`jq -e`](https://jqlang.org/manual/), el estado de salida depende del resultado, y así puedes usarlo en un `if`:

```bash
body=$(api_get "https://api.example.com/v1/status")

if ! jq -e '.status == "running"' >/dev/null <<<"$body"; then
    echo "el servicio no está en marcha" >&2
    exit 1
fi
```

Para sacar valores, usa `jq -r`, que quita las comillas. Sin ello comparas `"running"`, con comillas incluidas, contra `running`, y no coinciden nunca. Y `.campo // "desconocido"` pone un texto propio cuando el dato falta.

## Que el token no quede a la vista

Si la API pide autenticación, no pases el token como argumento: mientras el comando corre, otros usuarios del sistema pueden verlo con `ps`. Léelo del entorno y entrégalo por la entrada estándar.

```bash
: "${API_TOKEN:?falta API_TOKEN en el entorno}"

curl -sS --max-time 10 -H @/dev/stdin \
  https://api.example.com/v1/status <<<"Authorization: Bearer $API_TOKEN"
```

La primera línea detiene el script con un mensaje claro si la variable no está, que es mejor que perseguir un 401.

## Que cron se entere

Con varios servicios, lo que interesa es una línea por cada uno y un estado de salida distinto de 0 si alguno falla:

```bash
fallos=0
while read -r url; do
    code=$(curl -so /dev/null -w '%{http_code}' --max-time 5 --retry 2 "$url") || true
    echo "$code $url"
    [[ $code == [23]* ]] || fallos=1
done < /etc/check-servicios.list
exit "$fallos"
```

El `exit` del final es lo que convierte la lista en un aviso. Con [`--retry`](https://curl.se/docs/manpage.html#--retry), un 503 pasajero se vuelve a intentar antes de darlo por malo, y un 401 no, porque repetirlo no lo arregla. Ojo si capturas el cuerpo en una variable en vez de tirarlo: los intentos fallidos se acumulan con el bueno, así que en ese caso escribe a un fichero con `-o`.

Antes de fiarte, mete en la lista una URL que sepas que falla y comprueba que el script sale con 1. Y pásale [`shellcheck`](https://www.shellcheck.net/).

## Cuándo dejar Bash

Cuando tengas que construir JSON con estructura, guardar datos anidados o tratar cada error de una manera, pásate a Python. Si solo quieres saber si unas webs responden y que te avisen, no escribas nada: [Uptime Kuma](../monitoring/uptime_kuma.md) ya lo hace.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

La [página completa de la documentación](https://docs.frikiteam.es/doc/linux/bash_apis_rest/) añade paginación, reintentos propios y el chequeo en paralelo. Para guardar el token como es debido, [gestión de secretos](../cybersecurity/gestion_secretos.md).
