---
title: "Que nadie mande correo con tu dominio: SPF, DKIM y DMARC en orden"
description: "Cualquiera puede escribir tu dirección en el remitente. Tres registros DNS para que quien recibe lo detecte, y cómo endurecerlos sin perder tu propio correo."
updated: 2026-12-26
---

Te llega una respuesta a un correo que no has escrito. Alguien está mandando mensajes con tu dominio en el remitente, y no ha tenido que entrar en tu servidor para hacerlo: el correo permite poner ahí lo que se quiera.

Lo que se puede hacer es publicar en tu DNS cómo reconocer el correo legítimo. Son tres piezas, y el orden en que las pones importa.

## SPF: desde dónde envías

Un registro TXT en la raíz del dominio con los servidores autorizados. Si envías con Google Workspace:

```bind
example.com.  IN TXT "v=spf1 include:_spf.google.com -all"
```

Antes de escribirlo, haz inventario. La web que manda el formulario de contacto, el servicio de boletines, la impresora que envía escaneos: lo que falte, fallará. Cada proveedor te dice qué `include` añadir. Solo puede haber un registro SPF por dominio, así que todo va en la misma línea. Termina con `~all` (sospechoso) mientras dudes, y con `-all` (rechazar) cuando estés seguro de la lista.

## DKIM: que el mensaje va firmado

El servidor que envía firma cada mensaje con una clave privada y tú publicas la pública en `selector._domainkey.example.com`. En Google Workspace o Microsoft 365 la clave se genera desde su panel y solo tienes que copiar el registro y activar la firma. En tu propio Postfix lo habitual es OpenDKIM:

```bash
opendkim-genkey -s selector -d example.com
```

Te deja `selector.private`, que no sale del servidor, y `selector.txt`, con el registro para el DNS. Cuando esté publicado y OpenDKIM configurado, compruébalo:

```bash
opendkim-testkey -d example.com -s selector -vvv
```

## DMARC: qué hacer si algo falla

SPF y DKIM por sí solos no miran el remitente que ve la persona. DMARC sí: exige que el dominio del `From:` coincida con el que ha pasado SPF o DKIM, y dice qué hacer si no. Empieza sin castigar a nadie, solo pidiendo informes:

```bind
_dmarc.example.com.  IN TXT "v=DMARC1; p=none; rua=mailto:dmarc@example.com"
```

Durante unas semanas te llegarán resúmenes en XML con las IP que envían en tu nombre y si pasan o fallan. Aquí aparece el servicio que olvidaste en el inventario. Cuando todo lo tuyo pase, sube a `p=quarantine` y más tarde a `p=reject`.

Si sigues una guía antigua, verás que propone subir por porcentajes con `pct=`. La versión actual del estándar, la [RFC 9989](https://www.rfc-editor.org/rfc/rfc9989), lo ha retirado. En su lugar está `t=y`, que pide al receptor aplicar un escalón menos que la política publicada mientras pruebas.

Ojo si usas listas de correo: reenvían tus mensajes modificados, la firma puede dejar de valer y con `p=reject` algunos acabarán rechazados.

## No es opcional si quieres llegar

[Gmail exige SPF o DKIM a cualquier remitente](https://support.google.com/a/answer/81126), y a quien manda más de 5.000 mensajes al día le pide SPF, DKIM y DMARC, aunque sea con `p=none`. Además necesitas que la IP tenga [DNS inversa](registros_ptr_zonas_inversas.md).

Comprueba lo publicado desde fuera:

```bash
dig +short TXT example.com
dig +short TXT selector._domainkey.example.com
dig +short TXT _dmarc.example.com
```

Y envía un mensaje a un buzón externo para leer en sus cabeceras el resultado de `spf`, `dkim` y `dmarc`.

Los registros y comandos de aquí no están probados con un dominio real. Y ten presente el límite: esto protege tu dominio exacto, no impide que alguien registre uno parecido.

## Para seguir

Para que nadie manipule esos registros por el camino está [DNSSEC](dnssec.md). La sintaxis completa, todas las etiquetas y un script para leer los informes están en la [página completa de SPF, DKIM y DMARC](https://docs.frikiteam.es/doc/networking/spf_dkim_dmarc/).
