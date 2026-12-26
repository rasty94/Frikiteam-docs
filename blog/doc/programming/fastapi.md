---
title: "De uvicorn --reload a un servicio que se levanta solo: FastAPI en contenedor"
description: "Imagen en dos etapas, un healthcheck que no empeora las caídas, la IP real del cliente detrás del proxy y un Quadlet para que systemd se ocupe de la API."
updated: 2026-12-26
---

La API funciona en tu portátil con `uvicorn app.main:app --reload`. La subes al servidor y empiezan las preguntas que el tutorial no contestaba: quién la arranca tras un reinicio, cómo sabe el proxy que está lista, por qué en los logs todos los clientes tienen la misma IP.

Vamos a resolverlo con una máquina, Podman y un proxy delante. Nada de Kubernetes todavía.

## Una imagen que no arrastre la cocina

Tu proyecto necesita poco: el código en `app/` y un `requirements.txt` con las versiones fijadas, `fastapi` y `uvicorn` incluidos. Sin versiones, la imagen que reconstruyas dentro de un mes será otra.

La imagen se hace en dos etapas. La primera instala las dependencias en un entorno virtual y la segunda copia solo ese entorno y el código.

```dockerfile
FROM python:3.12-slim AS builder
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1
RUN useradd --system --uid 10001 --no-create-home appuser
WORKDIR /srv
COPY --from=builder /opt/venv /opt/venv
COPY app ./app
USER appuser
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

El `CMD` va como lista a propósito. Así la señal de parada llega a uvicorn y se apaga limpio; escrito como una línea suelta, la recibe un shell y el contenedor acaba muriendo a la fuerza. El `--host 0.0.0.0` también importa: por defecto uvicorn solo escucha dentro del propio contenedor.

```bash
podman build -t localhost/miapi:1.0.0 .
```

## Dos preguntas distintas sobre la salud

Un `/health` que siempre devuelve 200 solo dice que el proceso contesta. Conviene separar «¿sigue vivo?» de «¿puede atender peticiones?».

```python
from fastapi import FastAPI, Response, status

app = FastAPI()


@app.get("/livez")
def livez():
    return {"status": "alive"}


@app.get("/readyz")
def readyz(response: Response):
    if not db_is_reachable():  # tu comprobación real
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded"}
    return {"status": "ready"}
```

`/livez` sirve para decidir si hay que reiniciar y no debe mirar nada externo. `/readyz` sirve para que el proxy deje de mandar tráfico. Si los mezclas y se cae la base de datos, reinicias en bucle una API que no tenía ningún problema y añades un incidente al que ya tenías.

## Que systemd se ocupe

Con un [Quadlet](../docker/quadlets.md), el contenedor pasa a ser un servicio más, con sus reinicios y sus logs en `journalctl`. Crea `~/.config/containers/systemd/miapi.container`:

```ini
[Unit]
Description=API FastAPI

[Container]
Image=localhost/miapi:1.0.0
PublishPort=127.0.0.1:8000:8000
HealthCmd=python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/livez', timeout=2)"
HealthInterval=30s
HealthStartPeriod=10s
Notify=healthy

[Service]
Restart=always

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user start miapi.service
loginctl enable-linger $USER
```

La última línea es la que se olvida. Sin ella, un servicio de usuario no arranca hasta que alguien inicia sesión. `Notify=healthy` hace que systemd no dé la API por arrancada hasta que pasa el healthcheck; depende de la versión de Podman, así que míralo en la [documentación de Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) si no te lo acepta.

El puerto solo escucha en `127.0.0.1`. A la API se llega a través del proxy.

## La IP del cliente

uvicorn lee las cabeceras `X-Forwarded-*`, pero [solo si vienen de una IP en la que confía](https://uvicorn.dev/settings/), y de serie esa lista es el propio localhost. Con un contenedor, el proxy casi nunca llega desde ahí, y por eso ves la misma dirección en todas las peticiones.

Mira en los logs qué IP aparece y decláralo en la sección `[Container]`:

```ini
Environment=FORWARDED_ALLOW_IPS=10.89.0.1
```

Pon la tuya, no esa. Admite varias separadas por comas y rangos. La tentación es escribir `*`, y solo es razonable si nadie más que el proxy puede llegar al contenedor; si no, cualquiera se inventa su IP.

Si además publicas la API bajo una ruta como `/api`, díselo con `--root-path`, o la página `/docs` pedirá el esquema OpenAPI donde no está.

## ¿Cuántos workers?

Empieza con uno y mide. Cada worker carga la aplicación entera, así que cuatro workers con un modelo grande en memoria son cuatro copias del modelo. Si tienes varios núcleos libres y una sola máquina, `--workers` basta; no hace falta poner gunicorn delante. Si aun así quieres gunicorn, el [worker que venía dentro de uvicorn está obsoleto](https://uvicorn.dev/deployment/) y ahora va en el paquete `uvicorn-worker`.

Y antes de subir procesos, revisa que no tengas una llamada bloqueante dentro de una ruta `async`. Eso no se arregla con más workers.

Los ficheros no están probados de punta a punta en un servidor: salen de la documentación de FastAPI, uvicorn y Podman.

## Para seguir

La [página completa de FastAPI](https://docs.frikiteam.es/doc/programming/fastapi/) añade los ejemplos de Traefik y HAProxy, el pipeline de GitHub Actions y una tabla de averías. Para el servicio en sí, [Quadlets](../docker/quadlets.md).
