---
title: "Si entran en un contenedor, que no puedan seguir: tres cierres en Kubernetes"
description: "Mínimo privilegio y defensa en capas aplicados a un Deployment: qué puede hacer el contenedor, qué puede pedir al API y con quién puede hablar."
updated: 2026-12-26
---

Una aplicación tuya tiene un fallo y alguien consigue ejecutar comandos dentro de su contenedor. A partir de ahí, lo que importa es cuánto puede hacer desde dentro. En muchos clusters la respuesta es bastante, porque nadie cambió los valores de serie.

Los principios de siempre (capas, mínimo privilegio, no fiarse de nadie por estar dentro de la red) se concretan en tres preguntas sobre ese contenedor.

## Qué puede hacer en su propia máquina

Un contenedor que corre como root y puede escalar privilegios facilita mucho el siguiente paso. Se corrige en el propio Deployment:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: web
          image: nginxinc/nginx-unprivileged:stable-alpine
          ports:
            - containerPort: 8080
          securityContext:
            allowPrivilegeEscalation: false
            capabilities:
              drop: ["ALL"]
```

La imagen importa. Con `runAsNonRoot`, una imagen pensada para arrancar como root no levanta, y por eso el ejemplo usa la variante sin privilegios de Nginx, que escucha en el 8080.

## Qué puede pedirle al API

La línea `automountServiceAccountToken: false` del ejemplo responde a esto. Por defecto, cada pod [recibe montado un token](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) para hablar con el API de Kubernetes. Un servidor web no lo necesita, así que no se lo des.

Si una aplicación sí usa el API, que tenga su propia ServiceAccount con un `Role` limitado a su namespace y a los verbos que use. `cluster-admin` para «que funcione ya» es la forma más rápida de convertir un fallo en una web en la pérdida del cluster entero.

## Con quién puede hablar

Sin políticas de red, un pod puede abrir conexiones a cualquier otro del cluster, incluida la base de datos de otro equipo. La salida es denegar todo en el namespace y abrir lo necesario:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: denegar-todo
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: permitir-dns
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
      ports:
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
```

La segunda política no es opcional: si cortas la salida sin permitir DNS, las aplicaciones dejan de resolver nombres y parece que se ha caído todo. Después tendrás que añadir una regla por cada conexión legítima, empezando por quién puede entrar al 8080 de `web`.

Hay una trampa peor. Las NetworkPolicy solo se cumplen si el plugin de red del cluster las implementa. Si no, el API las acepta igual y no filtran nada. Compruébalo intentando una conexión que debería fallar. Prueba también lo que debería seguir funcionando: a mí una NetworkPolicy me ha cortado tráfico que hacía falta.

## Por dónde empezar sin romper nada

No apliques las tres cosas a todo a la vez. Elige un servicio expuesto a internet, en un namespace de pruebas, y ve en este orden: token, `securityContext` y red. Cada paso rompe cosas distintas y así sabes cuál ha sido.

Ninguno de estos cierres sustituye a actualizar la aplicación vulnerable. Lo que hacen es que el fallo se quede donde ocurrió.

## Para seguir

La [página de principios de seguridad](https://docs.frikiteam.es/doc/cybersecurity/principios_seguridad/) recoge las capas y el checklist completo. Para ir más allá de la red plana, [Zero Trust en práctica](zero_trust.md).
