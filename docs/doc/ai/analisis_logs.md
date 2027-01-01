---
title: "Análisis de Logs y Troubleshooting con LLMs"
description: "Uso de Large Language Models para análisis automático de logs, detección de errores y sugerencias de solución de problemas"
tags: ['ai', 'llm', 'logs', 'troubleshooting', 'observability']
difficulty: intermediate
estimated_time: 74 min
category: Inteligencia Artificial
status: published
prerequisites: ["ollama_basics", "chatbots_locales"]
updated: 2027-01-01
last_reviewed: 2026-12-27
---

# Análisis de Logs y Troubleshooting con LLMs

## Resumen

Los LLMs pueden analizar logs de sistemas, detectar patrones de errores y sugerir soluciones automáticamente. Esta guía cubre técnicas prácticas para usar modelos locales en troubleshooting de infraestructura, con el objetivo de reducir el tiempo medio de resolución (MTTR).

## 🎯 Por Qué Usar LLMs para Análisis de Logs

### Problemas Comunes en Troubleshooting

- **Volumen abrumador:** Demasiadas líneas para leerlas a mano
- **Ruido excesivo:** La mayoría de líneas son información rutinaria
- **Contexto distribuido:** Errores span múltiples servicios
- **Expertise escasa:** No todos conocen cada sistema
- **Tiempo crítico:** Downtime cuesta dinero

### Beneficios de LLMs

- ✅ **Detección automática** de anomalías en logs
- ✅ **Correlación inteligente** de eventos relacionados
- ✅ **Sugerencias contextuales** de soluciones
- ✅ **Análisis multilingüe** de logs en diferentes formatos

## 🔍 Caso de Uso 1: Análisis de Logs de Aplicación

### Parser Inteligente de Stack Traces

```python
import json
import re
import requests
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class LogAnalysis:
    error_type: str
    root_cause: str
    affected_components: List[str]
    suggested_fix: str
    related_logs: List[str]
    severity: str  # critical, high, medium, low

class LogAnalyzer:
    def __init__(self, model: str = "gemma3:12b"):
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
    
    def analyze_error(self, error_log: str, context_logs: List[str] = None) -> LogAnalysis:
        """
        Analiza un error y su contexto para identificar causa raíz.
        
        Args:
            error_log: Stack trace o mensaje de error
            context_logs: Logs previos al error (opcional)
        
        Returns:
            LogAnalysis con diagnóstico completo
        """
        
        context = "\n".join(context_logs) if context_logs else "No hay contexto adicional"
        
        prompt = f"""
Eres un experto en análisis de logs y troubleshooting de sistemas. Analiza este error:

**ERROR:**
{error_log}

**CONTEXTO (logs previos):**
{context}

Proporciona:
1. **Tipo de error:** Clasificación específica
2. **Causa raíz:** Explicación técnica del problema
3. **Componentes afectados:** Servicios/módulos involucrados
4. **Solución sugerida:** Pasos concretos para resolver
5. **Severidad:** critical/high/medium/low

Formato JSON:
{{
  "error_type": "...",
  "root_cause": "...",
  "affected_components": ["...", "..."],
  "suggested_fix": "...",
  "severity": "..."
}}
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},  # los parámetros del modelo van en options
        })
        
        if response.status_code == 200:
            result = response.json()["response"]
            
            # Parsear JSON
            analysis_data = json.loads(result)
            
            return LogAnalysis(
                error_type=analysis_data["error_type"],
                root_cause=analysis_data["root_cause"],
                affected_components=analysis_data["affected_components"],
                suggested_fix=analysis_data["suggested_fix"],
                related_logs=context_logs or [],
                severity=analysis_data["severity"]
            )
        else:
            raise Exception(f"Error analizando logs: {response.text}")

# Ejemplo de uso
analyzer = LogAnalyzer()

error = """
Traceback (most recent call last):
  File "/app/api/users.py", line 245, in get_user
    user = db.query(User).filter(User.id == user_id).one()
  File "/venv/lib/sqlalchemy/orm/query.py", line 2827, in one
    raise NoResultFound("No row was found for one()")
sqlalchemy.orm.exc.NoResultFound: No row was found for one()
"""

context = [
    "2026-01-25 10:15:32 INFO Starting user query for user_id=12345",
    "2026-01-25 10:15:32 DEBUG Database pool: 8/10 connections active",
    "2026-01-25 10:15:32 WARNING Cache miss for user:12345"
]

analysis = analyzer.analyze_error(error, context)
print(f"🔴 Severidad: {analysis.severity}")
print(f"🐛 Tipo: {analysis.error_type}")
print(f"💡 Causa raíz: {analysis.root_cause}")
print(f"🔧 Solución: {analysis.suggested_fix}")
```

