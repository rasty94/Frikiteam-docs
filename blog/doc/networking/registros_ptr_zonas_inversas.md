---
title: "DNS inversa: quién puede cambiar el PTR de tu IP y cómo comprobarlo"
description: "Tu dominio apunta bien a la IP, pero la IP no responde con tu nombre. Por qué el registro PTR no se cambia donde crees y qué pedir a tu proveedor."
updated: 2026-12-26
---

Pones un servidor de correo en un VPS, apuntas `mail.example.com` a su IP y mandas el primer mensaje. Acaba en spam o rebota. Entre las causas posibles hay una que se mira en un minuto: que la IP, preguntada al revés, no conteste con tu nombre.

[Gmail pide DNS directa e inversa válidas](https://support.google.com/a/answer/81126) a todo el que le envía correo, y [Yahoo lo mismo](https://senders.yahooinc.com/best-practices/). La directa es el registro A de siempre. La inversa es el registro PTR, que va de la IP al nombre.

## Compruébalo en las dos direcciones

Primero pregunta quién dice ser la IP y luego a dónde apunta ese nombre:

```bash
dig -x 203.0.113.25 +short       # espera mail.example.com.
dig mail.example.com A +short    # espera 203.0.113.25
```

`203.0.113.25` es una IP reservada para documentación; pon la tuya. Las dos respuestas tienen que cerrar el círculo. Un PTR genérico del proveedor, del estilo de los que llevan la propia IP dentro del nombre, responde a la primera pregunta pero no con tu dominio. Si tienes IPv6 y envías por él, repite con la dirección IPv6 y el registro AAAA.

## Por qué tu zona no sirve

La primera reacción es crear el PTR en el panel DNS del dominio. Puede que hasta te deje, y no cambia nada.

Las consultas inversas no pasan por tu dominio. `dig -x 203.0.113.25` pregunta por `25.113.0.203.in-addr.arpa`, la IP escrita al revés bajo un dominio especial, y esa rama se delega según quién tiene asignado el bloque de direcciones. En un VPS o en la línea de casa, el dueño del bloque es el proveedor.

Así que el PTR se cambia donde él te deje: un campo «reverse DNS» o «rDNS» junto a la IP en su panel, o un ticket. Antes de pedirlo, crea el registro A y espera a que resuelva, porque algunos paneles lo comprueban y rechazan el cambio si no coincide. Pide un solo nombre por IP, el que use tu servidor de correo al presentarse.

Para saber quién manda en la zona:

```bash
dig -x 203.0.113.25 +trace
```

Las últimas líneas `NS` son los servidores que responden por ese bloque.

## Cuando la zona sí es tuya

En tu red privada el bloque es tuyo, así que la zona inversa la sirve tu propio DNS. Para `192.168.1.0/24` en BIND, se declara la zona con los tres primeros octetos al revés:

```
zone "1.168.192.in-addr.arpa" {
    type primary;
    file "/etc/bind/zones/db.192.168.1";
};
```

Y dentro del fichero cada registro lleva solo el último octeto. El punto final del nombre es obligatorio; sin él, BIND le añade la zona detrás.

```
$TTL 86400
@   IN SOA ns1.example.com. admin.example.com. (
        2026122601 3H 1H 1W 1D )
    IN NS  ns1.example.com.
10  IN PTR nas.example.com.
```

```bash
sudo named-checkzone 1.168.192.in-addr.arpa /etc/bind/zones/db.192.168.1
```

Valida así antes de recargar, y sube el número de serie en cada cambio.

Si tienes un bloque público propio más pequeño que un `/24`, la delegación necesita el truco de la [RFC 2317](https://www.rfc-editor.org/rfc/rfc2317), que tiene que montar tu proveedor contigo.

Un PTR correcto no basta para que el correo llegue: es el requisito previo. La configuración de esta página no está probada en un servidor.

## Para seguir

El siguiente paso para el correo es [SPF, DKIM y DMARC](spf_dkim_dmarc.md). Los ejemplos para IPv6 (`ip6.arpa`), PowerDNS y Windows DNS están en la [página completa de registros PTR](https://docs.frikiteam.es/doc/networking/registros_ptr_zonas_inversas/).
