---
title: "🚀 Welcome to Frikiteam Docs 🚀"
description: Complete technical documentation on DevOps, infrastructure, containers and cloud. Practical guides for Ansible, Docker, Kubernetes, OpenStack and more.
keywords: devops, infrastructure, docker, kubernetes, ansible, terraform, openstack, proxmox, haproxy, ceph, networking
tags: ['documentation', 'devops']
updated: 2026-07-19
---

# 🚀 Welcome to Frikiteam Docs 🚀

Welcome to Frikiteam's technical documentation! I am a professional passionate about technology who shares knowledge and experiences in the world of infrastructure, cloud, and automation.

## 🎯 My Idea

My idea is to provide practical, clear, and useful documentation about the technologies I use daily. I want to share not only theory but also real experiences, tricks, and best practices I've learned in the technological "trenches."

## 🆕 Latest Updates

### 📅 **December 27, 2026**

#### **See what happens on your network and your servers (ES/EN)**

- **Cybersecurity**: [Falco: Runtime Detection](doc/cybersecurity/falco.md).
- **Cybersecurity**: [nmap to audit your own network](doc/cybersecurity/nmap.md).
- **Networking**: [iperf3: actually measuring your home network](doc/networking/iperf3.md).

### 📅 **December 26, 2026**

#### **From the blog to the docs (ES/EN)**

- **DevOps**: [n8n: user onboarding and a Telegram bot without writing code](doc/automation/n8n.md).
- **DevOps**: [Ansible: what it is and what it is for](doc/ansible/ansible_que_es.md).
- **Containers**: [Docker: what it is and how it differs from a virtual machine](doc/docker/docker_que_es.md).
- **Networking**: [HAProxy with several certificates on the same frontend](doc/haproxy/haproxy_multicertificado.md).

### 📅 **December 13, 2026**

#### **Invisible SSH (ES/EN)**

- **Cybersecurity**: [Invisible SSH with port knocking and SPA (knockd and fwknop)](doc/cybersecurity/port_knocking.md) — SSH on 65022 with `ssh.socket`, an nftables ruleset that closes everything, knockd and why it can be replayed, SPA with fwknop over nftables, `ProxyCommand`, and which clients (Termius, SecureCRT, PuTTY, MobaXterm) can knock.
- **Cybersecurity**: [Port knocking and SPA on Rocky Linux 10 and RHEL: firewalld and SELinux](doc/cybersecurity/port_knocking_rhel.md) — the same recipe on Rocky Linux 10.3, from start to finish: `semanage` so `sshd` can listen on the new port, firewalld with expiring ipsets and a `DROP` target, knockd and fwknop from EPEL, and why fwknop's native firewalld mode opens nothing.
- **Linux**: [Automatic rollback: change the firewall or SSH without locking yourself out](doc/linux/vuelta_atras_automatica.md) — a `systemd-run` timer that undoes the change unless you cancel it, why `AccuracySec=1s`, the open-session trap, snapshot and restore scripts for nftables and firewalld, and a rescue unit to test a reboot.

### 📅 **December 11, 2026**

#### **Linux on an iPad (ES/EN)**

- **Linux**: [Linux on an iPad 6: Omarchy A dual-booting with iPadOS](doc/linux/linux_en_un_ipad_6.md) — what is behind it (checkm8, PongoOS, m1n1), the storage, what failed and what it costs to boot.
- **Orchard and Omarchy A**: [Installing and booting Linux with checkm8](doc/linux/ipad6_orchard_omarchy.md) — `orchard install`, `orchard launch`, DFU, SSH and updates.

### 📅 **December 8, 2026**

#### **A broken phone as a server (ES/EN)**

