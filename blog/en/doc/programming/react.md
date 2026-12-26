---
title: "Your React app builds: how to serve it without 404s or exposed secrets"
description: "Nginx in a container, the route fallback, caching that doesn't leave you on the old version, and where the API URL goes."
updated: 2026-12-26
---

Everything works with `npm run dev`. You put it on a server, browse to `/usuarios/42` with no trouble, hit F5 and get a 404. A little later you find out the API URL points at your laptop.

Neither is a React bug. They happen because what you deploy is very different from what you use while coding: `npm run build` leaves a folder of static files (`dist/` with Vite) and that's it. There is no Node process, only an `index.html` and some assets whose names carry a hash of their content. Any web server will do, as long as you explain two things to it.

## The first: routes that don't exist

The browser knows what `/usuarios/42` is because the router lives in JavaScript. The server looks for a file with that name, doesn't find it and answers 404. The fix is to have it serve `index.html` when there is no file and let the router take over.

## The second: what can be cached

Files under `assets/` can be kept for a year, because when they change, their name changes. `index.html` is what points at them, so the browser must always ask whether there is a new one. Do it the other way round and you'll have users on last week's version.

All of it in `nginx.conf`:

```nginx
server {
    listen 80;
    root /usr/share/nginx/html;

    add_header_inherit merge;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    location /assets/ {
        add_header Cache-Control "public, max-age=31536000, immutable";
    }

    location = /index.html {
        add_header Cache-Control "no-cache";
    }

    location = /config.js {
        add_header Cache-Control "no-store";
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

The `add_header_inherit merge` line avoids a classic nginx surprise: an `add_header` inside a `location` wipes all the ones above, and the security headers vanish exactly where you set the cache one. The directive exists [since version 1.29.3](https://nginx.org/en/docs/http/ngx_http_headers_module.html#add_header_inherit); with an older one you have to repeat the headers in every block.

The `assets/` cache has no `always` on purpose. With it, a passing 404 during a deploy would also be kept for a year.

If the API hangs off the same domain, add its `location /api/` with the `proxy_pass`. Forget it and a mistyped API route returns the application's HTML with a 200, and the console shows a `SyntaxError` while reading the JSON.

## The API URL

Vite [replaces](https://vite.dev/guide/env-and-mode.html) `import.meta.env.VITE_API_URL` with its value at build time. It ends up written inside the JavaScript, and that has two consequences.

The first is serious: anything you put in a `VITE_` variable can be read by anyone. A third-party service key in there is a published key. If it has already happened, rebuilding is not enough; rotate it and move that call to the backend.

The second is awkward: the image you tested in staging is no good for production, because it carries the other URL inside. You fix it by reading the configuration when the container starts. Create `40-config.sh`:

```sh
#!/bin/sh
set -eu
cat > /usr/share/nginx/html/config.js <<CONF
window.APP_CONFIG = { apiUrl: "${API_URL}" };
CONF
```

In `index.html`, load `<script src="/config.js"></script>` before the main script and read `window.APP_CONFIG.apiUrl` in your code. It is still public; the only thing that changes is when it gets written.

## The image

```dockerfile
FROM node:lts-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --chmod=755 40-config.sh /docker-entrypoint.d/
```

The official nginx image runs whatever it finds in `/docker-entrypoint.d/` at startup, but only if it is executable. Node stays in the first stage and never reaches production.

Next to it, a `.dockerignore`:

```text
node_modules
dist
.git
.env*
```

Without it, `COPY . .` puts your machine's modules into the image and, worse, your `.env` files.

```bash
docker build -t mi-app .
docker run --rm -p 8080:80 -e API_URL=https://api.example.com mi-app
```

Check with `curl` against the container, because reading the configuration misleads:

```bash
curl -sI http://localhost:8080/usuarios/42
curl -sI http://localhost:8080/config.js
```

The first must answer 200 and both must carry `X-Content-Type-Options`. The files on this page have not been built or run, so don't skip that check.

TLS is still missing, and it belongs in the proxy in front, whether [Traefik](../traefik/traefik_base.md) or [HAProxy](../haproxy/haproxy_base.md). And if you're still torn between this and server rendering: without a clear need for SEO or users on slow networks, I'd stick with static files. A Node process is something you have to watch.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Where to go next

The [full React in production page](https://docs.frikiteam.es/en/doc/programming/react/) adds the CI pipeline, bundle size and the failure table. To build smaller and faster images, see [image optimization](../docker/docker_optimizations.md).
