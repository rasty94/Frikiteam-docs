---
title: Inicio - Frikiteam Docs
description: Documentación técnica completa sobre DevOps, infraestructura, contenedores y nube. Guías prácticas de Ansible, Docker, Kubernetes, OpenStack y más.
keywords: devops, infraestructura, docker, kubernetes, ansible, terraform, openstack, proxmox, haproxy, ceph, networking
tags: ['documentation', 'devops']
updated: 2026-07-19
---

## 🚀 Bienvenido a Frikiteam Docs 🚀

¡Bienvenido a la documentación técnica de Frikiteam! Soy un profesional apasionado por la tecnología que comparte conocimiento y experiencias en el mundo de la infraestructura, la nube y la automatización.

## 🎯 Mi Idea

Mi idea es proporcionar documentación práctica, clara y útil sobre las tecnologías que utilizo día a día. Quiero compartir no solo la teoría, sino también las experiencias reales, los trucos y las mejores prácticas que he aprendido en la "trinchera" tecnológica.

## 🆕 Últimas Novedades

### 📅 **27 de diciembre de 2026**

#### **Mirar qué pasa en tu red y en tus servidores (ES/EN)**

- **Ciberseguridad**: [Falco: detección en tiempo de ejecución](doc/cybersecurity/falco.md).
- **Ciberseguridad**: [nmap para auditar tu propia red](doc/cybersecurity/nmap.md).
- **Redes**: [iperf3: medir de verdad la red de casa](doc/networking/iperf3.md).

### 📅 **26 de diciembre de 2026**

#### **Del blog a la documentación (ES/EN)**

- **DevOps**: [n8n: alta de usuarios y un bot de Telegram sin escribir código](doc/automation/n8n.md).
- **DevOps**: [Ansible: qué es y para qué sirve](doc/ansible/ansible_que_es.md).
- **Contenedores**: [Docker: qué es y en qué se diferencia de una máquina virtual](doc/docker/docker_que_es.md).
- **Redes**: [HAProxy con varios certificados en el mismo frontend](doc/haproxy/haproxy_multicertificado.md).

### 📅 **13 de diciembre de 2026**

#### **SSH invisible (ES/EN)**

- **Ciberseguridad**: [SSH invisible con port knocking y SPA (knockd y fwknop)](doc/cybersecurity/port_knocking.md) — SSH en el 65022 con `ssh.socket`, nftables que lo cierra todo, knockd y por qué se puede repetir, SPA con fwknop sobre nftables, `ProxyCommand` y qué clientes (Termius, SecureCRT, PuTTY, MobaXterm) pueden llamar a la puerta.
- **Ciberseguridad**: [Port knocking y SPA en Rocky Linux 10 y RHEL: firewalld y SELinux](doc/cybersecurity/port_knocking_rhel.md) — la misma receta en Rocky Linux 10.3, de principio a fin: `semanage` para que `sshd` pueda escuchar en el puerto nuevo, firewalld con ipsets que caducan y destino `DROP`, knockd y fwknop de EPEL y por qué el modo nativo de fwknop para firewalld no abre nada.
- **Linux**: [Vuelta atrás automática: cambiar el firewall o SSH sin quedarte fuera](doc/linux/vuelta_atras_automatica.md) — un temporizador de `systemd-run` que deshace el cambio si no lo cancelas, por qué `AccuracySec=1s`, la trampa de la sesión abierta, scripts de foto y restauración para nftables y firewalld, y una unit de rescate para probar un reinicio.

### 📅 **11 de diciembre de 2026**

#### **Linux en un iPad (ES/EN)**

- **Linux**: [Linux en un iPad 6: Omarchy A en dual-boot con iPadOS](doc/linux/linux_en_un_ipad_6.md) — qué hay detrás (checkm8, PongoOS, m1n1), el espacio, lo que falló y lo que cuesta arrancarlo.
- **Orchard y Omarchy A**: [Instalar y arrancar Linux con checkm8](doc/linux/ipad6_orchard_omarchy.md) — `orchard install`, `orchard launch`, DFU, SSH y actualizaciones.

### 📅 **8 de diciembre de 2026**

