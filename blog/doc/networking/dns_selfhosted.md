---
title: "DNS propio en casa: un resolutor, una zona y ningún /etc/hosts a mano"
description: "Cómo montar el DNS de tu red con Unbound y BIND, por qué conviene separarlos y los fallos que dejan a todos sin resolver."
updated: 2026-12-26
---

Mueves un servicio a otra IP y media casa sigue apuntando a la vieja. El portátil tiene una línea en `/etc/hosts` que ya ni recordabas, el router guarda otra, y el NAS va por libre. O el DNS de tu operador se cae un rato y parece que no hay internet, aunque la línea funcione.

Se arregla con DNS propio. Lo que conviene saber antes de empezar es que "un DNS" son dos trabajos distintos.

## Dos servicios, no uno

El resolutor es a quien preguntan tus equipos. Sabe buscar cualquier nombre y guarda las respuestas en caché. El autoritativo es el dueño de tu zona interna: contesta solo por sus nombres y es donde los editas.

Puedes meter los dos en un mismo programa, y en una red pequeña funciona. Yo los separaría igual. Un autoritativo no debe buscar nada para nadie, un resolutor no debe estar abierto a internet, y así cada uno se configura cerrado. Además, tocar un registro no te obliga a reiniciar lo que da servicio a toda la casa.

En los ejemplos, el resolutor es `192.168.10.2` (Unbound), el autoritativo `192.168.10.3` (BIND) y la zona, `lab.ejemplo.org`.

## El resolutor

En Debian o Ubuntu, instala `unbound` y deja esto en un fichero propio:

```yaml
# /etc/unbound/unbound.conf.d/resolutor.conf
server:
    interface: 127.0.0.1
    interface: 192.168.10.2
    access-control: 127.0.0.0/8 allow
    access-control: 192.168.10.0/24 allow
    private-address: 192.168.0.0/16
    private-domain: "lab.ejemplo.org"
    # solo si ejemplo.org está firmado con DNSSEC y tu zona interna no
    domain-insecure: "lab.ejemplo.org"

stub-zone:
    name: "lab.ejemplo.org."
    stub-addr: 192.168.10.3
```

Parece YAML y no lo es, es el formato de Unbound. `access-control` decide quién puede preguntar: sin la línea de tu red, los clientes reciben `REFUSED`. `private-address` descarta respuestas de fuera que apunten a IPs privadas, y `private-domain` hace la excepción con tu zona. Y `stub-zone` es [lo que toca cuando el destino es un autoritativo](https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound.conf.html); `forward-zone` está pensado para reenviar a otro resolutor.

Antes de reiniciar, siempre `unbound-checkconf`. Un fichero roto deja la red sin DNS.

## La zona

En BIND, lo importante es `recursion no`:

```text
// /etc/bind/named.conf.options
options {
    directory "/var/cache/bind";
    listen-on { 192.168.10.3; };
    recursion no;
    allow-query { 192.168.10.0/24; };
    allow-transfer { none; };
};

// /etc/bind/named.conf.local
zone "lab.ejemplo.org" {
    type primary;
    file "/etc/bind/zones/db.lab.ejemplo.org";
};
```

Y la zona es un fichero de texto:

```text
$TTL 1h
@   IN  SOA ns1.lab.ejemplo.org. hostmaster.lab.ejemplo.org. (
            2026122601  ; serial
            1h 15m 1w 5m )

    IN  NS  ns1.lab.ejemplo.org.

ns1     IN  A     192.168.10.3
nas     IN  A     192.168.10.20
grafana IN  CNAME nas
```

Dos cosas se rompen una y otra vez. Un nombre completo sin punto final se completa con la zona, así que acabas con `ns1.lab.ejemplo.org.lab.ejemplo.org`. Y el serial tiene que subir en cada cambio, o el día que añadas un secundario se quedará con los datos viejos.

```bash
named-checkzone lab.ejemplo.org /etc/bind/zones/db.lab.ejemplo.org
sudo rndc reload
dig @192.168.10.2 nas.lab.ejemplo.org +short
```

Si cambias un registro y los clientes siguen viendo el anterior, es la caché del resolutor. Con el [control remoto de Unbound](https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound-control.html) activado, `unbound-control flush nas.lab.ejemplo.org` la limpia.

## No llames a tu red .local

Es la trampa más desconcertante. `.local` está reservado para mDNS, y macOS, Avahi o `systemd-resolved` preguntan esos nombres por multicast, sin pasar por tu DNS. Resultado: `dig nas.local` responde y `ping nas.local` tarda o falla.

Usa un subdominio de un dominio tuyo. Si no tienes, está [`home.arpa`](https://www.rfc-editor.org/rfc/rfc8375), reservado para esto. Con Unbound añade `local-zone: "home.arpa." nodefault`, porque por defecto contesta esa zona él mismo.

## Repartirlo, y que no sea uno solo

El DHCP es quien dice a los equipos a quién preguntar. Con dnsmasq:

```ini
dhcp-option=option:dns-server,192.168.10.2,192.168.10.5
dhcp-option=option:domain-search,lab.ejemplo.org
```

Fíjate en que van dos. El `192.168.10.5` es un segundo Unbound, idéntico, en otra máquina. No hay nada que replicar. Y si tu DNS vive en una VM de un clúster, deja los nodos también en `/etc/hosts`: un clúster que necesita DNS para arrancar el DNS es un mal sitio donde estar.

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

Para que tus servicios internos tengan HTTPS válido con ese dominio, mira los [certificados TLS](certificados_tls.md). El secundario con TSIG, PowerDNS, split-horizon y la integración con Proxmox y Kubernetes están en la [página completa de DNS propio](https://docs.frikiteam.es/doc/networking/dns_selfhosted/).
