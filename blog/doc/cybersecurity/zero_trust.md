---
title: "Zero Trust en Kubernetes: que solo el frontend pueda hablar con la API"
description: "Un caso pequeño para empezar: identidad con mTLS, una autorización por servicio y una NetworkPolicy que no te corte el DNS."
updated: 2026-12-26
---

En un clúster recién montado, cualquier pod puede llamar a cualquier otro. Si alguien compromete un contenedor secundario, desde ahí llega a tu API igual que llega el frontend, y la API no tiene forma de notar la diferencia.

Zero Trust, dicho sin ceremonia, es dejar de fiarse de una petición solo porque viene de dentro. El [NIST lo describe así](https://csrc.nist.gov/pubs/sp/800/207/final): el acceso se decide por identidad y en cada petición, no por la red en la que estás. Aplicarlo entero es un proyecto largo. Aquí cerramos un solo camino: en el namespace `prod`, a la API solo le habla el frontend.

## Saber quién llama

Una IP de pod cambia en cada despliegue, así que no sirve como identidad. Una malla como Istio da a cada carga un certificado ligado a su cuenta de servicio y cifra el tráfico entre ellas con mTLS. Para eso los dos pods tienen que estar dentro de la malla, con su sidecar o en modo ambient.

Por defecto Istio acepta también tráfico sin cifrar. Se cambia así:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: prod
spec:
  mtls:
    mode: STRICT
```

Antes de aplicarlo, comprueba que todo lo que llama a servicios de `prod` está en la malla. Lo que no lo esté dejará de poder conectar en cuanto entre `STRICT`.

## Decidir quién pasa

Con identidad ya puedes escribir la regla. Necesitas que el frontend use una cuenta de servicio propia, aquí `frontend`, y no la `default` que comparte con todo lo demás.

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: allow-frontend-to-api
  namespace: prod
spec:
  selector:
    matchLabels:
      app: api
  rules:
  - from:
    - source:
        principals: ["cluster.local/ns/prod/sa/frontend"]
    to:
    - operation:
        ports: ["8080"]
```

Fíjate en el formato del [principal](https://istio.io/latest/docs/reference/config/security/authorization-policy/): sin `spiffe://` delante y con el dominio de confianza de la malla, que por defecto es `cluster.local`. Si lo escribes mal no da error, simplemente no coincide y el frontend se queda fuera. Y al existir una regla que permite, todo lo que no encaje en ella se deniega.

## Cerrar también la red

La autorización anterior la aplica el sidecar. Una `NetworkPolicy` la aplica el plugin de red, por debajo, y sigue en pie si un pod se salta la malla. Necesitas un plugin que [las implemente](https://kubernetes.io/docs/concepts/services-networking/network-policies/); si no, el objeto se crea y no hace nada.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend-to-api
  namespace: prod
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes: [Ingress, Egress]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: frontend
    ports:
    - protocol: TCP
      port: 8080
  egress:
  - to:
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 443
    - protocol: TCP
      port: 15012   # istiod: el sidecar pide aquí sus certificados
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

El bloque de salida es donde se rompen las cosas. En cuanto restringes `Egress`, todo lo que no nombres se corta, incluido el DNS. Y con Istio, también el puerto 15012 por el que el sidecar habla con el plano de control. Si tu API llama a una base de datos, añade su puerto antes de aplicar nada.

## Comprobar que cierra

Aplica esto primero en un entorno de pruebas. Luego haz dos llamadas: una desde el frontend, que tiene que funcionar, y otra desde un pod cualquiera del mismo namespace, que tiene que fallar. La segunda es la que importa. Una política que nadie ha visto denegar algo es una suposición.

## Lo que dejaría para después

SPIRE emite identidades a cargas que no viven solo en Kubernetes, y Gatekeeper o Kyverno rechazan despliegues que no cumplen tus normas. Los dos tienen sentido, pero no el primer día. Con un par de servicios, la identidad que ya trae la malla te basta. Añade SPIRE cuando tengas que identificar algo que la malla no cubre.

Y si todavía no usas ninguna malla, empieza por la `NetworkPolicy`. Es menos fina, porque filtra por etiquetas y puertos sin saber quién es nadie, pero no requiere instalar nada más que un plugin de red que la respete.

## Para seguir

Las identidades con SPIFFE/SPIRE y las políticas de admisión están en la [página completa de la documentación](https://docs.frikiteam.es/doc/cybersecurity/zero_trust/). De dónde salen estos principios, en [Principios de Seguridad](principios_seguridad.md).

Manifiestos sin probar en un clúster: hazlo tú en uno de pruebas antes de llevarlos a producción.