#### **Un móvil roto como servidor (ES/EN)**

- **Android**: [Un OnePlus 7T con la pantalla rota como servidor doméstico](doc/android/oneplus7t_servidor_domestico.md) — el recorrido completo: `scrcpy`, desbloqueo del bootloader a ciegas, LineageOS 24.0, ADB sin pantalla dentro de las imágenes, Homedroid con SSH, Caddy y MCP, y lo que se paga en seguridad.
- **ADB sin pantalla**: [Parchear product y system_ext](doc/android/oneplus7t_adb_sin_pantalla.md) — qué decide si ADB pide permiso, el contenedor Docker, los scripts completos y el grabado desde fastbootd
- **Recovery con ADB root**: [Reempaquetar el ramdisk del recovery](doc/android/oneplus7t_recovery_adb_root.md) — la cabecera de arranque v2, LZ4 y cpio, y el formateo de `/data` en ext4
- **Ajustes para 24/7**: [Android enchufado 24/7](doc/android/oneplus7t_ajustes_24x7.md) — carga limitada al 80 %, modo avión con Wi-Fi, aplicaciones desactivadas y `scrcpy`, todo por ADB

### 📅 **25 de noviembre de 2026**

#### **Homelab como código y operación del día 2 (ES/EN)**

- **Plantillas cloud-init**: [Plantillas cloud-init en Proxmox](doc/proxmox/cloud_init_templates.md) — plantilla a partir de la imagen cloud de Debian 13, usuario, claves SSH e IP con `qm set`, clones enlazados y completos, snippets `cicustom` y qemu-guest-agent.
- **OpenTofu**: [Proxmox como código con OpenTofu](doc/proxmox/opentofu.md) — token de API con permisos mínimos, provider `bpg/proxmox`, clones desde la plantilla con `for_each`, estado remoto, deriva e importación de VMs existentes.
- **Actualizaciones desatendidas**: [Actualizaciones desatendidas en Debian](doc/linux/unattended_upgrades.md) — qué actualiza de verdad `unattended-upgrades` en trixie, orígenes, lista negra, timers de apt, reinicio controlado, avisos y qué no conviene actualizar solo.
- **Simulacro de restauración**: [Simulacro de restauración: probar que el backup vuelve](doc/backups/restore_drill.md) — RPO/RTO, restaurar en una máquina aislada, comprobaciones con restic, Borg y PBS, un servicio con PostgreSQL, medir el tiempo real y registrar el ensayo.
- **DietPi**: [DietPi — Debian mínimo para Raspberry Pi, otros SBC y x86](doc/linux/dietpi.md) — primer arranque desatendido con `dietpi.txt`, `dietpi-software`, cuidar la SD (RAMlog, root en SSD), `dietpi-backup`, actualizaciones, SSH, y cuándo tiene sentido en un mini PC o una VM.

### 📅 **23 de noviembre de 2026**

#### 💾 **NetApp ONTAP a fondo: guía base ampliada, SnapMirror/DR y automatización con Harvest (ES/EN)**

- **NetApp ONTAP (base ampliada)**: [NetApp ONTAP — Guía base](doc/storage/netapp/netapp_base.md) — diagrama de arquitectura, red y failover (`ifgrp`, VLANs, Broadcast Domains, `is-home false`), iSCSI paso a paso con multipath ALUA, QoS y protección antiransomware.
- **SnapMirror y DR**: [NetApp ONTAP: SnapMirror, SnapVault y recuperación ante desastres](doc/storage/netapp/snapmirror_dr.md) — cluster/SVM peering, políticas `XDP` (`MirrorAllSnapshots` frente a `MirrorAndVault`), failover (`break`), vuelta atrás segura con `resync` inverso y diagnóstico de *lag*.
- **Automatización y métricas**: [NetApp ONTAP automatizado: REST API, Ansible y métricas con Harvest](doc/storage/netapp/automation_monitoring.md) — consultas a la REST API nativa, playbooks idempotentes con `netapp.ontap` y métricas en Prometheus/Grafana con NetApp Harvest.

#### 📡 **Monitorización clásica: Zabbix y Nagios (ES/EN)**

