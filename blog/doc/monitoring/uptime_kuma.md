---
title: "Uptime Kuma: entérate de que tu web está caída antes de que te escriban"
description: "Montar Uptime Kuma 2 en una máquina aparte, elegir el monitor adecuado, vigilar las copias nocturnas y asegurarte de que el aviso llega."
updated: 2026-12-26
---

Te enteras de que el servicio está caído porque alguien te manda un mensaje. Montar métricas, paneles y alertas para saber si una web responde es demasiado, y un `curl` en el cron no avisa a nadie ni guarda histórico.

Uptime Kuma cubre ese hueco: una aplicación con interfaz web que comprueba cada cierto tiempo si las cosas contestan y te avisa cuando dejan de hacerlo. No te dirá por qué la CPU está al 100 %. Para eso están las [métricas](observability_stack.md). Yo lo uso junto con Zabbix, Nagios y Checkmate, que me avisan de memoria, red y demás.

## Ponlo en otro sitio

Antes del contenedor, decide dónde va. Si corre en la misma máquina que lo que vigila y esa máquina se cae, se lleva al vigilante y nadie avisa. Otra máquina, otra red o incluso otro proveedor.

```yaml
services:
  uptime-kuma:
    image: louislam/uptime-kuma:2
    container_name: uptime-kuma
    restart: unless-stopped
    volumes:
      - ./uptime-kuma-data:/app/data
    ports:
      - "127.0.0.1:3001:3001"
```

El puerto solo escucha en local para que lo publique tu [proxy con TLS](../traefik/traefik_base.md). El proxy tiene que reenviar WebSocket; si la página carga y se queda en «conectando», es eso. La carpeta de datos debe estar en disco local, porque [sobre NFS la base SQLite puede corromperse](https://github.com/louislam/uptime-kuma/wiki/%F0%9F%94%A7-How-to-Install).

Si tienes una instalación 1.x, no cambies la etiqueta a la ligera. La [migración a la 2](https://github.com/louislam/uptime-kuma/wiki/Migration-From-v1-To-v2) convierte el histórico, puede tardar horas y no se debe interrumpir. Copia antes el directorio de datos.

El primer usuario que entre se queda con el administrador, así que créalo antes de exponer nada. Activa después el segundo factor en *Settings → Security*.

## El aviso primero, los monitores después

Configura un canal en *Settings → Notifications* (Telegram, correo, Discord, un webhook) y usa el botón de prueba. Un monitor sin aviso solo sirve para mirarlo.

Márcalo como *Default enabled* para que los monitores nuevos lo usen. Para lo crítico pondría dos canales independientes: si lo que se cae es el servidor de correo, el aviso por correo no llega.

## Qué monitor poner

Para una web o una API, HTTP(s). De paso vigila la caducidad del certificado. Si tu aplicación devuelve un 200 con un error dentro de la página, usa la variante con palabra clave y busca un texto que solo salga cuando todo va bien. Para una base de datos o SSH basta con el puerto TCP.

Pon uno o dos reintentos antes de dar algo por caído. Un paquete perdido no debería despertarte. Y para los reinicios planificados usa una ventana de mantenimiento en vez de pausar monitores a mano, que luego se olvida reactivarlos.

## El backup que dejó de ejecutarse

Es el monitor que más fácil se pasa por alto. Con el tipo *Push* la dirección se invierte: es tu script el que llama a Uptime Kuma al terminar bien, y si pasa el intervalo sin noticias, salta la alarma.

```bash
# Al final del script de backup, solo si todo salió bien
curl -fsS "https://status.ejemplo.com/api/push/<token>?status=up&msg=OK" > /dev/null
```

Una comprobación desde fuera nunca vería que el cron lleva una semana sin ejecutarse.

## Si enseñas el estado a otros

Puedes crear una página pública en `/status/<slug>` con los monitores que elijas. Ponles nombres como «Correo» o «Web» y deja fuera nombres de máquina e IPs.

## Cuida también al vigilante

Todo vive en el directorio de datos, incluidos los tokens de tus canales, así que la copia es material sensible. La forma segura de hacerla es en frío:

```bash
docker compose stop uptime-kuma
tar -czf uptime-kuma-$(date +%F).tar.gz uptime-kuma-data
docker compose start uptime-kuma
```

Sácala de la máquina. Y si puedes, que otro monitor externo vigile a este, porque su silencio se parece mucho a que todo va bien.

## Para seguir

En la [página completa de Uptime Kuma](https://docs.frikiteam.es/doc/monitoring/uptime_kuma/) están las etiquetas de Traefik, la integración con Prometheus y la tabla de errores. Para las copias que vas a vigilar, mira [restic y Borg](../backups/restic_borg.md).
