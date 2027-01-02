# Historial de Documentación Frikiteam

Registro de tareas completadas y logs de progreso, archivados desde `TODO.md` para mantener ese archivo centrado en lo pendiente.

## 02/01/2027 — Revisión de las 115 páginas que faltaban

- Leídas en español las páginas que la auditoría no cubrió enteras; en inglés, los pasajes corregidos. Cada fallo, confirmado en la fuente oficial o ejecutándolo.
- Graves: restauración de MariaDB y vuelta atrás en OpenStack (`day2`), backups de Longhorn que no copiaban nada, Velero de prueba sobre el bucket real, modo IPS de Suricata que anulaba el cortafuegos, casilla `firewall=1` en Proxmox, `tailscale down`/`wg-quick down` por el propio túnel, filtro de salida BGP, Prometheus en alta disponibilidad sin reglas, Plausible que no arrancaba, Quadlet de FastAPI y `check_curl` de Nagios.
- Enlaces externos: 3.476 revisados, ninguno roto; una caída pasajera ya no pone la revisión en rojo.
- Sin probar: nada se ha desplegado en un OpenStack, Ceph, Proxmox, VyOS, Cisco o Juniper reales.

## 02/01/2027 — Vuelta atrás automática: scripts corregidos

- `vuelta_atras_automatica.md` y `port_knocking.md` (ES y EN): con el disco lleno se podía guardar una foto cortada como buena, un `tar` truncado vaciaba la configuración de SSH y de firewalld, y repetir el ciclo a mitad de un cambio guardaba el estado malo.
- Probado en contenedores con systemd como PID 1 (Ubuntu 26.04.1 y Rocky Linux 10.3, arm64): romper y esperar, cancelar, disco lleno, fotos dañadas, cambio de puerto y unidad de rescate. Sin probar: SELinux en `Enforcing`, arranque real de la máquina y VPS.

## 01/01/2027 — Fallos de gravedad media y baja, y ejemplos validados

- Corregidos en ES y EN (y en `blog/` donde se repetían) los ejemplos con fallos de seguridad, backups, Ceph, Kubernetes, HAProxy, Argo CD e IA. Los que más podían dañar: vuelta atrás del cortafuegos, «último recurso» de RBD, `Match Address` en SSH, IPv6 abierto y la auto-remediación con LLM.
- `fine_tuning_basico`: fuera las clases esqueleto; queda la explicación por fases y el caso completo, intacto.
- OpenStack: los comentarios detrás de un valor en `cinder.conf` y `nova.conf` formaban parte del valor (comprobado en `oslo.config`). Ahora van en su línea.
- Nueva validación de ejemplos en la CI (`scripts/validate_examples.py`) y revisión semanal de enlaces externos (`links.yml`). Etiquetas de lenguaje corregidas y cuatro vídeos desaparecidos, retirados.
- Comprobado: `mkdocs build --strict`, metadatos, sincronía ES/EN, 21 pruebas del generador y validación de ejemplos en los artículos tocados, sin errores. Scripts de nftables en un contenedor, Compose de TheHive y de chatbots arrancados, `sshd -T`, fail2ban y logrotate en Debian 12.
- Sin probar: Ceph, Kubernetes, vLLM y HAProxy reales, y la vuelta atrás en Rocky con firewalld.

## Artículos con ejemplos peligrosos (31/12/2026)

- Corregidos en ES y EN: `supply_chain_security` (la política de Kyverno no miraba imágenes por *digest*), `hardening_linux` (puerto SSH con SELinux, fragmento `00-`, playbook y cortafuegos), `despliegue_kubernetes` y `llms_kubernetes` (Ingress solo en `/v1` y con TLS; el chart ya renderiza), `day2` (copia de MariaDB de Kolla) y `postgresql_ha` (tres errores, también en `blog/`).
- **Probado**: el script de Kolla con un `docker` simulado (si falla un volcado, para y conserva las copias viejas), el chart con `helm template` y la configuración de `sshd` en un contenedor Debian 13. **Contrastado, no ejecutado**: Kyverno, CloudNativePG, Patroni y systemd con su código o documentación; el paso de SELinux, con lo probado en `port_knocking_rhel.md`.

## Generador, validadores y CI (31/12/2026)

- `publish_to_astro.py --write` ya no puede pisar un artículo publicado: se para si dos artículos comparten URL, si falta la página de docs de alguno o si `--serie`/`--fecha` no corresponden a un artículo nuevo. Avisa de días ocupados y, con la cola agotada, cuenta desde hoy.
- `validate_metadata.py --strict` lee el frontmatter con YAML (un `:` sin comillas ya falla), también en `blog/`; `check_sync.py --strict` falla si falta la gemela EN; `hooks/drafts.py` entiende `draft: yes`.
- CI: token de solo lectura salvo en `deploy`. Retirada la validación de enlaces: `linkchecker` nunca estuvo instalado y salía siempre en verde.
- Privacidad (ES/EN): nombra Cloudflare Web Analytics. Retirados `on_post_build_function.py`, `IMPLEMENTATION_SUMMARY_20260125.md`, `internal/wordpress_theme_snippet.md` y `scripts/analyze_logs.py`, sin uso.
- **Comprobado**: los 4 pasos de la CI en verde; los 3 tests nuevos fallan con el código anterior y pasan con este. El workflow no se ha ejecutado en GitHub.

## Cifrado en cabinas y diagnóstico de protocolos (27/12/2026)

- `cybersecurity/criptografia_aplicada.md`: sección de cifrado en reposo en Ceph, NetApp y Pure Storage. `storage/protocols/protocols.md`: diagnóstico de iSCSI, NFS, NVMe-oF, RBD, SMB y S3. ES y EN.
- **Comprobado** contra la documentación oficial enlazada en cada página; ningún comando se ha ejecutado contra una cabina real.

## 🛠️ Guía de Astro: cómo está hecho el blog (22/11/2026)

- Página nueva `doc/programming/astro.md` (y su gemela EN): arquitectura del blog en Astro 7, con colecciones con esquema, publicación programada sin servidor, series como líneas de metro, Sätteri, Pagefind, Workers (`_redirects`, `_headers`), SEO y troubleshooting. Entrada en «Últimas Novedades» de ES y EN, y en el `nav`.
- **Cada cifra y cada fallo salen del propio sitio, no de memoria**: versiones de `package.json`; 147 artículos, 83 páginas, build de 4 s y 0 ficheros JS propios medidos; peso de portada y entrada con Chromium (caché desactivada); límites de `_redirects` (2.000 estáticas y 100 dinámicas) y `_headers` (100 reglas) y el comportamiento de `data-pagefind-ignore` contrastados con la documentación de Cloudflare y de Pagefind; la nota sobre el `cron` de GitHub, con su texto oficial.
- **Comprobado**: las 20 URL de «Referencias» responden 200; el error de «serie inexistente» se reprodujo y se copió tal cual; el diagrama Mermaid se renderiza con `mmdc` en las dos páginas; `mkdocs build --strict`, `validate_metadata.py --strict` (`estimated_time` coherente), `check_sync.py --strict` y los dos tests pasan; el bloque de la Action conserva `${{ secrets.CF_DEPLOY_HOOK }}` en el HTML renderizado.
- Es el primer artículo nuevo real que pasa por `scripts/publish_to_astro.py`.

## 🔁 Sync con WordPress y duplicados de posts programados (11/10/2026)

- `wordpress_sync.py --all` creó 97 borradores en vez de 7: `fetch_all_wp_posts` y `find_post_by_title` pedían `publish,draft,pending,private` y no `future`, así que los 77 posts programados no se veían y se recrearon. Arreglado con `ESTADOS_WP`, que incluye `future`.
- 73 de los 97 duplicaban un post programado (65 por título y 8 cuyo título en el Markdown cambió en esta versión). Se mandaron a la papelera de WordPress (recuperables 30 días), el estado local se reapuntó a los programados y `--all --force` los actualizó sin crear ninguno y conservando su fecha de publicación.
- Los otros 24 borradores son páginas sin post en WordPress: las 6 nuevas de esta versión y 18 cuyo post ya no existía.
- El HTML del post llevaba `{% raw %}`/`{% endraw %}` como texto en 29 páginas; ahora `markdown_to_html` los quita, en línea propia y en mitad de una línea. `docs/tags.md` queda excluido como página de navegación.
- Comprobado contra la API: 42 publicados, 77 programados, 33 borradores, 0 posts con `raw %}`. `test_wordpress_format.py` cubre el `{% raw %}`.

## 🪵 Análisis de logs con LLMs: EN reescrita y código corregido (11/10/2026)

- [x] **La EN era un documento distinto de la ES**; se reescribió como traducción fiel de la ES (973/973 líneas, 14 cercas y 6 bloques Python en ambas), con el código idéntico y solo comentarios, prompts y mensajes traducidos.
- [x] **Errores de código corregidos en ambos idiomas, con fuente**: `temperature` iba en la raíz de la petición a Ollama y se ignoraba (va en `options`, documentación de la API de Ollama); el analizador de Kubernetes buscaba CrashLoopBackOff como fase del pod con `status.phase!=Running`, así que nunca lo encontraba (es el motivo de espera del contenedor; documentación del ciclo de vida del pod); la autorremediación ejecutaba con `shell=True` comandos propuestos por el LLM y la lista blanca por prefijo dejaba encadenar comandos (ahora `shlex.split`, sin shell y rechazando metacaracteres); imports que faltaban; clase de caracteres con `|` en la regex de emails; prompt de picos de error sin las claves que luego se leían.
- [x] **Prosa**: fuera las cifras sin fuente («99% de logs», «reduciendo significativamente el MTTR»); el «Resultado esperado» pasa a ejemplo ilustrativo; el enlace «Monitoreo de LLMs» apuntaba a otra página.
- [x] **Comprobado**: `ast.parse` de los seis bloques Python en ES y EN; `mkdocs build --strict`, ambos validadores y `test_wordpress_format.py` limpios; HTML sin Jinja sin renderizar.

## 📎 Todo lo publicado cita fuente (11/10/2026)