- **Zabbix**: [Zabbix 8.0 LTS: monitorización de servidores y red](doc/monitoring/zabbix.md) — instalación en Debian 13 con PostgreSQL y Nginx desde el repositorio oficial, agente 2 en modo activo y con PSK, plantillas y macros, descubrimiento, alertas que no se ignoran, proxies y cómo evitar que la base de datos se coma el disco.
- **Nagios**: [Nagios Core: monitorización clásica con plugins](doc/monitoring/nagios.md) — el paquete de Debian 13 y por qué hay que activarle la autenticación, hosts y servicios en ficheros, los Monitoring Plugins (`check_curl` en vez de `check_http`), NRPE sin `dont_blame_nrpe` y un plugin propio para vigilar las copias.

### 📅 **22 de noviembre de 2026**

#### 🚀 **¡Hemos migrado! Frikiteam ya no es WordPress (ES/EN)**

- **Astro**: [¡Hemos migrado! Frikiteam, ahora un blog estático con Astro](doc/programming/astro.md) — desde el 22 de noviembre de 2026 el blog es un sitio estático. Qué cambia para ti (casi nada: las mismas direcciones y el mismo RSS, y un buscador nuevo con `/`), cómo está hecho —series dibujadas como líneas de metro, publicación programada sin servidor, Pagefind, Cloudflare Workers— y qué pasó el día del cambio.

### 📅 **11 de octubre de 2026**

#### 🧭 **Cinco guías nuevas del roadmap (ES/EN)**

- **DNS propio**: [resolutor y servidor autoritativo](doc/networking/dns_selfhosted.md) — Unbound como resolutor, BIND o PowerDNS para la zona interna, split-horizon, por qué `home.arpa` o un subdominio propio y no `.local`, y transferencias con TSIG. Es la página base que les faltaba a [DNSSEC](doc/networking/dnssec.md) y a las zonas inversas.
- **Kubernetes en homelab**: [k3s, Ingress y cert-manager](doc/kubernetes/k3s_ingress_certmanager.md) — de un clúster vacío a un servicio con HTTPS válido: ServiceLB o MetalLB, Traefik o ingress-nginx, y HTTP-01 frente a DNS-01.
- **eBPF y Cilium**: [red, seguridad y observabilidad](doc/kubernetes/ebpf_cilium.md) — Cilium como CNI y sustituto de kube-proxy, políticas L7 y por FQDN, y Hubble para ver qué paquete bloquea qué regla.
- **Backup de Kubernetes**: [Velero y snapshots de etcd](doc/backups/kubernetes_backup.md) — qué copiar y qué ya está en Git, snapshots CSI frente a copia de ficheros con Kopia, hooks para bases de datos y la prueba de restauración.
- **Forense en Linux**: [evidencias, memoria y línea temporal](doc/cybersecurity/forense_digital.md) — la continuación de [respuesta a incidentes](doc/cybersecurity/respuesta_incidentes.md): orden de volatilidad, cadena de custodia, triaje en vivo y volcado de memoria de una VM desde Proxmox.
- **MTU a 25G, 40G y 100G**: nueva sección en [valores MTU/MSS](doc/networking/mtu_mss_values.md).

#### 🌍 **Diecisiete páginas inglesas que seguían en español**

La versión inglesa de 17 páginas tenía el frontmatter traducido y el cuerpo en español: casi toda la sección de redes básica, siete de ciberseguridad, optimización de modelos y el stack de observabilidad. Cuatro tenían además un título sin sentido sacado de un comentario de código («Instalar», «Usando Helm»). Ya están traducidas, y `check_sync.py --strict` falla si vuelve a pasar. De paso se corrigieron errores que estaban en los dos idiomas: el nombre inverso IPv6 de los PTR tenía 29 nibbles en vez de 32, la tabla de rangos IP atribuía los rangos privados a cada registro regional, y TEST-NET citaba el RFC equivocado.

#### 💾 **Almacenamiento local: ZFS y LVM (ES/EN)**

