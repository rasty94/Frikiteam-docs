---
title: "De Proxmox VE 8 a 9 sin reinstalar: el orden de los pasos"
description: "Actualizar un nodo en el sitio de Proxmox VE 8 a 9: qué comprobar con pve8to9, cómo cambiar los repositorios y qué puede fallar al reiniciar."
updated: 2026-12-26
---

Tienes un Proxmox VE 8 que funciona y que has ido dejando. Desde [agosto de 2026 ya no tiene soporte](https://pve.proxmox.com/wiki/FAQ), así que toca pasar a la 9. Se puede hacer sobre el mismo servidor con `apt`, sin reinstalar, siempre que respetes el orden. La referencia es la [guía oficial](https://pve.proxmox.com/wiki/Upgrade_from_8_to_9), y lo que sigue es su recorrido para un nodo.

Los comandos salen de esa guía; aquí no se han probado en una máquina.

## Lo que tiene que estar antes

Primero, copias de las máquinas y contenedores que hayas **restaurado alguna vez**, además de `/etc/pve` y la configuración de red. No hay vuelta atrás soportada de la 9 a la 8: si sale mal, reinstalas y restauras.

Segundo, una forma de llegar al servidor que no dependa de su red, como IPMI o un monitor y un teclado. Si solo tienes SSH, trabaja dentro de `tmux` o `screen`. No uses la consola de la interfaz web, que se corta a mitad.

Tercero, al menos 5 GB libres en `/`, mejor más de 10. Y si usas Ceph hiperconvergido, súbelo antes a la versión 19.2 (Squid).

## Preguntar a pve8to9

```bash
apt update && apt dist-upgrade
pveversion               # 8.4.1 como mínimo
pve8to9 --full
```

`pve8to9` solo mira y avisa, no cambia nada. Arregla lo que señale y vuelve a pasarlo hasta que no quede nada que te preocupe. En un clúster, saca del nodo las máquinas que tengan que seguir encendidas.

## Cambiar los repositorios

```bash
sed -i 's/bookworm/trixie/g' /etc/apt/sources.list
sed -i 's/bookworm/trixie/g' /etc/apt/sources.list.d/pve-enterprise.list   # si existe

# solo sin suscripción
cat > /etc/apt/sources.list.d/proxmox.sources << EOF
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
```

Con suscripción no añadas ese bloque: usa el repositorio enterprise que indica la guía. Revisa `/etc/apt/sources.list.d/`, borra la entrada antigua de PVE 8, pasa la de Ceph a Trixie y comenta lo que sea de terceros y no tenga versión para la nueva base.

## Actualizar

```bash
apt update
apt policy
apt dist-upgrade
```

`apt policy` es el momento de parar: si aparece algo de Bookworm o falta el repositorio de Proxmox, corrígelo antes de seguir. Si `apt` propone **desinstalar `proxmox-ve`**, di que no. Suele significar que falta un repositorio de Trixie, o que instalaste Proxmox sobre un Debian y sobra el paquete `linux-image-amd64`.

Durante la actualización te preguntará por ficheros de configuración que hayas tocado. Mira las diferencias; la guía oficial dice qué elegir en los más habituales, como `sshd_config`, `lvm.conf` o `grub`.

```bash
pve8to9 --full
reboot
```

## Lo que puede sorprenderte al volver

Alguna tarjeta de red puede cambiar de nombre con el kernel nuevo y dejarte sin conexión, y ahí es donde agradeces el acceso fuera de banda. Lo que tuvieras en `/etc/sysctl.conf` deja de aplicarse: hay que moverlo a `/etc/sysctl.d/`. Los contenedores con un systemd muy antiguo, como CentOS 7 o Ubuntu 16.04, ya no están soportados.

Comprueba la interfaz web (recarga sin caché), los almacenamientos, los puentes de red y que la siguiente copia programada termina bien. En un clúster, repite todo nodo a nodo y no des por cerrada la migración hasta que todos estén en la 9.

Si el servidor es viejo, usa plugins de almacenamiento de terceros, vGPU o passthrough, lee antes los problemas conocidos de la guía.

## Para seguir

- [La página completa](https://docs.frikiteam.es/doc/curiosidades/upgrade_pve8_a_pve9/) con la lista de comprobaciones.
- [Problemas conocidos en la guía oficial](https://pve.proxmox.com/wiki/Upgrade_from_8_to_9#Known_Upgrade_Issues).
