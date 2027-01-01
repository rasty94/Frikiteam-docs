---
title: "Hardening de Servidores Linux"
description: "Guía práctica de hardening en servidores Linux: SSH, usuarios, kernel sysctl, servicios mínimos y auditoría continua."
updated: 2027-01-01
tags: ['cybersecurity', 'linux', 'hardening', 'firewall']
difficulty: intermediate
estimated_time: 35 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Linux intermedio"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Hardening de Servidores Linux

## Introducción

Esta guía proporciona un checklist completo para securizar servidores Linux en producción, siguiendo las mejores prácticas de seguridad y estándares CIS (Center for Internet Security).

## Checklist de Hardening

### 1. Actualizaciones y Parches

#### Debian/Ubuntu
```bash
# Actualizar sistema
apt update && apt upgrade -y

# Configurar actualizaciones automáticas
apt install unattended-upgrades -y
dpkg-reconfigure -plow unattended-upgrades

# Verificar integridad de paquetes
debsums -c
```

#### RHEL/CentOS/Rocky
```bash
# Actualizar sistema
yum update -y

# Configurar actualizaciones automáticas
yum install dnf-automatic -y
systemctl enable --now dnf-automatic-install.timer

# Verificar integridad
rpm -Va
```

### 2. Gestión de Usuarios y Contraseñas

#### Crear usuario administrativo
```bash
# Crear usuario con sudo
useradd -m -s /bin/bash admin
passwd admin
usermod -aG sudo admin  # Debian/Ubuntu
usermod -aG wheel admin # RHEL/CentOS

# Remover usuarios por defecto innecesarios
userdel -r games
userdel -r irc
```

#### Configurar políticas de contraseñas fuertes
```ini
# /etc/security/pwquality.conf
minlen = 14
dcredit = -1
ucredit = -1
ocredit = -1
lcredit = -1
minclass = 4
```

```bash
# Expiración de contraseñas
chage -M 90 -m 7 -W 14 admin

# Bloqueo de cuenta tras intentos fallidos (pam_faillock)
# RHEL/Rocky: con authselect, sin editar PAM a mano
authselect enable-feature with-faillock
# Debian/Ubuntu: el orden de las líneas PAM importa; ver pam_faillock(8) en Referencias
```

```ini
# /etc/security/faillock.conf
deny = 5
unlock_time = 900
```

### 3. SSH Hardening Avanzado

#### Configuración completa SSH
Hazlo con una sesión abierta y habiendo comprobado antes que entras con tu clave y un usuario con `sudo`: esta configuración cierra las contraseñas y el acceso de root. Va en un fragmento `00-` porque `sshd` se queda con el primer valor que lee, y otro fragmento, como el `50-cloud-init.conf` de muchas imágenes, puede dejar las contraseñas activas.

```bash
# /etc/ssh/sshd_config.d/00-hardening.conf
# Mientras pruebas, escucha en los dos puertos
Port 22                                # Quítalo cuando ya entres por el 2222
Port 2222                              # Puerto nuevo
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
PermitEmptyPasswords no
KbdInteractiveAuthentication no
UsePAM yes
X11Forwarding no
AllowTcpForwarding no
ClientAliveInterval 300
ClientAliveCountMax 2
MaxAuthTries 3
MaxSessions 2
LoginGraceTime 60
AllowUsers admin                       # Solo usuarios específicos

# Criptografía fuerte
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com
# KexAlgorithms: no la fijes, o perderás el intercambio poscuántico por defecto

```

El orden importa. En la familia RHEL, SELinux solo deja a `sshd` escuchar en los puertos etiquetados: si pones únicamente el 2222 sin etiquetarlo, el servicio se queda sin ningún puerto y te quedas fuera.

```bash
# 1. RHEL/Rocky: etiquetar el puerto (paquete policycoreutils-python-utils)
semanage port -a -t ssh_port_t -p tcp 2222

# 2. Abrir el puerto nuevo en el cortafuegos que uses, sin cerrar todavía el 22
firewall-cmd --permanent --add-port=2222/tcp && firewall-cmd --reload   # RHEL/Rocky
ufw allow 2222/tcp                                                      # Debian/Ubuntu

# 3. Validar, aplicar y comprobar
sshd -t && systemctl restart sshd      # Debian/Ubuntu: ssh
ss -tlnp | grep -E ':(22|2222) '       # tienen que salir los dos
sshd -T | grep -E '^(passwordauthentication|permitrootlogin) '

# Ubuntu 24.04+ (activación por socket): el puerto lo aplica ssh.socket
# systemctl daemon-reload && systemctl restart ssh.socket
```