- **Nueva guía**: [ZFS y LVM en local](doc/storage/zfs_lvm.md) — el disco de un nodo Proxmox explicado desde abajo. PV, VG y LV, thin pools y el riesgo de sobreasignarlos, snapshots y sus límites; pools, vdevs y datasets, `zfs send/receive` para réplica, scrub y por qué el ARC parece comerse la RAM. Con una tabla para elegir entre los dos y mdadm como tercera vía. Proxmox, PBS y la estrategia 3-2-1 los daban por sabidos y ninguna página los explicaba.

### 📅 **10 de octubre de 2026**

#### 📚 **Dieciséis guías que cabían en una pantalla (ES/EN)**

Dieciséis páginas que llevaban entre 38 y 59 líneas bajo un título de guía completa. Ahora siguen la estructura de referencia del sitio (problema, secciones técnicas, troubleshooting con tabla síntoma → causa → arreglo, buenas prácticas), avisan donde algo depende de la versión y enlazan a las páginas vecinas en vez de repetirlas. Están escritas de conocimiento, no ejecutadas en laboratorio: los puntos a verificar quedan anotados en `TODO.md`.

- **Backups**: [estrategia 3-2-1](doc/backups/strategy_321.md), [Proxmox Backup Server](doc/backups/pbs.md) y [Restic y Borg](doc/backups/restic_borg.md) — datastores, prune y verificación, cifrado y repositorios remotos, y por qué una copia que nadie ha restaurado no es una copia.
- **Storage**: [NetApp ONTAP](doc/storage/netapp/netapp_base.md) (antes sin un solo bloque de código), [Pure Storage FlashArray](doc/storage/pure_storage/pure_storage_base.md) y [tuning de Ceph](doc/storage/ceph/ceph_tuning.md) — SVM, exports y snapshots; volúmenes, hosts y protection groups; PGs, BlueStore y memoria de OSD con la regla de medir antes de tocar.
- **Linux**: [systemd](doc/linux/systemd.md), [seguridad SSH](doc/linux/ssh_security.md) y [WireGuard](doc/linux/wireguard.md) — drop-ins y sandboxing de units, claves y certificados SSH con `Match`, y la configuración de pares con `AllowedIPs` que casi siempre es la causa del "conecta pero no pasa tráfico".
- **Redes**: [VyOS como vRouter](doc/networking/vrouter_vyos.md), ahora al nivel de sus hermanas de la serie, y [benchmarks de red](doc/networking/benchmarks.md) — metodología con iperf3, MTU y offloads; se retiró una tabla de cifras que no provenían de ninguna medición.
- **Bases de datos**: [Redis](doc/databases/redis.md) y [PostgreSQL](doc/databases/postgres.md) — persistencia RDB/AOF y políticas de memoria, `pg_hba.conf`, roles y parámetros que piden reinicio, ambos desplegados con Quadlet.
- **Identidad y monitorización**: [Keycloak](doc/identity/keycloak.md) y [Uptime Kuma](doc/monitoring/uptime_kuma.md) — realms y clients OIDC detrás de un reverse proxy; monitores, notificaciones y copia del volumen de datos.
- **Programación**: [FastAPI en producción](doc/programming/fastapi.md) — imagen multi-stage, workers de uvicorn, endpoint de health para probes, Traefik delante y pipeline de GitHub Actions.

#### 🧰 **Metadatos en el árbol inglés**

Las 146 gemelas EN declaran ya los mismos `description`, `keywords`, `prerequisites` y `last_reviewed` que su ES, y `validate_metadata.py --strict` falla si vuelve a faltar alguno. Antes, 41 páginas inglesas heredaban la descripción del sitio, que está en español.

### 📅 **3 de septiembre de 2026**

#### 🧰 **Los tres stubs que quedaban (ES/EN)**

- **Proxmox SDN**: [redes definidas por software](doc/proxmox/sdn.md) — tipos de zona con criterio real de elección, y la MTU en overlays, que es la causa número uno de "va lento y a veces falla". Caso curioso: el árbol inglés estaba más completo que el español, así que aquí se tradujo al revés.
- **Flutter en producción**: [build, firma y distribución](doc/programming/flutter.md) — credenciales de firma en CI sin meterlas en el repositorio, y por qué un secreto embebido en el binario es recuperable.
- **Troubleshooting del repositorio**: [cuando el build se rompe](troubleshooting.md) — el fallo estrella de este sitio explicado a fondo: el plugin de macros pasa cada página por Jinja antes que Markdown, y para Jinja un bloque de código no existe. Una tabla de qué hace con cada secuencia, y el caso que de verdad muerde: `${#ARRAY[@]}` abre un comentario de Jinja y, si más adelante aparece un `#}`, **borra todo lo que hay en medio sin dar error**.

