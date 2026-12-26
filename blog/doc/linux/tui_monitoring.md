---
title: "El servidor va lento: qué mirar primero desde la terminal"
description: "Un orden para diagnosticar una máquina lenta por SSH: presión de CPU, disco y memoria, y luego la herramienta que señala al culpable."
updated: 2026-12-26
---

Un servicio va lento, estás dentro por SSH y el panel te dice que la CPU está al 70 %. Ayer, cuando todo iba bien, decía algo parecido. La gráfica cuenta cómo ha ido la máquina. Ahora necesitas saber qué le pasa en este momento y quién lo causa.

La tentación es abrir `top` y mirar hasta que algo llame la atención. Sale más a cuenta preguntar primero qué recurso falta.

## El load no es un porcentaje

```bash
uptime
nproc
```

El *load average* cuenta los procesos que quieren ejecutarse y también los que están en espera ininterrumpible, normalmente por disco o por red. Un 8 en una máquina de 8 núcleos puede ser una CPU justa de trabajo, o un NFS que no responde con la CPU parada y ocho procesos esperándolo. El mismo número, dos averías distintas. Divídelo siempre entre los núcleos y no saques más conclusiones de él.

## Pregunta por la presión

Linux tiene desde la versión 4.20 un dato que sí separa los casos, el [PSI](https://docs.kernel.org/accounting/psi.html):

```bash
grep . /proc/pressure/*
```

La línea `some` indica qué parte del tiempo reciente hubo al menos una tarea parada esperando ese recurso; `full`, qué parte lo estuvieron todas las que tenían algo que hacer. Mira `avg10`, los últimos diez segundos, y compáralo con `avg300` para ver si va a más.

Si sube la CPU, falta CPU. Si sube `io`, aunque la CPU esté tranquila, mira el disco o el almacenamiento en red. Si `memory` tiene un `full` distinto de cero, hay ratos en los que nadie avanza por falta de memoria. Y si no sube nada, deja de buscar dentro: toca revisar DNS, la red o el servicio remoto del que dependes.

## Encontrar al culpable

Con CPU o memoria, `btop`. Muestra los procesos con sus gráficas, `f` filtra por nombre y `e` los ordena en árbol para ver quién ha lanzado a quién. Las teclas `t` y `k` terminan o matan el proceso seleccionado, así que mira dónde estás antes de pulsarlas.

```bash
sudo apt install btop iotop
btop
```

Con disco, primero quién escribe y luego cuánto tarda el dispositivo:

```bash
sudo iotop -oPa
iostat -xz 2
```

`iostat` viene en el paquete `sysstat`. Fíjate en `r_await` y `w_await`, los milisegundos que espera cada lectura o escritura. `%util` engaña en SSD y NVMe, que atienden muchas peticiones a la vez.

Si el problema parece de red, `sudo ss -tulpn` enseña qué está escuchando y dónde. Descubrir que un servicio solo escucha en `127.0.0.1` explica bastantes «el proxy no llega».

## Antes de instalar nada

En una máquina donde no puedes o no quieres instalar paquetes, esto ya está:

```bash
journalctl -p err -b --no-pager | tail -40   # errores desde el arranque
ps aux --sort=-rss | head -11                # quién ocupa más memoria
df -h; df -i                                 # espacio e inodos
```

No te saltes `df -i`. Un directorio con millones de ficheros pequeños agota los inodos, y el error dice que no queda espacio aunque `df -h` muestre el disco a medias.

## Si hay contenedores

Desde el host ves los procesos, pero no el límite de memoria de cada contenedor. Uno que muere al llegar a su límite puede no dejar nada en los logs de la aplicación. Búscalo en el kernel con `journalctl -k | grep -i "killed process"`.

Para verlos de un vistazo está [`lazydocker`](https://github.com/jesseduffield/lazydocker), con logs, reinicio y una shell dentro (`E`). `ctop` hace la parte de consumo, pero [su última versión es de 2022](https://github.com/bcicen/ctop/releases) y hoy no lo pondría en un servidor nuevo. En Kubernetes, [`k9s`](https://k9scli.io/) ahorra mucho `kubectl`: con `l` abres los logs de un pod y con `p` los del contenedor anterior, que son los que explican un `CrashLoopBackOff`.

Si quieres mirar una máquina desde fuera, `glances -w` levanta una web en el puerto 61208. Desde la [versión 5](https://github.com/nicolargo/glances/releases/tag/v5.0.0) solo escucha en la propia máquina, así que se llega por un túnel SSH. Las anteriores escuchan en todas las interfaces y sin contraseña: cuidado.

Lo que te toque diagnosticar dos veces, llévalo a Prometheus. La terminal no guarda histórico ni avisa.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

Las tablas de teclas y el diagrama de diagnóstico están en la [página completa de la documentación](https://docs.frikiteam.es/doc/linux/tui_monitoring/). Para tener histórico y alertas, el [stack de observabilidad](../monitoring/observability_stack.md).
