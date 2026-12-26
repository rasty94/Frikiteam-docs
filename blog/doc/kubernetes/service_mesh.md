---
title: "¿Te hace falta un service mesh? Cómo saberlo y cuál elegir si la respuesta es sí"
description: "Qué resuelve de verdad un mesh, en qué casos sobra y cómo decidir entre Istio, Linkerd y Cilium."
updated: 2026-12-26
---

Tienes decenas de microservicios hablando entre ellos en texto plano. Un equipo quiere mandar el 5 % del tráfico a una versión nueva, otro pregunta por qué el checkout tarda tanto y seguridad exige cifrado dentro del clúster. Alguien dice: «Pongamos un service mesh».

Puede que tenga razón. Pero es la pieza de infraestructura que más veces he visto instalar sin que nadie supiera exactamente qué problema estaba resolviendo, así que conviene preguntárselo antes.

## Qué hace

Un mesh pone un proxy en el camino entre tus servicios y aplica ahí lo que si no tendrías que programar en cada uno. Cifra e identifica las dos puntas con mTLS y renueva los certificados. Mide peticiones, errores y latencia entre cada par de servicios sin tocar el código. Reparte tráfico por porcentajes. Reintenta y corta por tiempo.

Lo que no hace es arreglar una aplicación lenta. Tampoco te da trazas completas: si tu código no reenvía la cabecera `traceparent` de la petición que entra a las que salen, las trazas saldrán cortadas.

## Cuándo no lo pondría

Si tienes un puñado de servicios y conoces sus llamadas de memoria, el mesh añade más de lo que quita. Lo mismo si todo está en un solo lenguaje y una librería compartida ya te da reintentos y timeouts.

Muchas veces el requisito es más pequeño de lo que suena. Si es «que el frontend solo hable con la API», eso es una [NetworkPolicy](../cybersecurity/kubernetes_security.md). Si es «TLS y rutas para entrar desde fuera», es un Ingress o Gateway API. Si es «que el tráfico vaya cifrado», sin exigir identidad por servicio, el cifrado WireGuard de tu red de pods (Cilium y Calico lo tienen) cuesta bastante menos.

Y la condición que más pesa: alguien tiene que ser su dueño. Con un mesh, un error 503 puede venir de la aplicación, de cualquiera de los dos proxies, de un timeout, de un certificado o de una política mal escrita. Si nadie va a actualizarlo y saber depurarlo, no lo instales.

## Cuál, si la respuesta es sí

**Linkerd** es por donde yo empezaría. El mTLS entre pods con proxy viene activado sin configurar nada, usa un proxy pequeño escrito en Rust y tiene pocos conceptos. Antes de elegirlo, mira su [política de versiones](https://linkerd.io/releases/): el proyecto abierto publica versiones *edge*, y las estables llegan a través de distribuciones de terceros como la de Buoyant.

**Istio en modo ambient** es la opción si necesitas reglas de enrutado y autorización finas. No mete un contenedor en cada pod: un agente por nodo, `ztunnel`, se ocupa del cifrado, y solo donde pides funciones HTTP despliegas un proxy adicional, el *waypoint*.

**Cilium** tiene sentido si ya es el plugin de red del clúster. Cifra con WireGuard o IPsec, observa con Hubble y reparte tráfico entre servicios mediante [GAMMA](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gamma/). Se queda corto en reintentos y en apartar instancias que fallan. Y no cuentes con su autenticación mutua: está [marcada como obsoleta y desaparecerá en la 1.21](https://docs.cilium.io/en/stable/network/servicemesh/mutual-authentication/mutual-authentication/).

Sobre el rendimiento no te voy a dar cifras: dependen de tu tráfico y de tus nodos. Sí cambia dónde pagas. Con un proxy por pod, mil pods son mil proxies; con agentes por nodo, el coste crece con los nodos.

## Probarlo sin comprometerse

Con Istio ambient se puede entrar namespace a namespace:

```bash
istioctl install --set profile=ambient --skip-confirmation
kubectl label namespace mi-app istio.io/dataplane-mode=ambient
istioctl ztunnel-config workloads
```

El último comando confirma qué cargas han quedado dentro. Por defecto se sigue aceptando tráfico sin cifrar de quien no está en el mesh. Cuando las métricas digan que todo llega cifrado, puedes exigirlo:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: mi-app
spec:
  mtls:
    mode: STRICT
```

Si aplicas esto de entrada, cortas al instante a los clientes que no estén en el mesh.

Sin probar en un clúster: los pasos salen de la documentación.

## Para seguir

La [comparativa completa en la documentación](https://docs.frikiteam.es/doc/kubernetes/service_mesh/) tiene la instalación de los tres, políticas de autorización y reparto de tráfico. Antes de instalar nada, la [guía de ambient de Istio](https://istio.io/latest/docs/ambient/getting-started/).