### Ejemplo de respuesta

Ilustrativo: la salida del modelo cambia en cada ejecución y hay que validarla antes de actuar.

```
🔴 Severidad: medium
🐛 Tipo: Database Query Error - NoResultFound
💡 Causa raíz: La consulta SQL esperaba exactamente un resultado pero no encontró ninguno. 
   El usuario con ID 12345 no existe en la base de datos o fue eliminado recientemente.
🔧 Solución: 
   1. Usar .first() en lugar de .one() para retornar None si no hay resultados
   2. Implementar manejo de excepciones apropiado
   3. Validar existencia del usuario antes de la query
   4. Verificar integridad referencial en la DB
   Código sugerido:
   user = db.query(User).filter(User.id == user_id).first()
   if not user:
       raise HTTPException(status_code=404, detail="User not found")
```

## 📊 Caso de Uso 2: Análisis de Logs de Kubernetes

### Monitor de Pods con Anomalías

```python
import subprocess
import json
import requests
from datetime import datetime
from typing import List, Dict

class KubernetesLogAnalyzer:
    def __init__(self, model: str = "gemma3:12b"):
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
    
    def get_pod_logs(
        self,
        namespace: str,
        pod_name: str,
        since: str = "1h",
        tail: int = 500
    ) -> str:
        """Obtiene logs de un pod de Kubernetes."""
        
        cmd = [
            "kubectl", "logs",
            f"--namespace={namespace}",
            pod_name,
            f"--since={since}",
            f"--tail={tail}"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.stdout
    
    def detect_crash_loop(self, logs: str, pod_events: str) -> Dict:
        """Detecta y analiza CrashLoopBackOff."""
        
        prompt = f"""
Analiza estos logs y eventos de un pod de Kubernetes que está en CrashLoopBackOff:

**LOGS DEL POD:**
{logs[-2000:]}  # Últimas 2000 chars

**EVENTOS DEL POD:**
{pod_events}

Identifica:
1. **Causa del crash:** ¿Por qué el pod se está reiniciando?
2. **Línea/código específico:** Señala el error exacto
3. **Dependencias faltantes:** ¿Falta algún servicio/config?
4. **Fix inmediato:** Acción rápida para resolver
5. **Fix permanente:** Solución definitiva

Formato JSON:
{{
  "crash_reason": "...",
  "error_line": "...",
  "missing_dependencies": ["..."],
  "immediate_fix": "...",
  "permanent_fix": "..."
}}
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        })
        
        return json.loads(response.json()["response"])
    
    def analyze_resource_issues(self, namespace: str) -> List[Dict]:
        """Analiza problemas de recursos en un namespace."""
        
        # Obtener todos los pods del namespace
        cmd = [
            "kubectl", "get", "pods",
            f"--namespace={namespace}",
            "-o", "json"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        pods_data = json.loads(result.stdout)
        
        issues = []
        
        for pod in pods_data["items"]:
            pod_name = pod["metadata"]["name"]
            phase = pod["status"]["phase"]
            
            # CrashLoopBackOff no es una fase del pod (que sigue en Running):
            # es el motivo de espera de un contenedor
            reasons = [
                cs.get("state", {}).get("waiting", {}).get("reason")
                for cs in pod["status"].get("containerStatuses", [])
            ]
            crash_loop = "CrashLoopBackOff" in reasons
            if phase not in ("Pending", "Failed", "Unknown") and not crash_loop:
                continue
            
            # Obtener eventos del pod
            events_cmd = [
                "kubectl", "get", "events",
                f"--namespace={namespace}",
                f"--field-selector=involvedObject.name={pod_name}",
                "-o", "json"
            ]
            
            events_result = subprocess.run(events_cmd, capture_output=True, text=True)
            events = json.loads(events_result.stdout)
            
            # Analizar con LLM
            logs = self.get_pod_logs(namespace, pod_name)
            
            analysis = self.detect_crash_loop(
                logs,
                json.dumps(events, indent=2)
            )
            
            issues.append({
                "pod": pod_name,
                "status": "CrashLoopBackOff" if crash_loop else phase,
                "analysis": analysis
            })
        
        return issues
    
    def generate_incident_report(self, issues: List[Dict]) -> str:
        """Genera reporte de incidente para compartir con el equipo."""
        
        prompt = f"""
Genera un reporte de incidente profesional basado en estos problemas de Kubernetes:

{json.dumps(issues, indent=2)}

El reporte debe incluir:
1. **Resumen ejecutivo:** Qué pasó en 2-3 líneas
2. **Impacto:** Servicios afectados y usuarios impactados
3. **Causa raíz:** Explicación técnica
4. **Cronología:** Timeline del incidente
5. **Acciones tomadas:** Pasos de mitigación
6. **Prevención futura:** Cómo evitarlo

Formato Markdown, profesional, conciso.
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.4},
        })
        
        return response.json()["response"]

# Uso
k8s_analyzer = KubernetesLogAnalyzer()

# Analizar namespace problemático
issues = k8s_analyzer.analyze_resource_issues("production")

for issue in issues:
    print(f"\n🔴 Pod: {issue['pod']}")
    print(f"📊 Status: {issue['status']}")
    print(f"💡 Causa: {issue['analysis']['crash_reason']}")
    print(f"🔧 Fix inmediato: {issue['analysis']['immediate_fix']}")

# Generar reporte
if issues:
    report = k8s_analyzer.generate_incident_report(issues)
    with open(f"incident_{datetime.now().strftime('%Y%m%d_%H%M')}.md", 'w') as f:
        f.write(report)
    print("\n📄 Reporte generado")
```

