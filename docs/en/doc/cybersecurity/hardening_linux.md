---
title: "Linux Server Hardening"
description: "Practical Linux server hardening guide: SSH, users, kernel sysctl, minimal services and continuous auditing."
updated: 2027-01-01
last_reviewed: 2026-12-26
tags: ['cybersecurity', 'linux', 'hardening', 'firewall']
difficulty: intermediate
category: Cybersecurity
status: published
estimated_time: 35 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Intermediate Linux"
---


# Linux Server Hardening

## Introduction

This guide provides a complete checklist for securing production Linux servers, following security best practices and CIS (Center for Internet Security) standards.

## Hardening Checklist

### 1. Updates and Patches

#### Debian/Ubuntu
```bash
# Update system
apt update && apt upgrade -y

# Configure automatic updates
apt install unattended-upgrades -y
dpkg-reconfigure -plow unattended-upgrades

# Verify package integrity
debsums -c
```

#### RHEL/CentOS/Rocky
```bash
# Update system
yum update -y

# Configure automatic updates
yum install dnf-automatic -y
systemctl enable --now dnf-automatic-install.timer

# Verify integrity
rpm -Va
```

### 2. User and Password Management

#### Create administrative user
```bash
# Create user with sudo
useradd -m -s /bin/bash admin
passwd admin
usermod -aG sudo admin  # Debian/Ubuntu
usermod -aG wheel admin # RHEL/CentOS

# Remove unnecessary default users
userdel -r games
userdel -r irc
```

#### Configure strong password policies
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
# Password expiration
chage -M 90 -m 7 -W 14 admin

# Account lockout after failed attempts (pam_faillock)
# RHEL/Rocky: with authselect, without editing PAM by hand
authselect enable-feature with-faillock
# Debian/Ubuntu: the order of the PAM lines matters; see pam_faillock(8) in References
```

```ini
# /etc/security/faillock.conf
deny = 5
unlock_time = 900
```

### 3. Advanced SSH Hardening

#### Complete SSH configuration
Do this with a session open and after checking that you can log in with your key and a user with `sudo`: this configuration shuts out passwords and root logins. It goes in a `00-` fragment because `sshd` keeps the first value it reads, and another fragment, such as the `50-cloud-init.conf` of many images, can leave passwords enabled.

```bash
# /etc/ssh/sshd_config.d/00-hardening.conf
# While testing, listen on both ports
Port 22                                # Remove it once you can log in through 2222
Port 2222                              # New port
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
AllowUsers admin                       # Specific users only

# Strong cryptography
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com
# KexAlgorithms: do not pin it, or you lose the default post-quantum exchange

```

The order matters. On the RHEL family, SELinux only lets `sshd` listen on labelled ports: if you set 2222 alone without labelling it, the service is left with no port at all and you are locked out.

```bash
# 1. RHEL/Rocky: label the port (policycoreutils-python-utils package)
semanage port -a -t ssh_port_t -p tcp 2222

# 2. Open the new port in the firewall you use, without closing 22 yet
firewall-cmd --permanent --add-port=2222/tcp && firewall-cmd --reload   # RHEL/Rocky
ufw allow 2222/tcp                                                      # Debian/Ubuntu

# 3. Validate, apply and check
sshd -t && systemctl restart sshd      # Debian/Ubuntu: ssh
ss -tlnp | grep -E ':(22|2222) '       # both must show up
sshd -T | grep -E '^(passwordauthentication|permitrootlogin) '

# Ubuntu 24.04+ (socket activation): the port is applied by ssh.socket
# systemctl daemon-reload && systemctl restart ssh.socket
```

#### SSH key authentication
```bash
# On client, generate SSH key
ssh-keygen -t ed25519 -C "admin@server"

# Copy key to server
ssh-copy-id -i ~/.ssh/id_ed25519.pub admin@server -p 2222

# On server, secure permissions
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys
```

#### Implement 2FA with Google Authenticator
```bash
# Install
apt install libpam-google-authenticator -y

# Configure for user
google-authenticator

# /etc/pam.d/sshd (add)
auth required pam_google_authenticator.so

# /etc/ssh/sshd_config
KbdInteractiveAuthentication yes
AuthenticationMethods publickey,keyboard-interactive
```

### 4. Firewall (UFW and firewalld)

#### UFW (Debian/Ubuntu)
```bash
# Install and enable
apt install ufw -y
ufw default deny incoming
ufw default allow outgoing

# Allow specific services
ufw allow 2222/tcp comment 'SSH'
ufw allow 80/tcp comment 'HTTP'
ufw allow 443/tcp comment 'HTTPS'

# Rate limit SSH
ufw limit 2222/tcp

# Enable
ufw enable
ufw status verbose
```

#### firewalld (RHEL/CentOS)
```bash
# Install and enable
yum install firewalld -y
systemctl enable --now firewalld

# Configure default zone
firewall-cmd --set-default-zone=public

# Allow services
firewall-cmd --permanent --add-service=http
firewall-cmd --permanent --add-service=https

