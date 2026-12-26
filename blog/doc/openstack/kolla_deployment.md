---
title: "Tu primer OpenStack con Kolla-Ansible: qué decidir antes de lanzar el deploy"
description: "Una sola máquina, dos interfaces de red y los pocos valores de globals.yml que de verdad tienes que pensar, con la versión 2026.2."
updated: 2026-12-26
---

Quieres un OpenStack propio y te encuentras con una docena de servicios, cada uno con su configuración. Kolla-Ansible los mete en contenedores y los despliega con Ansible, así que el trabajo de instalar se reduce mucho. Lo que no hace es decidir por ti, y los fallos que se sufren después suelen venir de esas decisiones.

Mi consejo es empezar por una sola máquina, lo que Kolla llama *all-in-one*. Aprendes el ciclo completo y, si algo sale mal, la reinstalas. La alta disponibilidad pide al menos tres controladores y puede esperar.

## Antes de tocar nada

La [guía oficial](https://docs.openstack.org/kolla-ansible/latest/user/quickstart.html) pide como mínimo 2 interfaces de red, 8 GB de RAM y 40 GB de disco. Con eso arrancan los servicios; para crear máquinas dentro querrás bastante más.

El sistema importa. A 26 de diciembre de 2026 la versión actual es [OpenStack 2026.2 (Hibiscus)](https://releases.openstack.org/), y su [matriz de soporte](https://docs.openstack.org/kolla-ansible/latest/user/support-matrix.html) admite Ubuntu 24.04, Debian 13 y Rocky Linux 10. Si sigues un tutorial con Ubuntu 22.04 y `kolla-ansible==17`, estás instalando una versión de 2023.

Las dos interfaces tienen papeles distintos. Una lleva la gestión y tiene IP. La otra se la queda Neutron para sacar tráfico al exterior y **no debe tener IP**. Si le das la interfaz por la que estás conectado por SSH, te quedas fuera.

Necesitas además una IP libre de la red de gestión, que no use nadie ni reparta el DHCP. Será la VIP donde escucharán las APIs, incluso con un solo nodo.

## Instalar la herramienta

Todo va en un entorno virtual. Estos comandos son para Ubuntu o Debian:

```bash
sudo apt install git python3-dev libffi-dev gcc libssl-dev libdbus-glib-1-dev python3-venv
python3 -m venv ~/kolla-venv
source ~/kolla-venv/bin/activate
pip install -U pip
pip install git+https://opendev.org/openstack/kolla-ansible@stable/2026.2

sudo mkdir -p /etc/kolla
sudo chown $USER:$USER /etc/kolla
cp -r ~/kolla-venv/share/kolla-ansible/etc_examples/kolla/* /etc/kolla
cp ~/kolla-venv/share/kolla-ansible/ansible/inventory/all-in-one ~/
kolla-ansible install-deps
kolla-genpwd
```

El último comando rellena `/etc/kolla/passwords.yml` con contraseñas aleatorias. Guarda ese fichero como guardarías las llaves de casa.

## Lo que hay que pensar en globals.yml

El fichero es largo y casi todo está bien por defecto. Para empezar basta con esto:

```yaml
kolla_base_distro: "ubuntu"
network_interface: "eno1"
neutron_external_interface: "eno2"
kolla_internal_vip_address: "10.0.10.100"
```

Cambia los nombres de interfaz por los tuyos (`ip link` te los da) y la IP por la libre que has reservado.

Lo que dejaría para otro día es Ceph, la monitorización y los logs centralizados. Cada cosa que activas suma contenedores, memoria y sitios donde fallar. Ojo con dos detalles si sigues guías antiguas: Kolla [no despliega Ceph](https://docs.openstack.org/kolla-ansible/latest/reference/storage/external-ceph-guide.html), solo se conecta a un clúster que ya tengas, y Cinder necesita un almacén detrás antes de activarlo.

## El despliegue

Ansible necesita que tu usuario pueda usar `sudo` sin contraseña. Con eso, tres pasos en este orden:

```bash
kolla-ansible bootstrap-servers -i ~/all-in-one
kolla-ansible prechecks -i ~/all-in-one
kolla-ansible deploy -i ~/all-in-one
```

`prechecks` es el que más disgustos ahorra. Si falla, arregla lo que dice y repítelo antes de seguir. Lanzar `deploy` con un precheck en rojo solo traslada el error a un sitio donde cuesta más leerlo.

## Comprobar que hay nube

```bash
pip install python-openstackclient \
  -c https://releases.openstack.org/constraints/upper/2026.2
kolla-ansible post-deploy -i ~/all-in-one
source /etc/kolla/admin-openrc.sh
openstack compute service list
openstack network agent list
```

Si los servicios y los agentes salen activos, ya tienes plataforma. Para crear una imagen, redes y sabores de ejemplo está el script `init-runonce`, en `~/kolla-venv/share/kolla-ansible/`. Es solo para pruebas y trae una red externa que no será la tuya, así que pásale tus valores:

```bash
EXT_NET_CIDR=192.168.100.0/24 EXT_NET_GATEWAY=192.168.100.1 \
EXT_NET_RANGE='start=192.168.100.150,end=192.168.100.199' \
~/kolla-venv/share/kolla-ansible/init-runonce
```

Horizon queda en la VIP. Sin más configuración es HTTP, así que no lo publiques fuera de tu red sin [activar TLS](https://docs.openstack.org/kolla-ansible/latest/admin/tls.html).

## Cuando falle

Cada servicio es un contenedor, así que `docker ps -a` enseña cuál se ha caído y `docker logs <nombre>` suele decir por qué. Si cambias algo en `globals.yml`, no vuelvas a instalar desde cero: aplica el cambio con `kolla-ansible reconfigure -i ~/all-in-one`.

Y una advertencia para después, porque es tentador: no actives un firewall en el nodo permitiendo solo SSH, la web y las APIs. Los servicios se hablan por muchos más puertos y el clúster se cae.

El recorrido sale de la documentación de 2026.2, sin haberlo desplegado sobre hardware para este texto. Por eso no doy tiempos ni salidas de ejemplo.

## Para seguir

Cuando el nodo único se te quede corto, la [guía de despliegue en la documentación](https://docs.frikiteam.es/doc/openstack/kolla_deployment/) cubre varios nodos, el diseño de redes, TLS y las actualizaciones. Para mantenerlo después están las [operaciones del día 2](day2.md).
