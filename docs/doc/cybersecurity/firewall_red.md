---
title: "Firewall y Seguridad de Red"
description: "Configuración de firewalls en Linux (UFW, iptables, nftables) y detección de intrusiones con Suricata y Zeek en servidores y contenedores."
tags: ['cybersecurity', 'firewall', 'networking', 'siem']
updated: 2027-01-02
difficulty: intermediate
estimated_time: 15 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Linux intermedio"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

## El problema

Levantar un servicio en un servidor Linux sin filtrar qué entra y qué sale deja expuestos puertos de administración, bases de datos y demonios que nunca deberían verse desde fuera —y cuando entra Docker en la ecuación, sus reglas de NAT pueden saltarse el cortafuegos sin avisar. Aquí repasamos cómo cerrar el perímetro con UFW, iptables y nftables, y cómo complementarlo con detección de intrusiones (Suricata y Zeek) en servidores y contenedores.

## Prerrequisitos

- Conocimientos básicos de redes (TCP/IP, puertos, protocolos).
- Acceso a un servidor Linux (Ubuntu/Debian/CentOS).
- Familiaridad con comandos de terminal.

## Firewalls en Linux

### UFW (Uncomplicated Firewall)

Interfaz simplificada para iptables, recomendado para principiantes.

#### Instalación y Configuración Básica

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install ufw

# Primero la política por defecto y las reglas
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Habilitar al final: si activas UFW sin permitir SSH, te quedas fuera
sudo ufw enable
```

#### Reglas Avanzadas

```bash
# Permitir rango de puertos
sudo ufw allow 3000:4000/tcp

# Permitir desde IP específica
sudo ufw allow from 192.168.1.100 to any port 22

# Limitar conexiones SSH
sudo ufw limit ssh

# Ver estado
sudo ufw status verbose
```

### iptables

Herramienta clásica para configuración de firewall en kernel Linux.

#### Sintaxis Básica

```bash
# Ver reglas actuales
sudo iptables -L -n

# Permitir loopback
sudo iptables -A INPUT -i lo -j ACCEPT

# Permitir conexiones establecidas
sudo iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Permitir SSH
sudo iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# Política por defecto
sudo iptables -P INPUT DROP
sudo iptables -P FORWARD DROP
sudo iptables -P OUTPUT ACCEPT

# IPv6 va aparte: sin estas reglas, todo queda abierto por IPv6
sudo ip6tables -A INPUT -i lo -j ACCEPT
sudo ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo ip6tables -A INPUT -p ipv6-icmp -j ACCEPT   # sin ICMPv6, IPv6 deja de funcionar
sudo ip6tables -A INPUT -p udp -s fe80::/10 --dport 546 -j ACCEPT   # DHCPv6
sudo ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT
sudo ip6tables -P INPUT DROP
sudo ip6tables -P FORWARD DROP
sudo ip6tables -P OUTPUT ACCEPT

# Guardar reglas
# (iptables-persistent desinstala UFW: usa uno u otro)
sudo apt install iptables-persistent
sudo netfilter-persistent save
```

### nftables

Reemplazo moderno de iptables, más eficiente y legible.

#### Ejemplo Básico

```bash
# Crear tabla
sudo nft add table inet filter

# Crear cadenas
sudo nft add chain inet filter input { type filter hook input priority 0 \; }
sudo nft add chain inet filter output { type filter hook output priority 0 \; }

# Reglas
sudo nft add rule inet filter input iif lo accept
sudo nft add rule inet filter input ct state established,related accept
sudo nft add rule inet filter input tcp dport 22 accept
# Sin ICMPv6, IPv6 deja de funcionar
sudo nft add rule inet filter input meta l4proto { icmp, ipv6-icmp } accept
sudo nft add rule inet filter input drop

# Ver reglas
sudo nft list ruleset
```

## Herramientas de Detección de Intrusiones (IDS)

### Suricata

IDS/IPS open-source, similar a Snort pero más moderno.

#### Instalación

```bash
# Ubuntu
sudo apt install suricata

