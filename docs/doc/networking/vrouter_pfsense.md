---
title: "pfSense (vRouter/cortafuegos virtual)"
description: "Guía rápida para desplegar pfSense como firewall y router virtual"
tags: ['networking', 'cybersecurity', 'vrouter']
updated: 2026-10-11
difficulty: intermediate
estimated_time: 1 min
category: Redes
status: published
last_reviewed: 2026-10-11
prerequisites:
  - "Fundamentos de redes"
  - "Conocimientos básicos de virtualización"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

Cuando necesitas segmentar VLANs, gestionar NAT y levantar VPNs en un entorno virtualizado sin depender de un firewall físico ni pelearte con la consola en cada cambio, pfSense sigue siendo una apuesta segura por madurez y previsibilidad operativa.

## Cuándo elegir pfSense

- Necesitas estabilidad y una base muy extendida en producción
- Tu equipo prefiere operar desde interfaz gráfica con flujos tradicionales
- Quieres políticas de cortafuegos/NAT claras y conocidas

## Despliegue recomendado (producción tradicional)

- 2-3 vNIC:
  - WAN
  - LAN
  - DMZ opcional
- CPU: 2-4 vCPU, RAM: 4 GB recomendado
- Disco: 16-32 GB

## Configuración base

1. Asigna interfaces y define puertas de enlace.
2. Configura alias de red para simplificar reglas.
3. Implementa firewall por zonas (LAN/DMZ/WAN).
4. Ajusta NAT de salida y redirección de puertos mínima.
5. Habilita NTP, DNS Resolver y copias de seguridad.

## Buenas prácticas

- Usa alias en vez de IP sueltas en reglas.
- Etiqueta reglas por servicio/equipo para auditoría.
- Valida cambios en ventana de mantenimiento.
- Monitoriza estados del cortafuegos y consumo de recursos.

## Riesgos comunes

- Reglas acumuladas sin limpieza periódica.
- Dependencia excesiva de reglas temporales.
- No probar restauración de copias de seguridad antes de incidentes.

## Lista de comprobación operativa

- ¿Política WAN está cerrada por defecto?
- ¿Reglas LAN/DMZ siguen mínimo privilegio?
- ¿Copia y restauración están verificadas?
- ¿El equipo conoce el procedimiento de caída?

## Referencias

- [pfSense: requisitos mínimos](https://docs.netgate.com/pfsense/en/latest/hardware/minimum-requirements.html)
- [pfSense: documentación](https://docs.netgate.com/pfsense/en/latest/)
- [vRouters y firewalls virtuales](vrouters.md)
- [OPNsense (vRouter/cortafuegos virtual)](vrouter_opnsense.md)
- [VyOS (vRouter orientado a automatización)](vrouter_vyos.md)
- [MikroTik CHR (enrutador en la nube)](vrouter_mikrotik_chr.md)
