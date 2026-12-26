---
title: "DNSSEC: qué te protege, cómo activarlo y cómo no quedarte sin dominio"
description: "Firmar tu dominio con DNSSEC en un proveedor gestionado o con BIND, comprobar que funciona y desactivarlo sin romper la resolución."
updated: 2026-12-26
---

Alguien pregunta por la IP de tu web y recibe una respuesta. ¿Cómo sabe que es la tuya y no una que le han colado por el camino a su resolutor? Con el DNS de siempre, no lo sabe.

DNSSEC añade una firma a las respuestas. Tu zona firma sus registros, el dominio de arriba (`.com`, `.es`) guarda una huella de tu clave, y así hasta la raíz. Un resolutor que valida recorre esa cadena y, si algo no cuadra, se niega a contestar.

## Lo que no hace

No cifra nada. Quien mire el tráfico sigue viendo qué preguntas. Tampoco protege el último tramo, entre tu equipo y el resolutor: para eso están DNS over TLS o sobre HTTPS. Y no sustituye al certificado de tu web.

Lo que evita es que te envenenen la caché con una respuesta falsa. Merece la pena en un dominio público, sobre todo si de él cuelgan correo o servicios que otros usan, siempre que tengas claro cómo se desactiva.

## Si tu DNS lo lleva un proveedor

Es lo más fácil, y lo que elegiría si ya usas uno que lo soporte. En [Cloudflare](https://developers.cloudflare.com/dns/dnssec/), por ejemplo, activas DNSSEC en los ajustes de DNS y te da un registro DS. Ese DS se copia en el panel de tu registrador, que es quien lo publica en la zona de arriba. Las claves y las refirmas las lleva el proveedor.

El paso del registrador es el que se olvida. Sin DS, tu zona está firmada pero nadie tiene motivos para comprobarlo.

## Si sirves tu zona con BIND

Desde BIND 9.16 no hace falta generar claves ni firmar a mano. Se declara una política:

```bind
zone "example.com" {
    type primary;
    file "/var/lib/bind/db.example.com";
    dnssec-policy default;
    inline-signing yes;
};
```

[`dnssec-policy`](https://bind9.readthedocs.io/en/latest/dnssec-guide.html) crea la clave, firma la zona y renueva las firmas. La política `default` usa una sola clave ECDSAP256SHA256 que no caduca. En Debian, pon el fichero en `/var/lib/bind`: `named` necesita escribir al lado la versión firmada.

```bash
sudo rndc reconfig
sudo rndc dnssec -status example.com
dig @127.0.0.1 example.com DNSKEY | dnssec-dsfromkey -f - example.com
```

El último comando imprime el DS que tienes que llevar al registrador. Hazlo cuando el servidor ya esté contestando con la zona firmada, no antes.

## Comprueba que valida

Pregunta a un resolutor que valide y busca la marca `ad` (datos autenticados) en la cabecera:

```bash
dig @1.1.1.1 example.com SOA +dnssec
```

Si en `flags` aparece `ad`, la cadena está completa. Para ver el caso contrario, `dig @1.1.1.1 www.dnssec-failed.org` pide un dominio roto a propósito y tiene que devolver `SERVFAIL`.

Si eres tú quien lleva el resolutor, el paquete de Unbound en Debian ya valida. En BIND es `dnssec-validation auto;`.

## Cómo se rompe

El fallo de DNSSEC es total. Un DS que no corresponde a tus claves, o unas firmas caducadas, y para los resolutores que validan tu dominio deja de existir: web, correo y todo lo demás. Desde un resolutor sin validación seguirá funcionando, y eso despista mucho al diagnosticar. `dig +cd` (sin comprobación) contra uno que valida te lo aclara: si con `+cd` responde y sin él no, el problema es DNSSEC.

Hay dos momentos delicados. El primero es cambiar de proveedor de DNS con el DS antiguo todavía publicado. El segundo, desactivar DNSSEC en el orden equivocado.

> Para quitarlo, primero borra el DS en el registrador y espera a que caduque su TTL (mira `dig DS example.com`, suele ser cosa de uno o dos días). Solo entonces deja de firmar. Al revés te quedas sin resolución.

Antes de migrar de proveedor, el mismo orden: fuera DS, esperar, mover, volver a firmar.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

Si todavía no tienes tu zona montada, empieza por el [DNS propio](dns_selfhosted.md). Los tipos de registro, NSEC3 y la rotación de claves están en la [página de DNSSEC de la documentación](https://docs.frikiteam.es/doc/networking/dnssec/).