## 🌐 Caso de Uso 3: Análisis de Logs de Nginx/Apache

### Detector de Anomalías en Access Logs

```python
import json
import re
import requests
from collections import defaultdict
from datetime import datetime
from typing import List, Dict

class WebServerLogAnalyzer:
    def __init__(self, model: str = "gemma3:4b"):
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
    
    def parse_nginx_log(self, log_line: str) -> Dict:
        """Parsea una línea de log de Nginx."""
        
        pattern = r'(\S+) - - \[(.*?)\] "(.*?)" (\d+) (\d+) "(.*?)" "(.*?)"'
        match = re.match(pattern, log_line)
        
        if match:
            return {
                "ip": match.group(1),
                "timestamp": match.group(2),
                "request": match.group(3),
                "status": int(match.group(4)),
                "bytes": int(match.group(5)),
                "referer": match.group(6),
                "user_agent": match.group(7)
            }
        return None
    
    def detect_attack_patterns(self, logs: List[Dict]) -> Dict:
        """Detecta patrones de ataque (SQL injection, XSS, brute force)."""
        
        # Agrupar por IP
        by_ip = defaultdict(list)
        for log in logs:
            if log:
                by_ip[log["ip"]].append(log)
        
        # Buscar IPs sospechosas
        suspicious_ips = []
        
        for ip, requests in by_ip.items():
            # Fuerza bruta: más de 100 peticiones de una IP en el fragmento analizado
            if len(requests) > 100:
                suspicious_ips.append({
                    "ip": ip,
                    "reason": "brute_force",
                    "requests": len(requests),
                    "sample": requests[:5]
                })
            
            # SQL injection attempts
            sql_patterns = ["'", "SELECT", "UNION", "DROP", "INSERT"]
            sql_attempts = [
                r for r in requests
                if any(p in r["request"] for p in sql_patterns)
            ]
            
            if sql_attempts:
                suspicious_ips.append({
                    "ip": ip,
                    "reason": "sql_injection",
                    "attempts": len(sql_attempts),
                    "sample": sql_attempts[:3]
                })
        
        # Analizar con LLM
        if suspicious_ips:
            analysis = self.analyze_suspicious_activity(suspicious_ips)
            return analysis
        
        return {"status": "normal", "threats": []}
    
    def analyze_suspicious_activity(self, suspicious_ips: List[Dict]) -> Dict:
        """Analiza actividad sospechosa con LLM."""
        
        prompt = f"""
Analiza esta actividad sospechosa detectada en logs de servidor web:

{json.dumps(suspicious_ips, indent=2)}

Para cada IP sospechosa, determina:
1. **Tipo de ataque:** Qué están intentando
2. **Nivel de amenaza:** critical/high/medium/low
3. **Acción recomendada:** Ban IP, rate limit, investigar, etc.
4. **Regla de firewall:** Comando específico para bloquear

Formato JSON:
{{
  "threats": [
    {{
      "ip": "...",
      "attack_type": "...",
      "threat_level": "...",
      "recommended_action": "...",
      "firewall_rule": "..."
    }}
  ]
}}
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        })
        
        return json.loads(response.json()["response"])
    
    def analyze_error_surge(self, logs: List[Dict]) -> Dict:
        """Analiza incremento anormal de errores 5xx."""
        
        # Contar errores por minuto
        errors_by_minute = defaultdict(int)
        
        for log in logs:
            if log and log["status"] >= 500:
                timestamp = datetime.strptime(log["timestamp"], "%d/%b/%Y:%H:%M:%S %z")
                minute = timestamp.strftime("%Y-%m-%d %H:%M")
                errors_by_minute[minute] += 1
        
        # Detectar picos
        avg_errors = sum(errors_by_minute.values()) / max(len(errors_by_minute), 1)
        
        spikes = {
            minute: count
            for minute, count in errors_by_minute.items()
            if count > avg_errors * 3  # 3x el promedio
        }
        
        if spikes:
            # Obtener logs de ejemplo de los picos
            spike_logs = []
            for log in logs:
                if log and log["status"] >= 500:
                    timestamp = datetime.strptime(log["timestamp"], "%d/%b/%Y:%H:%M:%S %z")
                    minute = timestamp.strftime("%Y-%m-%d %H:%M")
                    if minute in spikes:
                        spike_logs.append(log)
            
            return self.diagnose_error_spike(spike_logs[:20])
        
        return {"status": "normal"}
    
    def diagnose_error_spike(self, error_logs: List[Dict]) -> Dict:
        """Diagnostica causa de pico de errores."""
        
        prompt = f"""
Se detectó un pico anormal de errores 5xx. Analiza estos logs:

{json.dumps(error_logs, indent=2)}

Identifica:
1. **Patrón común:** ¿Qué tienen en común estos errores?
2. **Causa probable:** Backend down, database, timeout, etc.
3. **Endpoints afectados:** Rutas específicas
4. **Diagnóstico:** Pasos para investigar
5. **Mitigación:** Acciones inmediatas

Formato JSON:
{{
  "common_pattern": "...",
  "probable_cause": "...",
  "affected_endpoints": ["..."],
  "diagnosis": "...",
  "mitigation": "..."
}}
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        })
        
        return json.loads(response.json()["response"])

# Uso
analyzer = WebServerLogAnalyzer()

# Leer logs de Nginx
with open("/var/log/nginx/access.log", 'r') as f:
    raw_logs = f.readlines()

parsed_logs = [analyzer.parse_nginx_log(line) for line in raw_logs]

# Detectar ataques
attack_analysis = analyzer.detect_attack_patterns(parsed_logs)
if attack_analysis.get("threats"):
    print("🚨 Amenazas detectadas:")
    for threat in attack_analysis["threats"]:
        print(f"  IP: {threat['ip']} - {threat['attack_type']} ({threat['threat_level']})")
        print(f"  Acción: {threat['recommended_action']}")
        print(f"  Comando: {threat['firewall_rule']}")

# Detectar picos de errores
error_analysis = analyzer.analyze_error_surge(parsed_logs)
if error_analysis.get("status") != "normal":
    print(f"\n⚠️  Pico de errores detectado:")
    print(f"  Causa: {error_analysis['probable_cause']}")
    print(f"  Mitigación: {error_analysis['mitigation']}")
```

