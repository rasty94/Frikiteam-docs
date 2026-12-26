---
title: "Certificados TLS: cuál pedir y cómo no enterarte tarde de que ha caducado"
description: "DV, OV o EV, HTTP-01 o DNS-01, y la renovación, que es donde falla casi todo. Lo que necesitas para poner HTTPS en tus servicios y olvidarte."
updated: 2026-12-26
---

Abres tu servicio una mañana y el navegador te recibe con una pantalla roja. No ha entrado nadie y no se ha roto nada: el certificado caducó anoche.

Sacar un certificado hoy es gratis y se tarda un par de minutos. Lo difícil es que siga siendo válido dentro de un año sin que tengas que acordarte.

## Cuál pedir

Hay tres tipos, y se distinguen por lo que la autoridad comprueba antes de firmar:

- DV: que controlas el dominio. Es automático.
- OV: además, que la organización existe.
- EV: lo mismo, con una revisión más a fondo.

El cifrado es igual en los tres. Y la famosa barra verde con el nombre de la empresa ya no existe: Chrome la retiró de la barra de direcciones [en la versión 77](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/security/ev-to-page-info.md) y ahora ese dato está escondido en el panel de información de la página.

Para un homelab, un blog o casi cualquier API, pide un DV. OV y EV tienen sentido cuando te los exige un contrato o una auditoría.

## Cómo demuestras que el dominio es tuyo

Con Let's Encrypt lo normal es elegir entre dos pruebas.

**HTTP-01** deja un fichero en tu servidor web y Let's Encrypt lo lee por el puerto 80. Si tu servicio es público, es la más sencilla:

```bash
sudo certbot certonly --webroot -w /var/www/html \
  -d example.com -d www.example.com
```

**DNS-01** crea un registro TXT en tu zona. Necesitas que tu proveedor de DNS tenga API, pero a cambio no hay que abrir ningún puerto. Por eso es la buena para lo que solo vive en tu red. También es la única que sirve para comodines:

```bash
sudo certbot certonly --dns-cloudflare \
  --dns-cloudflare-credentials /root/.secrets/cloudflare.ini \
  -d example.com -d '*.example.com'
```

Fíjate en que pido los dos nombres. `*.example.com` cubre `blog.example.com`, pero no `example.com` a secas, ni tampoco `api.blog.example.com`.

> El token de Cloudflare de ese fichero puede cambiar tu DNS. Dale permiso solo sobre esa zona y deja el fichero con permisos `600`.

## La renovación es donde se rompe

Certbot renueva solo. Lo que no hace, si no se lo dices, es avisar a tu servidor web, que puede seguir sirviendo el certificado viejo que tiene en memoria. Se arregla con un *deploy hook*, que solo se ejecuta cuando la renovación ha ido bien:

```bash
sudo certbot renew --deploy-hook "systemctl reload nginx"
```

Antes de darlo por hecho, ensáyalo con `sudo certbot renew --dry-run`.

Esto va a importar cada vez más, porque los certificados duran cada vez menos. Let's Encrypt pasará su perfil por defecto de 90 a 64 días el 10 de febrero de 2027, y [llegará a 45 en 2028](https://letsencrypt.org/2025/12/02/from-90-to-45). Si aún renuevas a mano, tienes poco margen.

## Que te avise otro

Let's Encrypt [dejó de mandar correos de caducidad](https://letsencrypt.org/2025/01/22/ending-expiration-emails) en junio de 2025. Si contabas con ellos, ahora mismo no te avisa nadie.

Pregúntale al servidor, y no al fichero del disco, qué certificado está entregando:

```bash
echo | openssl s_client -servername example.com -connect example.com:443 2>/dev/null \
  | openssl x509 -noout -enddate
```

Para no hacerlo a mano, [Uptime Kuma](../monitoring/uptime_kuma.md) vigila la caducidad de cada web que le des de alta.

## Si algo falla

**`unable to get local issuer certificate`.** Tu servidor entrega el certificado sin el intermedio. En Nginx, apunta `ssl_certificate` a `fullchain.pem`, no a `cert.pem`. Es traicionero, porque muchos navegadores lo disimulan y el error solo aparece con `curl` o desde otra aplicación.

**El nombre no coincide.** El dominio que has escrito no está en el certificado. Suele faltar el `www`, o es un subdominio de dos niveles que el comodín no cubre.

**Nginx avisa de que ignora `ssl_stapling`.** Let's Encrypt [apagó OCSP](https://letsencrypt.org/2024/12/05/ending-ocsp) en agosto de 2025. Con sus certificados esas líneas ya no hacen nada y puedes borrarlas.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

Si tienes varios dominios detrás de un balanceador, mira cómo servir [varios certificados con HAProxy](../haproxy/haproxy_multicertificado.md). El detalle que aquí sobra (generar un CSR, HSTS, cifrados, Certificate Transparency) está en la [página de certificados TLS de la documentación](https://docs.frikiteam.es/doc/networking/certificados_tls/).