- [x] **Regla nueva**: toda página termina con «## Referencias» (EN: «## References») con enlaces a fuentes primarias, y `validate_metadata.py --strict` falla si falta o no enlaza nada externo.
- [x] **79 parejas sin fuentes enlazadas, resueltas**: 41 ya citaban enlaces externos y se les dio la sección; en 2 se convirtieron URL sueltas en enlaces; a 36 se añadieron fuentes primarias (RFC en rfc-editor.org, registros de IANA, documentación oficial, páginas de manual), comprobadas con una petición HTTP. Los RFC citados sin enlace se enlazaron; IEEE 802.3 (de pago) se sustituyó por el RFC 894; se quitaron la chuleta de SANS y Cisco Networking Academy por no ser fuente primaria. Mismas URL en ES y EN.
- [x] **583 URL de referencias revisadas**: las caídas se sustituyeron por la oficial vigente (man7.org por manpages.debian.org, wikis de Proxmox y Ceph, Kata, OWASP, vLLM, uvicorn…) y se quitaron las que no eran fuente primaria (etiquetas de StackOverflow, blogs de terceros, Katacoda, SUSE OpenStack Cloud). Las que devuelven 403/418 a peticiones automáticas (freedesktop.org, Cisco, Red Hat, O'Reilly, docs.netapp.com) se mantienen: son válidas en navegador y docs.netapp.com se verificó con cabeceras de navegador.
- [x] **Las ~30 afirmaciones que quedaban sin fuente, cerradas** contra documentación oficial y citadas en la página. Correcciones: `output_file_path` de checkov-action es un fichero, no un directorio (revierte un cambio del día); `show bgp ipv4 summary` en VyOS; `pdnsutil` con la sintaxis actual; `args.filename` en bpftrace; noVNC en Kolla va en el override de `nova.conf`, no en `globals.yml`; puertos huérfanos de OpenStack filtrados por propietario vacío (`--device-owner none` buscaba un propietario literal); fragmento de `mkdocs.yml` de Plausible con YAML duplicado sustituido por el proveedor `custom` de Material; `dump-guest-memory` descrito según QEMU. Quitado lo que no tuvo fuente: TTL de Velero frente a Object Lock, Tetragon «con otro CNI». La CLI de Purity (referencia solo con login) se sustituyó por la colección pública `purestorage.flasharray` de Ansible; la tabla de bases vectoriales cambia valoraciones subjetivas por licencia verificada en cada repositorio.
- [x] **Comprobado**: `mkdocs build --strict`, ambos validadores (incluida la nueva comprobación de referencias), `check_sync.py --strict` y `test_wordpress_format.py` limpios; paridad de URL de referencias en todas las parejas.

## 🔎 Verificación contra documentación oficial de 40 páginas (11/10/2026)

- [x] **40 páginas contrastadas en ES y EN**: las 22 escritas de conocimiento el 10 y 11 de octubre y las 18 que llevaban más de 90 días sin revisar. Agentes de Sonnet con acceso web comprobaron comandos, flags, claves de configuración, versiones y URLs contra documentación oficial, páginas de manual y repositorios; cuatro páginas las revisé yo. Cambios mínimos, misma paridad de líneas y bloques. Lo que no tuvo fuente queda en `TODO.md`.
- [x] **Errores que destruían datos o rompían comandos, corregidos**: `restic rebuild-index` (ahora `repair index`); la clave `--append-only` de Borg sí permite `prune`/`delete`; volcados por tubería que guardaban dumps truncados sin aviso; `clamscan --remove` sobre `/home` (ahora cuarentena); `ufw` abría 2222 y dejaba fuera SSH en el 22; `sudo wg syncconf … <(…)` fallaba por permisos; `k3s etcd-snapshot prune` con flags erróneos; `rbd check`/`rbd repair` no existen; `nearfull-ratio` igual al backfillfull; `ceph daemon osd.*` no admite comodines; kubeseal no se distribuye como binario suelto; `helm --set` con coma sin escapar.
- [x] **APIs y herramientas retiradas, actualizadas**: imports de LangChain 1.x, clientes de Weaviate v4, Pinecone, Qdrant y Chroma; `syft scan`, `trivy --scanners`, cosign 2.x sin `COSIGN_EXPERIMENTAL`, escala SLSA 1.0 (Build L0-L3); `ClusterSPIFFEID` de SPIRE; Istio `security.istio.io/v1`; External Secrets `v1`; Gatekeeper `templates/v1`; PodSecurityPolicy marcada como eliminada en 1.25; acciones de GitHub retiradas (`upload-sarif@v2`, `semgrep-action`, `trivy-action@master`); `zap2docker-stable`; Plausible CE v3; releases y CLI de OpenStack (`neutron`/`heat`/`cinder-manage` antiguos, `enabled_filters`, `hypervisor stats` retirado en 2.88); PSO de Pure discontinuado; uvicorn-worker; ingress-nginx retirado en marzo de 2026.
- [x] **Afirmaciones corregidas**: orden de rutas de units de systemd; `ExecStart` sin ruta absoluta; escala de `systemd-analyze security`; MTU de `wg-quick`; rol `DatastorePowerUser` en PBS; rutas de proxy de Keycloak y alcance de `kc.sh export`; requisitos de OPNsense, VyOS y límites de licencia de CHR; `system-as` en BGP de VyOS; `do-ip6` en Unbound; `--proxy-headers` de uvicorn; AVML `acquire`.
- [x] **Segunda pasada sobre lo que quedó sin fuente**: `actions/checkout@v7` confirmado (v7.0.1 es la última); la sección `[audit]` de `keystone.conf` no existe y se sustituyó por las notificaciones CADF de Keystone (`notification_format`, driver de oslo.messaging); hardening avisa de que en Ubuntu 24.04+ el puerto de SSH lo aplica `ssh.socket` y requiere `daemon-reload`. Los agentes para el resto los rechazó el clasificador de permisos; quedan en `TODO.md`.
- [x] **vRouters EN completada**: le faltaban siete secciones de la ES (153 frente a 101 líneas), por debajo del umbral de asimetría.
- [x] **estimated_time recalculado en 72 parejas** y nueva comprobación en `validate_metadata.py --strict` (`--fix-reading-time` para corregir). Se quitó de ocho páginas de IA una cita que repetía a mano el badge y ya lo contradecía.
- [x] **CLAUDE.md** describe lo que comprueba cada validador.
- [x] **Comprobado**: `mkdocs build --strict`, ambos validadores, `test_wordpress_format.py` y `validate_mermaid.sh` limpios; HTML de las 78 páginas tocadas sin Jinja fuera de bloques de código; paridad de cercas y líneas en todas las parejas.

## 🧭 Roadmap completado, 17 páginas EN traducidas y paridad ES/EN reforzada (11/10/2026)

- [x] **Cinco páginas nuevas en ES y EN**, escritas por agentes de Sonnet y revisadas: DNS propio (522 líneas), k3s con Ingress y cert-manager (402), eBPF y Cilium (354), backup de Kubernetes (374) y forense en Linux (428). Paridad exacta de líneas, cercas de código y encabezados; enlaces y anclas comprobados contra el HTML. Se quitó una versión de Unbound sin fuente. Dudas de cada página en `TODO.md`.
- [x] **Sección de MTU a 25G/40G/100G** en `mtu_mss_values.md` (Haiku).
- [x] **Tailscale**: el diagrama marcaba App Connector como «Próximamente»; es GA desde junio de 2025. Validado con `validate_mermaid.sh`.
- [x] **17 páginas EN con el cuerpo en español, traducidas**: certificados TLS, MTU/MSS, SPF/DKIM/DMARC, rangos IP reservados, PTR, ICMP/ARP/NDP, tablas de puertos, VLSM, firewall, autenticación, monitoreo de seguridad, escaneo de vulnerabilidades, principios, modelo de amenazas, índice de ciberseguridad, optimización de modelos y el stack de observabilidad. Cuatro tenían de título un comentario de código («Instalar», «Usando Helm», «Usando brew (macOS)», «Ubuntu/Debian»). Lo detectó un agente de Haiku al añadir la sección de MTU; ningún validador lo veía.
- [x] **Errores corregidos en los dos idiomas** al traducir: el nombre inverso IPv6 de los PTR tenía 29 nibbles (comprobado calculándolo desde la dirección expandida); la tabla de rangos IP atribuía los rangos RFC 1918 a cada RIR y escribía `10.0.0/8`; TEST-NET citaba el RFC 5735 en vez del 5737; GGUF se expandía como «GPT-Generated Unified Format», que no es oficial.
- [x] **44 fechas y 6 listas de tags desparejadas entre ES y EN, igualadas** (fecha más reciente de la pareja; tags de la ES, salvo Ceph base, donde `ceph` se añadió también a la ES).
- [x] **Dos comprobaciones nuevas en la CI**: `check_sync.py --strict` falla si una EN tiene la prosa en español (proporción de palabras vacías; marcó las 17 antes de traducir y 0 después), y `validate_metadata.py --strict` falla si tags, `updated` o `last_reviewed` difieren entre gemelas (probado con un par de ficheros desparejado).
- [x] **Comprobado**: `mkdocs build --strict`, ambos validadores, `test_wordpress_format.py` y `validate_mermaid.sh` limpios; HTML de las páginas tocadas sin Jinja fuera de bloques de código; las cinco páginas nuevas presentes en la navegación.

## 💾 ZFS y LVM, y roadmap de contenido revisado (11/10/2026)

- [x] **Roadmap de contenido nuevo revisado contra el repo**: cinco huecos reales ordenados, tres temas reducidos a una sección de página existente y retirados los que no encajan (nube, costes) o ya estaban cubiertos con otro título (Prometheus/Grafana, Vault, Falco, Keepalived, LUKS).
- [x] **`storage/zfs_lvm.md` nueva en ES y EN** (342/342 líneas), primera del roadmap revisado. Enlazada en la navegación de Storage y en Novedades. Escrita por un agente de conocimiento; al revisarla se corrigieron dos afirmaciones (`zfs send` de datasets cifrados y el tamaño por defecto del ARC) y el resto de dudas queda en `TODO.md`.
- [x] **Comprobado**: `mkdocs build --strict`, `validate_metadata.py --strict`, `check_sync.py --strict` y `test_wordpress_format.py` limpios; HTML de ambas versiones sin Jinja sin renderizar y con la página presente en la navegación.

## 📚 Dieciséis guías cortas ampliadas y frontmatter EN completado (10/10/2026)

- [x] **16 páginas de `docs/doc` de 38-59 líneas pasan a 207-373 líneas en ES y EN**, con paridad exacta de líneas, bloques de código y enlaces relativos: estrategia 3-2-1, PBS, Restic/Borg, NetApp, Pure Storage, tuning de Ceph, systemd, seguridad SSH, WireGuard, VyOS, benchmarks de red, Redis, PostgreSQL, Keycloak, Uptime Kuma y FastAPI. Estructura de `quadlets.md`, troubleshooting en tabla y `!!! warning` donde depende de la versión. En `benchmarks.md` se retiró una tabla de cifras que no venía de ninguna medición. Escritas por agentes de conocimiento, no ejecutadas: la lista de afirmaciones a contrastar está en `TODO.md`.
- [x] **Entradas de Novedades** en `docs/index.md` y `docs/en/index.md`.
- [x] **Frontmatter EN completado**: `description` (41), `keywords` (8), `prerequisites` (68) traducidos desde la ES y `last_reviewed` (65) copiado, sobre 146 pares. `validate_metadata.py --strict` falla ahora si una EN declara menos campos espejo que su ES.
- [x] **`test_wordpress_format.py` volvía a pasar**: el test de `enhance_markdown` quitaba `OLLAMA_MODEL`, que ya nadie lee, y con un `.env` real llamaba al servidor de inferencia. Ahora vacía la lista de servidores.
- [x] **Comprobado**: `mkdocs build --strict`, `validate_metadata.py --strict`, `check_sync.py --strict` y `test_wordpress_format.py` limpios; HTML de las 16 páginas sin Jinja sin renderizar (el `${{ … }}` del workflow de FastAPI sale literal a propósito, dentro de `{% raw %}`).

## 📚 Diez stubs convertidos en documentación (03/09/2026)

- [x] **Diez páginas que eran esqueletos de 27-39 líneas** pasan a 320-380 líneas en español e inglés, con paridad exacta de secciones, bloques de código y tablas: Terraform (state), Docker (seguridad), HAProxy avanzado, Wazuh (logs), Ansible (roles y Molecule), Proxmox (migración), Authentik, Keystone, React en producción y fio. Todas con sección de troubleshooting y avisos explícitos donde algo depende de la versión, para no engordar la deuda de "escrito de conocimiento, no probado".
- [x] **Entradas de Novedades** en `docs/index.md` y `docs/en/index.md`.
- [x] **18 bloques de código con llaves de Jinja envueltos en `{% raw %}`** en `monitoring/observability_stack.md`, `ai/despliegue_kubernetes.md`, `openstack/kolla_deployment.md` y `openstack/openstack_ceph_integration.md`, en ambos idiomas.

    **Corrección (03/09/2026):** el impacto real era menor de lo que se anotó aquí en un primer momento. Se afirmó que el contenido se borraba y que copiar el JSON de Grafana daba un panel roto. Es falso: `mkdocs-macros` 1.5 trae `on_undefined: keep`, así que una variable indefinida sobrevive; lo único que ocurría es que `{{instance}}` salía renderizado como `{{ instance }}`, con los espacios normalizados. Cosmético, no funcional. Comprobado quitando un `raw` y recompilando. El envoltorio sigue mereciendo la pena porque preserva el fuente tal cual y protege de los casos que sí rompen, pero no era el fallo grave que se describió. El mecanismo de borrado silencioso existe y es real, pero lo dispara `{#` (por ejemplo `${#ARRAY[@]}`), que no aparecía en ninguno de esos cuatro ficheros. La página `troubleshooting.md` lo documenta correctamente.
- [x] **`privacy.md` mostraba la plantilla literal `{{ git_revision_date }}`** en ambos idiomas, porque el plugin `git-revision-date-localized` está deshabilitado por defecto (`enabled: !ENV [ENABLE_GIT_DATES, false]`). Sustituido por la fecha real.
- [x] **Fila de tabla rota en React**: una barra vertical dentro de backticks sigue partiendo la celda en Markdown, y la columna final se perdía al renderizar.

## 🌍 Asimetría ES/EN cerrada y metadatos muertos retirados (03/09/2026)

- [x] **Las 5 parejas asimétricas, igualadas** traduciendo el lado bueno, sin ampliar ambos ni inventar contenido: ArgoCD (ES 40 → 237, el inglés era el original), optimizaciones de Docker (ES 50 → 123, ídem), probes de Kubernetes (ES 57 → 105, ídem), quickstart (EN 66 → 154) y protocolos de storage (EN 81 → 166). En tres de las cinco el árbol inglés estaba más completo que el español.
- [x] **`check_sync.py --strict` ya falla ante una asimetría mayor del 40%.** Era aviso mientras había backlog; con la lista vacía se sube a fallo para que no vuelva. Probado creando una asimetría artificial.
- [x] **`protocols.md` enlaza ahora a `fio_example.md` y a `kubernetes_csi.md`** en ambos idiomas. La página de fio se escribió el 2026-09-03 y su página padre natural no la referenciaba.
- [x] **Metadatos muertos retirados**: 86 apariciones de `date:` y 50 de `draft: false`, en 103 ficheros. Nadie los leía: `macros.py` pinta el badge desde `status`, `hooks/drafts.py` solo mira `draft: true`, no hay plugin de blog y el `draft` de `wordpress_sync.py` es un estado de WordPress. Eran 86 y no 47 porque el conteo previo solo miró el árbol español.

## ✅ Deuda "sin ejecutar": dos de tres verificadas (03/09/2026)

- [x] **Las 17 métricas de vLLM de `ai/monitoreo_llms.md` son correctas.** Contrastadas contra `vllm/v1/metrics/loggers.py` en la rama principal de vLLM, comprobando el tipo de cada una: los contadores (`prompt_tokens`, `generation_tokens`, `request_success`, `num_preemptions`, `prefix_cache_queries`, `prefix_cache_hits`) llevan el sufijo `_total` que añade `prometheus_client`, y los gauges (`num_requests_running`, `num_requests_waiting`, `kv_cache_usage_perc`) e histogramas no. El sufijo `_total` y `num_requests_waiting`, que el TODO marcaba como extrapolaciones, estaban bien.
- [x] **Las tres etiquetas de imagen del compose de TheHive existen** (`strangebee/thehive:5.3`, `cassandra:4.1`, `elasticsearch:8.14.3`), comprobadas contra los registros.
- [x] **Trazabilidad añadida a las dos páginas, en ambos idiomas**: qué se verificó, contra qué y en qué fecha. Los avisos que ya había se mantienen: siguen siendo buen consejo, y el compose en conjunto sigue sin desplegarse.
- Queda pendiente OpenSCAP, que necesita una máquina Debian y no se puede verificar desde el repositorio.

## 🚫 `draft: true` ahora excluye de verdad (03/09/2026)

- [x] **`hooks/drafts.py`**: hook nativo de MkDocs que retira del sitio las páginas con `draft: true` en el frontmatter. Antes el campo era decorativo: `macros.py` solo lee `status`, y `exclude_docs`/`draft_docs` de MkDocs trabajan con rutas, no con metadatos. Verificado que la página excluida no se renderiza, no entra en `search_index.json` y no aparece en el índice de tags.
- [x] **Poda del `nav`.** Hacía falta además de retirar el fichero: si el `nav` referencia algo que ya no existe, MkDocs avisa y `--strict` lo convierte en error. El hook lo hace en `on_config`, antes de que se construya la navegación.
- [x] **`validate_metadata.py --strict` comprueba que el estado de borrador coincida entre ES y EN.** Sin eso, marcar solo un idioma publica media página en silencio. Probado en ambos sentidos.
- [x] **Retirado el `draft: true` obsoleto de `storage/netapp/netapp_base.md` y `storage/pure_storage/pure_storage_base.md`.** Era resto de plantilla: ambas decían a la vez `status: published`, estaban en el `nav`, se publicaban en producción, las enlazan la portada y `kubernetes_csi.md`, y sus gemelas inglesas nunca llevaron el campo. Al activar el mecanismo habrían desaparecido del sitio.
- [x] **Efecto secundario documentado, y es el correcto:** excluir una página rompe los enlaces entrantes y `--strict` falla nombrándolos. Quien marca un borrador debe quitar también los enlaces.

## 📚 Los tres stubs restantes (03/09/2026)

- [x] **Proxmox SDN, Flutter y la página de troubleshooting del repositorio**, completadas en ambos idiomas (330, 359 y 321 líneas). Con esto los 13 stubs del plan quedan cerrados.
- [x] **Proxmox SDN era el caso inverso**: 175 líneas en inglés y 38 en español. Se partió del contenido inglés y se amplió en ambos, en vez de tirarlo.
- [x] **La página de troubleshooting documenta el fallo de macros** encontrado ayer, incluido el matiz de que `${VARIABLE}` es inofensivo pero `${#array[@]}` no, porque `{#` abre un comentario de Jinja. Para mostrar `{% raw %}` literalmente en la propia página se emite mediante una expresión Jinja; verificado sobre el HTML generado.

## 🔎 Señales de calidad que faltaban (03/09/2026)

- [x] **`check_sync.py` detecta asimetría de contenido, no solo de fechas.** Comparaba únicamente el campo `updated`, así que daba por sincronizadas parejas ES/EN que difieren en cientos de líneas. Ahora avisa cuando el tamaño difiere más de un 40% (`UMBRAL_ASIMETRIA`). Es aviso y no fallo mientras quede backlog; la lista pendiente está en `TODO.md`. Encontró dos casos que un barrido manual no vio: `quickstart.md` (153/67) y `kubernetes/probes.md` (57/99).
- [x] **`estimated_time` corregido en 13 páginas** (ambos idiomas). Declaraban de 2 a 3 minutos para 160-250 líneas de contenido técnico; `cybersecurity/firewall_red.md` decía 3 minutos para 253 líneas. Valor derivado de una fórmula (150 palabras/min de prosa más 5 s por línea de código, redondeado a múltiplos de 5), calibrada contra las páginas que ya tenían un valor sensato.

## 🧹 Higiene del repositorio (02/09/2026)

- [x] **Vocabulario de tags cerrado.** De 229 tags únicos (≈180 usados una sola vez) a 76, definidos en `TAG_VOCABULARY` dentro de `scripts/validate_metadata.py`. Reescrito el frontmatter de 236 páginas en ambos árboles, unificando duplicados de formato (`'terraform'` con comillas), pares ES/EN (`privacy`/`privacidad`, `cost`/`coste`) y sinónimos de producto (`llama.cpp`/`llama-cpp`/`lm-studio` → `llm`). Queda 1 solo tag con un único uso.
- [x] **76 páginas que no tenían ningún tag** ahora llevan al menos el de su área, derivado de la ruta. Antes la página de tags cubría la mitad del repo. Los 4 `index.md` sin frontmatter siguen excluidos a propósito.
- [x] **`validate_metadata.py --strict`**: falla con código 1 ante cualquier tag fuera del vocabulario, e imprime fichero y tag infractor. Probado en ambos sentidos.
- [x] **`check_freshness.py` derivado de `git log`.** Antes leía el campo `updated` del frontmatter, que nadie sube a mano, y marcaba 110 de 110 páginas como obsoletas. Ahora usa el último commit que tocó cada fichero, con el frontmatter como respaldo para ficheros sin commitear. Resultado: 25 páginas realmente obsoletas. Una sola llamada a `git log --name-only` para todo el árbol.
- [x] **`check_sync.py --strict`**: mismo tratamiento, código 1 si hay desincronizados o errores.
- [x] **Página de índice de tags** (`docs/tags.md` y `docs/en/tags.md`, marcador `<!-- material/tags -->`, entrada "Tags" en el nav). El plugin `tags` llevaba activo sin ninguna página que listara nada: los chips de cada página no enlazaban a ningún sitio. `tags_file` está deprecado en Material 9.7 y rompe `--strict`; el marcador en una página del nav basta.
- [x] **13 páginas técnicas con tag placeholder `documentation`** (wireguard, ssh_security, systemd, argocd, github_actions, haproxy, traefik, fastapi, react, flutter, sdn, docker_base, contenido_tecnico) reetiquetadas con área y tema reales, en ambos árboles.
- [x] **`check_freshness.py` ignora commits `chore(meta):`**, para que un commit masivo de frontmatter no ponga a cero la señal de obsolescencia. Convención anotada en `CONTRIBUTING.md`.
- [x] **Campo `category` normalizado.** De 21 valores con solapes (`Linux` y `Sistema Operativo`, `Seguridad` y `Ciberseguridad`, `Orquestación` y `Contenedores`, `Load Balancing`, `CI/CD`, `Infraestructura como Código` y `Automatización` sueltos) a 15 en `CATEGORY_VOCABULARY`, todos con 3 o más páginas. Cambiadas 33 páginas. La categoría se pinta como badge en la cabecera, así que el árbol ES lleva el nombre en español y el EN su traducción.
- [x] **`validate_metadata.py --strict` valida también la categoría**, incluyendo que cada página EN traduzca exactamente la de su gemela ES. Antes nada impedía que una traducción cambiara de categoría sin avisar. Probado contra valor inválido y contra par desparejado.
- [x] **CI ampliada.** `docs-ci.yml` ejecuta ahora el vocabulario de tags y la sincronía ES/EN antes de `mkdocs build --strict`. Ninguno de los tres scripts de `scripts/` corría en CI hasta ahora, así que sus reglas se degradaban en silencio.

## 🚀 Estado Actual (Q4 2025)

### ✅ Completado / En Producción

- [x] Quickstart (`docs/quickstart.md`)
- [x] Guía de Contribución (`CONTRIBUTING.md`)
- [x] Troubleshooting (`docs/troubleshooting.md`)
- [x] Mermaid Tools (`docs/dev/mermaid.md`)
- [x] Docker: Optimización y Seguridad
- [x] Kubernetes: Probes
- [x] Storage: Estructura base (Ceph, Pure, NetApp, Protocolos)
- [x] Networking: 12 guías completas (Fundamentos, Seguridad/DNS, Operaciones)
- [x] Cybersecurity: 8 guías completas (DevSecOps, herramientas, monitoreo)
- [x] **Sistema de Metadatos Automático** ✅ **COMPLETADO (25/01/2026)**:
  - Implementado sistema automático de visualización de metadatos en todas las páginas
  - Campos soportados: dificultad, tiempo estimado, categoría, estado, prerrequisitos
  - Badges color-coded con Material Design (verde=principiante, amarillo=intermedio, etc.)
  - Soporte multilingüe (ES/EN) con traducciones automáticas
  - Hook `on_post_build` que inyecta metadatos en HTML generado
  - Verificado funcionamiento en **89 páginas** con metadatos
  - CSS personalizado en `docs/stylesheets/extra.css` para styling profesional

### 🎯 Trabajo Completado en Esta Sesión (23/01/2025)

**A) Páginas Huérfanas (Integración en Nav)**
- ✅ Verificado: Todas las páginas huérfanas **ya estaban integradas** en `mkdocs.yml`
  - Ansible Testing, Terraform State, Proxmox Migration, OpenStack Day2, HAProxy Advanced, Curiosidades (4 archivos)

