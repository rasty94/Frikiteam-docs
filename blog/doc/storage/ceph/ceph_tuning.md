---
title: "Cuánto puedes llenar un clúster Ceph antes de que deje de escribir"
description: "La capacidad útil no es la suma de los discos entre tres. Umbrales nearfull y full, el hueco para reconstruir un nodo y el OSD que se llena antes que los demás."
updated: 2026-12-26
---

Sumas los discos, divides entre tres réplicas y prometes esa capacidad. Meses después el clúster va al 80 % de media, un OSD pasa del umbral y las escrituras se paran, con terabytes libres en el resto.

Ceph no deja llenar un disco hasta el final a propósito, porque un OSD sin espacio es muy difícil de recuperar. Tiene [tres avisos](https://docs.ceph.com/en/latest/rados/operations/health-checks/), por defecto al 85, 90 y 95 %. En `nearfull` avisa. En `backfillfull` deja de mover datos hacia ese OSD, también para reconstruir. En `full` bloquea las escrituras.

## El que manda es el OSD más lleno

Los umbrales se miden disco a disco, no sobre la media. Por eso lo primero que miraría, antes que el total, es el reparto:

```bash
ceph osd df tree        # columnas %USE y VAR: busca el que se sale
ceph balancer status    # el balancer debería estar activo
ceph df                 # lo que queda por pool
```

El balancer iguala el uso moviendo grupos de colocación (PG). Con discos de tamaños muy distintos o pocos PG el reparto sale peor, y ese OSD adelantado es tu capacidad real.

## Deja sitio para lo que se va a romper

Cuando muere un disco o un nodo, Ceph rehace las copias perdidas en el espacio que queda. Ese espacio hay que tenerlo libre antes.

Haz la cuenta con tu diseño. Con cuatro nodos iguales, tres copias y los PG repartidos por nodo, al caer uno los otros tres absorben su parte: el uso se multiplica por 4/3. Para no cruzar el 85 % después, antes no puedes pasar de un 64 %. Con cinco nodos, de un 68 %. Son cuentas sobre un reparto perfecto, así que quédate por debajo.

Con tres nodos y tres copias el caso es distinto. Si cae un nodo no hay un cuarto sitio donde poner la tercera copia, y el clúster sigue degradado hasta que vuelva. Pero si lo que muere es un solo disco, sus datos van a los otros discos **del mismo nodo**. Con dos discos por máquina, el que sobrevive tiene que tragarse el doble. Con más discos y más pequeños, el golpe se reparte mejor.

## Cuando ya está casi lleno

La salida buena es añadir discos o borrar datos. Ojo con lo segundo: en una imagen RBD, borrar ficheros dentro de la máquina no devuelve espacio si no llega el `discard`, así que activa el descarte y pasa `fstrim`.

```bash
rbd du <pool>/<imagen>   # lo que ocupa de verdad
sudo fstrim -v /punto/de/montaje   # dentro del cliente
```

Subir el umbral `full` existe como maniobra de emergencia para poder borrar, con mucho cuidado y devolviéndolo a su sitio. Como forma de ganar capacidad es pedir el desastre con un margen más pequeño.

Bajar de tres réplicas a dos también libera espacio, y lo pagas con que un segundo fallo durante la reconstrucción puede llevarse datos. Yo no lo haría con nada que importe.

Al añadir capacidad habrá rebalanceo, que compite con tus clientes por disco y red. Añade por tandas y en horas tranquilas.

## Lo que dejaría puesto desde el primer día

Una alerta propia bastante antes del 85 %, calculada con la cuenta de arriba. `nearfull` llega cuando el margen para reconstruir ya puede haberse ido.

Los comandos de este artículo no están probados en una máquina: están contrastados con la documentación, y los porcentajes de reserva son aritmética sobre los valores por defecto. Comprueba los de tu clúster con `ceph osd dump | grep ratio`.

## Para seguir

- [Ceph: optimización y capacidad](https://docs.frikiteam.es/doc/storage/ceph/ceph_tuning/), con pools, BlueStore, red y pruebas con fio
- [Por dónde mirar un HEALTH_WARN](troubleshooting_ceph.md)
