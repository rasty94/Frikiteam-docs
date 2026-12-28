---
title: "Servidor Linux recién instalado: qué cerrar antes de ponerlo a trabajar"
description: "Un orden para endurecer un Linux nuevo sin romperlo: parches, acceso, cortafuegos, servicios que escuchan, ajustes del kernel y una auditoría con Lynis."
updated: 2026-12-26
---

Acabas de instalar el servidor y quieres ponerle ya lo que venía a hacer. Si lo dejas para después, el endurecimiento no llega nunca, y las listas de ochenta puntos que circulan por ahí tampoco ayudan: aplicadas de golpe rompen cosas y no sabes cuál de ellas ha sido.

Yo lo haría en este orden, comprobando cada paso antes del siguiente. Los ejemplos son para Debian y Ubuntu, con las diferencias de RHEL y Rocky donde importan.

## Parches, y que sigan llegando

```bash
sudo apt update && sudo apt upgrade
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

En RHEL y derivados hay una trampa. El timer `dnf-automatic.timer` de muchas guías, [con la configuración por defecto](https://dnf.readthedocs.io/en/latest/automatic.html), no instala las actualizaciones. El que las instala es este:

```bash
sudo dnf install dnf-automatic
sudo systemctl enable --now dnf-automatic-install.timer
```

## Un usuario y una puerta

Crea un usuario con `sudo`, dale tu clave SSH y comprueba que entras con ella. Después desactiva el acceso de `root` y las contraseñas. El procedimiento, con la forma de no quedarte fuera, está en [Seguridad SSH](../linux/ssh_security.md).

Un aviso sobre las recetas de «criptografía fuerte»: fijar a mano `KexAlgorithms` con una lista copiada puede dejarte peor que sin tocar nada. OpenSSH 10.0 usa por defecto un intercambio de claves [resistente a ordenadores cuánticos](https://www.openssh.org/pq.html), y una lista antigua lo quita.

## El cortafuegos

Todo cerrado de entrada salvo lo que vayas a servir. Permite SSH **antes** de activarlo:

```bash
sudo apt install ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw limit 22/tcp comment 'SSH'
sudo ufw allow 443/tcp comment 'HTTPS'
sudo ufw enable
sudo ufw status verbose
```

`limit` permite la conexión y frena a quien abre muchas seguidas. Si tu SSH está en otro puerto, pon ese. En la familia RHEL el equivalente es `firewalld`. Y si usas Docker, ten presente que los puertos que publica [se saltan las reglas de ufw](https://docs.docker.com/engine/network/packet-filtering-firewalls/#docker-and-ufw).

## Lo que ya está escuchando

```bash
sudo ss -tulpn
systemctl list-units --type=service --state=running
```

Es el paso que más enseña. Por cada puerto, pregúntate si lo necesitas. Lo que no, fuera con `sudo systemctl disable --now nombre`. Lo que solo use la propia máquina, como una base de datos local, debería escuchar en `127.0.0.1`.

## Unos pocos ajustes del kernel

En `/etc/sysctl.d/99-hardening.conf`:

```ini
net.ipv4.conf.all.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.tcp_syncookies = 1
fs.suid_dumpable = 0
```

Se cargan con `sudo sysctl --system`. Muchas listas añaden `net.ipv4.ip_forward = 0`. Es correcto en un servidor que no enruta nada, pero rompe la red de Docker, una VPN o un router. Revisa qué hace tu máquina antes de copiarlo.

Sobre SELinux y AppArmor, mi consejo es corto: déjalos activados. Cuando algo falle por su culpa, ajusta la política de ese servicio en lugar de apagarlos para todo el sistema.

## Que te lo revise una herramienta

```bash
sudo apt install lynis
sudo lynis audit system
```

[Lynis](https://cisofy.com/lynis/) recorre el sistema y devuelve sugerencias, con el detalle en `/var/log/lynis.log`. No las apliques todas: cada una es una pregunta sobre si tiene sentido en este servidor. Lo útil es pasarlo ahora, guardar el resultado y repetirlo dentro de unos meses para ver qué se ha aflojado.

Si tienes que cumplir una norma concreta, como los perfiles CIS, eso ya es trabajo de OpenSCAP y de un documento que diga qué excepciones aceptas y por qué.

Falta una cosa que no aparece en ninguna auditoría de puertos: una copia de seguridad que hayas restaurado al menos una vez. Ningún endurecimiento te devuelve los datos.

## Para seguir

- [La página completa de hardening](https://docs.frikiteam.es/doc/cybersecurity/hardening_linux/): auditd, AIDE, 2FA, firewalld y el playbook de Ansible.
- [Tu primer playbook de Ansible](../ansible/ansible_base.md), para no repetir esto a mano en cada servidor.
- [Actualizaciones desatendidas](../linux/unattended_upgrades.md), para afinar qué se instala solo.
- [nftables y fail2ban](nftables_fail2ban.md), si quieres escribir tus propias reglas.