#### 📚 **Diez guías que eran esqueletos y ahora son documentación (ES/EN)**

Diez páginas que llevaban tiempo en el índice con treinta líneas y un título prometedor. Ahora tienen contenido reproducible, sección de troubleshooting y avisos explícitos allí donde algo depende de la versión.

- **Terraform**: [backend de estado y migración](doc/terraform/terraform_state.md) — qué guarda el state y por qué contiene secretos en claro, S3 con bloqueo y política IAM mínima, la diferencia entre `-migrate-state` y `-reconfigure`, y por qué los workspaces no aíslan credenciales.
- **Docker**: [hardening, secretos y escaneo](doc/docker/docker_security.md) — el daemon es equivalente a root, capabilities, sistema de ficheros de solo lectura, secretos que no deben acabar en una capa y cómo detectarlos si ya están.
- **HAProxy avanzado**: [balanceo, TLS y alta disponibilidad](doc/haproxy/haproxy_advanced.md) — criterio real para elegir algoritmo, stick tables para limitar tasa, y qué rompe la recarga sin cortar conexiones.
- **Wazuh**: [centralización de logs](doc/monitoring/wazuh_logs.md) — arquitectura y qué falla al caer cada pieza, reglas propias sin romper las del sistema, y probar con `wazuh-logtest` antes de aplicar.
- **Ansible**: [roles y testing con Molecule](doc/ansible/roles_testing.md) — los cuatro niveles de comprobación, el test de idempotencia explicado de verdad y los patrones que lo rompen.
- **Proxmox**: [migración de VMs y contenedores](doc/proxmox/migration_guide.md) — requisitos reales de la migración en vivo, y los drivers que hay que preparar antes de apagar el origen.
- **Authentik**: [SSO, flows y forward auth](doc/identity/authentik.md) — el modelo de datos que a todo el mundo le cuesta, y el proxy provider para aplicaciones sin soporte de SSO.
- **Keystone**: [identidad, catálogo y tokens](doc/identity/keystone.md) — dominios y proyectos, endpoints mal apuntados, y por qué rotar mal las claves Fernet invalida sesiones en todo el cloud.
- **React en producción**: [build, despliegue y operación](doc/programming/react.md) — el 404 al recargar una ruta de cliente, y por qué un secreto en el bundle es un error irreversible.
- **fio**: [medir IOPS y latencia sin engañarte](doc/storage/protocols/examples/fio_example.md) — por qué `dd` no sirve, los cuatro perfiles canónicos y los errores que invalidan una medición.

### 📅 **3 de agosto de 2026**

#### 🛡️ **Operación en Linux: firewall, scripting y diagnóstico (ES/EN)**

- **nftables + fail2ban**: [ruleset persistente e integración real](doc/cybersecurity/nftables_fail2ban.md) — sets con caducidad, red de seguridad para no quedarte fuera, `backend = systemd` y `banaction = nftables-*` (los valores de las guías antiguas dejan la jail inactiva en silencio), jail `recidive` y filtros propios.
- **Bash y APIs REST**: [curl y jq sin scripts que mienten](doc/linux/bash_apis_rest.md) — separar cuerpo/estado/errores de red, backoff exponencial, paginación, secretos fuera de la línea de comandos y un checker de servicios probado.
- **Monitorización en terminal**: [btop, glances, ctop, lazydocker y k9s](doc/linux/tui_monitoring.md) — cómo leer load average y PSI sin equivocarse, y un orden de diagnóstico para "el servidor va lento".

#### 🐋 **Podman Quadlet: contenedores como servicios de systemd (ES/EN)**