## 🔄 Caso de Uso 4: Pipeline Completo de Troubleshooting

### Sistema de Respuesta Automática a Incidentes

```python
import json
import subprocess
import time
import requests
from datetime import datetime
from enum import Enum
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

class Severity(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

@dataclass
class Incident:
    id: str
    title: str
    severity: Severity
    description: str
    affected_services: List[str]
    root_cause: Optional[str] = None
    resolution: Optional[str] = None
    status: str = "open"

# Lista cerrada: comandos fijos, con servicios y objetivos fijos.
# Cámbialos por los tuyos; el modelo no puede añadir ni parámetros ni acciones.
ACTIONS = {
    "restart_api": ["systemctl", "restart", "my-api.service"],
    "restart_worker": ["docker", "restart", "my-worker"],
    "rollout_web": ["kubectl", "rollout", "restart", "deployment/web", "-n", "production"],
}

class AutomatedTroubleshooter:
    def __init__(self, model: str = "gemma3:12b", state_file: str = "troubleshooter.offset",
                 cooldown: int = 3600):
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
        self.incidents = []
        self.state_file = Path(state_file)
        self.cooldown = cooldown
        self.proposed: Dict[str, float] = {}
    
    def monitor_and_respond(self, log_source: str, check_interval: int = 60):
        """
        Monitorea el log, analiza solo lo nuevo y propone acciones.

        Args:
            log_source: Ruta al fichero de log
            check_interval: Intervalo de chequeo en segundos
        """
        
        print(f"🔍 Iniciando monitoreo de {log_source}...")
        
        while True:
            try:
                # 1. Obtener solo lo escrito desde la última pasada
                logs, offset = self.get_new_logs(log_source)
                
                # 2. Analizar con LLM
                anomalies = self.detect_anomalies(logs) if logs else []
                
                # 3. Si hay anomalías, crear incidente
                for anomaly in anomalies:
                    incident = self.create_incident(anomaly)
                    
                    # 4. Proponer un arreglo y pedir aprobación
                    if incident.severity in [Severity.MEDIUM, Severity.LOW]:
                        self.propose_fix(incident)
                    else:
                        # 5. Escalar a humanos
                        self.escalate_incident(incident)
                
                # Guardar la posición solo si todo lo anterior ha ido bien
                self.state_file.write_text(str(offset))
                time.sleep(check_interval)
                
            except KeyboardInterrupt:
                print("\n🛑 Monitoreo detenido")
                break
            except Exception as e:
                print(f"⚠️  Error en monitoreo: {e}")
                time.sleep(check_interval)
    
    def get_new_logs(self, log_source: str) -> Tuple[str, int]:
        """Devuelve lo añadido al log desde la posición guardada y la nueva posición."""
        try:
            offset = int(self.state_file.read_text())
        except (FileNotFoundError, ValueError):
            offset = 0
        with open(log_source, "rb") as f:
            if offset > f.seek(0, 2):  # el log ha rotado
                offset = 0
            f.seek(offset)
            data = f.read()
            return data.decode(errors="replace"), f.tell()
    
    def detect_anomalies(self, logs: str) -> List[Dict]:
        """Detecta anomalías en logs usando LLM."""
        
        prompt = f"""
Analiza estos logs y detecta SOLO anomalías reales (errores, warnings críticos, comportamiento anormal):

{logs[-3000:]}

Para cada anomalía encontrada, responde en JSON:
{{
  "anomalies": [
    {{
      "type": "error|warning|performance|security",
      "severity": "critical|high|medium|low",
      "description": "...",
      "affected_component": "...",
      "evidence": "línea específica del log"
    }}
  ]
}}

Si NO hay anomalías, responde: {{"anomalies": []}}
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1},
        })
        
        result = json.loads(response.json()["response"])
        return result.get("anomalies", [])
    
    def create_incident(self, anomaly: Dict) -> Incident:
        """Crea un incidente estructurado."""
        
        incident = Incident(
            id=f"INC-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            title=anomaly["description"][:100],
            severity=Severity(anomaly["severity"]),
            description=anomaly["evidence"],
            affected_services=[anomaly["affected_component"]]
        )
        
        self.incidents.append(incident)
        
        print(f"\n🚨 Incidente creado: {incident.id}")
        print(f"   Severidad: {incident.severity.value}")
        print(f"   Descripción: {incident.title}")
        
        return incident
    
    def propose_fix(self, incident: Incident) -> bool:
        """El modelo elige de una lista cerrada; ejecuta solo si una persona aprueba."""
        
        prompt = f"""
Dado este incidente, elige como mucho una acción de la lista.

**Incidente:** {incident.title}
**Descripción:** {incident.description}
**Servicios afectados:** {', '.join(incident.affected_services)}

Acciones permitidas: {', '.join(ACTIONS)}

Responde en JSON. Si ninguna sirve, usa null en "action":
{{"action": "nombre_de_la_acción", "explanation": "por qué"}}
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        })
        
        plan = json.loads(response.json()["response"])
        action = plan.get("action")
        
        # El modelo solo puede nombrar una acción: el comando sale de ACTIONS, nunca de su respuesta
        if action not in ACTIONS:
            print(f"⚠️  {incident.id}: sin acción de la lista, requiere una persona")
            return False
        
        # No volver a proponer la misma acción en cada pasada
        if time.time() - self.proposed.get(action, 0) < self.cooldown:
            print(f"⏳ {action}: ya propuesta hace poco")
            return False
        self.proposed[action] = time.time()
        
        command = ACTIONS[action]
        print(f"🔧 Propuesta para {incident.id}: {' '.join(command)}")
        print(f"   Motivo: {plan.get('explanation', '')}")
        
        try:
            approved = input("   ¿Ejecutar? [s/N] ").strip().lower() == "s"
        except EOFError:  # sin terminal nadie puede aprobar
            approved = False
        if not approved:
            print("   No se ejecuta")
            return False
        
        result = subprocess.run(command, capture_output=True, text=True)
        print(f"   Código de salida: {result.returncode} {result.stdout[:200]}")
        if result.returncode == 0:
            incident.status = "resolved"
            incident.resolution = plan.get("explanation")
        return result.returncode == 0
    
    def escalate_incident(self, incident: Incident):
        """Escala incidente a equipo humano."""
        
        print(f"📢 Escalando {incident.id} a equipo de oncall...")
        
        # Generar reporte detallado
        report = self.generate_detailed_report(incident)
        
        # Enviar notificación (Slack, PagerDuty, email, etc.)
        self.send_notification(
            channel="oncall",
            message=f"🚨 Incidente {incident.severity.value.upper()}: {incident.title}",
            report=report
        )
    
    def generate_detailed_report(self, incident: Incident) -> str:
        """Genera reporte detallado del incidente."""
        
        prompt = f"""
Genera un reporte de incidente detallado y profesional:

**ID:** {incident.id}
**Título:** {incident.title}
**Severidad:** {incident.severity.value}
**Servicios:** {', '.join(incident.affected_services)}
**Evidencia:** {incident.description}

El reporte debe incluir:
1. Resumen ejecutivo
2. Impacto estimado
3. Pasos de troubleshooting sugeridos
4. Posibles causas raíz
5. Comandos útiles para investigar

Formato Markdown.
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.3},
        })
        
        return response.json()["response"]
    
    def send_notification(self, channel: str, message: str, report: str):
        """Envía notificación a canal apropiado."""
        
        # Implementación simplificada - en producción usar Slack SDK, etc.
        print(f"\n📧 Notificación enviada a {channel}:")
        print(f"   {message}")
        print(f"\n{report}")

# Uso
troubleshooter = AutomatedTroubleshooter()

# Monitoreo continuo
troubleshooter.monitor_and_respond(
    log_source="/var/log/app/production.log",
    check_interval=60
)
```