# SSH rate limiting
# No limit here: a rich rule limit is global, not per IP, and a scanner would lock you out. Fail2Ban takes care of that
firewall-cmd --permanent --add-port=2222/tcp
firewall-cmd --permanent --remove-service=ssh   # only once you can log in through 2222

# Apply changes
firewall-cmd --reload
```

### 5. Kernel and Sysctl - Complete Configuration

```ini
# /etc/sysctl.conf or /etc/sysctl.d/99-hardening.conf

# IP Forwarding (disable if not a router)
net.ipv4.ip_forward = 0
net.ipv6.conf.all.forwarding = 0

# IP spoofing protection
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.default.rp_filter = 1

# Ignore ICMP redirects
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0

# Don't send ICMP redirects
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.default.send_redirects = 0

# SYN flood protection
net.ipv4.tcp_syncookies = 1
net.ipv4.tcp_max_syn_backlog = 2048

# Ignore pings (optional)
net.ipv4.icmp_echo_ignore_all = 1

# ASLR (Address Space Layout Randomization)
kernel.randomize_va_space = 2

# Core dumps of setuid binaries (disable)
kernel.core_uses_pid = 1
fs.suid_dumpable = 0
```

```bash
# Apply changes
sysctl --system
```

### 6. Advanced Logging and Auditing

#### Configure auditd
```bash
# Install
apt install auditd audispd-plugins -y

# /etc/audit/rules.d/hardening.rules
# Monitor config file changes
-w /etc/passwd -p wa -k passwd_changes
-w /etc/group -p wa -k group_changes
-w /etc/shadow -p wa -k shadow_changes
-w /etc/sudoers -p wa -k sudoers_changes

# Monitor login attempts
-w /var/log/faillog -p wa -k logins
-w /var/log/lastlog -p wa -k logins

# Monitor privileged commands
-a always,exit -F arch=b64 -S execve -F euid=0 -k root_commands

# Load rules
auditctl -R /etc/audit/rules.d/hardening.rules
systemctl restart auditd
```

#### Configure logrotate
```text
# /etc/logrotate.d/rsyslog already exists: edit it. A second file with the same
# paths makes logrotate reject the entry as a duplicate. Without rsyslog (Debian 12
# does not ship it by default) these logs do not exist: everything goes to the journal.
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

#### Send logs to centralized server
```bash
# /etc/rsyslog.conf
*.* @@log-server.example.com:514  # TCP
# *.* @log-server.example.com:514 # UDP (one of the two, not both)

systemctl restart rsyslog
```

### 7. Service Management

#### List and disable unnecessary services
```bash
# List active services
systemctl list-units --type=service --state=running

# Disable unnecessary services
systemctl disable --now avahi-daemon
systemctl disable --now cups
systemctl disable --now bluetooth

# Check services listening on network
ss -tulpn
netstat -tulpn
```

#### Configure SELinux (RHEL/CentOS)
```bash
# Check status
sestatus

# Enable SELinux in enforcing mode
# /etc/selinux/config
SELINUX=enforcing
SELINUXTYPE=targeted

# Apply contexts
restorecon -Rv /var/www/html

# Troubleshooting
audit2allow -a -M custom_policy
semodule -i custom_policy.pp
```

#### Configure AppArmor (Debian/Ubuntu)
```bash
# Check status
aa-status

# Create profile for application
aa-genprof /usr/bin/myapp

# Enable profile
aa-enforce /etc/apparmor.d/usr.bin.myapp
```

### 8. Malware Protection

#### ClamAV
```bash
# Install
apt install clamav clamav-daemon -y

# Update definitions
freshclam

# Scan system
clamscan -r --infected --move=/var/lib/clamav-quarantine /home

# Scheduled scan (crontab)
0 2 * * * /usr/bin/clamscan -r --quiet --infected --log=/var/log/clamav/scan.log /home
```

#### rkhunter and chkrootkit
```bash
# Install
apt install rkhunter chkrootkit -y

# Run rkhunter
rkhunter --update
rkhunter --check

# Run chkrootkit
chkrootkit
```

### 9. Filesystem Protection

#### Configure partitions with secure mount options
```text
# /etc/fstab (example UUIDs: get yours with blkid)
UUID=11111111-1111-1111-1111-111111111111 /tmp  ext4 defaults,noexec,nosuid,nodev 0 0
UUID=22222222-2222-2222-2222-222222222222 /var  ext4 defaults,nosuid              0 0
UUID=33333333-3333-3333-3333-333333333333 /home ext4 defaults,nodev,nosuid        0 0
```

```bash
# Check the file before remounting or rebooting
findmnt --verify
mount -o remount /tmp
```

#### Configure critical permissions
```bash
# Protect sensitive files
# /etc/shadow and /etc/gshadow: keep the package permissions (they differ between distributions)
chmod 644 /etc/passwd
chmod 644 /etc/group

# Remove unnecessary SUID/SGID
find / -perm /4000 -type f -exec ls -ld {} \;
find / -perm /2000 -type f -exec ls -ld {} \;

# Remove SUID from non-essential files
chmod g-s /usr/bin/wall
```

## Automated Hardening Script

