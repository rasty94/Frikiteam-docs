---
title: "Tres cerrojos para un clúster de Kubernetes recién instalado"
description: "Pod Security Admission, NetworkPolicies y permisos mínimos: por dónde empezar a cerrar un clúster y qué se rompe al hacerlo."
updated: 2026-12-26
---

Acabas de montar un clúster, despliegas tu primera aplicación y todo funciona a la primera. Funciona, entre otras cosas, porque casi nada se lo impide: un pod puede hablar con cualquier otro y, si la imagen arranca como `root`, nadie protesta.

Cerrar un clúster entero da para un libro. Si tienes que elegir por dónde empezar, yo empezaría por tres cosas que vienen con Kubernetes: qué puede hacer un pod, con quién puede hablar y qué puede pedirle a la API.

## Qué puede hacer un pod

Kubernetes define tres niveles, los [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/): `privileged`, `baseline` y `restricted`. Se aplican con etiquetas en el namespace, sin instalar nada.

No empieces exigiendo. Antes pregunta qué se rompería:

```bash
kubectl label --dry-run=server --overwrite ns --all \
  pod-security.kubernetes.io/enforce=baseline
```

El `--dry-run=server` no cambia nada, pero te devuelve un aviso por cada namespace con pods que incumplen. Cuando esté limpio, exige `baseline` y deja `restricted` en modo aviso mientras corriges el resto:

```bash
kubectl label --overwrite ns produccion \
  pod-security.kubernetes.io/enforce=baseline \
  pod-security.kubernetes.io/warn=restricted
```

`enforce` rechaza los pods nuevos y no toca los que ya corren, así que el susto puede llegar días después, en el siguiente despliegue.

Para pasar `restricted`, un contenedor necesita como mínimo esto:

```yaml
securityContext:
  runAsNonRoot: true
  allowPrivilegeEscalation: false
  capabilities:
    drop: ["ALL"]
  seccompProfile:
    type: RuntimeDefault
```

La imagen tiene que saber funcionar sin `root`. Muchas imágenes oficiales no lo hacen tal cual, y ahí está casi todo el trabajo.

## Con quién puede hablar

Por defecto, con todo el mundo. Lo habitual es cortar todo en el namespace y abrir lo necesario. Antes de aplicarlo, confirma que tu plugin de red [hace cumplir las NetworkPolicies](https://kubernetes.io/docs/concepts/services-networking/network-policies/): si no, el objeto se crea igual y no filtra nada.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: cerrar-todo
  namespace: produccion
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: permitir-dns
  namespace: produccion
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
    - to:
        - namespaceSelector: {}
      ports:
        - { protocol: UDP, port: 53 }
        - { protocol: TCP, port: 53 }
```

La segunda es la que se olvida. Sin ella nada resuelve nombres y los errores que ves hablan de conexiones, no de DNS. Fíjate también en que has cortado los dos sentidos: para que el frontend llegue al backend hacen falta una regla de salida en el primero y otra de entrada en el segundo.

## Qué puede pedirle a la API

Cada pod recibe por defecto el token de una *ServiceAccount*. Si tu aplicación no habla con la API de Kubernetes, que es lo normal, quítaselo:

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: mi-app
  namespace: produccion
automountServiceAccountToken: false
```

Usa esa cuenta en el `serviceAccountName` del Deployment. Si sí necesita la API, dale un `Role` limitado a su namespace y a los recursos concretos. Cuidado con los Secrets: el permiso `list` [ya permite leer su contenido](https://kubernetes.io/docs/concepts/security/rbac-good-practices/), no solo ver los nombres.

Para saber qué puede hacer una cuenta ahora mismo, pregúntaselo al clúster:

```bash
kubectl auth can-i --list -n produccion \
  --as=system:serviceaccount:produccion:mi-app
```

## Lo que queda fuera

Con esto no tienes un clúster seguro, tienes uno que ya no está abierto de par en par. Faltan el cifrado de Secrets, el escaneo de imágenes, la auditoría de la API y las políticas propias con Kyverno o Gatekeeper. Yo no metería un motor de políticas hasta que Pod Security se te quede corto.

Estos ejemplos están contrastados con la documentación y sin probar en un clúster. Ensáyalos en uno de pruebas.

## Para seguir

La [página completa de seguridad en Kubernetes](https://docs.frikiteam.es/doc/cybersecurity/kubernetes_security/) recorre RBAC, secretos, escaneo y auditoría. Para escanear lo que ya tienes desplegado está [Trivy Operator](trivy_operator.md).