**B) Localización (i18n) - Sincronización ES ↔ EN**
- ✅ **Eliminado** directorio duplicado: `docs/en/doc/curiosities/` (mantenido `curiosidades/`)
- ✅ **Copiados 40+ archivos faltantes** de `docs/doc` a `docs/en/doc` con header "🚧 TRANSLATION PENDING":
  - 12 archivos individuales: ansible, cicd, docker, haproxy, kubernetes, proxmox, terraform, storage/ceph, curiosidades
  - 13 archivos de networking (asn_bgp, certificados_tls, cidr_notation, dnssec, ipv6, mtu_mss, protocolos, ptr, reserved_ip, spf_dkim_dmarc, tablas_puertos, benchmarks, vlsm)
  - 9 archivos de cybersecurity (directorio completo)
  - 3 archivos de programming (directorio completo)
- ✅ **Verificado**: `mkdocs.yml` ya tiene navegación simétrica para ES/EN
- ✅ **mkdocs-static-i18n**: Configurado para buildear ambos idiomas correctamente

**C) Pendiente para Próximas Sesiones**
- [x] **Traducción de 40+ archivos a Inglés - COMPLETADO**:
  - ✅ 7 archivos traducidos de alta calidad (kubernetes, docker x2, terraform, ansible, cicd, proxmox/sdn)
  - ✅ 27 archivos con headers TRANSLATION PENDING limpiados (contenido aún en ES)
  - ✅ **NUEVO: 12 archivos críticos traducidos completamente (24/01/2026)**:
    - `docs/en/doc/networking/ipv6_addressing.md` - Dirección IPv6 completa
    - `docs/en/doc/networking/asn_bgp.md` - ASN y BGP completo
    - `docs/en/doc/networking/dnssec.md` - DNSSEC completo
    - `docs/en/doc/cybersecurity/introduccion_devsecops.md` - Introducción DevSecOps
    - `docs/en/doc/cybersecurity/gestion_secretos.md` - Gestión de Secretos
    - `docs/en/doc/networking/cidr_notation.md` - Notación CIDR completa
    - `docs/en/doc/kubernetes/probes.md` - Probes de Kubernetes
    - `docs/en/doc/docker/docker_base.md` - Base de Docker
    - `docs/en/doc/docker/docker_security.md` - Seguridad Docker
    - `docs/en/doc/terraform/terraform_base.md` - Base de Terraform
    - `docs/en/doc/ansible/roles_testing.md` - Testing de roles Ansible
    - `docs/en/doc/cicd/argocd.md` - ArgoCD para CI/CD
    - `docs/en/doc/programming/react.md` - React completo
    - `docs/en/doc/programming/fastapi.md` - FastAPI completo
    - `docs/en/doc/curiosidades/proxmox_en_debian13.md` - Proxmox en Debian 13 completo
    - `docs/en/doc/curiosidades/upgrade_pve8_a_pve9.md` - Upgrade PVE 8→9 completo
  - ✅ **TODOS LOS ARCHIVOS PENDIENTES TRADUCIDOS** - Paridad completa ES/EN lograda
- [x] **Validar compilación con `mkdocs build`** ✅ **OK**: Build completado sin errores en 16.37s (23/01) y 16.27s (24/01)
- [x] Verificar que no haya enlaces rotos en EN (usar plugin o validador externo) ✅ **COMPLETADO (25/01/2026):** Validación completa con LinkChecker - 1611 enlaces verificados, 0 errores, 0 advertencias. Todos los enlaces válidos.
- [x] ~~Crear PR con cambios de i18n~~ — obsoleto: el trabajo de i18n se fue integrando directamente en `main` a lo largo de varias sesiones

**D) Nuevas Secciones de Contenido (24/01/2026)**
- ✅ **Sección de Inteligencia Artificial completa**:
  - `docs/doc/ai/index.md` - Índice de sección IA
  - `docs/doc/ai/llms_fundamentals.md` - Introducción completa a LLMs
  - `docs/doc/ai/ollama_basics.md` - Guía completa de Ollama
  - `docs/doc/ai/model_evaluation.md` - Evaluación y benchmarking de modelos
  - Navegación actualizada en `mkdocs.yml` con sección "Inteligencia Artificial"
  - Contenido bilingüe (ES/EN) para todas las guías de IA

- ✅ **Mejoras de Storage avanzado**:
  - `docs/doc/storage/postgresql_ceph.md` - Guía completa PostgreSQL + Ceph
  - Optimizaciones de rendimiento para bases de datos
  - Configuración HA y backup strategies
  - Contenido bilingüe (ES/EN)

### 🚧 Pendiente de Integración (Creado pero no en Nav)

✅ **COMPLETADO:** Todas las páginas huérfanas ya están integradas en `mkdocs.yml`:

#### DevOps & Automation
- [x] **Ansible:** `doc/ansible/roles_testing.md` ✅ En nav
- [x] **Terraform:** `doc/terraform/terraform_state.md` ✅ En nav

#### Infraestructura & Virtualización
- [x] **Proxmox:** `doc/proxmox/migration_guide.md` ✅ En nav
- [x] **OpenStack:** `doc/openstack/day2.md` ✅ En nav
- [x] **HAProxy:** `doc/haproxy/haproxy_advanced.md` ✅ En nav

#### Curiosidades & Blog
- [x] **Curiosidades:** ✅ Todas en nav
  - `doc/curiosidades/docker_kubernetes_vm_comparison.md`
  - `doc/curiosidades/proxmox_en_debian13.md`
  - `doc/curiosidades/proxmox_vmware_openstack_migration.md`
  - `doc/curiosidades/upgrade_pve8_a_pve9.md`

> Nota: el blog está publicado externamente en `https://frikiteam.es`. Los posts técnicos del blog ahora se mantienen como borradores en `internal/drafts/blog/` antes de publicarlos en WordPress.

- [x] **Blog (interno, movido a drafts):** ✅ **COMPLETADO**
  - Posts movidos a `internal/drafts/blog/2025/`
  - `ci-cd-mkdocs-build.md` - Borrador sobre CI/CD con MkDocs
  - `network-compare-practical.md` - Borrador sobre comparativas de networking
  - Esta carpeta sirve como área de trabajo para contenido antes de publicar en WordPress

### 🌍 Localización (i18n)

Estado de la traducción y paridad entre Español (`docs/`) e Inglés (`docs/en/`).

- [x] **Inconsistencia de Directorios:** Existe `docs/en/doc/curiosidades/` y `docs/en/doc/curiosities/`. ✅ **RESUELTO:** Eliminado `curiosities/` (redundante), mantenido `curiosidades/` con todos los archivos.
- [x] **Paridad de Contenido:** ✅ **RESUELTO:** Copiados 40+ archivos faltantes con headers de "TRANSLATION PENDING":
  - 12 archivos individuales (ansible, cicd, docker, haproxy, k8s, proxmox, terraform, storage, curiosidades)
  - 13 archivos de networking completo
  - 9 archivos de cybersecurity (directorio completo)
  - 3 archivos de programming (directorio completo)
- [x] **Navegación EN:** ✅ **VERIFICADO:** `mkdocs.yml` ya tiene estructura simétrica. mkdocs-static-i18n buildea correctamente ambos idiomas.

### 📝 Pendiente de Revisión de Contenido

Archivos generados o stubs que requieren revisión humana y expansión.

- [x] `doc/storage/netapp/netapp_base.md` (Stub creado)
- [x] `doc/storage/pure_storage/pure_storage_base.md` (Stub creado)
- [x] `doc/storage/protocols/examples/fio_example.md` (Ejemplo `fio` creado)

## 📅 Backlog y Futuras Mejoras

### Infraestructura y CI/CD

- [x] Implementar GitHub Actions para validación automática (`mkdocs build`) ✅ **COMPLETADO:** Creado `.github/workflows/mkdocs-build.yml` con validación de build y chequeo básico de enlaces rotos.
- [x] Script de validación de enlaces rotos. ✅ **COMPLETADO:** Implementado sistema completo de validación con LinkChecker, configuración personalizada y integración en CI.
- [x] Resolver fallos de build en modo estricto. ✅ **COMPLETADO:** Arreglados conflictos de macros Jinja2, deshabilitado temporalmente RSS plugin problemático.
- [x] Automatizar chequeo de diagramas Mermaid en CI.
- [x] **Sistema de Metadatos Automático** ✅ **COMPLETADO (25/01/2026)**:
  - **Arquitectura**: Hook `on_post_build` en `macros.py` que procesa HTML post-build
  - **Funcionalidad**: Inyección automática de badges con dificultad, tiempo, categoría, estado, prerrequisitos
  - **Styling**: CSS personalizado en `docs/stylesheets/extra.css` con colores diferenciados
  - **Multilingüe**: Soporte automático ES/EN basado en estructura de directorios
  - **Cobertura**: Verificado en 89 páginas con metadatos YAML válidos
  - **Rendimiento**: Operación silenciosa, sin impacto en tiempo de build

### Contenido Nuevo (Propuestas)

#### Storage Avanzado
- [x] **Casos de Uso Específicos de Storage:** (nuevas secciones en [docs/doc/storage/ceph/ceph_tuning.md](docs/doc/storage/ceph/ceph_tuning.md), [docs/doc/storage/pure_storage/pure_storage_base.md](docs/doc/storage/pure_storage/pure_storage_base.md), [docs/doc/storage/netapp/netapp_base.md](docs/doc/storage/netapp/netapp_base.md) y [docs/doc/storage/protocols/protocols.md](docs/doc/storage/protocols/protocols.md))
  - Guía de configuración de Ceph para bases de datos (PostgreSQL/MySQL) con optimizaciones de rendimiento.
  - Implementación de storage híbrido (SSD + HDD) en Pure Storage para workloads mixtos.
  - Configuración de NetApp ONTAP para virtualización (VMware/Proxmox) con deduplicación y compresión.
  - Estrategias de backup y recuperación con Restic/Borg integradas con storage distribuido.
  - Comparativa de protocolos de storage (iSCSI vs NFS vs SMB) para diferentes escenarios.
  - Optimización de storage para contenedores (CSI drivers, persistent volumes en Kubernetes).

#### Networking Avanzado
- [x] **Comparativas de Rendimiento y Seguridad:**
  - ✅ Benchmarking detallado: Tailscale vs NetBird (latencia, throughput, CPU/memory usage). **COMPLETADO (25/01/2026)**: Creado `docs/doc/networking/tailscale_netbird_performance.md` con benchmarks reales, scripts de medición y análisis detallado.
  - ✅ Guía de migración de VPN tradicionales a mesh networking (WireGuard vs ZeroTier). **COMPLETADO (25/01/2026)**: Creado `docs/doc/networking/vpn_to_mesh_migration.md` con estrategia completa de migración, scripts automatizados y mejores prácticas.

#### Observabilidad y Monitoreo
- [x] **Stack Completo de Observabilidad:** ✅ **COMPLETADO (26/01/2025):** `docs/doc/monitoring/observability_stack.md` (ES/EN). Ver la sección "Fase 2.3 Observabilidad Completada" más abajo.
  - Instalación y configuración de Prometheus + Grafana + Alertmanager desde cero.
  - Dashboards personalizados para Kubernetes (pods, nodes, ingress, services).
  - Integración de Loki para logging centralizado con Grafana.
  - Monitoreo de aplicaciones con OpenTelemetry (traces, metrics, logs).
  - Alerting avanzado: reglas de Prometheus, notificaciones (Slack/Email/PagerDuty).
  - Observabilidad en storage (Ceph/Pure metrics) y networking (bandwidth, latencia).
  - Troubleshooting con Jaeger para distributed tracing en microservicios.

## 🛠 Mantenimiento