```bash
#!/bin/bash
# hardening.sh - Automated hardening script

set -euo pipefail

LOGFILE="/var/log/hardening.log"

log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOGFILE"
}

log "Starting system hardening..."

# Update system
log "Updating packages..."
apt update && apt upgrade -y

# Configure firewall
log "Configuring UFW..."
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw --force enable

# SSH hardening
log "Configuring SSH..."
# In sshd the first value read wins: 00- is read before the other fragments.
# Before running, check that you can log in with a key.
cat > /etc/ssh/sshd_config.d/00-hardening.conf <<EOF
PermitRootLogin no
PasswordAuthentication no
EOF
if ! sshd -t; then
    rm /etc/ssh/sshd_config.d/00-hardening.conf
    log "sshd -t failed: SSH change removed"
    exit 1
fi
systemctl reload ssh

# Kernel hardening
log "Applying kernel configuration..."
cat >> /etc/sysctl.d/99-hardening.conf <<EOF
net.ipv4.ip_forward=0
net.ipv4.conf.all.rp_filter=1
net.ipv4.conf.all.accept_redirects=0
net.ipv4.tcp_syncookies=1
kernel.randomize_va_space=2
EOF
sysctl -p /etc/sysctl.d/99-hardening.conf

# Install security tools
log "Installing tools..."
apt install -y fail2ban auditd rkhunter

log "Hardening completed. Review $LOGFILE"
```

## Automation and Audit Tools

### Lynis
```bash
# Install
apt install lynis -y

# Run full audit
lynis audit system

# Review recommendations
cat /var/log/lynis.log
```

### OpenSCAP
```bash
# Install
apt install libopenscap8 -y

# Download CIS profiles
wget https://github.com/ComplianceAsCode/content/releases/download/v0.1.82/scap-security-guide-0.1.82.zip
unzip scap-security-guide-0.1.82.zip

# Scan system
oscap xccdf eval --profile xccdf_org.ssgproject.content_profile_cis_level1_server \
  --results scan-results.xml \
  scap-security-guide-0.1.82/ssg-ubuntu2204-ds.xml

# Generate HTML report
oscap xccdf generate report scan-results.xml > report.html
```

### Ansible for Hardening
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
        dest: /etc/ssh/sshd_config.d/00-hardening.conf   # the first value read wins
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
        - 22    # the port your sshd listens on
        - 80
        - 443

  handlers:
    - name: restart ssh
      service:
        name: ssh
        state: restarted
```

## Continuous Monitoring

### Fail2Ban for brute-force protection
```bash
# Install
apt install fail2ban -y
```

```ini
# /etc/fail2ban/jail.local
[sshd]
enabled = true
port = 2222
filter = sshd
# Reads the journal: on Debian 12 without rsyslog there is no /var/log/auth.log and fail2ban will not start
backend = systemd
maxretry = 3
bantime = 3600
findtime = 600
```

```bash
systemctl restart fail2ban

# Check bans
fail2ban-client status sshd
```

### AIDE (Advanced Intrusion Detection Environment)
```bash
# Install
apt install aide -y

# Initialize database
aideinit

# Move database
mv /var/lib/aide/aide.db.new /var/lib/aide/aide.db

# Check integrity (run daily)
aide --check

# Cron job
0 3 * * * /usr/bin/aide --check | mail -s "AIDE Report" admin@example.com
```

## Final Validation Checklist

- [ ] Automatic updates configured
- [ ] SSH configured on non-standard port with keys
- [ ] Root login disabled
- [ ] Firewall active with minimal rules
- [ ] SELinux/AppArmor in enforcing mode
- [ ] Auditd configured and functional
- [ ] Fail2Ban active for SSH
- [ ] Unnecessary services disabled
- [ ] Security kernel parameters applied
- [ ] Logs rotating correctly
- [ ] AIDE or similar for intrusion detection
- [ ] Lynis scan passed
- [ ] Backups configured and tested

## References

- [CIS Linux Benchmarks](https://www.cisecurity.org/cis-benchmarks/)
- [Lynis](https://cisofy.com/lynis/)
- [OpenSCAP](https://www.open-scap.org/)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)
- [Debian Hardening (wiki)](https://wiki.debian.org/Hardening)
- [Red Hat Security Hardening (RHEL 9)](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/security_hardening/index)
- [pam_faillock(8)](https://manpages.ubuntu.com/manpages/noble/man8/pam_faillock.8.html) · [`with-faillock` in authselect](https://github.com/authselect/authselect/blob/master/profiles/sssd/README) · [sshd_config(5)](https://man.openbsd.org/sshd_config) · [findmnt(8)](https://man7.org/linux/man-pages/man8/findmnt.8.html)
- [Ubuntu: changing Port with ssh.socket (bug 2069041)](https://bugs.launchpad.net/ubuntu/+source/openssh/+bug/2069041)
- [SSH Security](../linux/ssh_security.md)
- [nftables + fail2ban — Wall and doorman](nftables_fail2ban.md)
- [Unattended upgrades on Debian with unattended-upgrades](../linux/unattended_upgrades.md)
