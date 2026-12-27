---
title: "Saber qué hay en tu red y enterarte cuando cambie, con nmap"
description: "Inventario de equipos, puertos abiertos y una comparación programada con ndiff para que un servicio nuevo no pase desapercibido."
updated: 2026-12-27
---

Una tele, un par de enchufes, el NAS, una máquina virtual que montaste para probar algo, un contenedor que publica un puerto. ¿Sabrías decir ahora mismo cuántos equipos hay en tu red y qué está escuchando en cada uno? Con `nmap` se contesta en una tarde, y con un script pequeño te avisa cuando la respuesta cambie.

Antes de nada: escanea solo redes tuyas o para las que tengas permiso expreso. La del trabajo sin que te lo hayan pedido, la del hotel o una IP ajena no entran. Las implicaciones legales dependen del país y nmap las explica en su [página al respecto](https://nmap.org/book/legal-issues.html).

## Primero, quién está

```bash
sudo nmap -sn 192.168.1.0/24    # cambia por tu subred
```

No mira puertos, solo descubre equipos. El `sudo` importa: en tu red local permite preguntar por ARP, a lo que un equipo contesta aunque su firewall ignore los pings, y además te da la MAC y el fabricante. Apunta qué es cada cosa. Lo que no sepas identificar es lo primero que hay que investigar, y recuerda que un móvil dormido puede no salir.

## Después, qué escucha

```bash
sudo nmap -sS -sV 192.168.1.10
```

`-sS` escanea los puertos TCP y `-sV` pregunta a cada uno qué es. Por defecto son solo los 1000 más habituales, así que contra los equipos que te importen lanza de vez en cuando `-p-`, que recorre todos. Un panel de administración en un puerto raro es justo lo que se escapa.

No tomes la versión como sentencia. Debian o RHEL corrigen fallos sin cambiar el número que se ve desde fuera, de modo que un número viejo no demuestra que haya una vulnerabilidad.

En los equipos Linux, contrasta con lo que dice el propio sistema:

```bash
sudo ss -tlnp
```

Si un servicio escucha en `127.0.0.1`, desde fuera no debe verse. Si escucha en `0.0.0.0` y nmap lo marca `filtered`, lo está tapando el firewall, y conviene preguntarse por qué escucha ahí. El caso que más merece mirar es el contrario: nmap ve un puerto abierto y `ss` no enseña nada. Suele ser un reenvío por NAT, por ejemplo de contenedores; Docker publica puertos con reglas propias que pueden saltarse `ufw`.

## Enterarte de los cambios

El inventario de hoy envejece. `ndiff` compara dos escaneos guardados en XML:

```bash
sudo nmap -sS -sV -oX base.xml 192.168.1.0/24
# una semana después
sudo nmap -sS -sV -oX hoy.xml 192.168.1.0/24
ndiff base.xml hoy.xml
```

Lo que aparece con `+` es nuevo y lo que lleva `-` ha desaparecido. En Debian y Ubuntu `ndiff` se instala como paquete aparte.

Para automatizarlo, yo no compararía cada foto con la anterior, porque el cambio se avisa una vez y al día siguiente ya es normal. Mejor una foto base que has revisado: el aviso se repite hasta que decides si es legítimo, y entonces actualizas la base. `ndiff` sale con código 0 si no hay diferencias, 1 si las hay y 2 si falla, lo que da para un script corto lanzado por un timer semanal de systemd. El script completo y las units están en la documentación.

Dos cosas harán ruido. Los equipos que entran y salen, y los que cambian de IP por DHCP. Si reservas direcciones en el router para lo fijo, o limitas el escaneo a ese rango, el aviso vuelve a significar algo. Y manda la salida a algún sitio que leas; un resultado enterrado en el journal es como no tener nada.

Las fotos son un plano de tu red: guárdalas como tal y fuera de repositorios públicos.

Si al revisar aparece un puerto que nadie sabe justificar, para el servicio o átalo a `127.0.0.1`. El firewall viene después, como segunda barrera.

## Para seguir

- La [página completa de nmap](https://docs.frikiteam.es/doc/cybersecurity/nmap/) incluye el script, el timer y la tabla de estados de puerto.
- Si quieres ver qué se hace con un servicio una vez encontrado, en tu laboratorio, [Pentesting básico](pentesting_basico.md).