## 📈 Métricas y KPIs

```python
from datetime import datetime

class TroubleshootingMetrics:
    def __init__(self):
        self.metrics = {
            "incidents_detected": 0,
            "auto_resolved": 0,
            "escalated": 0,
            "mttr_minutes": [],  # Mean Time To Resolution
            "false_positives": 0
        }
    
    def record_incident(
        self,
        detected_at: datetime,
        resolved_at: datetime,
        auto_resolved: bool,
        was_false_positive: bool = False
    ):
        self.metrics["incidents_detected"] += 1
        
        if was_false_positive:
            self.metrics["false_positives"] += 1
            return
        
        if auto_resolved:
            self.metrics["auto_resolved"] += 1
        else:
            self.metrics["escalated"] += 1
        
        # Calcular MTTR
        resolution_time = (resolved_at - detected_at).total_seconds() / 60
        self.metrics["mttr_minutes"].append(resolution_time)
    
    def report(self) -> str:
        avg_mttr = sum(self.metrics["mttr_minutes"]) / len(self.metrics["mttr_minutes"]) if self.metrics["mttr_minutes"] else 0
        
        auto_resolution_rate = (
            self.metrics["auto_resolved"] / max(self.metrics["incidents_detected"], 1) * 100
        )
        
        return f"""
📊 Métricas de Troubleshooting con LLM

Incidentes detectados: {self.metrics['incidents_detected']}
Auto-resueltos: {self.metrics['auto_resolved']} ({auto_resolution_rate:.1f}%)
Escalados: {self.metrics['escalated']}
Falsos positivos: {self.metrics['false_positives']}

MTTR promedio: {avg_mttr:.1f} minutos
MTTR mínimo: {min(self.metrics['mttr_minutes']) if self.metrics['mttr_minutes'] else 0:.1f} min
MTTR máximo: {max(self.metrics['mttr_minutes']) if self.metrics['mttr_minutes'] else 0:.1f} min
"""

metrics = TroubleshootingMetrics()
```

