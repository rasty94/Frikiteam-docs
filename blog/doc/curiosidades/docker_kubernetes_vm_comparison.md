---
title: "Contenedor, Kubernetes o máquina virtual: qué necesita de verdad tu aplicación"
description: "Las tres cosas no compiten: cada una resuelve un problema distinto. Cómo elegir sin montar más de lo que vas a mantener."
updated: 2026-12-26
---

Tienes una aplicación que funciona en tu portátil y un servidor vacío. Preguntas cómo desplegarla y te responden tres cosas: «métela en una máquina virtual», «haz un contenedor», «pon Kubernetes». Suenan a alternativas, pero contestan preguntas distintas y es normal acabar usando dos, o las tres.

## Qué separa cada una

Una máquina virtual simula un ordenador entero. Arranca su propio sistema operativo, con su kernel, sobre un hipervisor como KVM o ESXi. Puedes tener un Windows y varias distribuciones de Linux en el mismo hierro, y lo que se rompa dentro de una, normalmente se queda dentro. A cambio, cada una ocupa disco y memoria con un sistema completo que además tienes que actualizar.

Un contenedor es un proceso aislado que viaja con sus dependencias. No arranca un sistema operativo: usa el kernel del anfitrión. Por eso pesa poco y se inicia enseguida. También por eso un contenedor Linux necesita un kernel Linux. En Windows o macOS, Docker Desktop lo proporciona con una máquina virtual que no ves.

Ese kernel compartido es la diferencia que importa en seguridad. Si vas a ejecutar código de terceros en el que no confías, la frontera de una VM es bastante más difícil de cruzar que la de un contenedor.

Kubernetes no es una tercera forma de aislar. Es lo que decide dónde se ejecutan muchos contenedores repartidos entre varias máquinas, los repone cuando caen y actualiza las versiones poco a poco. Necesita máquinas debajo, físicas o virtuales.

## Cómo elegir

Si lo que tienes es una aplicación que espera un sistema entero, con su instalador, sus servicios y quizá Windows, ponla en una VM. Convertir software antiguo en contenedores puede costar más de lo que devuelve.

Si es una aplicación tuya, o una que ya se distribuye como imagen, usa un contenedor. Cuando son varias piezas, por ejemplo la web, la base de datos y una caché, Docker Compose las describe en un fichero y en un solo servidor llega muy lejos. Con una política de reinicio vuelven solas tras un fallo o un reinicio de la máquina.

Kubernetes entra cuando un servidor ya no basta: necesitas que el servicio siga en pie si se cae una máquina, despliegas tantas veces que las actualizaciones sin corte dejan de ser un lujo, o varios equipos comparten la misma plataforma. Si ninguna de las tres te suena, yo no lo pondría. Un clúster hay que actualizarlo, vigilarlo y respaldarlo, y ese trabajo existe aunque solo corra una web dentro.

Una señal útil: si ibas a montar Kubernetes en un único servidor para una sola aplicación, lo que quieres es Compose. La excepción es que el objetivo sea aprender, y entonces adelante.

## La combinación habitual

En la práctica se apilan. El servidor físico ejecuta un hipervisor, por ejemplo [Proxmox](../proxmox/proxmox_base.md). Encima hay máquinas virtuales para separar cosas que no quieres mezclar. Dentro de alguna de ellas corren contenedores, con Compose o como nodos de un clúster.

Así puedes sacar una copia de la VM entera antes de un cambio delicado y, a la vez, actualizar la aplicación cambiando una etiqueta de imagen. También existe el camino inverso: con [KubeVirt](https://kubevirt.io/) se gestionan máquinas virtuales desde Kubernetes, útil si ya tienes un clúster y te quedan unas pocas VM, pero no una razón para montarlo.

## Para seguir

La [comparación completa en la documentación](https://docs.frikiteam.es/doc/curiosidades/docker_kubernetes_vm_comparison/) tiene la tabla lado a lado y algo de historia. Para dar el primer paso, [Docker](../docker/docker_base.md) o, si el problema ya pide un clúster, [Kubernetes](../kubernetes/kubernetes_base.md).
