---
title: "Código del que no te fías en un contenedor: pon gVisor o Kata por medio"
description: "Un contenedor normal comparte el kernel con el host. Cómo interponer gVisor en Docker, cómo comprobarlo y cuándo merece la pena pasar a Kata."
updated: 2026-12-26
---

Vas a ejecutar algo que no has escrito tú: el script que sube un usuario, las pruebas de un pull request de un desconocido, una herramienta descargada de un repositorio con tres estrellas. La primera idea es meterlo en un contenedor.

Ayuda, pero menos de lo que parece. Con el runtime habitual, `runc`, un contenedor es un proceso del host al que se le recorta lo que ve. El kernel que atiende sus llamadas es el mismo que atiende todo lo demás, y un fallo de escalada en ese kernel sirve igual desde dentro. Quitar permisos [reduce mucho la superficie](docker_security.md), y conviene hacerlo en cualquier caso, pero el kernel sigue siendo compartido.

La alternativa es poner algo en medio.

## gVisor, el primer paso

[gVisor](https://gvisor.dev/docs/) es un kernel reimplementado que corre como un programa más, en espacio de usuario. El contenedor le habla a él, y es él quien hace un conjunto muy reducido de llamadas al kernel de verdad. No necesita virtualización por hardware, así que funciona también en una VM alquilada corriente.

La [instalación manual](https://gvisor.dev/docs/user_guide/install/) descarga un paquete, comprueba su suma y lo desempaqueta. Necesitas `zstd`:

```bash
(
  set -e
  ARCH=$(uname -m)
  URL=https://storage.googleapis.com/gvisor/releases/release/latest/${ARCH}
  wget ${URL}/gvisor.tar.zstd ${URL}/gvisor.tar.zstd.sha512
  sha512sum -c gvisor.tar.zstd.sha512
  sudo tar --zstd -xf gvisor.tar.zstd -C /usr/local/bin
  rm -f gvisor.tar.zstd gvisor.tar.zstd.sha512
)
sudo /usr/local/bin/runsc install
sudo systemctl reload docker
```

Si antes usabas instrucciones que bajaban `runsc` suelto, esas descargas ya no existen. También hay repositorio apt, que es lo que elegiría en un servidor para que se actualice solo.

`runsc install` añade un runtime a la configuración de Docker sin cambiar el predeterminado. Tú decides contenedor a contenedor:

```bash
docker run --rm --runtime=runsc hello-world
docker run --rm --runtime=runsc alpine dmesg | head
```

La segunda orden es la comprobación. Donde esperarías los mensajes de arranque de tu máquina debe aparecer `Starting gVisor...`. Sirve para verificar que lo has configurado bien; no la uses como garantía desde dentro de una aplicación.

## Lo que vas a pagar

gVisor no implementa todas las llamadas del sistema. La mayoría de aplicaciones normales no lo notan; las que hacen cosas poco comunes con el kernel pueden fallar, y las que leen y escriben mucho en disco o red van más lentas. El acceso a GPU y a dispositivos es limitado.

Cuando algo falle solo bajo `runsc`, registra un segundo runtime con trazas y repite:

```bash
sudo runsc install --runtime runsc-debug -- --debug --debug-log=/tmp/runsc-debug/
sudo systemctl reload docker
docker run --rm --runtime=runsc-debug mi-imagen
```

Prueba tu carga real antes de decidir. No hay una cifra de sobrecoste que te valga sin medirla con lo tuyo.

## Cuando quieres una máquina virtual

[Kata Containers](https://kata-containers.github.io/kata-containers/installation/) toma otro camino: arranca cada contenedor dentro de una máquina virtual ligera con su propio kernel. La aplicación ve un Linux completo, así que desaparecen los problemas de compatibilidad, y la frontera la pone el hipervisor.

A cambio gasta más memoria, tarda más en arrancar y exige `/dev/kvm`. En una VM en la nube eso significa que el proveedor tiene que permitir virtualización anidada. Compruébalo antes de instalar nada:

```bash
ls -l /dev/kvm
```

Para Docker o un nodo suelto se instala desde el paquete de cada release; en Kubernetes, con el chart de Helm `kata-deploy`. El script `kata-manager.sh` que verás en guías antiguas está retirado.

Mi criterio sería este: código propio y de confianza, `runc`. Código ajeno en una máquina sin virtualización, o muchos sandboxes que arrancan y mueren rápido, gVisor. Si algo no funciona en gVisor o te exigen aislamiento de máquina virtual, Kata.

## En Kubernetes

Los dos se exponen con un objeto [`RuntimeClass`](https://kubernetes.io/docs/concepts/containers/runtime-class/). Con el runtime ya instalado y declarado en containerd en los nodos:

```yaml
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
---
apiVersion: v1
kind: Pod
metadata:
  name: codigo-ajeno
spec:
  runtimeClassName: gvisor
  containers:
    - name: app
      image: nginx:1.30-alpine
```

El `handler` tiene que coincidir con el nombre del runtime en containerd. Si solo algunos nodos lo tienen, añade `scheduling.nodeSelector` al `RuntimeClass` para que los pods acaben donde pueden arrancar.

Sigue haciendo falta todo lo demás: límites de recursos, red restringida y ningún secreto a mano. Un sandbox que puede llamar a tu red interna es un problema aunque no escape nunca.

Nada de esto se ha ejecutado en una máquina para este artículo; los comandos salen de la documentación de cada proyecto.

## Para seguir

La configuración de containerd y de Kata, con la tabla comparativa, está en la [página de seguridad en ejecución de la documentación](https://docs.frikiteam.es/doc/docker/docker_runtime_security/).