- **Quadlet**: [declarar contenedores como units de systemd](doc/docker/quadlets.md) — ficheros `.container`/`.volume`/`.network`/`.pod`, healthchecks con reinicio automático, dependencias de arranque, auto-update con rollback y tabla de traducción desde Docker Compose.
- Amplía la sección de Quadlet de [Podman Rootless](doc/docker/podman_rootless.md), que ahora enlaza aquí para el ciclo de vida completo.

#### 🚦 **Traefik: proxy inverso dinámico (ES/EN)**

- **Traefik**: [guía base del proxy inverso con descubrimiento automático](doc/traefik/traefik_base.md) — configuración estática vs dinámica, HTTPS automático con Let's Encrypt (HTTP-01 y DNS-01 para wildcards), middlewares, dashboard seguro y métricas Prometheus.
- Completa la sección de balanceo junto a [HAProxy](doc/haproxy/haproxy_base.md) y la [comparativa de balanceadores](doc/networking/load_balancer_comparison.md), con criterio explícito de cuándo elegir cada uno.

### 📅 **19 de julio de 2026**

#### 🔒 **Ciberseguridad: backup, respuesta a incidentes, cumplimiento y auditoría ofensiva (ES/EN)**

- **Backup seguro**: [cifrado, inmutabilidad y testing de restauración](doc/cybersecurity/backup_seguro.md) frente a ransomware, con script de verificación de restore.
- **Respuesta a incidentes**: [playbook práctico con TheHive y MISP](doc/cybersecurity/respuesta_incidentes.md) siguiendo el ciclo de vida NIST SP 800-61.
- **Cumplimiento y auditoría**: [GDPR, ISO 27001 y OpenSCAP](doc/cybersecurity/cumplimiento_auditoria.md) como controles técnicos con evidencia reproducible.
- **Criptografía aplicada**: [primitivas, hashing de contraseñas y gestión de claves](doc/cybersecurity/criptografia_aplicada.md), complemento conceptual de [TLS](doc/networking/certificados_tls.md) y las VPN existentes.
- **Pentesting básico**: [metodología de auditoría de infraestructura propia](doc/cybersecurity/pentesting_basico.md) con Nmap, Burp Suite y Metasploit, encuadrada en autorización y alcance legal.

#### 🤖 **IA en producción: Kubernetes, observabilidad y coste (ES/EN)**

- **LLMs en Kubernetes**: [despliegue GitOps con Helm y ArgoCD](doc/ai/llms_kubernetes.md), y tres correcciones de fiabilidad en el [despliegue existente](doc/ai/despliegue_kubernetes.md) (startupProbe, HPA sobre métricas de vLLM, gestión de secretos).
- **Monitoreo de LLMs**: [observabilidad de inferencia](doc/ai/monitoreo_llms.md) con TTFT/TPOT, saturación de KV cache y métricas de vLLM verificadas.
- **Open-source vs cloud**: [coste, latencia, privacidad y control](doc/ai/opensource_vs_cloud.md), con el pipeline multi-servidor de este mismo repo como caso de estudio real.

#### 🐳 **Contenedores y bases de datos (ES/EN)**

- **Podman rootless**: [contenedores sin daemon ni root](doc/docker/podman_rootless.md), modelo de amenaza frente a Docker y migración práctica.
- **PostgreSQL en Alta Disponibilidad**: [replicación, Patroni y failover probado](doc/databases/postgresql_ha.md), ampliando la sección de HA de la [guía base de PostgreSQL](doc/databases/postgres.md).

### 📅 **18 de julio de 2026**

#### 🤖 **Ecosistema completo de LLMs locales (ES/EN)**

- **Motores de inferencia**: [LLaMA.cpp](doc/ai/llama_cpp.md) (compilación, cuantización GGUF y benchmarking), [LM Studio](doc/ai/lm_studio.md) (interfaz gráfica) y [vLLM](doc/ai/vllm.md) (serving a escala con alto throughput).
- **Gateway unificado**: [LiteLLM](doc/ai/litellm.md) como capa única OpenAI-compatible ante modelos locales y proveedores cloud, con control de presupuesto y fallbacks.
- **Inferencia distribuida**: [MeshLLM](doc/ai/meshllm.md), malla P2P que agrupa GPUs de varias máquinas tras un solo endpoint.
- **Protocolo MCP**: [MCP y FastMCP](doc/ai/mcp_fastmcp.md) integrado en la navegación.