- **Android**: [A OnePlus 7T with a broken screen as a home server](doc/android/oneplus7t_servidor_domestico.md) — the whole journey: `scrcpy`, unlocking the bootloader blind, LineageOS 24.0, screenless ADB built into the images, Homedroid with SSH, Caddy and MCP, and what it costs in security.
- **ADB without a screen**: [Patching product and system_ext](doc/android/oneplus7t_adb_sin_pantalla.md) — what decides whether ADB asks for permission, the Docker container, the full scripts and flashing from fastbootd
- **Recovery with ADB root**: [Repacking the recovery ramdisk](doc/android/oneplus7t_recovery_adb_root.md) — the v2 boot header, LZ4 and cpio, and formatting `/data` as ext4
- **Settings for 24/7**: [Android plugged in 24/7](doc/android/oneplus7t_ajustes_24x7.md) — charge limited to 80%, airplane mode with Wi-Fi, disabled apps and `scrcpy`, all over ADB

### 📅 **November 25, 2026**

#### **Homelab as code and day-2 operations (ES/EN)**

- **Cloud-init templates**: [Cloud-init templates in Proxmox](doc/proxmox/cloud_init_templates.md) — a template from the Debian 13 cloud image, user, SSH keys and IP with `qm set`, linked and full clones, `cicustom` snippets and qemu-guest-agent.
- **OpenTofu**: [Proxmox as code with OpenTofu](doc/proxmox/opentofu.md) — least-privilege API token, the `bpg/proxmox` provider, clones from the template with `for_each`, remote state, drift and importing existing VMs.
- **Unattended upgrades**: [Unattended upgrades on Debian](doc/linux/unattended_upgrades.md) — what `unattended-upgrades` really updates on trixie, origins, blacklist, apt timers, controlled reboots, notifications and what should not update on its own.
- **Restore drill**: [Restore drill: proving the backup comes back](doc/backups/restore_drill.md) — RPO/RTO, restoring on an isolated machine, checks with restic, Borg and PBS, a service with PostgreSQL, measuring real time and logging the drill.
- **DietPi**: [DietPi — Minimal Debian for Raspberry Pi, other SBCs and x86](doc/linux/dietpi.md) — unattended first boot with `dietpi.txt`, `dietpi-software`, looking after the SD card (RAMlog, root on SSD), `dietpi-backup`, updates, SSH, and when it makes sense on a mini PC or a VM.

### 📅 **November 23, 2026**

#### 💾 **NetApp ONTAP in depth: expanded base guide, SnapMirror/DR and automation with Harvest (ES/EN)**

- **NetApp ONTAP (expanded base)**: [NetApp ONTAP — Base Guide](doc/storage/netapp/netapp_base.md) — architecture diagram, networking and failover (`ifgrp`, VLANs, Broadcast Domains, `is-home false`), step-by-step iSCSI with ALUA multipath, Storage QoS and anti-ransomware.
- **SnapMirror & DR**: [NetApp ONTAP: SnapMirror, SnapVault and Disaster Recovery](doc/storage/netapp/snapmirror_dr.md) — cluster/SVM peering, `XDP` policies (`MirrorAllSnapshots` vs `MirrorAndVault`), failover (`break`), safe failback via reverse `resync` and lag troubleshooting.
- **Automation & metrics**: [Automating NetApp ONTAP: REST API, Ansible and Metrics with Harvest](doc/storage/netapp/automation_monitoring.md) — native REST API queries, idempotent playbooks with `netapp.ontap`, and Prometheus/Grafana metrics via NetApp Harvest.

#### 📡 **Classic monitoring: Zabbix and Nagios (ES/EN)**

- **Zabbix**: [Zabbix 8.0 LTS: server and network monitoring](doc/monitoring/zabbix.md) — installing on Debian 13 with PostgreSQL and Nginx from the official repository, agent 2 in active mode with PSK, templates and macros, discovery, alerts that don't get ignored, proxies and how to keep the database from eating the disk.
- **Nagios**: [Nagios Core: classic monitoring with plugins](doc/monitoring/nagios.md) — the Debian 13 package and why you must turn its authentication on, hosts and services in files, the Monitoring Plugins (`check_curl` instead of `check_http`), NRPE without `dont_blame_nrpe` and a custom plugin to watch your backups.

### 📅 **November 22, 2026**

#### 🚀 **We have migrated! Frikiteam is no longer WordPress (ES/EN)**

- **Astro**: [We have migrated! Frikiteam, now a static blog with Astro](doc/programming/astro.md) — since 22 November 2026 the blog is a static site. What changes for you (almost nothing: the same addresses and the same RSS, plus a new search box with `/`), how it is built —series drawn as metro lines, serverless scheduled publishing, Pagefind, Cloudflare Workers— and what happened on the day of the switch.

