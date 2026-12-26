---
title: "From uvicorn --reload to a service that restarts itself: FastAPI in a container"
description: "A two-stage image, a health check that does not make outages worse, the real client IP behind the proxy and a Quadlet so systemd looks after the API."
updated: 2026-12-26
---

The API works on your laptop with `uvicorn app.main:app --reload`. You copy it to the server and the questions the tutorial never answered show up: who starts it after a reboot, how the proxy knows it is ready, why every client has the same IP in the logs.

Let's solve it with one machine, Podman and a proxy in front. No Kubernetes yet.

## An image that leaves the kitchen behind

Your project needs very little: the code in `app/` and a `requirements.txt` with pinned versions, `fastapi` and `uvicorn` included. Without versions, the image you rebuild next month will be a different one.

The image is built in two stages. The first installs the dependencies into a virtual environment and the second copies only that environment and the code.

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

`CMD` is a list on purpose. That way the stop signal reaches uvicorn and it shuts down cleanly; written as a plain line, a shell receives it and the container ends up being killed. `--host 0.0.0.0` matters too: by default uvicorn only listens inside the container itself.

```bash
podman build -t localhost/miapi:1.0.0 .
```

## Two different questions about health

A `/health` that always returns 200 only says the process answers. It pays to separate "is it still alive?" from "can it serve requests?".

```python
from fastapi import FastAPI, Response, status

app = FastAPI()


@app.get("/livez")
def livez():
    return {"status": "alive"}


@app.get("/readyz")
def readyz(response: Response):
    if not db_is_reachable():  # your real check
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded"}
    return {"status": "ready"}
```

`/livez` is for deciding whether to restart, and it should not look at anything external. `/readyz` is for the proxy to stop sending traffic. Mix them up and when the database goes down you keep restarting an API that had nothing wrong with it, adding one incident to the one you already had.

## Let systemd handle it

With a [Quadlet](../docker/quadlets.md), the container becomes one more service, with its restarts and its logs in `journalctl`. Create `~/.config/containers/systemd/miapi.container`:

```ini
[Unit]
Description=FastAPI API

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

The last line is the one people forget. Without it, a user service does not start until somebody logs in. `Notify=healthy` stops systemd from considering the API started until the health check passes; it depends on the Podman version, so check the [Quadlet documentation](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) if yours rejects it.

The port only listens on `127.0.0.1`. The API is reached through the proxy.

## The client IP

uvicorn reads the `X-Forwarded-*` headers, but [only when they come from an IP it trusts](https://uvicorn.dev/settings/), and out of the box that list is localhost itself. With a container, the proxy almost never arrives from there, which is why you see the same address on every request.

Look at which IP shows up in the logs and declare it in the `[Container]` section:

```ini
Environment=FORWARDED_ALLOW_IPS=10.89.0.1
```

Use yours, not that one. It accepts several, comma separated, and ranges. It is tempting to write `*`, and that is only reasonable if nobody but the proxy can reach the container; otherwise anyone can make up their IP.

If you also publish the API under a path such as `/api`, tell it with `--root-path`, or the `/docs` page will ask for the OpenAPI schema where it is not.

## How many workers?

Start with one and measure. Each worker loads the whole application, so four workers with a large model in memory are four copies of the model. If you have spare cores and a single machine, `--workers` is enough; there is no need to put gunicorn in front. If you want gunicorn anyway, the [worker that shipped inside uvicorn is deprecated](https://uvicorn.dev/deployment/) and now lives in the `uvicorn-worker` package.

And before adding processes, make sure you do not have a blocking call inside an `async` route. More workers will not fix that.

These files have not been tested end to end on a server: they come from the FastAPI, uvicorn and Podman documentation.

## Keep going

The [full FastAPI page](https://docs.frikiteam.es/en/doc/programming/fastapi/) adds the Traefik and HAProxy examples, the GitHub Actions pipeline and a troubleshooting table. For the service itself, [Quadlets](../docker/quadlets.md).