#### 🔒 **Seguridad: runtime, IaC y GitOps (ES/EN)**

- **Aislamiento de contenedores**: [Seguridad Runtime en Docker](doc/docker/docker_runtime_security.md) con gVisor y Kata Containers, complemento del [hardening de imágenes](doc/docker/docker_security.md).
- **Infraestructura como Código**: [Seguridad en IaC](doc/cybersecurity/seguridad_iac.md) con Checkov y TFLint, integrado en pre-commit y CI/CD.
- **Secretos versionados**: [Secretos en GitOps](doc/cybersecurity/secrets_gitops.md) comparando SOPS, Sealed Secrets y External Secrets Operator.

#### ☸️ **Kubernetes y almacenamiento (ES/EN)**

- **Service Mesh**: [comparativa Istio vs Linkerd vs Cilium](doc/kubernetes/service_mesh.md), con sección honesta sobre cuándo *no* necesitas un service mesh.
- **Almacenamiento persistente**: [Storage en Kubernetes](doc/storage/kubernetes_csi.md) comparando Ceph RBD, Longhorn y OpenEBS, con metodología de benchmark reproducible.

### 📅 **18 de abril de 2026**

#### 🌐 **Nueva sección de vRouters (ES/EN)**

- **Visión general**: nueva guía de [vRouters y cortafuegos virtuales](doc/networking/vrouters.md) con criterios de selección.
- **Guías por plataforma**: documentación específica para [OPNsense](doc/networking/vrouter_opnsense.md), [pfSense](doc/networking/vrouter_pfsense.md), [MikroTik CHR](doc/networking/vrouter_mikrotik_chr.md) y [VyOS](doc/networking/vrouter_vyos.md).
- **Pruebas de rendimiento**: nueva [plantilla reutilizable](doc/networking/vrouter_benchmark_template.md) con KPI, perfiles por entorno y criterios de aceptación.
- **Paridad de idioma**: contenidos equivalentes también disponibles en inglés dentro de `en/doc/networking/`.

### 📅 **25 de enero de 2026**

#### 🚀 **Documentación Completa OpenStack + Ceph**

- **Nueva guía de despliegue**: [Despliegue con Kolla-Ansible](doc/openstack/kolla_deployment.md) - Instalación completa de OpenStack en producción
- **Integración storage**: [OpenStack + Ceph](doc/openstack/openstack_ceph_integration.md) - Backend Ceph para Glance, Cinder y Nova
- **Troubleshooting avanzado**: [Problemas OpenStack](doc/openstack/troubleshooting_openstack.md) y [Problemas Ceph](doc/storage/ceph/troubleshooting_ceph.md)
- **Operaciones producción**: [Day-2 Operations](doc/openstack/day2.md) expandido con upgrades, backups, monitorización y DR

#### 📊 **Analytics Respetuoso con Privacidad**

- **Plausible Analytics**: Guía completa de [auto-hosting](doc/monitoring/plausible_analytics.md) (GDPR-compliant, sin cookies)
- **Script de logs**: Análisis de acceso para monitorizar sin tracking invasivo
- **Configuración preparada**: MkDocs listo para integrar analytics cuando se despliegue

#### 🔧 **Mejoras de Mantenibilidad**

- **Freshness tracking**: Script que detecta documentación obsoleta (>90 días)
- **Checklist simplificado**: Guía de contribución actualizada con 5 puntos esenciales
- **Roadmap de mejoras**: TODO.md con plan de mantenibilidad práctica

#### 🤖 **Sección de Inteligencia Artificial**

- **Fundamentos LLMs**: [Introducción completa](doc/ai/llms_fundamentals.md) a modelos de lenguaje
- **Ollama**: [Guía práctica](doc/ai/ollama_basics.md) de IA local
- **Modelos y evaluación**: [Benchmarking](doc/ai/model_evaluation.md) y comparación de modelos

### 📅 **24 de enero de 2026**

