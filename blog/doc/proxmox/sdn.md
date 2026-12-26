---
title: "La misma red en todos los nodos de Proxmox: VLAN, VXLAN y la trampa de la MTU"
description: "Cómo declarar un segmento una sola vez con el SDN de Proxmox VE, cuándo basta una VLAN, cuándo hace falta VXLAN y por qué SSH se cuelga si olvidas la MTU."
updated: 2026-12-26
---

Añades una VLAN a un clúster de cinco nodos editando cinco `/etc/network/interfaces`. En uno escribes 130 donde iba 30. La máquina virtual funciona perfectamente hasta el día en que migra a ese nodo y se queda sin red.

El SDN de Proxmox VE sirve para que eso no pueda pasar: declaras la red una vez, se guarda en `/etc/pve`, que comparte todo el clúster, y cada nodo genera su configuración a partir de ahí.

## Qué vas a tocar

Son dos piezas. Una zona dice cómo viaja el tráfico entre nodos, y dentro de ella creas VNets, que son los bridges donde enchufas las máquinas.

Antes de empezar, comprueba que `/etc/network/interfaces` de cada nodo tiene la línea `source /etc/network/interfaces.d/*`, porque ahí es donde el SDN [deja lo que genera](https://pve.proxmox.com/pve-docs/chapter-pvesdn.html). Desde Proxmox VE 8.1 los paquetes vienen instalados; en versiones anteriores hay que instalar `libpve-network-perl` a mano.

La misma documentación avisa de que el núcleo del SDN tiene soporte completo, pero el IPAM con DHCP y el enrutado con FRR siguen marcados como vista previa. Con VLAN y VXLAN no dependes de ninguno de los dos.

## Si el switch ya sabe hacerlo, VLAN

Es el caso más común. El bridge físico tiene que ser VLAN-aware en todos los nodos:

```bash
# /etc/network/interfaces
auto vmbr0
iface vmbr0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
    bridge-ports eno1
    bridge-stp off
    bridge-fd 0
    bridge-vlan-aware yes
    bridge-vids 2-4094
```

Luego creas la zona y la VNet en Datacenter → SDN. Por debajo queda así:

```ini
# /etc/pve/sdn/zones.cfg
vlan: lan
	bridge vmbr0
	ipam pve

# /etc/pve/sdn/vnets.cfg
vnet: srv30
	zone lan
	tag 30
	alias Servidores internos
```

Y aquí está el paso que más tiempo hace perder: nada de esto funciona todavía. Lo que editas queda pendiente hasta que pulsas Apply, o lo haces desde la consola:

```bash
pvesh set /cluster/sdn
cat /etc/network/interfaces.d/sdn
qm set 100 --net0 virtio,bridge=srv30
```

Hazlo con todos los nodos encendidos y con quórum. El que falte en ese momento se queda con otra configuración, y no te enterarás hasta que una máquina migre allí.

Si después no hay conectividad, mira primero el trunk del switch. La VLAN 30 tiene que llegar al puerto de cada nodo, y el SDN no configura tu switch.

## Si la red física no puede enterarse, VXLAN

VXLAN mete las tramas dentro de paquetes UDP entre los nodos, así que el segmento existe aunque el switch no sepa nada de él:

```ini
# /etc/pve/sdn/zones.cfg
vxlan: overlay
	peers 10.10.10.1,10.10.10.2,10.10.10.3
	ipam pve
	mtu 1450

# /etc/pve/sdn/vnets.cfg
vnet: app100
	zone overlay
	tag 100
	alias Red interna de aplicaciones
```

En `peers` van todos los nodos, incluido el propio, y las IPs que pongas deciden por qué cable va el tráfico. Usa una red dedicada. Si lo mandas por la de gestión, compartirá enlace con corosync, y una copia grande puede dejarte sin quórum. El `tag` aquí ya no es una VLAN, es el identificador del segmento dentro del túnel. Entre nodos tiene que pasar el puerto UDP 4789.

## La MTU, que es donde falla

VXLAN añade 50 bytes a cada trama sobre IPv4, o 70 sobre IPv6. Si tu red física va a 1500, un paquete de 1550 no cabe y se descarta sin avisar.

Lo traicionero es el síntoma. El ping responde, SSH conecta y se queda colgado en cuanto sacas un listado largo, una web carga a medias. Parece cualquier cosa menos la red.

Tienes dos salidas. La buena es poner jumbo frames (9000) en todo el camino y dejar las máquinas a 1500. La otra es mantener la red a 1500 y bajar a 1450 la zona y también cada invitado, por DHCP o a mano. Con uno solo que se quede en 1500, el problema vuelve.

Compruébalo antes de dar nada por bueno, con un ping que no se pueda fragmentar:

```bash
ping -M do -s 8972 10.10.10.2   # solo responde si hay jumbo en todo el camino
ping -M do -s 1472 10.10.10.2   # paquete de 1500: tiene que responder
```

## Lo que las subredes no hacen

En el SDN puedes asociar una subred a una VNet y ponerle puerta de enlace. En una zona VLAN o VXLAN, escribir esa dirección no hace que nadie conteste en ella: el enrutado sigue siendo cosa de tu router o cortafuegos.

Proxmox levanta la puerta de enlace en las zonas simple y EVPN. La simple es local a cada nodo y va bien para un laboratorio. EVPN enruta entre varias VNets y mantiene la misma puerta de enlace en todos los nodos, a cambio de sesiones BGP, FRR y alguien que sepa depurarlo con `vtysh`.

Yo empezaría por VLAN siempre que el switch lo permita, porque cada capa de encapsulado es otra cosa que puede fallar. VXLAN, cuando no puedas tocar la red física. EVPN, solo si tienes varias redes que enrutar entre sí y quien lo mantenga.

Sea cual sea, la prueba final es la misma: migra una máquina de un nodo a otro y mira que sigue en su red.

Los comandos y ficheros salen de la documentación y están sin probar en un clúster.

## Para seguir

- [La página completa de SDN](https://docs.frikiteam.es/doc/proxmox/sdn/), con IPAM, EVPN, cortafuegos y una tabla de diagnóstico
- [Migración de VMs y contenedores](migration_guide.md)
