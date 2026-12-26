---
title: "Que te enteres cuando alguien abre una shell dentro de un contenedor"
description: "Falco en Kubernetes en tres pasos: instalarlo, provocar una alerta a propósito y hacer que te llegue donde la veas."
updated: 2026-12-26
---

Tus métricas dicen que el servicio responde y los logs no tienen errores. Mientras tanto, alguien podría estar dentro de un contenedor mirando variables de entorno, y nada de eso aparecería, porque la aplicación no sabe que está pasando.

Para verlo hace falta mirar lo que los procesos le piden al kernel. Eso hace [Falco](https://falco.org/docs/): observa las llamadas al sistema en cada nodo, las compara con un conjunto de reglas y avisa. Avisa, no bloquea. Conviene tenerlo claro desde el principio.

## Instalarlo

Necesitas un clúster con nodos Linux de kernel razonablemente reciente y Helm:

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm install falco falcosecurity/falco \
  --namespace falco --create-namespace \
  --set tty=true

kubectl get pods -n falco
```

Se despliega como DaemonSet, así que verás un pod por nodo. El `tty=true` hace que las alertas salgan en los logs al momento, sin esperar a que se llene un búfer.

## Provocar una alerta

Una herramienta de detección que nunca has visto saltar es una suposición. Así que hazla saltar. Crea un despliegue de prueba y entra en él:

```bash
kubectl create deployment nginx --image=nginx
kubectl exec -it deploy/nginx -- sh
```

Escribe `exit` y mira lo que ha registrado Falco:

```bash
kubectl logs -n falco -l app.kubernetes.io/name=falco -c falco | grep -i shell
```

Deberías encontrar una alerta de la regla `Terminal shell in container`, que viene entre [las reglas de serie](https://github.com/falcosecurity/rules/blob/main/rules/falco_rules.yaml), con el pod, el usuario y el comando. No has tenido que escribir nada.

## Que te llegue

Una alerta en el log de un pod no la lee nadie. Falcosidekick recoge los eventos de Falco y los reenvía, y viene como dependencia del mismo chart. Para Slack:

```bash
helm upgrade falco falcosecurity/falco --namespace falco --reuse-values \
  --set falcosidekick.enabled=true \
  --set falcosidekick.config.slack.webhookurl="$SLACK_WEBHOOK"
```

El webhook es un secreto: quien lo tenga puede escribir en tu canal. Ponlo en una variable y no lo subas a Git dentro de un `values.yaml`.

Repite el `kubectl exec` y comprueba que el mensaje llega. Si usas Alertmanager, el mismo Falcosidekick sabe hablar con él.

## El ruido

Aquí es donde se abandonan estas cosas. Instalas, entran avisos de tareas que son normales en tu entorno (un trabajo que abre una shell, un agente que lee ficheros sensibles), silencias el canal y a la semana no mira nadie.

Dedica los primeros días a leer lo que salta. Cada vez que algo sea legítimo, añade una excepción concreta, para ese contenedor y ese proceso, en tus propias reglas (`customRules` en el chart). No edites el fichero de reglas original, porque se sustituye al actualizar. Y no desactives una regla entera por un solo caso.

Cuando algo salte de verdad, deberías saber de antemano quién lo mira y qué hace primero. Sin eso tienes un registro muy detallado de lo que no atendiste.

## Y los servidores que no son Kubernetes

Para máquinas normales la herramienta habitual es Wazuh: un agente en cada equipo y un servidor central que correlaciona inicios de sesión, cambios en ficheros y vulnerabilidades. Si vas a instalarlo, ten en cuenta que [Wazuh 5.0 cambia el formato de las reglas y de la configuración](https://documentation.wazuh.com/current/migration-guide/index.html) respecto a la rama 4.x, así que muchos tutoriales que encuentres no valdrán tal cual.

Los pasos están contrastados con el chart y las reglas oficiales, pero no probados en un clúster.

## Para seguir

Cuando salte algo de verdad, ten a mano el [playbook de respuesta a incidentes](respuesta_incidentes.md). Reglas propias, métricas para Prometheus y Wazuh paso a paso están en la [página de monitorización de seguridad de la documentación](https://docs.frikiteam.es/doc/cybersecurity/monitoreo_seguridad/).
