---
title: "Comparación VPN Overlay: Tailscale vs NetBird vs ZeroTier"
description: "Comparativa práctica entre Tailscale, NetBird y ZeroTier: arquitectura, autohospedaje, políticas de acceso y cuándo elegir cada red mesh."
tags: ['networking', 'vpn', 'wireguard', 'zero-trust']
updated: 2027-01-02
difficulty: advanced
estimated_time: 9 min
category: Redes
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Fundamentos de redes"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Comparación VPN Overlay: Tailscale vs NetBird vs ZeroTier

Conectar servidores detrás de NAT, portátiles en movimiento y nodos de Kubernetes sin abrir puertos ni mantener túneles punto a punto a mano lleva casi siempre a las mismas tres opciones: Tailscale, NetBird y ZeroTier. Todas resuelven el enlace, pero cambian bastante en control, autohospedaje y gestión de políticas. Aquí las comparamos con criterio práctico.

## 🏗️ Arquitectura Técnica

### **Modelo de Red**

```mermaid
graph TD
    A[Tailscale Node] --> B[Control Plane]
    B --> C[DERP Servers]
    B --> D[Direct Connections]

    E[NetBird Agent] --> F[Management Server]
    F --> G[Signal Server]
    F --> H[Relay Servers]

    I[ZeroTier Node] --> J[Root Servers]
    I --> K[Network Controller]
```

### **Tailscale - WireGuard + Control Plane**
- **Protocolo base**: WireGuard con NAT traversal automático
- **Control plane**: SaaS de Tailscale, o [Headscale](https://github.com/juanfont/headscale), un proyecto abierto no oficial limitado a una sola tailnet
- **Descubrimiento**: MagicDNS para resolución automática de nombres
- **Si no hay conexión directa**: tráfico reenviado por DERP o por un [peer relay](https://tailscale.com/docs/features/peer-relay)

### **NetBird - WireGuard autohospedable**
- **Protocolo base**: WireGuard
- **Control plane**: NetBird Cloud o autohospedado, con interfaz web
- **Licencia**: cliente BSD-3; `management/`, `signal/`, `relay/` y `combined/` bajo [AGPLv3](https://github.com/netbirdio/netbird/blob/main/LICENSE)
- **Seguridad**: políticas de acceso entre grupos

### **ZeroTier - Ethernet virtual**
- **Protocolo base**: propio, cifrado extremo a extremo; emula Ethernet (capa 2)
- **Control plane**: servidores raíz más un controlador de red (ZeroTier Central o propio)
- **Licencia**: desde la 1.16 el controlador usa una [licencia source-available](https://github.com/zerotier/ZeroTierOne/blob/dev/nonfree/LICENSE.md) que exige licencia de pago para uso comercial
- **Seguridad**: redes privadas con autorización de miembros y reglas de flujo

## 📊 Comparación Detallada

| Aspecto | Tailscale | NetBird | ZeroTier |
|---------|-----------|---------|----------|
| **Capa** | 3 (IP) | 3 (IP) | 2 (Ethernet) |
| **Control plane propio** | Headscale (no oficial) | Sí, oficial | Sí, con licencia de pago para uso comercial |
| **Plan gratuito en la nube** | [Personal, hasta 6 usuarios](https://tailscale.com/pricing) | Consulta su web | Consulta su web |

## 🚀 Guías de Implementación

### **Tailscale - Inicio Rápido**

```bash
# Instalación en Ubuntu/Debian
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# Ver peers
tailscale status
```

**Configuración para equipo remoto:**
```bash
# Habilitar MagicDNS
sudo tailscale up --accept-dns
```

La política de acceso se edita en el panel (Access controls) y sustituye a la que haya; los grupos y las etiquetas que use tienen que estar definidos:

```json
{
  "groups": {"group:developers": ["ana@example.com"]},
  "tagOwners": {"tag:production": ["autogroup:admin"]},
  "acls": [
    {
      "action": "accept",
      "src": ["group:developers"],
      "dst": ["tag:production:*"]
    }
  ]
}
```

### **NetBird - Autohospedado**

Necesitas una VM Linux con un dominio público apuntando a ella, TCP 443 y UDP 3478 accesibles y Docker Compose. El [quickstart oficial](https://docs.netbird.io/selfhosted/selfhosted-quickstart) genera la configuración:

```bash
curl -fsSL https://github.com/netbirdio/netbird/releases/latest/download/getting-started.sh | bash
```

### **ZeroTier - Configuración IoT**

```bash
# Instalación
curl -s https://install.zerotier.com | sudo bash

# Unirse a red
sudo zerotier-cli join <network-id>

# Autorizar dispositivo
# En ZeroTier Central: Members → Authorize
```

Las reglas de flujo se escriben en el propio controlador con el [lenguaje de reglas de ZeroTier](https://docs.zerotier.com/rules/).

## 🔒 Seguridad y control

Los tres cifran el tráfico de extremo a extremo y los tres arrancan permitiendo o gestionando el acceso desde su plano de control: quien lo controla decide qué máquinas entran en la red. Revisa la política por defecto antes de meter servidores, porque una tailnet nueva y la política `Default` de NetBird permiten que todos hablen con todos.

## 🔧 Troubleshooting Común

### **Tailscale**
```bash
# Ver estado detallado
tailscale status --json

# Reiniciar la conexión en una sola orden. Un `tailscale down` suelto, si has
# entrado por Tailscale, corta la sesión antes de llegar al `up`
sudo systemctl restart tailscaled

# Volver a las opciones por defecto (desde consola o LAN): deja de anunciar
# rutas y exit node
sudo tailscale up --reset

# Diagnóstico de red (UDP, NAT, DERP)
tailscale netcheck
```

### **NetBird**
```bash
# Ver logs del agente
sudo journalctl -u netbird

# Reset conexión
sudo systemctl restart netbird

# Ver peers
netbird status
```

### **ZeroTier**
```bash
# Ver redes
sudo zerotier-cli listnetworks

# Debug info
sudo zerotier-cli info

# Peers y tipo de conexión (DIRECT/RELAY)
sudo zerotier-cli peers
```

## 🎯 Conclusión

**Elige Tailscale si:**
- Priorizas simplicidad y velocidad de adopción
- Tu equipo es técnico pero pequeño
- Necesitas integración con identity providers

**Elige NetBird si:**
- Trabajas con Kubernetes/cloud-native
- Necesitas políticas granulares
- Compliance y soberanía de datos son críticos

**Elige ZeroTier si:**
- Tienes muchos dispositivos IoT/edge
- Necesitas escalabilidad masiva
- Operas en entornos con conectividad limitada

Cada herramienta excel en su nicho específico. La elección depende de tu arquitectura actual y requisitos de escalabilidad.

## Referencias

- [Tailscale: documentación](https://tailscale.com/kb)
- [NetBird: documentación](https://docs.netbird.io/)
- [ZeroTier: documentación](https://docs.zerotier.com/)
- [WireGuard: protocolo](https://www.wireguard.com/protocol/)
- [ZeroTier: instalación y configuración básica](zerotier.md)