- **Paridad ES/EN completa**: Traducción de 40+ archivos críticos (Kubernetes, Docker, networking, cybersecurity)
- **Nueva documentación IA**: Ecosistemas locales, RAG, vector databases
- **Mejoras de storage**: PostgreSQL + Ceph, Pure Storage, NetApp

### 📅 **23 de enero de 2026**

- **Reorganización blog**: Posts técnicos movidos a drafts para publicación en WordPress
- **Corrección enlaces i18n**: Navegación simétrica español/inglés
- **Validación build**: MkDocs build limpio sin errores

---

*[Ver todas las actualizaciones →](https://github.com/rasty94/Frikiteam-docs/commits/main)*

## 📚 Documentación Técnica Disponible

### 🔧 **Automatización e Infraestructura**

- **[Ansible](doc/ansible/ansible_base.md)** - Automatización de infraestructura sin agentes
- **[Terraform & OpenTofu](doc/terraform/terraform_base.md)** - Infraestructura como Código
- **[Haproxy](doc/haproxy/haproxy_base.md)** - Balanceo de carga TCP/HTTP

### ☁️ **Plataformas de Nube**

- **[OpenStack](doc/openstack/openstack_base.md)** - Plataforma de nube privada y pública Open-Source
- **[Proxmox](doc/proxmox/proxmox_base.md)** - Plataforma de virtualización Open-Source

### 🐳 **Contenedores y Almacenamiento**

- **[Docker](doc/docker/docker_base.md)** - Contenedores y virtualización
- **[Kubernetes](doc/kubernetes/kubernetes_base.md)** - Orquestación de contenedores
- **[Ceph](doc/storage/ceph/ceph_base.md)** - Almacenamiento distribuido escalable
- **[Pure Storage](doc/storage/pure_storage/pure_storage_base.md)** - Almacenamiento All‑Flash empresarial
- **[NetApp](doc/storage/netapp/netapp_base.md)** - Soluciones de almacenamiento empresarial
- **[Protocols & Metrics](doc/storage/protocols/protocols.md)** - Protocolos (iSCSI/NFS/SMB/S3) y métricas (IOPS, latencia, throughput)

### 🌐 **Redes y Conectividad**

- **[Networking](doc/networking/index.md)** - VPN y soluciones de red (NetBird, Tailscale, ZeroTier)

### 🎯 **Curiosidades y Comparativas**

- **[Curiosidades](doc/curiosidades/index.md)** - Comparativas interesantes entre tecnologías

## 🚀 Empezando

¿No sabes por dónde empezar? Te recomendamos:

1. **Si eres nuevo en automatización**: Comienza con [Ansible](doc/ansible/ansible_base.md)
2. **Si quieres trabajar con contenedores**: Explora [Docker](doc/docker/docker_base.md)
3. **Si te interesa la nube**: Descubre [OpenStack](doc/openstack/openstack_base.md)
4. **Si quieres orquestar aplicaciones**: Aprende [Kubernetes](doc/kubernetes/kubernetes_base.md)
5. **Si te interesa montar un HomeLab completo y flexible**: Aprende [Proxmox](doc/proxmox/proxmox_base.md)
6. **Si necesitas conectar dispositivos de forma segura**: Explora [Networking](doc/networking/index.md)

## 📖 Blog y Artículos

Mantente al día con las últimas novedades y tutoriales en mi [blog](https://frikiteam.es). Comparto experiencias, mejores prácticas y casos de uso reales.

## 🤝 Contribuir

¡Tu contribución es bienvenida! Si encuentras errores, quieres añadir contenido o tienes sugerencias:

- **GitHub**: [rasty94/Frikiteam-docs](https://github.com/rasty94/Frikiteam-docs)
- **Issues**: Reporta problemas o solicita nuevas funcionalidades
- **Pull Requests**: Contribuye con mejoras o nuevo contenido

## 📞 Contacto

- **GitHub**: [@rasty94](https://github.com/rasty94) 🐙
- **Repositorio**: [Frikiteam-docs](https://github.com/rasty94/Frikiteam-docs) 📚

---

Gracias por ser parte de nuestra comunidad. Esperamos que esta documentación te sea útil en tu viaje tecnológico.

**Antonio Rodríguez** 🚀