### 📅 **October 11, 2026**

#### 🧭 **Five new guides from the roadmap (ES/EN)**

- **Self-hosted DNS**: [resolver and authoritative server](doc/networking/dns_selfhosted.md) — Unbound as the resolver, BIND or PowerDNS for the internal zone, split-horizon, why `home.arpa` or a subdomain you own and not `.local`, and transfers with TSIG. The parent page that [DNSSEC](doc/networking/dnssec.md) and reverse zones were missing.
- **Kubernetes at home**: [k3s, Ingress and cert-manager](doc/kubernetes/k3s_ingress_certmanager.md) — from an empty cluster to a service with valid HTTPS: ServiceLB or MetalLB, Traefik or ingress-nginx, and HTTP-01 versus DNS-01.
- **eBPF and Cilium**: [networking, security and observability](doc/kubernetes/ebpf_cilium.md) — Cilium as the CNI and kube-proxy replacement, L7 and FQDN policies, and Hubble to see which packet a rule drops.
- **Kubernetes backup**: [Velero and etcd snapshots](doc/backups/kubernetes_backup.md) — what to back up and what already lives in Git, CSI snapshots versus file-level backup with Kopia, hooks for databases and the restore test.
- **Linux forensics**: [evidence, memory and timeline](doc/cybersecurity/forense_digital.md) — the follow-up to [incident response](doc/cybersecurity/respuesta_incidentes.md): order of volatility, chain of custody, live triage and dumping a VM's memory from Proxmox.
- **MTU at 25G, 40G and 100G**: new section in [MTU/MSS values](doc/networking/mtu_mss_values.md).

#### 🌍 **Seventeen English pages that were still in Spanish**

The English version of 17 pages had a translated front matter and a Spanish body: most of the basic networking section, seven cybersecurity pages, model optimization and the observability stack. Four also had a meaningless title taken from a code comment. They are now translated, and `check_sync.py --strict` fails if it happens again. Errors present in both languages were fixed along the way: the IPv6 PTR reverse name had 29 nibbles instead of 32, the IP ranges table attributed the private ranges to each regional registry, and TEST-NET cited the wrong RFC.

#### 💾 **Local storage: ZFS and LVM (ES/EN)**

- **New guide**: [ZFS and LVM on local disks](doc/storage/zfs_lvm.md) — the disk of a Proxmox node explained from the ground up. PVs, VGs and LVs, thin pools and the risk of overcommitting them, snapshots and their limits; pools, vdevs and datasets, `zfs send/receive` for replication, scrubs and why the ARC seems to eat the RAM. With a table to choose between the two and mdadm as a third way. Proxmox, PBS and the 3-2-1 strategy took them for granted and no page explained them.

### 📅 **October 10, 2026**

#### 📚 **Sixteen guides that fit on one screen (ES/EN)**

Sixteen pages that sat between 38 and 59 lines under the title of a full guide. They now follow the site's reference structure (problem, technical sections, troubleshooting with a symptom → cause → fix table, best practices), warn wherever something depends on the version, and link to neighbouring pages instead of repeating them. They were written from knowledge, not executed in a lab: the points to verify are recorded in `TODO.md`.