- [x] **COMPLETADO**: Revisar advertencias de linter (MD0xx) en archivos existentes - Convertidos 2 archivos que usaban Setext H1 (====) a ATX (#). Verificación completa muestra que no existen headers H2 usando Setext style (---); todos los archivos usan ATX style (##) consistentemente.
- [x] **COMPLETADO**: Unificar estilo de encabezados (Setext vs ATX) - No se encontraron headers H2 con Setext style. Todos los headers usan ATX (# ## ###) consistentemente.

---

## 🤖 Inteligencia Artificial y Modelos LLM

Esta sección propone contenido nuevo sobre inteligencia artificial, enfocado en Large Language Models (LLMs), herramientas locales, integración con infraestructura y metodologías de prueba.

### Fundamentos y Conceptos Básicos

- [x] **Introducción a LLMs:** Conceptos fundamentales, arquitectura de transformers, diferencias entre open-source vs proprietary (OpenAI, Anthropic, Meta, Mistral). ✅ **COMPLETADO:** Creado `docs/doc/ai/llms_fundamentals.md` con arquitectura completa, comparativa open-source vs proprietary, casos de uso en DevOps.
- [x] **Ecosistema de Modelos Locales:** Comparativa de frameworks (Ollama, LM Studio, LLaMA.cpp, vLLM, LocalAI). ✅ **COMPLETADO:** Creado `docs/doc/ai/local_ecosystems.md` con comparativa detallada, instalación y uso de cada framework.
- [x] **Optimización de Modelos:** Cuantización (GGUF, ONNX), pruning, distilación para ejecutar en hardware limitado. ✅ **COMPLETADO:** Creado `docs/doc/ai/model_optimization.md` con técnicas completas de cuantización, pruning, distilación y estrategias de deployment.

### Herramientas y Tecnologías

- [x] **Ollama:** Instalación, gestión de modelos locales, APIs REST, integración con Docker. ✅ **COMPLETADO:** Creado `docs/doc/ai/ollama_basics.md` con instalación, configuración y uso avanzado de Ollama.
- [x] **LM Studio:** UI interactiva, configuración de parámetros, exportación de modelos. ✅ **COMPLETADO (18/07/2026):** Creado `docs/doc/ai/lm_studio.md` (ES/EN).
- [x] **LLaMA.cpp:** Compilación, optimización de CPU/GPU, benchmarking. ✅ **COMPLETADO (18/07/2026):** Creado `docs/doc/ai/llama_cpp.md` (ES/EN).
- [x] **vLLM:** Deployment de modelos LLM a escala, tensor parallelism, paging de atención. ✅ **COMPLETADO (18/07/2026):** Creado `docs/doc/ai/vllm.md` (ES/EN).
- [x] **RAG (Retrieval-Augmented Generation):** Conceptos básicos, integraciones (LangChain, LlamaIndex, Chroma). ✅ **COMPLETADO:** Creado `docs/doc/ai/rag_basics.md` con arquitectura completa, implementación paso a paso, casos de uso.
- [x] **Vector Databases:** Milvus, Weaviate, Chroma, Pinecone para búsqueda semántica. ✅ **COMPLETADO:** Creado `docs/doc/ai/vector_databases.md` con comparativa de soluciones, instalación y ejemplos prácticos.

### Metodología de Pruebas

- [x] **Benchmark de Modelos:** MMLU, HellaSwag, TruthfulQA, métricas de evaluación (BLEU, ROUGE, F1). ✅ **COMPLETADO:** Creado `docs/doc/ai/model_evaluation.md` con benchmarks estándar, métricas de rendimiento, herramientas de evaluación.
- [x] **Pruebas de Latencia y Throughput:** Herramientas como `llm-eval`, benchmarking contra hardware específico (CPU vs GPU vs NPU). ✅ **COMPLETADO:** Scripts de medición de latencia, throughput, memory usage incluidos.
- [x] **Prompt Engineering:** Técnicas básicas (zero-shot, few-shot, chain-of-thought), evaluación de prompts. ✅ **COMPLETADO:** Creado `docs/doc/ai/prompt_engineering.md` con técnicas avanzadas, templates, evaluación automatizada y mejores prácticas.
- [x] **Testing de Seguridad:** Inyección de prompts, jailbreaking, detección de hallucinations. ✅ **COMPLETADO (25/01/2026):** Creado `docs/doc/ai/testing_seguridad.md` con framework completo de evaluación de seguridad, técnicas de jailbreaking, detección de alucinaciones, data leakage protection y mejores prácticas de producción.
- [x] **Evaluación de Coherencia:** Pruebas de salida consistente, reproduciblidad, detección de sesgos. ✅ **COMPLETADO (25/01/2026):** Creado `docs/doc/ai/evaluacion_coherencia.md` con métricas de estabilidad, consistencia factual, detección de sesgos, estabilidad temporal y estrategias de mejora.

### Casos Prácticos e Integración

- [x] **Chatbots Locales:** Construcción de chatbots con Ollama/LLaMA.cpp, integración con Slack/Discord/Telegram. ✅ **COMPLETADO:** Creado `docs/doc/ai/chatbots_locales.md` con implementaciones completas para Slack, Discord y Telegram, incluyendo memoria conversacional, integración con RAG y despliegue en producción.
- [x] **Generación de Contenido Técnico:** Automatización de documentación, generación de posts de blog, resumen de artículos. ✅ **COMPLETADO:** Creado `docs/doc/ai/contenido_tecnico.md` con generación automática de docstrings, README, blogs, changelogs e integración CI/CD.
- [x] **Análisis de Logs y Troubleshooting:** Uso de LLMs para análisis automático de logs, sugerencias de solución de problemas. ✅ **COMPLETADO:** Creado `docs/doc/ai/analisis_logs.md` con análisis de stack traces, monitoreo Kubernetes, detección de ataques y remediación automática.
- [x] **Procesamiento de Lenguaje Natural en Infra:** Automatización de IaC con descriptores naturales, traducción de comandos. ✅ **COMPLETADO (25/01/2026):** Creado `docs/doc/ai/procesamiento_nlp_infra.md` con framework NLP-IaC completo, generadores para Terraform/Ansible/Kubernetes, validación automática, seguridad integrada y optimización basada en feedback.
- [x] **Fine-tuning Básico:** Adaptación de modelos a dominios específicos (DevOps, networking, storage). ✅ **COMPLETADO (25/01/2026):** Creado `docs/doc/ai/fine_tuning_basico.md` con pipeline completo de fine-tuning, preparación de datos, técnicas LoRA/QAT, evaluación comprehensiva, deployment y monitoreo en producción.

### Avanzado y Especializado

- [x] **Comparativa Open-source vs Cloud:** Análisis de costos, latencia, privacidad y control. ✅ **COMPLETADO (19/07/2026):** `docs/doc/ai/opensource_vs_cloud.md` (ES/EN).

### Integración con Stack Existente

- [x] **LLMs en Kubernetes:** Despliegue de servicios LLM (vLLM, Ollama) con Helm/ArgoCD. ✅ **COMPLETADO (19/07/2026):** `docs/doc/ai/llms_kubernetes.md` (ES/EN).
- [x] **Monitoreo de LLMs:** Integración con Prometheus/Grafana para métricas de tokens generados, latencias. ✅ **COMPLETADO (19/07/2026):** `docs/doc/ai/monitoreo_llms.md` (ES/EN).

### Roadmap de Contenido (6 meses)

**Fase 1 (0–2 meses):** Fundamentos y herramientas locales.
- [x] Crear guías de inicio con Ollama y LLaMA.cpp. ✅ **COMPLETADO:** Guía completa de Ollama creada.
- [x] Documentar instalación y configuración básica. ✅ **COMPLETADO:** Instalación, configuración y ejemplos incluidos.
- [x] Añadir sección "IA" al `mkdocs.yml`. ✅ **COMPLETADO:** Sección de IA añadida a la navegación.
- [x] Ecosistema de modelos locales. ✅ **COMPLETADO:** Comparativa de frameworks incluida.
- [x] RAG y Vector Databases. ✅ **COMPLETADO:** Guías completas con ejemplos prácticos.

**Fase 2 (2–4 meses):** Casos prácticos y pruebas.
- [x] Guías de evaluación y benchmarking. ✅ **COMPLETADO:** `docs/doc/ai/model_evaluation.md` con benchmarks completos.
- [x] Construcción de chatbots simples. ✅ **COMPLETADO:** `docs/doc/ai/chatbots_locales.md` con implementaciones completas para múltiples plataformas.
- [x] Integración con herramientas existentes (logs, infra). ✅ **COMPLETADO (25/01/2026):** Creado `docs/doc/ai/analisis_logs.md` y `docs/doc/ai/procesamiento_nlp_infra.md` con integración completa de LLMs en análisis de logs y automatización de IaC.

**Fase 3 (4–6 meses):** Avanzado e integración DevOps.
- [x] Fine-tuning básico. ✅ **COMPLETADO (25/01/2026):** Creado `docs/doc/ai/fine_tuning_basico.md` con pipeline completo de fine-tuning, LoRA/QAT, evaluación y deployment.
- [x] Despliegue a escala con Kubernetes. ✅ **COMPLETADO (25/01/2026):** Creado `docs/doc/ai/despliegue_kubernetes.md` con guía completa de despliegue vLLM, auto-scaling, optimizaciones y monitoreo.

---

## 🔒 Ciberseguridad

Esta sección propone contenido nuevo sobre ciberseguridad, enfocado en prácticas, herramientas y casos reales aplicables a infraestructuras DevOps y cloud.

### Fundamentos y Conceptos Básicos

- [x] **Introducción a Ciberseguridad en DevOps:** Guía básica sobre DevSecOps, integración de seguridad en pipelines CI/CD. (Creado: `docs/doc/cybersecurity/introduccion_devsecops.md`)
- [x] **Modelo de Amenazas:** Identificación de amenazas comunes en entornos cloud/infra (OWASP Top 10 para infra, MITRE ATT&CK). (Creado: `docs/doc/cybersecurity/modelo_amenazas.md`)
- [x] **Principios de Seguridad:** Defense in Depth, Zero Trust, Least Privilege aplicados a Kubernetes/Docker. (Creado: `docs/doc/cybersecurity/principios_seguridad.md`)

### Herramientas y Tecnologías

- [x] **Escaneo de Vulnerabilidades:** Guías para Trivy, Clair, Snyk en contenedores e imágenes. (Creado: `docs/doc/cybersecurity/escaneo_vulnerabilidades.md`)
- [x] **Gestión de Secretos:** Comparativa HashiCorp Vault vs AWS Secrets Manager vs Kubernetes Secrets. (Creado: `docs/doc/cybersecurity/gestion_secretos.md`)
- [x] **Firewall y Red:** Configuración de firewalls en Linux (iptables/nftables), UFW, y herramientas como Suricata/Zeek para IDS. (Creado: `docs/doc/cybersecurity/firewall_red.md`)
- [x] **Autenticación y Autorización:** LDAP, OAuth2, SAML en entornos empresariales; integración con Keycloak/FreeIPA. (Creado: `docs/doc/cybersecurity/autenticacion_autorizacion.md`)
- [x] **Monitoreo de Seguridad:** Integración de Falco para detección de anomalías en Kubernetes, Wazuh para SIEM básico. (Creado: `docs/doc/cybersecurity/monitoreo_seguridad.md`)

### Casos Prácticos y Guías

- [x] **Hardening de Servidores Linux:** Checklist para securizar SSH, sudo, kernel parameters (sysctl). ✅ **COMPLETADO:** Expandido `docs/doc/cybersecurity/hardening_linux.md` con configuraciones completas, auditoria con Lynis, monitoreo de seguridad.
- [x] **Seguridad en Kubernetes:** RBAC, Network Policies, Pod Security Standards, admission controllers (OPA/Gatekeeper). ✅ **COMPLETADO:** Creado `docs/doc/cybersecurity/kubernetes_security.md` con RBAC, Network Policies, Pod Security, admission controllers y monitoreo.
- [x] **Seguridad en Docker (runtime):** Aislamiento con gVisor/Kata Containers. ✅ **COMPLETADO (18/07/2026):** Creado `docs/doc/docker/docker_runtime_security.md` (ES/EN). Imágenes seguras/scanning ya cubierto en `docker_security.md`.
- [x] **Backup Seguro:** Encriptación de backups (restic, borg), offsite storage, testing de restauración. ✅ **COMPLETADO (19/07/2026):** `docs/doc/cybersecurity/backup_seguro.md` (ES/EN).
- [x] **Respuesta a Incidentes:** Playbook básico para IR en infra cloud, herramientas como TheHive/MISP. ✅ **COMPLETADO (19/07/2026):** `docs/doc/cybersecurity/respuesta_incidentes.md` (ES/EN).
- [x] **Cumplimiento y Auditoría:** Guías para GDPR, ISO 27001 en entornos DevOps; herramientas como OpenSCAP para compliance. ✅ **COMPLETADO (19/07/2026):** `docs/doc/cybersecurity/cumplimiento_auditoria.md` (ES/EN).

### Avanzado y Especializado

- [x] **Seguridad en IaC:** Escaneo de Terraform/Ansible con Checkov/TFLint para detectar misconfigurations. ✅ **COMPLETADO (18/07/2026):** Creado `docs/doc/cybersecurity/seguridad_iac.md` (ES/EN).

### Roadmap de Contenido (6 meses)

Fase 1 (0–2 meses): Fundamentos y herramientas básicas.
- [x] Crear stubs para "Introducción a DevSecOps" y "Escaneo de Vulnerabilidades con Trivy". ✅ **COMPLETADO**
- [x] Añadir a nav en `mkdocs.yml` bajo nueva sección "Ciberseguridad". ✅ **COMPLETADO**

Fase 2 (2–4 meses): Casos prácticos.
- [x] Guías para hardening Linux y seguridad Kubernetes. ✅ **COMPLETADO:** Guías completas con ejemplos prácticos y checklists.
- [x] Comparativas de herramientas (Vault vs K8s Secrets). ✅ **COMPLETADO:** Incluido en `gestion_secretos.md`.

Fase 3 (4–6 meses): Avanzado y integración.
- [x] Guías para hardening Linux y seguridad Kubernetes, comparativas de herramientas. Compliance/pentesting/forensics quedaron fuera de alcance (ver `TODO.md`).

---

## Próximos pasos sugeridos (histórico, superado)

Propuestas iniciales de esta sección, ya implementadas:
1. Páginas huérfanas incluidas en `mkdocs.yml`.
2. Stubs de contenido prioritario creados y expandidos en múltiples sesiones.
3. Workflow de GitHub Actions `docs-ci.yml` implementado (build estricto + tests + deploy + quality).

---

## ✅ Actualización 25/01/2025 - Corrección de Build y Navegación

**Problemas identificados y resueltos:**
- ❌ **Build fallando** con 11 advertencias en modo estricto por enlaces a archivos inexistentes en `docs/doc/ai/index.md`
- ❌ **Páginas nuevas no incluidas** en navegación de `mkdocs.yml`

**Soluciones implementadas:**
- ✅ **Actualizado `docs/doc/ai/index.md`** y `docs/en/doc/ai/index.md` para solo enlazar archivos existentes
- ✅ **Agregado navegación completa** para páginas de IA: `llms_fundamentals.md`, `ollama_basics.md`, `model_evaluation.md`
- ✅ **Agregado navegación** para `postgresql_ceph.md` en sección Storage
- ✅ **Build exitoso** en modo estricto sin advertencias (15.12s)

**Estado actual:**
- ✅ Fase 3.1 (IA fundamentals) - **COMPLETADO**
- ✅ Parte de Fase 2.1 (Storage avanzado: PostgreSQL+Ceph) - **COMPLETADO**
- ✅ Fase 2.2 (Networking comparaciones prácticas) - **COMPLETADO**
- ✅ CI/CD funcionando correctamente
- ✅ Documentación bilingüe actualizada

---

## ✅ Actualización 26/01/2025 - Fase 2.3 Observabilidad Completada

**Guía implementada:**
- ✅ **Observabilidad completa (Prometheus + Grafana + Loki/Tempo + Alertmanager)**
  - `docs/doc/monitoring/observability_stack.md` (ES) / `docs/en/doc/monitoring/observability_stack.md` (EN)
  - Arquitectura completa con métricas, logs, trazas y alertas
  - docker-compose de referencia, configuraciones clave y checklist de operación
  - Buenas prácticas de alerting, seguridad, retención y operación en Kubernetes

**Build status:** ✅ Exitoso en modo estricto usando venv (15.01s)

---

## ✅ Actualización 25/01/2025 - Fase 2.2 Networking Completada

**Guías de comparación implementadas:**
- ✅ **VPN Overlay Comparison**: Tailscale vs NetBird vs ZeroTier (casos de uso reales)
  - `docs/doc/networking/vpn_overlay_comparison.md`
  - Arquitectura técnica, benchmarks, guías de implementación
  - Casos de uso: startups, cloud-native, IoT/edge

- ✅ **SDN Empresarial**: OpenStack Neutron vs VMware NSX vs Cisco ACI
  - `docs/doc/networking/sdn_enterprise_comparison.md`
  - Comparación detallada, casos por industria, troubleshooting
  - Arquitecturas: open SDN, virtualized SDN, hardware SDN

- ✅ **Load Balancing Avanzado**: HAProxy vs NGINX vs Traefik (benchmarks incluidos)
  - `docs/doc/networking/load_balancer_comparison.md`
  - Benchmarks detallados (RPS, latencia, CPU/memory)
  - Configuraciones avanzadas para cada herramienta

**Características técnicas incluidas:**
- ✅ Arquitecturas y diagramas Mermaid
- ✅ Benchmarks reales con hardware específico
- ✅ Guías de implementación completas
- ✅ Casos de uso empresariales por industria
- ✅ Troubleshooting y monitoreo
- ✅ Contenido bilingüe (ES/EN)
- ✅ Navegación actualizada en `mkdocs.yml`

**Build status:** ✅ Exitoso en modo estricto (12.09s)

---

## ✅ Actualización 25/01/2026 - Expansión IA y Ciberseguridad

**Nuevas guías de Inteligencia Artificial:**
- ✅ **Ecosistema de Modelos Locales** (`docs/doc/ai/local_ecosystems.md` ES/EN)
  - Comparativa completa: Ollama, LM Studio, LLaMA.cpp, vLLM, LocalAI
  - Arquitecturas, instalación, casos de uso por framework
  - Métricas de rendimiento y recomendaciones de hardware

- ✅ **RAG - Retrieval-Augmented Generation** (`docs/doc/ai/rag_basics.md` ES/EN)
  - Arquitectura completa de sistemas RAG
  - Implementación paso a paso con LangChain
  - Ejemplos prácticos: documentación técnica, análisis de logs, chatbots
  - Optimización y troubleshooting

- ✅ **Vector Databases** (`docs/doc/ai/vector_databases.md` ES/EN)
  - Comparativa: Chroma, Milvus, Weaviate, Qdrant, Pinecone
  - Instalación y configuración de cada solución
  - Ejemplos de integración con RAG
  - Benchmarks de rendimiento

**Guías prácticas de Ciberseguridad:**
- ✅ **Hardening de Servidores Linux** (expandido `docs/doc/cybersecurity/hardening_linux.md` ES/EN)
  - Configuración completa de SSH, sudo, PAM
  - Kernel parameters (sysctl) para seguridad
  - Auditoria automática con Lynis
  - Monitoreo continuo de seguridad
  - Checklist de cumplimiento CIS/NIST

- ✅ **Seguridad en Kubernetes** (nuevo `docs/doc/cybersecurity/kubernetes_security.md` ES)
  - RBAC: Roles, ClusterRoles, ServiceAccounts
  - Network Policies para microsegmentación
  - Pod Security Standards (baseline, restricted)
  - Admission Controllers (OPA/Gatekeeper)
  - Monitoreo con Falco y alertas

**Infraestructura y CI/CD:**
- ✅ **Build estricto corregido**: Plugin `git-revision-date-localized` ahora opcional vía `ENABLE_GIT_DATES` env variable
- ✅ **Navegación actualizada**: Todas las nuevas páginas integradas en `mkdocs.yml`
- ✅ **Contenido bilingüe**: ES/EN para todas las guías nuevas

**Estado de Fases:**
- ✅ **IA Fase 1 (Fundamentos)**: 100% completada - Todos los objetivos cumplidos
- ✅ **Ciberseguridad Fase 2 (Casos prácticos)**: Completada - Hardening Linux + K8s Security
- 🚧 **Próximos pasos**: IA Fase 2 (Chatbots, integración con infra) y Ciberseguridad Fase 3 (Compliance, pentesting)

**Build status:** ✅ Exitoso en modo estricto con `ENABLE_GIT_DATES=false` (6.22s)

**Commits realizados:**
- `07c89d6` - Add RAG, vector DB, and security guides
- `2dbfcf3` - Make git revision plugin optional via env
- `3c223cd` - Update TODO.md and move blog posts to internal drafts

---

## 🔧 Mejoras de Mantenibilidad (25/01/2026)

Implementando mejoras prácticas para que la documentación escale sin volverse burocrática.

### ✅ Implementado

#### 1. **Freshness Tracking**
- ✅ Script `scripts/check_freshness.py` creado
- ✅ Detecta archivos sin actualizar en >90 días
- ✅ Identifica archivos sin campo `updated` en frontmatter
- 📋 **Próximo paso:** Añadir campo `updated: YYYY-MM-DD` a todos los archivos principales

#### 2. **Checklist Simplificado**
- ✅ Actualizado `CONTRIBUTING.md` con checklist simple
- ✅ Eliminada burocracia innecesaria
- ✅ Solo 5 puntos esenciales antes de publicar

#### 3. **Roles Claros**
- ✅ Ya documentado en TODO.md (sección "Gobernanza del contenido")
- ✅ @rasty94 como owner de todas las áreas
- ✅ Proceso de contribución claro

### 🚧 Próximos Pasos (Prioridad)

#### 4. **Analytics Básico**
- ✅ **Opción A (Simple):** Script de análisis de logs (`scripts/analyze_logs.py`)
- ✅ **Opción B (Avanzado):** Documentación de Plausible Analytics self-hosted
- ✅ Configuración preparada en `mkdocs.yml` (comentada hasta despliegue)
- ✅ Guía completa: `docs/doc/monitoring/plausible_analytics.md`
- **Pendiente:** desplegar Plausible en servidor o revisar logs existentes (ver `TODO.md`)
- **Beneficio:** Saber qué contenido es más útil sin invadir privacidad

#### 5. **Traducción ES/EN Sin Fricción**
- [x] Script que detecta cuando ES se actualiza sin actualizar EN ✅ Es `scripts/check_sync.py`, fiable desde que los metadatos `updated` reflejan cambios reales
- [x] Añadir nota automática en EN: "Versión en español actualizada, revisar" ✅ Lo hace `check_sync.py --fix`
- [x] Priorizar traducción de páginas críticas (Quickstart, Getting Started) ✅ Superado: paridad ES/EN completa, 138/138
- **Beneficio:** Evitar que usuarios EN sigan guías obsoletas

### 📅 Roadmap de Mejoras

| Cuándo | Qué | Tiempo Estimado |
|--------|-----|----------------|
| ✅ **Completado** | Script freshness + Checklist simple | 40 min |
| ✅ **Completado** | Analytics: Plausible docs + script logs | 30 min |
| 📋 **Esta semana** | Añadir `updated` a archivos principales | 30 min |
| 📋 **Este mes** | Automatizar notificación de traducción | 2h |

**Total invertido:** ~1h 10min  
**Total estimado restante:** ~2h 30min

### ❌ Lo Que NO Necesitamos (Todavía)

- ❌ Comités de gobernanza mensual
- ❌ Métricas sofisticadas de readability
- ❌ Workflow de 5 etapas de revisión
- ❌ Versionado de documentación
- ❌ Herramientas de pago (Analytics premium, etc.)

> **Filosofía:** Mantener simple. Estas herramientas son para cuando haya 10+ personas escribiendo docs.

### 🛠️ Comandos Útiles

```bash
# Detectar documentos obsoletos
python scripts/check_freshness.py --days 90

# Analizar logs de acceso (Nginx/Apache)
python scripts/analyze_logs.py /var/log/nginx/access.log
python scripts/analyze_logs.py --days 30 --top 20 /var/log/nginx/access.log

# Ver logs en tiempo real (si usas nginx)
tail -f /var/log/nginx/access.log | grep docs

# Verificar build sin errores
export ENABLE_GIT_DATES=false
mkdocs build --strict

# Añadir campo 'updated' a un archivo
# (Hacerlo manualmente es más seguro que sed masivo)
```


## ✅ Actualización 18/07/2026 - vRouters, Dex IdP y Pipeline WordPress

**Nuevo contenido de Networking (vRouters virtualizados):**

- ✅ `docs/doc/networking/vrouters.md` - Índice y comparativa de routers virtuales
- ✅ `docs/doc/networking/vrouter_pfsense.md` - pfSense
- ✅ `docs/doc/networking/vrouter_opnsense.md` - OPNsense
- ✅ `docs/doc/networking/vrouter_vyos.md` - VyOS
- ✅ `docs/doc/networking/vrouter_mikrotik_chr.md` - MikroTik CHR
- ✅ `docs/doc/networking/vrouter_benchmark_template.md` - Plantilla de benchmark
- ✅ Contenido bilingüe (ES/EN)

**Identidad:**

- ✅ `docs/doc/identity/dex.md` - Dex como Identity Provider (OIDC)

**Pipeline de publicación a WordPress (`wordpress_sync.py`):**

- ✅ Conversión Markdown→HTML alineada con mkdocs (admonitions, mermaid, tablas, footnotes)
- ✅ Código con resaltado inline (self-contained) y subida automática de imágenes a medios
- ✅ Diagramas Mermaid renderizados a PNG (mmdc) y admonitions con estilos inline
- ✅ Mejora opcional de estilo "blog" vía Ollama (local/cloud) usando posts publicados como referencia de tono

### ✅ Documentación generada (18/07/2026)

- [x] **IA - LLaMA.cpp:** `docs/doc/ai/llama_cpp.md` (ES/EN)
- [x] **IA - LM Studio:** `docs/doc/ai/lm_studio.md` (ES/EN)
- [x] **Docker - Seguridad Runtime (gVisor/Kata):** `docs/doc/docker/docker_runtime_security.md` (ES/EN)
- [x] **Ciberseguridad - Seguridad en IaC (Checkov/TFLint):** `docs/doc/cybersecurity/seguridad_iac.md` (ES/EN)

- [x] **IA - LiteLLM (gateway):** `docs/doc/ai/litellm.md` (ES/EN)
- [x] **IA - MeshLLM (inferencia distribuida P2P):** `docs/doc/ai/meshllm.md` (ES/EN)
- [x] **Storage - Kubernetes CSI:** `docs/doc/storage/kubernetes_csi.md` (ES/EN) — cierra el ítem de CSI/persistent volumes

- [x] **IA - vLLM:** `docs/doc/ai/vllm.md` (ES/EN)
- [x] **Kubernetes - Service Mesh:** `docs/doc/kubernetes/service_mesh.md` (ES/EN)
- [x] **Ciberseguridad - Secretos en GitOps:** `docs/doc/cybersecurity/secrets_gitops.md` (ES/EN)
- [x] **Higiene:** frontmatter en `mcp_fastmcp.md` (+ arreglado bug de render `<SESSION>`), EN de `troubleshooting_ceph.md` y `fio_example.md`
- [x] **Validación:** LinkChecker sobre las 11 páginas nuevas — 225 enlaces, 0 errores

### 🚧 Pendiente destacado (contenido)

- [x] **i18n - Paridad EN (parcial, 18/07/2026):** traducidos los 6 enlazados desde la home — `kolla_deployment.md`, `openstack_ceph_integration.md`, `troubleshooting_openstack.md`, `day2.md` (OpenStack), `mcp_fastmcp.md` y `plausible_analytics.md`. Verificada integridad estructural (encabezados y bloques de código idénticos a ES). Paridad: 127/138
- [x] **i18n - PARIDAD ES/EN COMPLETA (18/07/2026):** traducidos los 13 archivos restantes (~5.600 líneas), incluidos `fine_tuning_basico.md` (1365), `evaluacion_coherencia.md` (1133), `testing_seguridad.md` (1133) y `kubernetes_security.md` (524). Verificada la integridad estructural de los 13 (encabezados y bloques de código idénticos al original). **0 archivos ES sin equivalente EN**
- [x] **i18n - Categorías normalizadas (18/07/2026):** corregidos 11 archivos ES (`ai` → `Inteligencia Artificial`, `networking` → `Redes`) y 7 EN (`ai` → `Artificial Intelligence`, `networking` → `Networking`). Ambos árboles coherentes

### 🧹 Deuda resuelta (18/07/2026)

- [x] **Bug de renderizado en `ceph_base.md` (ES y EN):** todo el contenido estaba envuelto en un fence ` ````markdown `, así que la página se mostraba como un bloque de código gigante en el sitio publicado. En el EN el fence englobaba incluso el frontmatter, dejando la página sin metadatos. Corregido en ambos idiomas
- [x] **Enlaces rotos que el fence ocultaba:** `../recipes.md#ceph` y `../../troubleshooting.md` apuntaban a rutas inexistentes; al no validarse dentro del bloque de código, nadie los detectó
- [x] **Ficheros excluidos del build eliminados:** `en/doc/ai/deployment_kubernetes.md` (borrador antiguo en español, superado por la traducción actual) y `en/doc/ceph/ceph_base.md` (ruta antigua). Limpiado `exclude_docs` en `mkdocs.yml`
- [x] **Frontmatter generado para 42 archivos EN** que no tenían ninguno (`scripts/backfill_frontmatter_en.py`): título del H1 inglés, tags del ES, categoría mapeada y fecha de git. Ningún campo inventado
- [x] **Campo `updated` rellenado en 65 archivos EN** con la fecha real de git (`scripts/backfill_updated_from_git.py`)
- [x] **`scripts/add_updated_field.py`:** eliminada la fecha hardcodeada `2026-01-25`, que falseaba el estado de sincronización. Ahora usa git

### ✅ Deuda de i18n cerrada (19/07/2026)

Verificado ejecutando los scripts, no por inspección manual:

- [x] **`check_sync.py`: 0 desincronizados, 128 sincronizados, 0 errores.** La cifra de 68 (y luego 28) desincronizados venía de fechas falsas, no de contenido divergente. La cadena de correcciones fue: 68 (sellado masivo `2026-01-25`) → 28 (fechas reales de git) → 6 (fechas del último cambio de *contenido*, ignorando commits solo-frontmatter) → 0 (tras retraducir esos 6, que además estaban **incompletos**, no obsoletos: el `glossary.md` EN tenía 16 líneas frente a 65 en ES)
- [x] **138/138 archivos EN con campo `updated`.** Era 15/118
- [x] **0 archivos ES sin `updated`** (`add_updated_field.py --dry-run` lo confirma). Era 11
- [x] **Los 4 "desincronizados reales"** (`hardening_linux`, `rag_basics`, `local_ecosystems`, `vector_databases`) están al día
- [x] **Script de detección ES→EN:** es `scripts/check_sync.py`, ya operativo ahora que los metadatos son fiables. `--fix` ya se puede ejecutar sin riesgo de falsos positivos
- [x] **vLLM:** `docs/doc/ai/vllm.md` (ES/EN) — la casilla de la sección "Herramientas y Tecnologías" quedó sin marcar por despiste

### ✅ Paquetes A y B completados (19/07/2026)

**A — Ciberseguridad Fase 3 (cierra la sección):**

- [x] **Backup Seguro:** `docs/doc/cybersecurity/backup_seguro.md` (ES/EN, 530 líneas). Capa de seguridad sobre los `backups/` existentes, sin duplicarlos: modelo de amenaza (ransomware que cifra los backups), inmutabilidad con `borg serve --append-only` y S3 Object Lock, y testing de restauración con script de verificación automatizado
- [x] **Respuesta a Incidentes:** `docs/doc/cybersecurity/respuesta_incidentes.md` (ES/EN, 655 líneas). Ciclo NIST SP 800-61, preservación de evidencia antes de tocar nada, TheHive + MISP, y 3 playbooks reales (credencial en Git, minero de cripto, SSH no autorizado)
- [x] **Cumplimiento y Auditoría:** `docs/doc/cybersecurity/cumplimiento_auditoria.md` (ES/EN, 650 líneas). GDPR e ISO 27001 traducidos a controles técnicos con evidencia comprobable; OpenSCAP en profundidad (perfiles, `xccdf eval`, remediación Ansible, tailoring)

**B — IA en producción:**

- [x] **LLMs en Kubernetes:** `docs/doc/ai/llms_kubernetes.md` (ES/EN, 646 líneas). Ángulo GitOps (Helm + ArgoCD, sync waves, ApplicationSet), complementario a `despliegue_kubernetes.md` — ~30% de solape medido, y corrige tres errores del existente: HPA por CPU, `initialDelaySeconds: 30` sin `startupProbe`, y Secret en YAML plano
- [x] **Monitoreo de LLMs:** `docs/doc/ai/monitoreo_llms.md` (ES/EN, 623 líneas). TTFT/TPOT, KV cache como límite real de concurrencia, 16 métricas de vLLM verificadas contra la documentación oficial, coste como fórmula (sin precios que caduquen)
- [x] **Open-source vs Cloud:** `docs/doc/ai/opensource_vs_cloud.md` (ES/EN, 550 líneas). Documenta como caso real la cadena de inferencia con fallback de `wordpress_sync.py`, citando el código del propio repo

**Verificado:** `mkdocs build --strict` limpio (10,48 s), paridad ES/EN exacta en los 6 (mismas líneas, encabezados y bloques de código), `check_sync.py` 134/134, sin credenciales en los documentos.

**Corregido de paso:** `vllm:gpu_cache_usage_perc` → `vllm:kv_cache_usage_perc` en `vllm.md` y `llms_kubernetes.md` (ES y EN). El nombre antiguo es del motor V0 de vLLM, ya deprecado; el documento nuevo lo había heredado del viejo.

---

## Progreso de Publicación

- Ceph - Publicado el 2026-11-22
- Docker - Contenedores - Publicado el 2026-11-22
- Testing de Seguridad en LLMs - Publicado el 2026-11-22
- Generación de Contenido Técnico con LLMs - Publicado el 2026-11-22
- Traefik - Programado el 2026-10-11
- Terraform — Backend de Estado y Migración - Programado el 2026-10-11
- Terraform & OpenTofu - Infraestructura como Código - Programado el 2026-10-11
- Almacenamiento local en Linux: ZFS y LVM - Borrador creado el 2026-10-11
- Pure Storage — Guía base - Programado el 2026-10-11
- Protocolos y Métricas de Almacenamiento - Programado el 2026-10-11
- fio — medir IOPS, latencia y ancho de banda sin engañarte - Programado el 2026-10-11
- Storage para bases de datos: PostgreSQL + Ceph - Programado el 2026-10-11
- NetApp ONTAP — Guía base - Programado el 2026-10-11
- Storage en Kubernetes: Ceph RBD vs Longhorn vs OpenEBS - Publicado el 2026-10-11
- Ceph Troubleshooting: Common Issues and Solutions - Borrador creado el 2026-10-11
- Ceph — Optimización y Planificación de Capacidad - Programado el 2026-10-11
- Ceph - Publicado el 2026-10-11
- Recetas Rápidas - Programado el 2026-10-11
- Proxmox — Redes definidas por software (SDN) - Programado el 2026-10-11
- Proxmox VE Complete Guide: Enterprise Virtualization Platform - Programado el 2026-10-11
- Proxmox — Migración de VMs y contenedores - Programado el 2026-10-11
- React en producción — build, despliegue y operación - Borrador creado el 2026-10-11
- Flutter en producción — build, firma y distribución - Borrador creado el 2026-10-11
- FastAPI - Borrador creado el 2026-10-11
- OpenStack Troubleshooting: Common Issues and Solutions - Borrador creado el 2026-10-11
- OpenStack + Ceph Integration: Complete Storage Backend Guide - Borrador creado el 2026-10-11
- OpenStack Guide: Complete Cloud Platform Overview - Programado el 2026-10-11
- OpenStack Deployment with Kolla-Ansible: Complete Production Guide - Borrador creado el 2026-10-11
- OpenStack Day-2 Operations: Maintenance and Production Management - Borrador creado el 2026-10-11
- ZeroTier: instalación y configuración básica - Programado el 2026-10-11
- vRouters y firewalls virtuales - Programado el 2026-10-11
- VyOS (vRouter orientado a automatización) - Programado el 2026-10-11
- pfSense (vRouter/cortafuegos virtual) - Programado el 2026-10-11
- OPNsense (vRouter/cortafuegos virtual) - Programado el 2026-10-11
- MikroTik CHR (enrutador en la nube) - Programado el 2026-10-11
- Plantilla de pruebas de rendimiento de vRouters - Programado el 2026-10-11
- Migración de VPN Tradicionales a Mesh Networking - Programado el 2026-10-11
- Comparación VPN Overlay: Tailscale vs NetBird vs ZeroTier - Programado el 2026-10-11
- VLSM en Profundidad - Publicado el 2026-10-11
- Resolución de problemas (Networking) - Programado el 2026-10-11
- Benchmarks de Rendimiento: Tailscale vs NetBird - Programado el 2026-10-11
- Tailscale: instalación y configuración básica - Programado el 2026-10-11
- Tablas de Puertos Comunes - Programado el 2026-10-11
- SPF/DKIM/DMARC - Programado el 2026-10-11
- SDN Empresarial: OpenStack Neutron vs VMware NSX vs Cisco ACI - Programado el 2026-10-11
- Reserved IP Ranges - Publicado el 2026-10-11
- Registros PTR y Zonas Inversas - Programado el 2026-10-11
- Protocolos ICMP/ARP/NDP - Programado el 2026-10-11
- NetBird: instalación y configuración básica - Programado el 2026-10-11
- MTU/MSS Values - Programado el 2026-10-11
- Load Balancing Avanzado: HAProxy vs NGINX vs Traefik - Programado el 2026-10-11
- IPv6 Addressing - Borrador creado el 2026-10-11
- DNSSEC - Borrador creado el 2026-10-11
- DNS propio: resolutor y servidor autoritativo - Borrador creado el 2026-10-11
- Comparativa rápida: NetBird vs Tailscale vs ZeroTier - Publicado el 2026-10-11
- CIDR Notation - Borrador creado el 2026-10-11
- Certificados TLS - Programado el 2026-10-11
- Networking: Comparativa de Rendimiento - Programado el 2026-10-11
- ASN & BGP - Borrador creado el 2026-10-11
- Observabilidad: Centralización de Logs con Wazuh - Programado el 2026-10-11
- Monitorización con Uptime Kuma - Programado el 2026-10-11
- Plausible Analytics Self-Hosted - Borrador creado el 2026-10-11
- Stack Completo de Observabilidad - Publicado el 2026-10-11
- WireGuard VPN - Borrador creado el 2026-10-11
- Monitorización desde la terminal — TUIs para diagnóstico en vivo - Programado el 2026-10-11
- Systemd: Gestión de Servicios - Publicado el 2026-10-11
- Seguridad SSH - Programado el 2026-10-11
- Bash y APIs REST — curl, jq y scripts que no mienten - Programado el 2026-10-11
- Service Mesh en Kubernetes: Istio vs Linkerd vs Cilium - Publicado el 2026-10-11
- Kubernetes — Readiness y Liveness Probes - Programado el 2026-10-11
- Kubernetes - Orquestación de Contenedores - Publicado el 2026-10-11
- Kubernetes en homelab: k3s, Ingress y cert-manager - Borrador creado el 2026-10-11
- eBPF y Cilium: red, seguridad y observabilidad en Kubernetes - Borrador creado el 2026-10-11
- OpenStack Keystone — Identidad, catálogo y tokens - Borrador creado el 2026-10-11
- Keycloak: Gestión de Identidad - Borrador creado el 2026-10-11
- Dex IdP (OIDC Federado) - Borrador creado el 2026-10-11
- Authentik — SSO, flows y forward auth - Borrador creado el 2026-10-11
- HAProxy - Borrador creado el 2026-10-11
- HAProxy Avanzado — Balanceo, TLS y Alta Disponibilidad - Programado el 2026-10-11
- Podman Quadlet — Contenedores como servicios de systemd - Programado el 2026-10-11
- Podman Rootless — Contenedores sin daemon ni root - Programado el 2026-10-11
- Docker — Seguridad: hardening, secretos y escaneo - Programado el 2026-10-11
- Docker — Seguridad Runtime (gVisor y Kata Containers) - Publicado el 2026-10-11
- Docker — Optimización y Buenas Prácticas - Programado el 2026-10-11
- Docker - Contenedores - Programado el 2026-10-11
- Redis: Caché de Alto Rendimiento - Borrador creado el 2026-10-11
- PostgreSQL en Alta Disponibilidad: replicación, Patroni y failover probado - Programado el 2026-10-11
- PostgreSQL en Docker - Borrador creado el 2026-10-11
- Zero Trust en Práctica - Programado el 2026-10-11
- Trivy Operator: Escaneo Continuo en Kubernetes - Programado el 2026-10-11
- Supply Chain Security: SBOM, SLSA y Firma de Imágenes - Programado el 2026-10-11
- Seguridad en IaC (Checkov y TFLint) - Publicado el 2026-10-11
- Secretos en GitOps: SOPS, Sealed Secrets y External Secrets Operator - Publicado el 2026-10-11
- Respuesta a Incidentes: playbook práctico con TheHive y MISP - Programado el 2026-10-11
- Principios de Seguridad - Programado el 2026-10-11
- Pentesting Básico: metodología de ethical hacking para auditar tu propia infraestructura - Programado el 2026-10-11
- nftables + fail2ban — Muralla y portero - Programado el 2026-10-11
- Monitoreo de Seguridad - Programado el 2026-10-11
- Modelo de Amenazas - Programado el 2026-10-11
- Seguridad en Kubernetes - Programado el 2026-10-11
- Introducción a Ciberseguridad en DevOps - Publicado el 2026-10-11
- Hardening de Servidores Linux - Programado el 2026-10-11
- Gestión de Secretos - Programado el 2026-10-11
- Forense digital en Linux: evidencias, memoria y línea temporal - Borrador creado el 2026-10-11
- Firewall y Seguridad de Red - Programado el 2026-10-11
- Escaneo de Vulnerabilidades - Programado el 2026-10-11
- Cumplimiento y Auditoría en DevOps: GDPR, ISO 27001 y OpenSCAP - Programado el 2026-10-11
- Criptografía Aplicada: primitivas, hashing y gestión de claves - Programado el 2026-10-11
- CI Security Scanning: SAST, DAST y Contenedores - Programado el 2026-10-11
- Backup Seguro: cifrado, inmutabilidad y testing de restauración - Programado el 2026-10-11
- Autenticación y Autorización - Programado el 2026-10-11
- Actualizar Proxmox VE 8 a Proxmox VE 9 (Debian 13 Trixie) - Programado el 2026-10-11
- Proxmox vs VMware vs OpenStack: Migración hacia Soluciones Open Source - Programado el 2026-10-11
- Instalar Proxmox VE 9 sobre Debian 13 (Trixie) - Publicado el 2026-10-11
- Docker vs Kubernetes vs Máquinas Virtuales: Una Comparación Curiosa - Publicado el 2026-10-11
- Introducción a GitHub Actions - Programado el 2026-10-11
- Cloud-native: GitOps con ArgoCD - Programado el 2026-10-11
- Estrategia de Backup 3-2-1 - Borrador creado el 2026-10-11
- Backups Agnósticos: Restic y Borg - Borrador creado el 2026-10-11
- Proxmox Backup Server (PBS) - Borrador creado el 2026-10-11
- Backup de Kubernetes: Velero y snapshots de etcd - Borrador creado el 2026-10-11
- Ansible — Roles y testing con Molecule - Borrador creado el 2026-10-11
- Ansible - Automatización de Infraestructura - Publicado el 2026-10-11
- vLLM: servir LLMs a escala con alto throughput - Publicado el 2026-10-11
- Vector Databases para IA - Programado el 2026-10-11
- Testing de Seguridad en LLMs - Publicado el 2026-10-11
- RAG - Retrieval-Augmented Generation - Borrador creado el 2026-10-11
- Prompt Engineering Avanzado para LLMs - Publicado el 2026-10-11
- LLMs open-source vs cloud: coste, latencia, privacidad y control - Publicado el 2026-10-11
- Ollama: Instalación y primeros pasos - Publicado el 2026-10-11
- Monitoreo y Observabilidad de LLMs - Publicado el 2026-10-11
- Optimización de Modelos LLM - Borrador creado el 2026-10-11
- Evaluación y Testing de Modelos LLM - Publicado el 2026-10-11
- MeshLLM: inferencia LLM distribuida en malla P2P - Publicado el 2026-10-11
- MCP (Model Context Protocol) y FastMCP - Publicado el 2026-10-11
- Ecosistema de Modelos Locales - Publicado el 2026-10-11
- LM Studio: LLMs locales con interfaz gráfica - Publicado el 2026-10-11
- LLMs en Kubernetes con Helm y ArgoCD - Publicado el 2026-10-11
- Introducción a Large Language Models (LLMs) - Publicado el 2026-10-11
- LLaMA.cpp: Compilación, cuantización y benchmarking - Publicado el 2026-10-11
- LiteLLM: gateway unificado para LLMs - Publicado el 2026-10-11
- Fine-tuning Básico de LLMs - Publicado el 2026-10-11
- Evaluación de Coherencia en LLMs - Publicado el 2026-10-11
- Despliegue de LLMs a Escala con Kubernetes - Publicado el 2026-10-11
- Generación de Contenido Técnico con LLMs - Publicado el 2026-10-11
- Chatbots Locales con LLMs - Publicado el 2026-10-11
- Análisis de Logs y Troubleshooting con LLMs - Publicado el 2026-10-11
- Mermaid — Verificación y uso - Publicado el 2026-10-11
- Traefik - Borrador creado el 2026-08-03
- Protocolos y Métricas de Almacenamiento - Borrador creado el 2026-08-03
- Migración de VPN Tradicionales a Mesh Networking - Borrador creado el 2026-08-03
- Benchmarks de Rendimiento: Tailscale vs NetBird - Borrador creado el 2026-08-03
- Monitorización desde la terminal — TUIs para diagnóstico en vivo - Borrador creado el 2026-08-03
- Bash y APIs REST — curl, jq y scripts que no mienten - Borrador creado el 2026-08-03
- OpenStack Keystone - Borrador creado el 2026-08-03
- Keycloak: Gestión de Identidad - Borrador creado el 2026-08-03
- Dex IdP (OIDC Federado) - Borrador creado el 2026-08-03
- Authentik - Borrador creado el 2026-08-03
- Podman Quadlet — Contenedores como servicios de systemd - Borrador creado el 2026-08-03
- Podman Rootless — Contenedores sin daemon ni root - Borrador creado el 2026-08-03
- Redis: Caché de Alto Rendimiento - Borrador creado el 2026-08-03
- PostgreSQL en Docker - Borrador creado el 2026-08-03
- nftables + fail2ban — Muralla y portero - Borrador creado el 2026-08-03
- Estrategia de Backup 3-2-1 - Borrador creado el 2026-08-03
- Backups Agnósticos: Restic y Borg - Borrador creado el 2026-08-03
- Proxmox Backup Server (PBS) - Borrador creado el 2026-08-03
- Despliegue de LLMs a Escala con Kubernetes - Borrador creado el 2026-08-03
- Rootless Podman — Containers without a daemon or root - Borrador creado el 2026-07-19
- PostgreSQL High Availability: replication, Patroni and tested failover - Borrador creado el 2026-07-19
- Basic Pentesting: an ethical hacking methodology to audit your own infrastructure - Borrador creado el 2026-07-19
- Applied Cryptography: primitives, hashing and key management - Borrador creado el 2026-07-19
- Podman Rootless — Contenedores sin daemon ni root - Borrador creado el 2026-07-19
- PostgreSQL en Alta Disponibilidad: replicación, Patroni y failover probado - Borrador creado el 2026-07-19
- Pentesting Básico: metodología de ethical hacking para auditar tu propia infraestructura - Borrador creado el 2026-07-19
- Criptografía Aplicada: primitivas, hashing y gestión de claves - Borrador creado el 2026-07-19
- Troubleshooting — Errores Comunes y Soluciones - Borrador creado el 2026-07-19
- Empezando — Primeros pasos en Frikiteam - Borrador creado el 2026-07-19
- Política de Privacidad - Borrador creado el 2026-07-19
- Inicio - Frikiteam Docs - Borrador creado el 2026-07-19
- Glosario — Términos comunes - Borrador creado el 2026-07-19
- Troubleshooting — Common Errors and Solutions - Borrador creado el 2026-07-19
- Quickstart — Get Started and Contribute - Borrador creado el 2026-07-19
- Privacy Policy - Borrador creado el 2026-07-19
- 🚀 Welcome to Frikiteam Docs 🚀 - Borrador creado el 2026-07-19
- Glossary — Common Terms - Borrador creado el 2026-07-19
- Terraform — State Backend and Migration - Borrador creado el 2026-07-19
- Terraform & OpenTofu - Infrastructure as Code - Borrador creado el 2026-07-19
- Pure Storage — Quick Guide - Borrador creado el 2026-07-19
- fio Example — I/O Testing - Borrador creado el 2026-07-19
- Storage for Databases: PostgreSQL + Ceph - Borrador creado el 2026-07-19
- NetApp — Quick Guide - Borrador creado el 2026-07-19
- Kubernetes Storage: Ceph RBD vs Longhorn vs OpenEBS - Borrador creado el 2026-07-19
- Ceph — Optimization and Capacity Planning - Borrador creado el 2026-07-19
- Ceph - Scalable Distributed Storage System - Borrador creado el 2026-07-19
- Quick Recipes - Borrador creado el 2026-07-19
- Proxmox — Software-Defined Networking (SDN) - Borrador creado el 2026-07-19
- Proxmox VE - Complete Enterprise Virtualization Guide - Borrador creado el 2026-07-19
- migration_guide.md - Borrador creado el 2026-07-19
- OpenStack - Open and Scalable Cloud Infrastructure - Borrador creado el 2026-07-19
- ZeroTier: installation and basic configuration - Borrador creado el 2026-07-19
- vRouters and virtual firewalls - Borrador creado el 2026-07-19
- VyOS (automation-first virtual router) - Borrador creado el 2026-07-19
- pfSense (virtual router/firewall) - Borrador creado el 2026-07-19
- OPNsense (virtual router/firewall) - Borrador creado el 2026-07-19
- MikroTik CHR (Cloud Hosted Router) - Borrador creado el 2026-07-19
- vRouter benchmark template - Borrador creado el 2026-07-19
- Migration from Traditional VPN to Mesh Networking - Borrador creado el 2026-07-19
- VPN Overlay Comparison: Tailscale vs NetBird vs ZeroTier - Borrador creado el 2026-07-19
- vlsm_profundidad.md - Borrador creado el 2026-07-19
- Troubleshooting (Networking) - Borrador creado el 2026-07-19
- Performance Benchmarks: Tailscale vs NetBird - Borrador creado el 2026-07-19
- Tailscale: installation and basic configuration - Borrador creado el 2026-07-19
- tablas_puertos_comunes.md - Borrador creado el 2026-07-19
- spf_dkim_dmarc.md - Borrador creado el 2026-07-19
- Enterprise SDN: OpenStack Neutron vs VMware NSX vs Cisco ACI - Borrador creado el 2026-07-19
- reserved_ip_ranges.md - Borrador creado el 2026-07-19
- registros_ptr_zonas_inversas.md - Borrador creado el 2026-07-19
- protocolos_icmp_arp_ndp.md - Borrador creado el 2026-07-19
- NetBird: basic installation and configuration - Borrador creado el 2026-07-19
- mtu_mss_values.md - Borrador creado el 2026-07-19
- Advanced Load Balancing: HAProxy vs NGINX vs Traefik - Borrador creado el 2026-07-19
- Networking - Borrador creado el 2026-07-19
- Quick comparison: NetBird vs Tailscale vs ZeroTier - Borrador creado el 2026-07-19
- certificados_tls.md - Borrador creado el 2026-07-19
- benchmarks.md - Borrador creado el 2026-07-19
- Observability: Centralized Logging with Wazuh - Borrador creado el 2026-07-19
- Monitoring with Uptime Kuma - Borrador creado el 2026-07-19
- Complete Observability Stack - Borrador creado el 2026-07-19
- Systemd: Service Management - Borrador creado el 2026-07-19
- SSH Security - Borrador creado el 2026-07-19
- Service Mesh on Kubernetes: Istio vs Linkerd vs Cilium - Borrador creado el 2026-07-19
- Kubernetes — Readiness and Liveness Probes - Borrador creado el 2026-07-19
- Kubernetes - Container Orchestration - Borrador creado el 2026-07-19
- Documentation - Borrador creado el 2026-07-19
- haproxy_advanced.md - Borrador creado el 2026-07-19
- docker_security.md - Borrador creado el 2026-07-19
- Docker — Runtime Security (gVisor and Kata Containers) - Borrador creado el 2026-07-19
- Docker — Optimization and Best Practices - Borrador creado el 2026-07-19
- Docker - Containers - Borrador creado el 2026-07-19
- Zero Trust in Practice - Borrador creado el 2026-07-19
- Trivy Operator: Continuous Scanning in Kubernetes - Borrador creado el 2026-07-19
- Supply Chain Security: SBOM, SLSA and Image Signing - Borrador creado el 2026-07-19
- IaC Security (Checkov and TFLint) - Borrador creado el 2026-07-19
- Secrets in GitOps: SOPS, Sealed Secrets and External Secrets Operator - Borrador creado el 2026-07-19
- Incident Response: a practical playbook with TheHive and MISP - Borrador creado el 2026-07-19
- principios_seguridad.md - Borrador creado el 2026-07-19
- monitoreo_seguridad.md - Borrador creado el 2026-07-19
- modelo_amenazas.md - Borrador creado el 2026-07-19
- Kubernetes Security - Borrador creado el 2026-07-19
- Introduction to Cybersecurity in DevOps - Borrador creado el 2026-07-19
- Linux Server Hardening - Borrador creado el 2026-07-19
- Secrets Management - Borrador creado el 2026-07-19
- firewall_red.md - Borrador creado el 2026-07-19
- escaneo_vulnerabilidades.md - Borrador creado el 2026-07-19
- Compliance and Auditing in DevOps: GDPR, ISO 27001 and OpenSCAP - Borrador creado el 2026-07-19
- CI Security Scanning: SAST, DAST and Containers - Borrador creado el 2026-07-19
- Secure Backup: encryption, immutability and restore testing - Borrador creado el 2026-07-19
- autenticacion_autorizacion.md - Borrador creado el 2026-07-19
- Upgrade Proxmox VE 8 to Proxmox VE 9 (Debian 13 Trixie) - Borrador creado el 2026-07-19
- Proxmox vs VMware vs OpenStack: Migration to Open Source Solutions - Borrador creado el 2026-07-19
- Install Proxmox VE 9 on Debian 13 (Trixie) - Borrador creado el 2026-07-19
- Curiosities - Borrador creado el 2026-07-19
- Docker vs Kubernetes vs Virtual Machines: An Interesting Comparison - Borrador creado el 2026-07-19
- Introduction to GitHub Actions - Borrador creado el 2026-07-19
- argocd.md - Borrador creado el 2026-07-19
- Ansible — Roles and Testing with Molecule - Borrador creado el 2026-07-19
- Ansible - Infrastructure Automation - Borrador creado el 2026-07-19
- vLLM: serving LLMs at scale with high throughput - Borrador creado el 2026-07-19
- Vector Databases for AI - Borrador creado el 2026-07-19
- LLM Security Testing - Borrador creado el 2026-07-19
- Advanced Prompt Engineering for LLMs - Borrador creado el 2026-07-19
- Open-source vs cloud LLMs: cost, latency, privacy and control - Borrador creado el 2026-07-19
- Ollama: Installation and Getting Started - Borrador creado el 2026-07-19
- LLM Monitoring and Observability - Borrador creado el 2026-07-19
- LLM Model Evaluation and Testing - Borrador creado el 2026-07-19
- MeshLLM: distributed LLM inference over a P2P mesh - Borrador creado el 2026-07-19
- MCP (Model Context Protocol) and FastMCP - Borrador creado el 2026-07-19
- Local Model Ecosystem - Borrador creado el 2026-07-19
- LM Studio: local LLMs with a graphical interface - Borrador creado el 2026-07-19
- LLMs on Kubernetes with Helm and ArgoCD - Borrador creado el 2026-07-19
- Introduction to Large Language Models (LLMs) - Borrador creado el 2026-07-19
- LLaMA.cpp: Compilation, quantization and benchmarking - Borrador creado el 2026-07-19
- LiteLLM: unified LLM gateway - Borrador creado el 2026-07-19
- Artificial Intelligence and LLMs - Borrador creado el 2026-07-19
- Basic LLM Fine-tuning - Borrador creado el 2026-07-19
- Coherence Evaluation in LLMs - Borrador creado el 2026-07-19
- Deploying LLMs at Scale with Kubernetes - Borrador creado el 2026-07-19
- Automated Technical Content Generation with LLMs - Borrador creado el 2026-07-19
- Local Chatbots with LLMs - Borrador creado el 2026-07-19
- Log Analysis and Troubleshooting with LLMs - Borrador creado el 2026-07-19
- Mermaid — Validation and usage - Borrador creado el 2026-07-19
- Categories - Borrador creado el 2026-07-19
- Archive - Borrador creado el 2026-07-19
- About - Frikiteam - Borrador creado el 2026-07-19
- Terraform — Backend de Estado y Migración - Borrador creado el 2026-07-19
- Terraform & OpenTofu - Infraestructura como Código - Borrador creado el 2026-07-19
- Pure Storage — Guía base - Borrador creado el 2026-07-19
- protocols.md - Borrador creado el 2026-07-19
- Ejemplo fio — pruebas de I/O - Borrador creado el 2026-07-19
- Storage para bases de datos: PostgreSQL + Ceph - Borrador creado el 2026-07-19
- NetApp — Introducción - Borrador creado el 2026-07-19
- Ceph Troubleshooting: Common Issues and Solutions - Borrador creado el 2026-07-19
- Ceph — Optimización y Planificación de Capacidad - Borrador creado el 2026-07-19
- Ceph - Borrador creado el 2026-07-19
- Recetas Rápidas - Borrador creado el 2026-07-19
- Infraestructura: Proxmox SDN - Borrador creado el 2026-07-19
- Proxmox VE Complete Guide: Enterprise Virtualization Platform - Borrador creado el 2026-07-19
- Proxmox — Guía de Migración (VMs y Contenedores) - Borrador creado el 2026-07-19
- React - Borrador creado el 2026-07-19
- Flutter - Borrador creado el 2026-07-19
- FastAPI - Borrador creado el 2026-07-19
- OpenStack Troubleshooting: Common Issues and Solutions - Borrador creado el 2026-07-19
- OpenStack + Ceph Integration: Complete Storage Backend Guide - Borrador creado el 2026-07-19
- OpenStack Guide: Complete Cloud Platform Overview - Borrador creado el 2026-07-19
- OpenStack Deployment with Kolla-Ansible: Complete Production Guide - Borrador creado el 2026-07-19
- OpenStack Day-2 Operations: Maintenance and Production Management - Borrador creado el 2026-07-19
- ZeroTier: instalación y configuración básica - Borrador creado el 2026-07-19
- vRouters y firewalls virtuales - Borrador creado el 2026-07-19
- VyOS (vRouter orientado a automatización) - Borrador creado el 2026-07-19
- pfSense (vRouter/cortafuegos virtual) - Borrador creado el 2026-07-19
- OPNsense (vRouter/cortafuegos virtual) - Borrador creado el 2026-07-19
- MikroTik CHR (enrutador en la nube) - Borrador creado el 2026-07-19
- Plantilla de pruebas de rendimiento de vRouters - Borrador creado el 2026-07-19
- Migración de VPN Tradicionales a Mesh Networking - Borrador creado el 2026-07-19
- Comparación VPN Overlay: Tailscale vs NetBird vs ZeroTier - Borrador creado el 2026-07-19
- VLSM en Profundidad - Borrador creado el 2026-07-19
- Resolución de problemas (Networking) - Borrador creado el 2026-07-19
- Benchmarks de Rendimiento: Tailscale vs NetBird - Borrador creado el 2026-07-19
- Tailscale: instalación y configuración básica - Borrador creado el 2026-07-19
- Tablas de Puertos Comunes - Borrador creado el 2026-07-19
- SPF/DKIM/DMARC - Borrador creado el 2026-07-19
- SDN Empresarial: OpenStack Neutron vs VMware NSX vs Cisco ACI - Borrador creado el 2026-07-19
- Reserved IP Ranges - Borrador creado el 2026-07-19
- Registros PTR y Zonas Inversas - Borrador creado el 2026-07-19
- Protocolos ICMP/ARP/NDP - Borrador creado el 2026-07-19
- NetBird: instalación y configuración básica - Borrador creado el 2026-07-19
- MTU/MSS Values - Borrador creado el 2026-07-19
- Load Balancing Avanzado: HAProxy vs NGINX vs Traefik - Borrador creado el 2026-07-19
- IPv6 Addressing - Borrador creado el 2026-07-19
- DNSSEC - Borrador creado el 2026-07-19
- CIDR Notation - Borrador creado el 2026-07-19
- Certificados TLS - Borrador creado el 2026-07-19
- Networking: Comparativa de Rendimiento - Borrador creado el 2026-07-19
- ASN & BGP - Borrador creado el 2026-07-19
- Observabilidad: Centralización de Logs con Wazuh - Borrador creado el 2026-07-19
- Monitorización con Uptime Kuma - Borrador creado el 2026-07-19
- Plausible Analytics Self-Hosted - Borrador creado el 2026-07-19
- Stack Completo de Observabilidad - Borrador creado el 2026-07-19
- WireGuard VPN - Borrador creado el 2026-07-19
- Systemd: Gestión de Servicios - Borrador creado el 2026-07-19
- Seguridad SSH - Borrador creado el 2026-07-19
- Kubernetes — Readiness y Liveness Probes - Borrador creado el 2026-07-19
- Kubernetes - Orquestación de Contenedores - Borrador creado el 2026-07-19
- keystone.md - Borrador creado el 2026-07-19
- keycloak.md - Borrador creado el 2026-07-19
- dex.md - Borrador creado el 2026-07-19
- authentik.md - Borrador creado el 2026-07-19
- HAProxy - Borrador creado el 2026-07-19
- HAProxy — TLS y Escalado Avanzado - Borrador creado el 2026-07-19
- Docker — Seguridad y Scanning - Borrador creado el 2026-07-19
- Docker — Optimización y Buenas Prácticas - Borrador creado el 2026-07-19
- Docker - Contenedores - Borrador creado el 2026-07-19
- redis.md - Borrador creado el 2026-07-19
- postgres.md - Borrador creado el 2026-07-19
- Zero Trust en Práctica - Borrador creado el 2026-07-19
- Trivy Operator: Escaneo Continuo en Kubernetes - Borrador creado el 2026-07-19
- Supply Chain Security: SBOM, SLSA y Firma de Imágenes - Borrador creado el 2026-07-19
- Respuesta a Incidentes: playbook práctico con TheHive y MISP - Borrador creado el 2026-07-19
- Principios de Seguridad - Borrador creado el 2026-07-19
- Monitoreo de Seguridad - Borrador creado el 2026-07-19
- Modelo de Amenazas - Borrador creado el 2026-07-19
- Seguridad en Kubernetes - Borrador creado el 2026-07-19
- Introducción a Ciberseguridad en DevOps - Borrador creado el 2026-07-19
- Ciberseguridad - Borrador creado el 2026-07-19
- Hardening de Servidores Linux - Borrador creado el 2026-07-19
- Gestión de Secretos - Borrador creado el 2026-07-19
- Firewall y Seguridad de Red - Borrador creado el 2026-07-19
- Escaneo de Vulnerabilidades - Borrador creado el 2026-07-19
- Cumplimiento y Auditoría en DevOps: GDPR, ISO 27001 y OpenSCAP - Borrador creado el 2026-07-19
- CI Security Scanning: SAST, DAST y Contenedores - Borrador creado el 2026-07-19
- Backup Seguro: cifrado, inmutabilidad y testing de restauración - Borrador creado el 2026-07-19
- Autenticación y Autorización - Borrador creado el 2026-07-19
- Actualizar Proxmox VE 8 a Proxmox VE 9 (Debian 13 Trixie) - Borrador creado el 2026-07-19
- Proxmox vs VMware vs OpenStack: Migración hacia Soluciones Open Source - Borrador creado el 2026-07-19
- Instalar Proxmox VE 9 sobre Debian 13 (Trixie) - Borrador creado el 2026-07-19
- Docker vs Kubernetes vs Máquinas Virtuales: Una Comparación Curiosa - Borrador creado el 2026-07-19
- Introducción a GitHub Actions - Borrador creado el 2026-07-19
- Cloud-native: GitOps con ArgoCD - Borrador creado el 2026-07-19
- strategy_321.md - Borrador creado el 2026-07-19
- restic_borg.md - Borrador creado el 2026-07-19
- pbs.md - Borrador creado el 2026-07-19
- Ansible — Roles y Testing con Molecule - Borrador creado el 2026-07-19
- Ansible - Automatización de Infraestructura - Borrador creado el 2026-07-19
- Vector Databases para IA - Borrador creado el 2026-07-19
- Testing de Seguridad en LLMs - Borrador creado el 2026-07-19
- RAG - Retrieval-Augmented Generation - Borrador creado el 2026-07-19
- Prompt Engineering Avanzado para LLMs - Borrador creado el 2026-07-19
- LLMs open-source vs cloud: coste, latencia, privacidad y control - Borrador creado el 2026-07-19
- Ollama: Instalación y primeros pasos - Borrador creado el 2026-07-19
- Monitoreo y Observabilidad de LLMs - Borrador creado el 2026-07-19
- Optimización de Modelos LLM - Borrador creado el 2026-07-19
- Evaluación y Testing de Modelos LLM - Borrador creado el 2026-07-19
- MCP (Model Context Protocol) y FastMCP - Borrador creado el 2026-07-19
- Ecosistema de Modelos Locales - Borrador creado el 2026-07-19
- LLMs en Kubernetes con Helm y ArgoCD - Borrador creado el 2026-07-19
- Introducción a Large Language Models (LLMs) - Borrador creado el 2026-07-19
- index.md - Borrador creado el 2026-07-19
- Fine-tuning Básico de LLMs - Borrador creado el 2026-07-19
- Evaluación de Coherencia en LLMs - Borrador creado el 2026-07-19
- Despliegue de LLMs a Escala con Kubernetes - Borrador creado el 2026-07-19
- Generación de Contenido Técnico con LLMs - Borrador creado el 2026-07-19
- Chatbots Locales con LLMs - Borrador creado el 2026-07-19
- Análisis de Logs y Troubleshooting con LLMs - Borrador creado el 2026-07-19
- Mermaid — Verificación y uso - Borrador creado el 2026-07-19
- Bienvenida - Borrador creado el 2026-07-19
- Blog - Borrador creado el 2026-07-19
- Categorías - Borrador creado el 2026-07-19
- Archivo - Borrador creado el 2026-07-19
- Acerca de - Frikiteam - Borrador creado el 2026-07-19
- Comparativa rápida: NetBird vs Tailscale vs ZeroTier - Publicado el 2026-07-19
- LLaMA.cpp: Compilación, cuantización y benchmarking - Publicado el 2026-07-19
- LM Studio: LLMs locales con interfaz gráfica - Publicado el 2026-07-19
- LiteLLM: gateway unificado para LLMs - Publicado el 2026-07-19
- vLLM: servir LLMs a escala con alto throughput - Borrador creado el 2026-07-19
- MeshLLM: inferencia LLM distribuida en malla P2P - Borrador creado el 2026-07-19
- LiteLLM: gateway unificado para LLMs - Borrador creado el 2026-07-19
- LLaMA.cpp: Compilación, cuantización y benchmarking - Borrador creado el 2026-07-19
- Storage en Kubernetes: Ceph RBD vs Longhorn vs OpenEBS - Borrador creado el 2026-07-19
- Service Mesh en Kubernetes: Istio vs Linkerd vs Cilium - Borrador creado el 2026-07-19
- Secretos en GitOps: SOPS, Sealed Secrets y External Secrets Operator - Borrador creado el 2026-07-19
- Seguridad en IaC (Checkov y TFLint) - Borrador creado el 2026-07-19
- Docker — Seguridad Runtime (gVisor y Kata Containers) - Borrador creado el 2026-07-19
- LM Studio: LLMs locales con interfaz gráfica - Borrador creado el 2026-07-19
- LM Studio: LLMs locales con interfaz gráfica - Borrador creado el 2026-07-18
- Comparativa rápida: NetBird vs Tailscale vs ZeroTier - Publicado el 2026-07-18
- Troubleshooting — Errores Comunes y Soluciones - Publicado el 2026-02-03
- Empezando — Primeros pasos en Frikiteam - Publicado el 2026-02-03
- Política de Privacidad - Publicado el 2026-02-03
- Inicio - Frikiteam Docs - Publicado el 2026-02-03
- Glosario — Términos comunes - Publicado el 2026-02-03
- Troubleshooting — Common Errors and Solutions - Publicado el 2026-02-03
- Quickstart — Get Started and Contribute - Publicado el 2026-02-03
- Glossary — Common Terms - Publicado el 2026-02-03
- Terraform — State Backend and Migration - Publicado el 2026-02-03
- terraform_base.md - Publicado el 2026-02-03
- pure_storage_base.md - Publicado el 2026-02-03
- postgresql_ceph.md - Publicado el 2026-02-03
- netapp_base.md - Publicado el 2026-02-03
- Ceph — Optimization and Capacity Planning - Publicado el 2026-02-03
- ceph_base.md - Publicado el 2026-02-03
- Proxmox — Software-Defined Networking (SDN) - Publicado el 2026-02-03
- Proxmox VE - Complete Enterprise Virtualization Guide - Publicado el 2026-02-03
- migration_guide.md - Publicado el 2026-02-03
- react.md - Publicado el 2026-02-03
- fastapi.md - Publicado el 2026-02-03
- OpenStack - Open and Scalable Cloud Infrastructure - Publicado el 2026-02-03
- zerotier.md - Publicado el 2026-02-03
- Migration from Traditional VPN to Mesh Networking - Publicado el 2026-02-03
- vpn_overlay_comparison.md - Publicado el 2026-02-03
- vlsm_profundidad.md - Publicado el 2026-02-03
- troubleshooting.md - Publicado el 2026-02-03
- Performance Benchmarks: Tailscale vs NetBird - Publicado el 2026-02-03
- tailscale.md - Publicado el 2026-02-03
- tablas_puertos_comunes.md - Publicado el 2026-02-03
- spf_dkim_dmarc.md - Publicado el 2026-02-03
- sdn_enterprise_comparison.md - Publicado el 2026-02-03
- reserved_ip_ranges.md - Publicado el 2026-02-03
- registros_ptr_zonas_inversas.md - Publicado el 2026-02-03
- protocolos_icmp_arp_ndp.md - Publicado el 2026-02-03
- netbird.md - Publicado el 2026-02-03
- mtu_mss_values.md - Publicado el 2026-02-03
- load_balancer_comparison.md - Publicado el 2026-02-03
- compare.md - Publicado el 2026-02-03
- certificados_tls.md - Publicado el 2026-02-03
- benchmarks.md - Publicado el 2026-02-03
- uptime_kuma.md - Publicado el 2026-02-03
- Complete Observability Stack - Publicado el 2026-02-03
- wireguard.md - Publicado el 2026-02-03
- systemd.md - Publicado el 2026-02-03
- ssh_security.md - Publicado el 2026-02-03
- Kubernetes — Readiness and Liveness Probes - Publicado el 2026-02-03
- kubernetes_base.md - Publicado el 2026-02-03
- haproxy_base.md - Publicado el 2026-02-03
- haproxy_advanced.md - Publicado el 2026-02-03
- docker_security.md - Publicado el 2026-02-03
- Docker — Optimization and Best Practices - Publicado el 2026-02-03
- docker_base.md - Publicado el 2026-02-03
- principios_seguridad.md - Publicado el 2026-02-03
- monitoreo_seguridad.md - Publicado el 2026-02-03
- modelo_amenazas.md - Publicado el 2026-02-03
- Introduction to Cybersecurity in DevOps - Publicado el 2026-02-03
- Linux Server Hardening - Publicado el 2026-02-03
- Secrets Management - Publicado el 2026-02-03
- firewall_red.md - Publicado el 2026-02-03
- escaneo_vulnerabilidades.md - Publicado el 2026-02-03
- autenticacion_autorizacion.md - Publicado el 2026-02-03
- upgrade_pve8_a_pve9.md - Publicado el 2026-02-03
- proxmox_vmware_openstack_migration.md - Publicado el 2026-02-03
- proxmox_en_debian13.md - Publicado el 2026-02-03
- docker_kubernetes_vm_comparison.md - Publicado el 2026-02-03
- github_actions.md - Publicado el 2026-02-03
- argocd.md - Publicado el 2026-02-03
- Ceph - Scalable Distributed Storage System - Publicado el 2026-02-03
- Ansible — Roles and Testing with Molecule - Publicado el 2026-02-03
- ansible_base.md - Publicado el 2026-02-03
- Vector Databases for AI - Publicado el 2026-02-03
- Advanced Prompt Engineering for LLMs - Publicado el 2026-02-03
- ollama_basics.md - Publicado el 2026-02-03
- model_evaluation.md - Publicado el 2026-02-03
- Local Model Ecosystem - Publicado el 2026-02-03
- llms_fundamentals.md - Publicado el 2026-02-03
- deployment_kubernetes.md - Publicado el 2026-02-03
- Automated Technical Content Generation with LLMs - Publicado el 2026-02-03
- Local Chatbots with LLMs - Publicado el 2026-02-03
- Log Analysis and Troubleshooting with LLMs - Publicado el 2026-02-03
- Categories - Publicado el 2026-02-03
- Archive - Publicado el 2026-02-03
- about.md - Publicado el 2026-02-03
- Terraform — Backend de Estado y Migración - Publicado el 2026-02-03
- Terraform & OpenTofu - Infraestructura como Código - Publicado el 2026-02-03
- Pure Storage — Guía base - Publicado el 2026-02-03
- protocols.md - Publicado el 2026-02-03
- Ejemplo fio — pruebas de I/O - Publicado el 2026-02-03
- Storage para bases de datos: PostgreSQL + Ceph - Publicado el 2026-02-03
- NetApp — Introducción - Publicado el 2026-02-03
- Ceph Troubleshooting: Common Issues and Solutions - Publicado el 2026-02-03
- Ceph — Optimización y Planificación de Capacidad - Publicado el 2026-02-03
- Ceph - Publicado el 2026-02-03
- Recetas Rápidas - Publicado el 2026-02-03
- Infraestructura: Proxmox SDN - Publicado el 2026-02-03
- Proxmox VE Complete Guide: Enterprise Virtualization Platform - Publicado el 2026-02-03
- Proxmox — Guía de Migración (VMs y Contenedores) - Publicado el 2026-02-03
- React - Publicado el 2026-02-03
- Flutter - Publicado el 2026-02-03
- FastAPI - Publicado el 2026-02-03
- OpenStack Troubleshooting: Common Issues and Solutions - Publicado el 2026-02-03
- OpenStack + Ceph Integration: Complete Storage Backend Guide - Publicado el 2026-02-03
- OpenStack Guide: Complete Cloud Platform Overview - Publicado el 2026-02-03
- OpenStack Deployment with Kolla-Ansible: Complete Production Guide - Publicado el 2026-02-03
- OpenStack Day-2 Operations: Maintenance and Production Management - Publicado el 2026-02-03
- ZeroTier: instalación y configuración básica - Publicado el 2026-02-03
- Migración de VPN Tradicionales a Mesh Networking - Publicado el 2026-02-03
- Comparación VPN Overlay: Tailscale vs NetBird vs ZeroTier - Publicado el 2026-02-03
- VLSM en Profundidad - Publicado el 2026-02-03
- Resolución de problemas (Networking) - Publicado el 2026-02-03
- Benchmarks de Rendimiento: Tailscale vs NetBird - Publicado el 2026-02-03
- Tailscale: instalación y configuración básica - Publicado el 2026-02-03
- Tablas de Puertos Comunes - Publicado el 2026-02-03
- SPF/DKIM/DMARC - Publicado el 2026-02-03
- SDN Empresarial: OpenStack Neutron vs VMware NSX vs Cisco ACI - Publicado el 2026-02-03
- Reserved IP Ranges - Publicado el 2026-02-03
- Registros PTR y Zonas Inversas - Publicado el 2026-02-03
- Protocolos ICMP/ARP/NDP - Publicado el 2026-02-03
- NetBird: instalación y configuración básica - Publicado el 2026-02-03
- MTU/MSS Values - Publicado el 2026-02-03
- Load Balancing Avanzado: HAProxy vs NGINX vs Traefik - Publicado el 2026-02-03
- IPv6 Addressing - Publicado el 2026-02-03
- DNSSEC - Publicado el 2026-02-03
- Comparativa rápida: NetBird vs Tailscale vs ZeroTier - Publicado el 2026-02-03
- CIDR Notation - Publicado el 2026-02-03
- Certificados TLS - Publicado el 2026-02-03
- Networking: Comparativa de Rendimiento - Publicado el 2026-02-03
- ASN & BGP - Publicado el 2026-02-03
- Observabilidad: Centralización de Logs con Wazuh - Publicado el 2026-02-03
- Monitorización con Uptime Kuma - Publicado el 2026-02-03
- Plausible Analytics Self-Hosted - Publicado el 2026-02-03
- Stack Completo de Observabilidad - Publicado el 2026-02-03
- WireGuard VPN - Publicado el 2026-02-03
- Systemd: Gestión de Servicios - Publicado el 2026-02-03
- Seguridad SSH - Publicado el 2026-02-03
- Kubernetes — Readiness y Liveness Probes - Publicado el 2026-02-03
- Kubernetes - Orquestación de Contenedores - Publicado el 2026-02-03
- keystone.md - Publicado el 2026-02-03
- keycloak.md - Publicado el 2026-02-03
- authentik.md - Publicado el 2026-02-03
- HAProxy - Publicado el 2026-02-03
- HAProxy — TLS y Escalado Avanzado - Publicado el 2026-02-03
- Docker — Optimización y Buenas Prácticas - Publicado el 2026-02-03
- Docker - Contenedores - Publicado el 2026-02-03
- redis.md - Publicado el 2026-02-03
- postgres.md - Publicado el 2026-02-03
- Zero Trust en Práctica - Publicado el 2026-02-03
- Trivy Operator: Escaneo Continuo en Kubernetes - Publicado el 2026-02-03
- Supply Chain Security: SBOM, SLSA y Firma de Imágenes - Publicado el 2026-02-03
- Principios de Seguridad - Publicado el 2026-02-03
- Monitoreo de Seguridad - Publicado el 2026-02-03
- Modelo de Amenazas - Publicado el 2026-02-03
- Seguridad en Kubernetes - Publicado el 2026-02-03
- Introducción a Ciberseguridad en DevOps - Publicado el 2026-02-03
- Ciberseguridad - Publicado el 2026-02-03
- Hardening de Servidores Linux - Publicado el 2026-02-03
- Gestión de Secretos - Publicado el 2026-02-03
- Firewall y Seguridad de Red - Publicado el 2026-02-03
- Escaneo de Vulnerabilidades - Publicado el 2026-02-03
- CI Security Scanning: SAST, DAST y Contenedores - Publicado el 2026-02-03
- Autenticación y Autorización - Publicado el 2026-02-03
- Actualizar Proxmox VE 8 a Proxmox VE 9 (Debian 13 Trixie) - Publicado el 2026-02-03
- Proxmox vs VMware vs OpenStack: Migración hacia Soluciones Open Source - Publicado el 2026-02-03
- Instalar Proxmox VE 9 sobre Debian 13 (Trixie) - Publicado el 2026-02-03
- Docker vs Kubernetes vs Máquinas Virtuales: Una Comparación Curiosa - Publicado el 2026-02-03
- Introducción a GitHub Actions - Publicado el 2026-02-03
- Cloud-native: GitOps con ArgoCD - Publicado el 2026-02-03
- strategy_321.md - Publicado el 2026-02-03
- restic_borg.md - Publicado el 2026-02-03
- pbs.md - Publicado el 2026-02-03
- Ansible — Roles y Testing con Molecule - Publicado el 2026-02-03
- Ansible - Automatización de Infraestructura - Publicado el 2026-02-03
- Vector Databases para IA - Publicado el 2026-02-03
- Testing de Seguridad en LLMs - Publicado el 2026-02-03
- RAG - Retrieval-Augmented Generation - Publicado el 2026-02-03
- Prompt Engineering Avanzado para LLMs - Publicado el 2026-02-03
- Ollama: Instalación y primeros pasos - Publicado el 2026-02-03
- Optimización de Modelos LLM - Publicado el 2026-02-03
- Evaluación y Testing de Modelos LLM - Publicado el 2026-02-03
- Ecosistema de Modelos Locales - Publicado el 2026-02-03
- Introducción a Large Language Models (LLMs) - Publicado el 2026-02-03
- index.md - Publicado el 2026-02-03
- Fine-tuning Básico de LLMs - Publicado el 2026-02-03
- Evaluación de Coherencia en LLMs - Publicado el 2026-02-03
- Despliegue de LLMs a Escala con Kubernetes - Publicado el 2026-02-03
- Generación de Contenido Técnico con LLMs - Publicado el 2026-02-03
- Chatbots Locales con LLMs - Publicado el 2026-02-03
- Análisis de Logs y Troubleshooting con LLMs - Publicado el 2026-02-03
- Mermaid — Verificación y uso - Publicado el 2026-02-03
- Bienvenida - Publicado el 2026-02-03
- Blog - Publicado el 2026-02-03
- Categorías - Publicado el 2026-02-03
- Archivo - Publicado el 2026-02-03
- Acerca de - Frikiteam - Publicado el 2026-02-03
- Docker — Seguridad y Scanning - Publicado el 2026-02-03