#### Autenticación con claves SSH
```bash
# En el cliente, generar clave SSH
ssh-keygen -t ed25519 -C "admin@server"

# Copiar clave al servidor
ssh-copy-id -i ~/.ssh/id_ed25519.pub admin@server -p 2222

# En el servidor, asegurar permisos
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys
```

#### Implementar 2FA con Google Authenticator
```bash
# Instalar
apt install libpam-google-authenticator -y

# Configurar para usuario
google-authenticator

# /etc/pam.d/sshd (añadir)
auth required pam_google_authenticator.so

# /etc/ssh/sshd_config
KbdInteractiveAuthentication yes
AuthenticationMethods publickey,keyboard-interactive
```

### 4. Firewall (UFW y firewalld)

#### UFW (Debian/Ubuntu)
```bash
# Instalar y habilitar
apt install ufw -y
ufw default deny incoming
ufw default allow outgoing

# Permitir servicios específicos
ufw allow 2222/tcp comment 'SSH'
ufw allow 80/tcp comment 'HTTP'
ufw allow 443/tcp comment 'HTTPS'

# Limitar intentos SSH
ufw limit 2222/tcp

# Habilitar
ufw enable
ufw status verbose
```

#### firewalld (RHEL/CentOS)
```bash
# Instalar y habilitar
yum install firewalld -y
systemctl enable --now firewalld

# Configurar zona por defecto
firewall-cmd --set-default-zone=public

# Permitir servicios
firewall-cmd --permanent --add-service=http
firewall-cmd --permanent --add-service=https

# Rate limiting para SSH
# Sin límite aquí: el de una rich rule es global, no por IP, y un escáner te dejaría fuera. De eso se ocupa Fail2Ban
firewall-cmd --permanent --add-port=2222/tcp
firewall-cmd --permanent --remove-service=ssh   # solo cuando ya entres por el 2222

# Aplicar cambios
firewall-cmd --reload
```

### 5. Kernel y Sysctl - Configuración Completa

```ini
# /etc/sysctl.conf o /etc/sysctl.d/99-hardening.conf

# IP Forwarding (deshabilitar si no es router)
net.ipv4.ip_forward = 0
net.ipv6.conf.all.forwarding = 0

# Protección contra IP spoofing
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.default.rp_filter = 1

# Ignorar ICMP redirects
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0

# No enviar ICMP redirects
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.default.send_redirects = 0

# Protección contra SYN flood
net.ipv4.tcp_syncookies = 1
net.ipv4.tcp_max_syn_backlog = 2048

# Ignorar pings (opcional)
net.ipv4.icmp_echo_ignore_all = 1

# ASLR (Address Space Layout Randomization)
kernel.randomize_va_space = 2

# Core dumps de binarios setuid (deshabilitar)
kernel.core_uses_pid = 1
fs.suid_dumpable = 0
```

```bash
# Aplicar cambios
sysctl --system
```

### 6. Logging y Auditoría Avanzada

#### Configurar auditd
```bash
# Instalar
apt install auditd audispd-plugins -y

# /etc/audit/rules.d/hardening.rules
# Monitorear cambios en archivos de configuración
-w /etc/passwd -p wa -k passwd_changes
-w /etc/group -p wa -k group_changes
-w /etc/shadow -p wa -k shadow_changes
-w /etc/sudoers -p wa -k sudoers_changes

# Monitorear intentos de login
-w /var/log/faillog -p wa -k logins
-w /var/log/lastlog -p wa -k logins

# Monitorear comandos privilegiados
-a always,exit -F arch=b64 -S execve -F euid=0 -k root_commands

# Cargar reglas
auditctl -R /etc/audit/rules.d/hardening.rules
systemctl restart auditd
```

#### Configurar logrotate
```text
# /etc/logrotate.d/rsyslog ya existe: edítalo. Un segundo fichero con las mismas
# rutas hace que logrotate rechace la entrada por duplicada. Sin rsyslog (Debian 12
# no lo trae por defecto) estos logs no existen: todo va al journal.
/var/log/syslog
/var/log/mail.log
/var/log/kern.log
/var/log/auth.log
/var/log/user.log
/var/log/cron.log
{
    rotate 90
    daily
    missingok
    notifempty
    compress
    delaycompress
    sharedscripts
    postrotate
        /usr/lib/rsyslog/rsyslog-rotate
    endscript
}
```

