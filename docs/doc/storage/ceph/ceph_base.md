---
title: "Ceph"
description: "Arquitectura y operación básica de Ceph: MON, OSD, MGR, pools, RBD, CephFS y comprobación de salud del clúster."
tags: ['storage', 'ceph']
updated: 2026-12-26
difficulty: beginner
estimated_time: 3 min
category: Almacenamiento
status: published
last_reviewed: 2026-12-26
prerequisites: ["Ninguno"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Ceph

Ceph es un sistema de almacenamiento distribuido que proporciona un almacenamiento altamente escalable y fiable para grandes cantidades de datos. Está diseñado para ser auto-gestionado, auto-reparado y auto-optimizado, lo que lo hace ideal para entornos de almacenamiento en la nube y centros de datos.

![Ceph Logo](ceph_logo.png){width=50%}
## Características Principales

- **Escalabilidad**: Ceph puede escalar desde unos pocos nodos hasta miles de nodos, permitiendo un crecimiento sin interrupciones.
- **Fiabilidad**: Utiliza replicación y codificación de borrado para asegurar la integridad de los datos.
- **Auto-gestión**: Ceph se auto-repara y se auto-optimiza, reduciendo la necesidad de intervención manual.
- **Flexibilidad**: Soporta múltiples interfaces de almacenamiento, incluyendo bloques, objetos y sistemas de archivos.

## Arquitectura de Ceph

Ceph se compone de varios componentes clave:

- **Ceph Monitors (MON)**: Mantienen un mapa del clúster y aseguran la coherencia de los datos.
- **Ceph OSD Daemons (OSD)**: Almacenan los datos y manejan las operaciones de replicación y recuperación.
- **Ceph Manager Daemons (MGR)**: Proporcionan funcionalidades adicionales como la monitorización y la gestión del clúster.
- **Ceph Metadata Servers (MDS)**: Gestionan los metadatos del sistema de archivos CephFS.

![Arquitectura de Ceph](Estructura_Ceph.png){width=80%}

## Casos de Uso

- **Almacenamiento en la Nube**: Ceph es ideal para proveedores de servicios en la nube que necesitan un almacenamiento escalable y fiable.
- **Big Data**: Ceph puede manejar grandes volúmenes de datos, lo que lo hace adecuado para aplicaciones de Big Data.
- **Backup y Recuperación**: La replicación y la codificación de borrado de Ceph aseguran que los datos estén siempre disponibles y protegidos.

## Instalación Básica con cephadm (Versión Umbrella)

A 26 de diciembre de 2026 las series con soporte son Umbrella (21.2) y Tentacle (20.2); Reef dejó de tenerlo en marzo de 2026 ([versiones](https://docs.ceph.com/en/latest/releases/)). Los pasos siguen la [guía de instalación con cephadm](https://docs.ceph.com/en/latest/cephadm/install/):

1. **Preparar los nodos**: al menos tres, con Python 3.9 o posterior, Podman o Docker, LVM2, hora sincronizada y discos vacíos.
2. **Descargar cephadm** en el nodo inicial.
    ```bash
    curl --fail --silent --show-error --remote-name --location https://download.ceph.com/rpm-21.2.2/el9/noarch/cephadm
    chmod +x cephadm
    ```
3. **Desplegar el clúster**.
    ```bash
    sudo ./cephadm bootstrap --mon-ip <IP_DEL_NODO_INICIAL>
    ```
4. **Agregar nodos**: primero la clave SSH del clúster, después el alta. Los comandos `ceph` se ejecutan dentro de `sudo ./cephadm shell`.
    ```bash
    ssh-copy-id -f -i /etc/ceph/ceph.pub root@<NOMBRE_DEL_NODO>
    ceph orch host add <NOMBRE_DEL_NODO> <IP_DEL_NODO>
    ```
5. **Crear los OSD**: mira antes qué discos va a usar. El servicio queda activo y también se quedará con los discos vacíos que añadas después.
    ```bash
    ceph orch apply osd --all-available-devices --dry-run
    ceph orch apply osd --all-available-devices
    ```
6. **Verificar la instalación**.
    ```bash
    ceph -s
    ```


## Referencias

### Videos tutoriales

<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden; max-width: 100%; height: auto;">
  <iframe src="https://www.youtube.com/embed/7HKy5qV9L8E" frameborder="0" allowfullscreen style="position: absolute; top: 0; left: 0; width: 100%; height: 100%;"></iframe>
</div>

*Video: Introducción a Ceph - Sistema de almacenamiento distribuido*

### Documentación oficial
- **Sitio web oficial:** [ceph.io](https://ceph.io/en/)
- **Documentación:** [docs.ceph.com](https://docs.ceph.com/)
- **GitHub:** [github.com/ceph/ceph](https://github.com/ceph/ceph)
- **Wiki:** [wiki.ceph.com](https://docs.ceph.com/en/latest/)

### Comunidad
- **Reddit:** [r/ceph](https://www.reddit.com/r/ceph/)

---

!!! tip "¿Buscas comandos rápidos?"
    Consulta nuestras **[Recetas rápidas](../../recipes.md#ceph)** para comandos copy-paste comunes.

!!! warning "¿Problemas con Ceph?"
    Revisa nuestra **[sección de troubleshooting](../../../troubleshooting.md)** para soluciones a errores comunes.
- [official Ceph documentation](https://docs.ceph.com/en/latest/)