## ⚠️ Consideraciones de Seguridad

!!! danger "No ejecutes en producción lo que proponga el modelo"
    Los logs contienen texto que escribe cualquiera (una URL, un *User-Agent*), así que pueden intentar dar órdenes al modelo (*prompt injection*). Por eso el ejemplo no ejecuta nada de lo que el modelo escriba: solo elige una acción de `ACTIONS`, una persona la aprueba y la misma acción no se vuelve a proponer durante una hora. Una lista blanca de prefijos no bastaría: `kubectl scale --replicas=0` empieza por un comando «permitido».

### Validación de Comandos

- ✅ **Whitelist estricta** de comandos permitidos
- ✅ **Sandboxing** para ejecución segura
- ✅ **Logging completo** de todas las acciones
- ✅ **Aprobación humana** para comandos destructivos
- ✅ **Rate limiting** para evitar loops infinitos

### Protección de Datos Sensibles

```python
import re

def sanitize_logs(logs: str) -> str:
    """Remueve información sensible de logs antes de enviar a LLM."""
    
    # Remover tokens de API
    logs = re.sub(r'token["\s:=]+[\w\-\.]+', 'token=REDACTED', logs, flags=re.IGNORECASE)
    
    # Remover passwords
    logs = re.sub(r'password["\s:=]+\S+', 'password=REDACTED', logs, flags=re.IGNORECASE)
    
    # Remover IPs privadas (opcional, depende del caso)
    logs = re.sub(r'\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '10.x.x.x', logs)
    logs = re.sub(r'\b192\.168\.\d{1,3}\.\d{1,3}\b', '192.168.x.x', logs)
    
    # Remover emails
    logs = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', 'email@REDACTED', logs)
    
    return logs
```