- **Backups**: [3-2-1 strategy](doc/backups/strategy_321.md), [Proxmox Backup Server](doc/backups/pbs.md) and [Restic and Borg](doc/backups/restic_borg.md) — datastores, prune and verification, encryption and remote repositories, and why a backup nobody has restored is not a backup.
- **Storage**: [NetApp ONTAP](doc/storage/netapp/netapp_base.md) (previously without a single code block), [Pure Storage FlashArray](doc/storage/pure_storage/pure_storage_base.md) and [Ceph tuning](doc/storage/ceph/ceph_tuning.md) — SVMs, exports and snapshots; volumes, hosts and protection groups; PGs, BlueStore and OSD memory with the rule of measuring before touching.
- **Linux**: [systemd](doc/linux/systemd.md), [SSH security](doc/linux/ssh_security.md) and [WireGuard](doc/linux/wireguard.md) — unit drop-ins and sandboxing, SSH keys and certificates with `Match`, and the peer configuration with `AllowedIPs` that is almost always the cause of "it connects but no traffic flows".
- **Networking**: [VyOS as a vRouter](doc/networking/vrouter_vyos.md), now on par with its siblings in the series, and [network benchmarks](doc/networking/benchmarks.md) — methodology with iperf3, MTU and offloads; a table of figures that came from no measurement was removed.
- **Databases**: [Redis](doc/databases/redis.md) and [PostgreSQL](doc/databases/postgres.md) — RDB/AOF persistence and memory policies, `pg_hba.conf`, roles and parameters that require a restart, both deployed with Quadlet.
- **Identity and monitoring**: [Keycloak](doc/identity/keycloak.md) and [Uptime Kuma](doc/monitoring/uptime_kuma.md) — realms and OIDC clients behind a reverse proxy; monitors, notifications and backup of the data volume.
- **Programming**: [FastAPI in production](doc/programming/fastapi.md) — multi-stage image, uvicorn workers, health endpoint for probes, Traefik in front and a GitHub Actions pipeline.

#### 🧰 **Metadata in the English tree**

All 146 EN twins now declare the same `description`, `keywords`, `prerequisites` and `last_reviewed` as their ES page, and `validate_metadata.py --strict` fails if any goes missing again. Before, 41 English pages inherited the site description, which is in Spanish.

### 📅 **September 3, 2026**

#### 🧰 **The last three stubs (ES/EN)**

- **Proxmox SDN**: [software-defined networking](doc/proxmox/sdn.md) — zone types with real selection criteria, and MTU on overlays, the number one cause of "it's slow and sometimes fails". A curious case: the English tree was more complete than the Spanish one, so this one was translated the other way round.
- **Flutter in production**: [build, signing and distribution](doc/programming/flutter.md) — signing credentials in CI without putting them in the repository, and why a secret embedded in the binary is recoverable.
- **Repository troubleshooting**: [when the build breaks](troubleshooting.md) — this site's flagship failure explained in depth: the macros plugin runs every page through Jinja before Markdown sees it, and as far as Jinja is concerned a code block does not exist. A table of what it does to each sequence, plus the case that really bites: `${#ARRAY[@]}` opens a Jinja comment and, if a `#}` shows up later, **everything in between is deleted with no error**.

#### 📚 **Ten guides that were skeletons and are now documentation (ES/EN)**

Ten pages that sat in the index with thirty lines and a promising title. They now carry reproducible content, a troubleshooting section, and explicit warnings wherever something depends on the version.

- **Terraform**: [state backend and migration](doc/terraform/terraform_state.md) — what the state holds and why it contains plaintext secrets, S3 with locking and a minimal IAM policy, the difference between `-migrate-state` and `-reconfigure`, and why workspaces do not isolate credentials.
- **Docker**: [hardening, secrets and scanning](doc/docker/docker_security.md) — the daemon is root-equivalent, capabilities, read-only filesystems, secrets that must never reach a layer and how to find them if they already did.
- **HAProxy advanced**: [balancing, TLS and high availability](doc/haproxy/haproxy_advanced.md) — real criteria for picking an algorithm, stick tables for rate limiting, and what breaks a seamless reload.
- **Wazuh**: [log centralization](doc/monitoring/wazuh_logs.md) — architecture and what fails when each piece goes down, custom rules that don't break the built-in ones, and testing with `wazuh-logtest` before applying.
- **Ansible**: [roles and testing with Molecule](doc/ansible/roles_testing.md) — the four levels of checking, the idempotence test properly explained, and the patterns that break it.
- **Proxmox**: [migrating VMs and containers](doc/proxmox/migration_guide.md) — the real requirements for live migration, and the drivers you must prepare before powering off the source.
- **Authentik**: [SSO, flows and forward auth](doc/identity/authentik.md) — the data model everyone struggles with, and the proxy provider for applications with no SSO support.
- **Keystone**: [identity, catalog and tokens](doc/identity/keystone.md) — domains and projects, mispointed endpoints, and why rotating Fernet keys badly invalidates sessions across the whole cloud.
- **React in production**: [build, deployment and operations](doc/programming/react.md) — the 404 when reloading a client-side route, and why a secret in the bundle is an irreversible mistake.
- **fio**: [measuring IOPS and latency without fooling yourself](doc/storage/protocols/examples/fio_example.md) — why `dd` won't do, the four canonical profiles, and the mistakes that invalidate a measurement.

