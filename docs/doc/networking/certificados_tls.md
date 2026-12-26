---
title: Certificados TLS
tags: ['networking', 'encryption', 'best-practices']
description: Tipos de validación (DV, OV, EV), cadenas de confianza y buenas prácticas de configuración.
updated: 2026-12-26
difficulty: intermediate
estimated_time: 16 min
category: Redes
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Fundamentos de redes"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Certificados TLS

Los certificados TLS (Transport Layer Security) permiten autenticar servidores y cifrar sus comunicaciones. Este documento cubre los tipos de validación, las cadenas de confianza y la configuración.

## Conceptos Básicos de TLS

### ¿Qué es un Certificado TLS?

Un certificado TLS es un documento digital que vincula una clave pública con una identidad (dominio, organización). La clave del certificado autentica al servidor durante el saludo TLS; el tráfico se cifra con claves de sesión simétricas.

### Componentes de un Certificado

- **Subject:** identidad del titular (CN, O, OU, etc.)
- **Issuer:** autoridad certificadora (CA)
- **Validity Period:** fechas de validez
- **Public Key:** clave pública del titular
- **Signature:** firma digital de la CA
- **Extensions:** información adicional (SAN, etc.)

## Tipos de Validación

Los tres tipos cifran igual. Cambia lo que la CA comprueba antes de firmar.

### DV (Domain Validation)

- **Validación:** solo el control del dominio
- **Proceso:** automático con ACME (HTTP-01, DNS-01 o TLS-ALPN-01)
- **Coste:** gratuito con Let's Encrypt

```bash
# DV con Let's Encrypt (HTTP-01)
certbot certonly --webroot -w /var/www/html -d example.com

# Con DNS-01 (necesario para comodines)
certbot certonly --dns-cloudflare \
  --dns-cloudflare-credentials /root/.secrets/cloudflare.ini \
  -d example.com -d '*.example.com'
```

### OV (Organization Validation)

- **Validación:** control del dominio e identidad de la organización
- **Proceso:** la CA verifica los datos legales antes de emitir

### EV (Extended Validation)

- **Validación:** como OV, con una verificación más estricta de la entidad
- **En el navegador:** no hay distintivo especial en la barra de direcciones; Chrome lo movió al panel de información de la página [en la versión 77](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/security/ev-to-page-info.md)