#### Enviar logs a servidor centralizado
```bash
# /etc/rsyslog.conf
*.* @@log-server.example.com:514  # TCP
# *.* @log-server.example.com:514 # UDP (uno de los dos, no ambos)

systemctl restart rsyslog
```

### 7. Gestión de Servicios

#### Listar y deshabilitar servicios innecesarios
```bash
# Listar servicios activos
systemctl list-units --type=service --state=running

# Deshabilitar servicios innecesarios
systemctl disable --now avahi-daemon
systemctl disable --now cups
systemctl disable --now bluetooth

# Verificar servicios escuchando en red
ss -tulpn
netstat -tulpn
```

#### Configurar SELinux (RHEL/CentOS)
```bash
# Verificar estado
sestatus

# Habilitar SELinux en modo enforcing
# /etc/selinux/config
SELINUX=enforcing
SELINUXTYPE=targeted

# Aplicar contextos
restorecon -Rv /var/www/html

# Troubleshooting
audit2allow -a -M custom_policy
semodule -i custom_policy.pp
```

#### Configurar AppArmor (Debian/Ubuntu)
```bash
# Verificar estado
aa-status

# Crear perfil para aplicación
aa-genprof /usr/bin/myapp

# Habilitar perfil
aa-enforce /etc/apparmor.d/usr.bin.myapp
```

### 8. Protección contra Malware

#### ClamAV
```bash
# Instalar
apt install clamav clamav-daemon -y

# Actualizar definiciones
freshclam

# Escanear sistema
clamscan -r --infected --move=/var/lib/clamav-quarantine /home

# Escaneo programado (crontab)
0 2 * * * /usr/bin/clamscan -r --quiet --infected --log=/var/log/clamav/scan.log /home
```

#### rkhunter y chkrootkit
```bash
# Instalar
apt install rkhunter chkrootkit -y

# Ejecutar rkhunter
rkhunter --update
rkhunter --check

# Ejecutar chkrootkit
chkrootkit
```

### 9. Protección de Filesystem

#### Configurar particiones con opciones de montaje seguras
```text
# /etc/fstab (UUID de ejemplo: saca los tuyos con blkid)
UUID=11111111-1111-1111-1111-111111111111 /tmp  ext4 defaults,noexec,nosuid,nodev 0 0
UUID=22222222-2222-2222-2222-222222222222 /var  ext4 defaults,nosuid              0 0
UUID=33333333-3333-3333-3333-333333333333 /home ext4 defaults,nodev,nosuid        0 0
```

```bash
# Comprobar el fichero antes de remontar o reiniciar
findmnt --verify
mount -o remount /tmp
```

#### Configurar permisos críticos
```bash
# Proteger archivos sensibles
# /etc/shadow y /etc/gshadow: deja los permisos del paquete (cambian según la distribución)
chmod 644 /etc/passwd
chmod 644 /etc/group

# Eliminar permisos SUID/SGID innecesarios
find / -perm /4000 -type f -exec ls -ld {} \;
find / -perm /2000 -type f -exec ls -ld {} \;

# Remover SUID de archivos no esenciales
chmod g-s /usr/bin/wall
```

## Script de Hardening Automatizado

```bash
#!/bin/bash
# hardening.sh - Script automatizado de hardening

set -euo pipefail

LOGFILE="/var/log/hardening.log"

log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOGFILE"
}

log "Iniciando hardening de sistema..."

# Actualizar sistema
log "Actualizando paquetes..."
apt update && apt upgrade -y

# Configurar firewall
log "Configurando UFW..."
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw --force enable

# SSH hardening
log "Configurando SSH..."
# En sshd gana el primer valor leído: 00- se lee antes que el resto de fragmentos.
# Antes de ejecutar, comprueba que entras con clave.
cat > /etc/ssh/sshd_config.d/00-hardening.conf <<EOF
PermitRootLogin no
PasswordAuthentication no
EOF
if ! sshd -t; then
    rm /etc/ssh/sshd_config.d/00-hardening.conf
    log "sshd -t falla: cambio de SSH retirado"
    exit 1
fi
systemctl reload ssh

# Kernel hardening
log "Aplicando configuración de kernel..."
cat >> /etc/sysctl.d/99-hardening.conf <<EOF
net.ipv4.ip_forward=0
net.ipv4.conf.all.rp_filter=1
net.ipv4.conf.all.accept_redirects=0
net.ipv4.tcp_syncookies=1
kernel.randomize_va_space=2
EOF
sysctl -p /etc/sysctl.d/99-hardening.conf

# Instalar herramientas de seguridad
log "Instalando herramientas..."
apt install -y fail2ban auditd rkhunter

log "Hardening completado. Revisar $LOGFILE"
```

