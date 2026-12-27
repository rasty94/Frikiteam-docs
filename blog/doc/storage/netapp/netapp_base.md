---
title: "Has creado el volumen en la NetApp y el cliente no lo ve"
description: "En ONTAP crear un volumen no lo publica. Junction path, export policy y LIF: qué es cada cosa y en qué orden comprobarlas cuando el montaje NFS falla."
updated: 2026-12-26
---

Creas el volumen, vas al servidor Linux, lanzas el `mount` y recibes un `access denied`, o se queda colgado. En un NAS casero habrías terminado. En ONTAP todavía faltan cosas, y cada una vive en un sitio distinto.

La idea que lo ordena todo: los clientes no hablan con la cabina ni con un nodo, hablan con una **SVM** (`vserver` en la CLI), un servidor virtual de ficheros con sus volúmenes, sus protocolos y sus direcciones. Esas direcciones son las **LIF**, interfaces lógicas que en NAS pueden cambiar de nodo sin que cambie la IP.

Para que un volumen se vea por NFS tienen que cumplirse tres cosas: que cuelgue del árbol de la SVM, que una política deje entrar a ese cliente y que haya una LIF a la que llegar.

## El camino completo

Conviene contrastar estos comandos con la [referencia de la CLI](https://docs.netapp.com/us-en/ontap-cli/) y con la ayuda (`?`) de tu versión. Se lanzan por SSH contra la gestión del cluster:

```text
volume create -vserver svm1 -volume vol_datos -aggregate aggr1_nodo1 -size 500GB -junction-path /vol_datos
vserver export-policy create -vserver svm1 -policyname pol_proxmox
vserver export-policy rule create -vserver svm1 -policyname pol_proxmox -clientmatch 10.0.10.0/24 -protocol nfs -rorule sys -rwrule sys -superuser sys
volume modify -vserver svm1 -volume vol_datos -policy pol_proxmox
```

El **junction path** (`/vol_datos`) es la posición del volumen en el árbol. Sin él el volumen existe y ocupa sitio, pero no hay ruta que montar.

La **export policy** hace el papel de `/etc/exports`. Una política sin reglas no deja pasar a nadie. Y `-superuser sys` es el equivalente a `no_root_squash`: dáselo a tus hipervisores y a quien lo necesite de verdad, nunca a `0.0.0.0/0`. Es donde yo me he encontrado los problemas.

En el cliente:

```bash
sudo mount -t nfs -o vers=4.1 10.0.10.50:/vol_datos /mnt/netapp
```

La IP es la de una LIF de datos de `svm1`, no la de gestión.

## Si sigue sin montar

Iría de la red hacia dentro.

```text
network interface show -vserver svm1
vserver nfs show -vserver svm1
volume show -vserver svm1 -volume vol_datos -fields junction-path,policy
vserver export-policy check-access -vserver svm1 -volume vol_datos -client-ip 10.0.10.21 -authentication-method sys -protocol nfs4 -access-type read-write
```

El primero dice si la LIF está arriba y en qué puerto; el segundo, qué versiones de NFS habla la SVM (si pides `vers=4.1` y no está activada, no hay montaje). El [último](https://docs.netapp.com/us-en/ontap-cli/vserver-export-policy-check-access.html) simula el acceso de una IP concreta y muestra qué regla se aplica en cada tramo de la ruta, incluida la raíz de la SVM. Es el que más tiempo ahorra: la política del volumen puede estar bien y la de la raíz cerrarle el paso.

Si monta pero los ficheros salen como `nobody`, el acceso ya funciona y lo que falla es la traducción de usuarios: en NFSv4 el dominio de IDs tiene que coincidir en cliente y SVM.

## Un detalle para después de un mantenimiento

Cuando un nodo se reinicia, sus LIF NAS migran al compañero y todo sigue funcionando, con más latencia porque el tráfico da un rodeo. `network interface show -is-home false` las enseña y `network interface revert *` las devuelve.

Con iSCSI la lógica cambia: las LIF no migran, el cliente usa varias rutas con multipath, y en vez de export policy hay un *igroup* con los IQN de los hosts y un mapeo de la LUN.

## Para seguir

- [NetApp ONTAP: guía base](https://docs.frikiteam.es/doc/storage/netapp/netapp_base/), con SMB, iSCSI, QoS y Trident
- [Volúmenes con Ansible y avisos con Harvest](automation_monitoring.md), para no repetir esto a mano
