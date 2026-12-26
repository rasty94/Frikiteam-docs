---
title: "Contar visitas sin cookies: Plausible en tu servidor y lo que te toca mantener"
description: "Montar Plausible Community Edition con el repositorio oficial, detrás de tu proxy, y saber qué copiar, qué actualizar y qué no trae frente al servicio de pago."
updated: 2026-12-26
---

Tienes una web pequeña y quieres saber qué se lee y de dónde llega la gente. Google Analytics te lo dice, a cambio de cookies, un aviso de consentimiento y un panel mucho más grande que tus preguntas.

[Plausible](https://plausible.io/) cuenta visitas sin cookies. Para distinguir visitantes genera un identificador a partir de la IP y el navegador con una sal que [se borra cada 24 horas](https://plausible.io/data-policy). Según sus autores no hace falta banner de consentimiento; si tu caso es delicado, confírmalo con quien lleve la parte legal.

## Antes de decidir

Puedes pagar su servicio o instalar la Community Edition, que es gratis y libre. La versión en tu servidor [sale dos veces al año](https://plausible.io/self-hosted-web-analytics), filtra peor los bots y no trae embudos ni recorridos de usuario, entre otras cosas. Las actualizaciones, las copias y las caídas son tuyas.

Si solo quieres las cifras y no te apetece mantener otra base de datos, paga. Si ya tienes un servidor con Docker y lo cuidas, adelante. Piden al menos 2 GB de RAM y un procesador con SSE 4.2 o NEON, por ClickHouse.

## Instalarlo

El [repositorio oficial](https://github.com/plausible/community-edition) trae el `compose.yml` hecho. Clona una versión concreta:

```bash
git clone -b v3.2.2 --single-branch https://github.com/plausible/community-edition plausible-ce
cd plausible-ce
```

Que sea la 3.2.2 o posterior. Esa versión [corrige una ejecución remota de código](https://github.com/plausible/analytics/releases/tag/v3.2.2) presente desde la 2.1.0.

La configuración va en un fichero `.env`:

```bash
echo "BASE_URL=https://stats.example.com" >> .env
echo "SECRET_KEY_BASE=$(openssl rand -base64 48)" >> .env
echo "HTTP_PORT=8000" >> .env
chmod 600 .env
```

El `compose.yml` no publica ningún puerto. Si ya tienes un proxy inverso en la máquina, abre el 8000 solo en local con un `compose.override.yml`:

```yaml
services:
  plausible:
    ports:
      - 127.0.0.1:8000:8000
```

Sin el `127.0.0.1` delante, el panel quedaría expuesto a internet en claro, y Docker suele saltarse las reglas de `ufw`. Con Caddy, el proxy son tres líneas:

```caddyfile
stats.example.com {
    reverse_proxy localhost:8000
}
```

Arranca y entra en tu dominio:

```bash
docker compose up -d
```

La primera vez te pide crear una cuenta. Hazlo en cuanto esté en línea. A partir de ahí el registro queda limitado a invitaciones, que es el valor por defecto.

Esta receta está sin probar en un servidor: sigue la guía del repositorio y su wiki.

## Ponerlo en tu web

Añade el sitio en el panel y te dará un fragmento de código para el `<head>`. Copia el que te muestre tu instancia, no uno de un tutorial. Si tu web es de MkDocs Material, se pega en un parcial de analítica personalizada; la [documentación lo explica](https://squidfunk.github.io/mkdocs-material/setup/setting-up-site-analytics/).

## Lo que hay que copiar

Hay dos bases de datos y es fácil confundirlas. PostgreSQL guarda cuentas y sitios. Las visitas están en ClickHouse. Un volcado como este es útil, pero no salva tus estadísticas:

```bash
docker compose exec -T plausible_db pg_dump -U postgres plausible_db > plausible.sql
```

Para las visitas, lo más sencillo en una instalación pequeña es incluir los volúmenes de Docker en la copia de la máquina, con los contenedores parados. Y prueba a restaurarla una vez.

Para actualizar no basta con `docker compose pull`, porque la versión está fijada. Sigue la [guía de actualización](https://github.com/plausible/community-edition/wiki/Upgrade) y suscríbete a las [releases](https://github.com/plausible/analytics/releases) en GitHub, que es como te enterarás del siguiente parche de seguridad.

## Para seguir

La integración con MkDocs, los eventos personalizados y la configuración de Nginx están en la [página completa de la documentación](https://docs.frikiteam.es/doc/monitoring/plausible_analytics/). Para saber si la web está caída, que es otra pregunta, mira [Uptime Kuma](uptime_kuma.md).