## Referencias

- [Ollama: API (parámetros en `options`)](https://github.com/ollama/ollama/blob/main/docs/api.md)
- [Kubernetes: ciclo de vida del pod (fases frente a CrashLoopBackOff)](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)
- [Python: shlex](https://docs.python.org/3/library/shlex.html)
- [ELK Stack](https://www.elastic.co/what-is/elk-stack)
- [Prometheus + Grafana](https://prometheus.io/)
- [Kubernetes Logging](https://kubernetes.io/docs/concepts/cluster-administration/logging/)
- [Kubernetes Troubleshooting Guide](https://kubernetes.io/docs/tasks/debug/)
- [ELK Stack for Log Analysis](https://www.elastic.co/elastic-stack)
- [Prometheus Monitoring](https://prometheus.io/docs/introduction/overview/)
- [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

## 📚 Próximos Pasos

Después de implementar análisis de logs, considera:

1. **[Prompt Engineering](prompt_engineering.md)** - Técnicas para mejores diagnósticos
2. **[Monitoreo de LLMs](monitoreo_llms.md)** - Métricas del sistema de análisis
3. **[Fine-tuning](fine_tuning_basico.md)** - Personalizar para tus sistemas específicos

---

*¿Has usado LLMs para troubleshooting? Comparte tus experiencias y casos de uso en los comentarios.*