# Configurar interfaz
sudo suricata -c /etc/suricata/suricata.yaml -i eth0
```

#### Configuración Básica

```yaml
# /etc/suricata/suricata.yaml
vars:
  address-groups:
    HOME_NET: "[192.168.0.0/16,10.0.0.0/8,172.16.0.0/12]"

rule-files:
  - suricata.rules
  - custom.rules
```

#### Reglas Personalizadas

```text
# Archivo custom.rules
alert tcp any any -> $HOME_NET 22 (msg:"SSH connection attempt"; sid:1000001; rev:1;)
```

#### Modos de Operación

```bash
# Modo IDS (solo detección)
suricata -c suricata.yaml -i eth0

# Modo IPS (prevención): el tráfico pasa por NFQUEUE y solo se bloquea con reglas "drop".
# Las reglas van en una tabla aparte que se evalúa DESPUÉS del cortafuegos.
# No uses "iptables -I INPUT -j NFQUEUE": lo que acepta Suricata (o el bypass, si no está
# en marcha) se salta el resto de la cadena, incluido el DROP por defecto
sudo nft add table inet ips
sudo nft add chain inet ips input { type filter hook input priority 10 \; }
sudo nft add chain inet ips output { type filter hook output priority 10 \; }
sudo nft add rule inet ips input queue num 0 bypass
sudo nft add rule inet ips output queue num 0 bypass
sudo suricata -c /etc/suricata/suricata.yaml -q 0
```

### Zeek (anteriormente Bro)

Framework de análisis de red, enfocado en seguridad.

#### Instalación y Uso

```bash
# Instalar desde el repositorio del proyecto (ejemplo para Ubuntu 24.04)
echo 'deb https://download.opensuse.org/repositories/security:/zeek/xUbuntu_24.04/ /' | sudo tee /etc/apt/sources.list.d/security:zeek.list
curl -fsSL https://download.opensuse.org/repositories/security:zeek/xUbuntu_24.04/Release.key | gpg --dearmor | sudo tee /etc/apt/trusted.gpg.d/security_zeek.gpg > /dev/null
sudo apt update
sudo apt install zeek-8.0

# Ejecutar (los logs quedan en el directorio actual)
sudo /opt/zeek/bin/zeek -i eth0 local

# Ver logs
tail -f conn.log
```

## Aplicación en Contenedores

### Docker

```bash
# Ejecutar contenedor con red host (menos seguro)
docker run --network host nginx

# Mejor: usar redes bridge y publicar puertos específicos
docker run -p 8080:80 nginx

# Ojo: los puertos publicados por Docker se saltan las reglas de UFW.
# Lo que no deba verse desde fuera, publícalo solo en localhost
docker run -p 127.0.0.1:8080:80 nginx
```

### Kubernetes

```yaml
# Network Policy para restringir tráfico
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-web
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: api
    ports:
    - protocol: TCP
      port: 80
```

## Mejores Prácticas

- **Principio de Least Privilege:** Permitir solo lo necesario.
- **Monitoreo:** Logs de firewall y alertas.
- **Actualizaciones:** Mantener reglas y firmas IDS actualizadas.
- **Testing:** Probar reglas antes de aplicar en producción.

## Troubleshooting

```bash
# Ver logs de UFW
sudo tail -f /var/log/ufw.log

# Ver logs de Suricata
sudo tail -f /var/log/suricata/fast.log

# Ver conexiones activas
sudo ss -tuln
sudo netstat -tuln
```

## Referencias

- [UFW Documentation](https://help.ubuntu.com/community/UFW)
- [iptables Tutorial](https://netfilter.org/documentation/)
- [nftables Wiki](https://wiki.nftables.org/)
- [Suricata User Guide](https://suricata.readthedocs.io/)
- [Zeek Documentation](https://docs.zeek.org/)
- [nftables + fail2ban — Muralla y portero](nftables_fail2ban.md)
- [OPNsense (vRouter/cortafuegos virtual)](../networking/vrouter_opnsense.md)
- [Zero Trust en Práctica](zero_trust.md)
- [Tablas de Puertos Comunes](../networking/tablas_puertos_comunes.md)