### 📅 **August 3, 2026**

#### 🛡️ **Linux operations: firewall, scripting and diagnosis (ES/EN)**

- **nftables + fail2ban**: [a persistent ruleset and real integration](doc/cybersecurity/nftables_fail2ban.md) — sets with expiry, a safety net so you don't lock yourself out, `backend = systemd` and `banaction = nftables-*` (the values in older guides leave the jail silently idle), the `recidive` jail and custom filters.
- **Bash and REST APIs**: [curl and jq without scripts that lie](doc/linux/bash_apis_rest.md) — separating body/status/network errors, exponential backoff, pagination, secrets off the command line and a tested service checker.
- **Terminal monitoring**: [btop, glances, ctop, lazydocker and k9s](doc/linux/tui_monitoring.md) — how to read load average and PSI correctly, plus a diagnostic order for "the server is slow".

#### 🐋 **Podman Quadlet: containers as systemd services (ES/EN)**

- **Quadlet**: [declaring containers as systemd units](doc/docker/quadlets.md) — `.container`/`.volume`/`.network`/`.pod` files, healthchecks with automatic restart, startup dependencies, auto-update with rollback and a translation table from Docker Compose.
- Expands the Quadlet section of [Rootless Podman](doc/docker/podman_rootless.md), which now links here for the full lifecycle.

#### 🚦 **Traefik: dynamic reverse proxy (ES/EN)**

- **Traefik**: [base guide to the reverse proxy with automatic discovery](doc/traefik/traefik_base.md) — static vs dynamic configuration, automatic HTTPS with Let's Encrypt (HTTP-01 and DNS-01 for wildcards), middlewares, secure dashboard and Prometheus metrics.
- Rounds out the load-balancing section alongside [HAProxy](doc/haproxy/haproxy_base.md) and the [load balancer comparison](doc/networking/load_balancer_comparison.md), with explicit criteria for choosing between them.

### 📅 **July 19, 2026**

#### 🔒 **Cybersecurity: backup, incident response, compliance and offensive auditing (ES/EN)**

- **Secure backup**: [encryption, immutability and restore testing](doc/cybersecurity/backup_seguro.md) against ransomware, with a restore-verification script.
- **Incident response**: [a practical playbook with TheHive and MISP](doc/cybersecurity/respuesta_incidentes.md) following the NIST SP 800-61 lifecycle.
- **Compliance and auditing**: [GDPR, ISO 27001 and OpenSCAP](doc/cybersecurity/cumplimiento_auditoria.md) as technical controls with reproducible evidence.
- **Applied cryptography**: [primitives, password hashing and key management](doc/cybersecurity/criptografia_aplicada.md), the conceptual companion to [TLS](doc/networking/certificados_tls.md) and the existing VPN guides.
- **Basic pentesting**: [a methodology for auditing your own infrastructure](doc/cybersecurity/pentesting_basico.md) with Nmap, Burp Suite and Metasploit, framed around authorization and legal scope.

#### 🤖 **LLMs in production: Kubernetes, observability and cost (ES/EN)**

- **LLMs on Kubernetes**: [GitOps deployment with Helm and ArgoCD](doc/ai/llms_kubernetes.md), plus three reliability fixes to the [existing deployment guide](doc/ai/despliegue_kubernetes.md) (startupProbe, HPA on vLLM metrics, secrets management).
- **LLM monitoring**: [inference observability](doc/ai/monitoreo_llms.md) covering TTFT/TPOT, KV cache saturation and verified vLLM metrics.
- **Open-source vs cloud**: [cost, latency, privacy and control](doc/ai/opensource_vs_cloud.md), using this repo's own multi-server inference pipeline as a real case study.

