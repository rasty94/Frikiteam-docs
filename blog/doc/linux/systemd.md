---
title: "Que tu script vuelva solo después de un reinicio, con systemd"
description: "Del tmux o el nohup a un servicio que arranca, se reinicia cuando falla y deja logs. Con timers en lugar de cron y un aislamiento básico."
updated: 2026-12-26
---

Lanzaste el script dentro de un `tmux`, o con un `nohup` que «de momento» funcionaba. Un día el servidor se reinicia, el script no vuelve y nadie se entera hasta que alguien pregunta por qué no hay copias desde hace tres semanas. Al investigar no hay logs ni código de salida.

systemd ya está supervisando todo lo demás que corre en esa máquina. Meter tu script en ese circuito cuesta un fichero de texto. Los ejemplos están contrastados con la documentación, sin probar en una máquina.

## El fichero mínimo

Crea `/etc/systemd/system/mi-servicio.service`:

```ini
[Unit]
Description=Mi servicio
After=network.target
StartLimitIntervalSec=300
StartLimitBurst=5

[Service]
User=mi_usuario
ExecStart=/usr/bin/python3 /home/mi_usuario/script.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Y ponlo en marcha:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mi-servicio
systemctl status mi-servicio
```

`enable` lo apunta para el próximo arranque y `--now` lo inicia ya. Cada vez que edites el fichero hay que repetir `daemon-reload`, porque systemd no lo relee solo.

Dos tropiezos explican la mayoría de los «a mano funciona y como servicio no». `ExecStart` no pasa por una shell: no hay `~`, ni tuberías, ni tu `PATH`, así que usa rutas absolutas. Y el programa tiene que quedarse en primer plano. Si se va él solo a segundo plano, systemd lo dará por terminado.

## Reiniciar, pero con freno

Verás muchos ejemplos con `Restart=always`. Yo pondría `on-failure`, que respeta una salida correcta y solo insiste cuando algo ha ido mal. Las dos líneas `StartLimit` evitan el otro extremo: un servicio roto reiniciándose sin parar. Tras cinco arranques en cinco minutos, systemd lo deja como `failed`. Arregla la causa y desbloquéalo con `sudo systemctl reset-failed mi-servicio`.

## Los logs salen gratis

Todo lo que el script escriba en la salida estándar acaba en el journal:

```bash
journalctl -u mi-servicio -f
journalctl -u mi-servicio -b -p err
```

El primero sigue en vivo; el segundo enseña solo los errores desde el último arranque. Según la distribución, el journal puede perderse al reiniciar. Si no existe `/var/log/journal/`, créalo y reinicia `systemd-journald`.

## Si es una tarea y no un servicio

Para algo que se ejecuta y termina, como una copia nocturna, el servicio lleva `Type=oneshot`, sin `[Install]`, y a su lado va un timer con el mismo nombre:

```ini
# /etc/systemd/system/backup.timer
[Unit]
Description=Backup cada noche

[Timer]
OnCalendar=*-*-* 03:00:00
Persistent=true
RandomizedDelaySec=300

[Install]
WantedBy=timers.target
```

Se habilita el timer, no el servicio: `sudo systemctl enable --now backup.timer`. Frente a cron ganas dos cosas que se notan en casa. `Persistent=true` recupera la pasada si el equipo estaba apagado a las tres, y cada ejecución queda en el journal con su resultado. Puedes lanzarla a mano con `sudo systemctl start backup.service` y ver cuándo toca la siguiente con `systemctl list-timers`.

## Quitarle permisos

Con el servicio funcionando, merece la pena recortar lo que puede tocar. Estas líneas van en `[Service]`:

```ini
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
StateDirectory=mi-servicio
```

`ProtectSystem=strict` deja el sistema de ficheros en solo lectura, y por eso es la que más cosas rompe. `StateDirectory=` crea `/var/lib/mi-servicio` para que tenga dónde escribir. Ojo con `ProtectHome=true` en el ejemplo de arriba: el script está en `/home`, así que antes hay que moverlo a `/opt`, o no arrancará. `systemd-analyze security mi-servicio` te dice qué más queda expuesto.

Si el programa lo instaló un paquete y quieres cambiar algo, no edites su fichero en `/usr/lib`, que la próxima actualización lo pisa. `sudo systemctl edit nombre` crea un añadido aparte donde escribes solo lo que cambia.

## Para seguir

- [La página completa de systemd](https://docs.frikiteam.es/doc/linux/systemd/): dependencias, orden de arranque, drop-ins y tabla de errores.
- [Podman Quadlet](../docker/quadlets.md), lo mismo para contenedores.