El candado tampoco indica que un sitio sea de fiar: Chrome [sustituyó ese icono en la versión 117](https://blog.chromium.org/2023/05/an-update-on-lock-icon.html) para evitar esa confusión.

## Cadenas de Certificado

### Estructura de la Cadena

```
Root CA
├── Intermediate CA 1
│   ├── Intermediate CA 2
│   │   └── Server Certificate
│   └── Server Certificate
└── Server Certificate
```

- **Root:** autofirmado, está en el almacén de confianza del sistema o del navegador y tiene validez larga.
- **Intermediate:** firmado por la raíz (o por otro intermedio); es quien firma los certificados de servidor.
- **Servidor (leaf):** el de tu dominio; los nombres van en SAN.

### Cuánto dura un certificado

La [norma del CA/Browser Forum](https://cabforum.org/working-groups/server/baseline-requirements/requirements/) limita los certificados públicos a 200 días desde el 15 de marzo de 2026, a 100 desde marzo de 2027 y a 47 desde marzo de 2029. Let's Encrypt emite hoy a 90 días, pasará su perfil por defecto a 64 el 10 de febrero de 2027 y [a 45 el 16 de febrero de 2028](https://letsencrypt.org/2025/12/02/from-90-to-45).

### Configuración de Cadena Completa

#### Apache

```apache
# Desde Apache 2.4.8, el intermedio va en el mismo fichero
SSLCertificateFile /etc/ssl/certs/fullchain.pem
SSLCertificateKeyFile /etc/ssl/private/example.com.key
```

#### Nginx

```nginx
server {
    listen 443 ssl;
    http2 on;    # nginx 1.25.1+
    server_name example.com;

    ssl_certificate /etc/ssl/certs/fullchain.pem;
    ssl_certificate_key /etc/ssl/private/example.com.key;
}
```

#### Verificar Cadena

```bash
# Ver contenido del certificado
openssl x509 -in example.com.crt -text -noout

# Verificar la cadena (chain.pem contiene los intermedios)
openssl verify -untrusted chain.pem example.com.crt

# Probar conexión TLS
openssl s_client -connect example.com:443 -servername example.com
```

## Gestión de Certificados

### Generación de CSR

Con ACME no hace falta: certbot genera la clave y el CSR. Para una CA tradicional, con clave ECDSA:

```bash
# Clave privada ECDSA P-256
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out example.com.key

# CSR con SAN
cat > san.cnf << EOF
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = ES
ST = Madrid
L = Madrid
O = Example Corp
CN = example.com

[v3_req]
keyUsage = digitalSignature
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = example.com
DNS.2 = www.example.com
DNS.3 = api.example.com
EOF

openssl req -new -key example.com.key -out example.com.csr -config san.cnf
```

Con clave RSA (`openssl genrsa -out example.com.key 2048`) usa `keyUsage = digitalSignature, keyEncipherment`. La CA decide qué extensiones acaban en el certificado.

### Renovación Automática

La mayoría de paquetes de certbot ya programan `certbot renew` (con un temporizador de systemd o cron). Lo que suele faltar es recargar el servidor web. Cualquier ejecutable en `/etc/letsencrypt/renewal-hooks/deploy/` [se lanza tras cada renovación correcta](https://eff-certbot.readthedocs.io/en/stable/using.html):

```bash
printf '#!/bin/sh\nsystemctl reload nginx\n' | sudo tee /etc/letsencrypt/renewal-hooks/deploy/reload-nginx
sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/reload-nginx

# Ensayar la renovación
sudo certbot renew --dry-run
```

## Configuraciones Seguras

### Protocolos y cifrados

Estos son los valores del perfil intermedio de [Mozilla](https://ssl-config.mozilla.org/), que sirven tanto con certificados ECDSA como RSA:

```nginx
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305;
ssl_prefer_server_ciphers off;
```

Si todos tus clientes hablan TLS 1.3, el perfil moderno se queda en `ssl_protocols TLSv1.3;`. TLS 1.0 y 1.1 están [declarados obsoletos](https://www.rfc-editor.org/rfc/rfc8996): no los actives.

### OCSP Stapling

Let's Encrypt [apagó su servicio OCSP](https://letsencrypt.org/2024/12/05/ending-ocsp) en agosto de 2025: con sus certificados, `ssl_stapling` no hace nada y puedes quitarlo. Solo tiene sentido si tu CA publica una URL de OCSP en el certificado. Compruébalo así (sin salida significa que no hay):

```bash
openssl x509 -noout -ocsp_uri -in cert.pem
```

### HSTS (HTTP Strict Transport Security)

```nginx
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
```

`includeSubDomains` obliga a que todos los subdominios sirvan HTTPS, y el navegador lo recuerda durante el `max-age`. Empieza con un valor corto. `preload` y la [lista de precarga](https://hstspreload.org/) son difíciles de deshacer.

### HPKP (Public Key Pinning), obsoleto

HPKP está retirado de los navegadores. Usa Certificate Transparency para detectar emisiones indebidas.

## Monitoreo y Alertas

Let's Encrypt [ya no envía correos de caducidad](https://letsencrypt.org/2025/01/22/ending-expiration-emails), así que la vigilancia es cosa tuya.

### Verificación de Certificados

```bash
# Verificar expiración
openssl x509 -enddate -noout -in cert.pem

# Verificar con servidor remoto
echo | openssl s_client -servername example.com -connect example.com:443 2>/dev/null | openssl x509 -noout -dates
```

Para revisar la configuración de un servidor público está el [test de SSL Labs](https://www.ssllabs.com/ssltest/).

### Script de Monitoreo

```python
import socket
import ssl
import time


def days_left(hostname, port=443):
    context = ssl.create_default_context()
    with socket.create_connection((hostname, port), timeout=10) as sock:
        with context.wrap_socket(sock, server_hostname=hostname) as conn:
            cert = conn.getpeercert()
    return int((ssl.cert_time_to_seconds(cert["notAfter"]) - time.time()) // 86400)


# Un certificado caducado o no válido lanza ssl.SSLCertVerificationError
print(days_left("example.com"))
```

### Alertas con Nagios/Icinga

```bash
# Plugin check_ssl_cert
/usr/lib/nagios/plugins/check_ssl_cert -H example.com -w 30 -c 7
```

## Problemas Comunes y Soluciones

### 1. Problemas de cadena

**Error:** `unable to get local issuer certificate`

**Solución:** servir los certificados intermedios (`fullchain.pem`)

### 2. El dominio no coincide

**Error:** `hostname mismatch`

**Solución:** comprobar que el nombre está en el SAN

### 3. Certificado caducado

**Error:** `certificate has expired`

**Solución:** renovar y recargar el servicio

## Certificate Transparency

Certificate Transparency (CT) es un sistema de registros públicos para auditar los certificados que emiten las CA. Los certificados incluyen SCT (Signed Certificate Timestamps) como prueba de que se registraron.

```bash
# Ver SCTs en un certificado
openssl x509 -in cert.pem -noout -text | grep -A 5 "CT Precertificate SCTs"

# Ver certificados emitidos para tu dominio
curl "https://crt.sh/?q=example.com&output=json"
```

## Mejores Prácticas

1. Automatiza la emisión y la renovación con ACME, y recarga el servicio con un deploy hook.
2. Vigila la caducidad desde fuera del propio servidor.
3. Protege las claves privadas y sus copias.
4. Usa ECDSA, o RSA de 2048 bits como mínimo.
5. Activa HSTS cuando todo el sitio funcione en HTTPS.

## Referencias

- [RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3](https://www.rfc-editor.org/rfc/rfc8446)
- [RFC 5280: Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile](https://www.rfc-editor.org/rfc/rfc5280)
- [RFC 6962: Certificate Transparency](https://www.rfc-editor.org/rfc/rfc6962)
- [CA/Browser Forum: Baseline Requirements](https://cabforum.org/working-groups/server/baseline-requirements/documents/)
- [RFC 8555: ACME](https://www.rfc-editor.org/rfc/rfc8555)
- [Let's Encrypt: documentación](https://letsencrypt.org/docs/)
- [Certbot: documentación](https://eff-certbot.readthedocs.io/en/stable/)
- [OpenSSL: páginas de manual](https://docs.openssl.org/master/man1/)
- [DNSSEC](dnssec.md)
- [HAProxy Avanzado — Balanceo, TLS y Alta Disponibilidad](../haproxy/haproxy_advanced.md)
- [Traefik](../traefik/traefik_base.md)
- [Kubernetes en homelab: k3s, Ingress y cert-manager](../kubernetes/k3s_ingress_certmanager.md)