## Herramientas de Automatización y Auditoría

### Lynis
```bash
# Instalar
apt install lynis -y

# Ejecutar auditoría completa
lynis audit system

# Revisar recomendaciones
cat /var/log/lynis.log
```

### OpenSCAP
```bash
# Instalar
apt install libopenscap8 -y

# Descargar perfiles CIS
wget https://github.com/ComplianceAsCode/content/releases/download/v0.1.82/scap-security-guide-0.1.82.zip
unzip scap-security-guide-0.1.82.zip

# Escanear sistema
oscap xccdf eval --profile xccdf_org.ssgproject.content_profile_cis_level1_server \
  --results scan-results.xml \
  scap-security-guide-0.1.82/ssg-ubuntu2204-ds.xml

# Generar reporte HTML
oscap xccdf generate report scan-results.xml > report.html
```

### Ansible para Hardening
```yaml
# hardening.yml
---
- name: Linux Server Hardening
  hosts: all
  become: yes
  tasks:
    - name: Update all packages
      apt:
        upgrade: dist
        update_cache: yes

    - name: Configure SSH
      copy:
        dest: /etc/ssh/sshd_config.d/00-hardening.conf   # el primer valor leído gana
        content: |
          PermitRootLogin no
          PasswordAuthentication no
        mode: '0600'
        validate: sshd -t -f %s
      notify: restart ssh

    - name: Configure UFW
      ufw:
        rule: allow
        port: '{{ item }}'
        proto: tcp
      loop:
        - 22    # el puerto en el que escuche tu sshd
        - 80
        - 443

  handlers:
    - name: restart ssh
      service:
        name: ssh
        state: restarted
```

## Monitoreo Continuo

### Fail2Ban para protección contra brute-force
```bash
# Instalar
apt install fail2ban -y
```

```ini
# /etc/fail2ban/jail.local
[sshd]
enabled = true
port = 2222
filter = sshd
# Lee del journal: en Debian 12 sin rsyslog no existe /var/log/auth.log y fail2ban no arranca
backend = systemd
maxretry = 3
bantime = 3600
findtime = 600
```

```bash
systemctl restart fail2ban

# Verificar bans
fail2ban-client status sshd
```

### AIDE (Advanced Intrusion Detection Environment)
```bash
# Instalar
apt install aide -y

# Inicializar base de datos
aideinit

# Mover base de datos
mv /var/lib/aide/aide.db.new /var/lib/aide/aide.db

# Verificar integridad (ejecutar diariamente)
aide --check

# Cron job
0 3 * * * /usr/bin/aide --check | mail -s "AIDE Report" admin@example.com
```

## Checklist Final de Validación

- [ ] Actualizaciones automáticas configuradas
- [ ] SSH configurado en puerto no estándar con claves
- [ ] Root login deshabilitado
- [ ] Firewall activo con reglas mínimas
- [ ] SELinux/AppArmor en modo enforcing
- [ ] Auditd configurado y funcional
- [ ] Fail2Ban activo para SSH
- [ ] Servicios innecesarios deshabilitados
- [ ] Kernel parameters de seguridad aplicados
- [ ] Logs rotando correctamente
- [ ] AIDE o similar para detección de intrusiones
- [ ] Escaneo con Lynis pasado
- [ ] Backups configurados y probados

## Referencias

- [CIS Linux Benchmarks](https://www.cisecurity.org/cis-benchmarks/)
- [Lynis](https://cisofy.com/lynis/)
- [OpenSCAP](https://www.open-scap.org/)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)
- [Debian Hardening (wiki)](https://wiki.debian.org/Hardening)
- [Red Hat Security Hardening (RHEL 9)](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/security_hardening/index)
- [pam_faillock(8)](https://manpages.ubuntu.com/manpages/noble/man8/pam_faillock.8.html) · [`with-faillock` en authselect](https://github.com/authselect/authselect/blob/master/profiles/sssd/README) · [sshd_config(5)](https://man.openbsd.org/sshd_config) · [findmnt(8)](https://man7.org/linux/man-pages/man8/findmnt.8.html)
- [Ubuntu: cambiar Port con ssh.socket (bug 2069041)](https://bugs.launchpad.net/ubuntu/+source/openssh/+bug/2069041)
- [Seguridad SSH](../linux/ssh_security.md)
- [nftables + fail2ban — Muralla y portero](nftables_fail2ban.md)
- [Actualizaciones desatendidas en Debian con unattended-upgrades](../linux/unattended_upgrades.md)