#### 🐳 **Containers and databases (ES/EN)**

- **Rootless Podman**: [containers without a daemon or root](doc/docker/podman_rootless.md), threat model versus Docker and a practical migration path.
- **PostgreSQL High Availability**: [replication, Patroni and tested failover](doc/databases/postgresql_ha.md), expanding the HA section of the [base PostgreSQL guide](doc/databases/postgres.md).

### 📅 **July 18, 2026**

#### 🤖 **Complete local LLM ecosystem (ES/EN)**

- **Inference engines**: [LLaMA.cpp](doc/ai/llama_cpp.md) (build, GGUF quantization and benchmarking), [LM Studio](doc/ai/lm_studio.md) (graphical interface) and [vLLM](doc/ai/vllm.md) (serving at scale with high throughput).
- **Unified gateway**: [LiteLLM](doc/ai/litellm.md) as a single OpenAI-compatible layer in front of local models and cloud providers, with budget control and fallbacks.
- **Distributed inference**: [MeshLLM](doc/ai/meshllm.md), a P2P mesh that pools GPUs from several machines behind a single endpoint.
- **MCP protocol**: [MCP and FastMCP](doc/ai/mcp_fastmcp.md) integrated into the navigation.

#### 🔒 **Security: runtime, IaC and GitOps (ES/EN)**

- **Container isolation**: [Docker Runtime Security](doc/docker/docker_runtime_security.md) with gVisor and Kata Containers, complementing [image hardening](doc/docker/docker_security.md).
- **Infrastructure as Code**: [IaC Security](doc/cybersecurity/seguridad_iac.md) with Checkov and TFLint, integrated into pre-commit and CI/CD.
- **Versioned secrets**: [Secrets in GitOps](doc/cybersecurity/secrets_gitops.md) comparing SOPS, Sealed Secrets and External Secrets Operator.

#### ☸️ **Kubernetes and storage (ES/EN)**

- **Service Mesh**: [Istio vs Linkerd vs Cilium comparison](doc/kubernetes/service_mesh.md), including an honest section on when you *don't* need a service mesh.
- **Persistent storage**: [Kubernetes Storage](doc/storage/kubernetes_csi.md) comparing Ceph RBD, Longhorn and OpenEBS, with a reproducible benchmark methodology.

### 📅 **April 18, 2026**

#### 🌐 **New vRouters section (ES/EN)**

- **Overview**: new guide on [vRouters and virtual firewalls](doc/networking/vrouters.md) with selection criteria.
- **Platform guides**: specific documentation for [OPNsense](doc/networking/vrouter_opnsense.md), [pfSense](doc/networking/vrouter_pfsense.md), [MikroTik CHR](doc/networking/vrouter_mikrotik_chr.md) and [VyOS](doc/networking/vrouter_vyos.md).
- **Performance testing**: new [reusable template](doc/networking/vrouter_benchmark_template.md) with KPIs, per-environment profiles and acceptance criteria.
- **Language parity**: equivalent content also available in English under `en/doc/networking/`.

### 📅 **January 25, 2026**

#### 🚀 **Complete OpenStack + Ceph documentation**

- **New deployment guide**: [Deployment with Kolla-Ansible](doc/openstack/kolla_deployment.md) - Full OpenStack installation in production
- **Storage integration**: [OpenStack + Ceph](doc/openstack/openstack_ceph_integration.md) - Ceph backend for Glance, Cinder and Nova
- **Advanced troubleshooting**: [OpenStack issues](doc/openstack/troubleshooting_openstack.md) and [Ceph issues](doc/storage/ceph/troubleshooting_ceph.md)
- **Production operations**: [Day-2 Operations](doc/openstack/day2.md) expanded with upgrades, backups, monitoring and DR

#### 📊 **Privacy-friendly analytics**

- **Plausible Analytics**: complete [self-hosting guide](doc/monitoring/plausible_analytics.md) (GDPR-compliant, cookie-free)
- **Log script**: access analysis to monitor without invasive tracking
- **Ready-made configuration**: MkDocs prepared to integrate analytics when deployed

#### 🔧 **Maintainability improvements**

