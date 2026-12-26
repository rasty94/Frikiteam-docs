---
title: "Han entrado en tu servidor: qué recoger antes de reiniciarlo"
description: "Aislar sin apagar, volcar la memoria, anotar lo que está vivo y copiar el disco: el orden que evita borrar las respuestas sobre cómo entraron."
updated: 2026-12-26
---

El servidor está haciendo cosas raras: un proceso que no conoces se come la CPU y hay conexiones hacia una dirección que no te suena de nada. El primer impulso es reiniciar. Si lo haces, pierdes la memoria, las conexiones y los procesos, y con ellos buena parte de lo que te diría cómo entraron.

Antes de arreglar nada hay que recoger, y el orden importa: primero lo que desaparece antes.

## Aíslalo, pero déjalo encendido

Si es una máquina virtual de Proxmox, desconecta su tarjeta de red desde el hipervisor:

```bash
qm config 100 | grep ^net
qm set 100 --net0 virtio=BC:24:11:AA:BB:CC,bridge=vmbr0,link_down=1
```

La segunda línea es un ejemplo. Copia la tuya tal como sale de la primera y añade solo `link_down=1`, porque si cambias la MAC estás alterando la evidencia. En un servidor físico, corta el puerto en el switch.

## La memoria, lo primero

En la RAM hay cosas que no están en ningún otro sitio: procesos cuyo ejecutable ya se borró, claves en claro y comandos que no llegaron al historial. [AVML](https://github.com/microsoft/avml), de Microsoft, la vuelca con un único binario y sin compilar módulos. Ejecútalo desde un USB y guarda el resultado también fuera del disco afectado:

```bash
sudo ./avml acquire /mnt/usb/memoria.lime
sha256sum /mnt/usb/memoria.lime | tee /mnt/usb/memoria.sha256
```

Con el bloqueo del kernel (*lockdown*) activado, AVML no puede leer la memoria, así que compruébalo en tus servidores un día tranquilo. Y apunta la salida de `uname -r`: para analizar el volcado con [Volatility 3](https://volatility3.readthedocs.io/) hacen falta los símbolos de ese kernel exacto.

## Luego, lo que está vivo

Conexiones, procesos, ficheros borrados que siguen abiertos y módulos cargados. Todo a un disco externo:

```bash
OUT=/mnt/usb/triaje; mkdir -p "$OUT"
ss -tupan  > "$OUT/conexiones.txt"
ps auxf    > "$OUT/procesos.txt"
lsof -nP +L1 > "$OUT/borrados-abiertos.txt"
lsmod      > "$OUT/modulos.txt"
last -F    > "$OUT/accesos.txt"
sha256sum "$OUT"/*.txt > "$OUT/MANIFIESTO.sha256"
```

No te fíes del todo de lo que leas. Un atacante con root puede haber sustituido `ps` o `ss`, así que lleva tus propios binarios si los tienes preparados. Ni eso basta contra un módulo de kernel malicioso, y por eso conviene comparar después con el volcado de memoria.

Si ves un proceso cuyo ejecutable aparece como `(deleted)`, cópialo desde `/proc/<pid>/exe` antes de que termine. Es de lo más valioso que vas a encontrar.

## Y después, el disco

En Proxmox no hace falta tocar el invitado. Un backup en modo snapshot sale con la máquina en marcha:

```bash
vzdump 100 --mode snapshot --storage forense --compress zstd
```

Aquí `forense` es el nombre de un almacenamiento que tienes que haber creado. Para analizar, restaura esa copia como una máquina nueva y déjala sin red antes de arrancarla. Sobre el original no se trabaja nunca.

## Anota mientras lo haces

Una línea por cada cosa: qué recogiste, de dónde, a qué hora en UTC y con qué comando. Calcula el hash de cada fichero en el momento de crearlo. Parece burocracia a las tres de la mañana, pero si esto acaba en la aseguradora o en una denuncia, es lo que permite demostrar que nadie ha tocado nada.

Haz todo ese trabajo en un equipo que no tenga acceso a producción, y no ejecutes nada que salga de las copias.

## Lo que hay que tener antes

La mejor evidencia suele ser la que ya no está en la máquina. Los logs locales los puede reescribir quien tenga root. Los que se enviaron a otro servidor antes de la intrusión, no. Si hoy no tienes un colector central y los relojes sincronizados, empieza por ahí; en [Wazuh: logs y reglas](../monitoring/wazuh_logs.md) tienes una forma de montarlo.

Lo otro es el USB: AVML descargado, tus binarios de confianza y un ensayo completo en una máquina de usar y tirar. A las tres de la mañana no se compila nada.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

La cadena de custodia, la línea temporal, YARA y los plugins de Volatility están en la [página completa de la documentación](https://docs.frikiteam.es/doc/cybersecurity/forense_digital/). Cómo se organiza el resto del incidente, quién decide qué y cuándo se contiene, en [Respuesta a incidentes](respuesta_incidentes.md).