- **Freshness tracking**: script that detects stale documentation (>90 days)
- **Simplified checklist**: contribution guide updated with 5 essential points
- **Improvement roadmap**: TODO.md with a practical maintainability plan

#### 🤖 **Artificial Intelligence section**

- **LLM fundamentals**: [complete introduction](doc/ai/llms_fundamentals.md) to language models
- **Ollama**: [practical guide](doc/ai/ollama_basics.md) to local AI
- **Models and evaluation**: [benchmarking](doc/ai/model_evaluation.md) and model comparison

### 📅 **January 24, 2026**

- **Full ES/EN parity**: translation of 40+ critical files (Kubernetes, Docker, networking, cybersecurity)
- **New AI documentation**: local ecosystems, RAG, vector databases
- **Storage improvements**: PostgreSQL + Ceph, Pure Storage, NetApp

### 📅 **January 23, 2026**

- **Blog reorganization**: technical posts moved to drafts for publication on WordPress
- **i18n link fixes**: symmetric Spanish/English navigation
- **Build validation**: clean MkDocs build with no errors

---

*[See all updates →](https://github.com/rasty94/Frikiteam-docs/commits/main)*

## 📚 Available Technical Documentation

### 🔧 **Automation & Infrastructure**
- **[Ansible](doc/ansible/ansible_base.md)** - Agentless infrastructure automation
- **[Terraform & OpenTofu](doc/terraform/terraform_base.md)** - Infrastructure as Code

### ☁️ **Cloud Platforms**
- **[OpenStack](doc/openstack/openstack_base.md)** - Private and public cloud platform
- **[Kubernetes](doc/kubernetes/kubernetes_base.md)** - Container orchestration

### 🐳 **Containers & Storage**
- **[Docker](doc/docker/docker_base.md)** - Containers and virtualization
- **[Kubernetes](doc/kubernetes/kubernetes_base.md)** - Container orchestration
- **[Ceph](doc/storage/ceph/ceph_base.md)** - Scalable distributed storage
- **[Pure Storage](doc/storage/pure_storage/pure_storage_base.md)** - Enterprise all-flash storage
- **[NetApp](doc/storage/netapp/netapp_base.md)** - Enterprise storage solutions
- **[Protocols & Metrics](doc/storage/protocols/protocols.md)** - Protocols (iSCSI/NFS/SMB/S3) and metrics (IOPS, latency, throughput)

### 🌐 **Networking & Connectivity**
- **[Networking](doc/networking/index.md)** - VPN and networking solutions (NetBird, Tailscale, ZeroTier)

### 🎯 **Curiosities and Comparisons**
- **[Curiosities](doc/curiosidades/index.md)** - Interesting comparisons between technologies

## 🚀 Getting Started

Don't know where to start? We recommend:

1. **If you're new to automation**: Start with [Ansible](doc/ansible/ansible_base.md)
2. **If you want to work with containers**: Explore [Docker](doc/docker/docker_base.md)
3. **If you're interested in cloud**: Discover [OpenStack](doc/openstack/openstack_base.md)
4. **If you want to orchestrate applications**: Learn [Kubernetes](doc/kubernetes/kubernetes_base.md)
5. **If you want to deploy a complete HomeLab**: Learn [Proxmox](doc/proxmox/proxmox_base.md)
6. **If you need to connect devices securely**: Explore [Networking](doc/networking/index.md)

## 📖 Blog and Articles

Stay up to date with the latest news and tutorials on my [blog](https://frikiteam.es). I share experiences, best practices, and real use cases.

## 🤝 Contributing

Your contribution is welcome! If you find errors, want to add content, or have suggestions:

- **GitHub**: [rasty94/Frikiteam-docs](https://github.com/rasty94/Frikiteam-docs)
- **Issues**: Report problems or request new features
- **Pull Requests**: Contribute with improvements or new content

## 📞 Contact

- **GitHub**: [@rasty94](https://github.com/rasty94) 🐙
- **Repository**: [Frikiteam-docs](https://github.com/rasty94/Frikiteam-docs) 📚

---

*Thank you for being part of our community. We hope this documentation is useful in your technological journey! ✨*

**Antonio Rodríguez** 🚀
