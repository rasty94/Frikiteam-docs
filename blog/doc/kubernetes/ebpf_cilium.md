---
title: "Saber qué política está cortando tu tráfico en Kubernetes con Cilium"
description: "Un pod no llega a otro y no hay ningún log que lo explique. Cómo usar Hubble para ver los descartes y escribir políticas de red a partir de ellos."
updated: 2026-12-26
---

Un pod deja de llegar a otro. Puede ser el DNS, una `NetworkPolicy`, el `Service` o la tabla de `iptables` del nodo, y ninguno de los cuatro te lo va a decir. Una política que bloquea tráfico con las herramientas estándar no deja un rastro que puedas consultar.

[Cilium](https://docs.cilium.io/en/stable/) cambia eso. Es un CNI que decide el tráfico dentro del kernel con eBPF (programas pequeños que el kernel verifica antes de ejecutar) y, como pasa todo por ahí, puede contarte qué ha dejado pasar y qué ha tirado. Para mí esa es la razón para instalarlo, por encima del rendimiento.

## Antes de instalar

Mira `uname -r` en cada nodo. Los [requisitos actuales](https://docs.cilium.io/en/stable/operations/system_requirements/) piden un kernel 5.10 o posterior (o equivalente, como el 4.18 de RHEL 8.10), y algunas funciones piden más. Los kernels viejos de ciertas imágenes cloud o de un NAS se quedan fuera.

La otra condición es que Cilium no convive con el CNI que tengas. Flannel o Calico se quitan antes; en k3s, el servidor se arranca con `--flannel-backend=none --disable-network-policy`.

Con eso, el camino corto es el CLI:

```bash
cilium install
cilium status --wait
cilium connectivity test
```

El último comando despliega pods temporales y prueba la red de verdad, así que tarda unos minutos. Si trabajas con GitOps, usa el chart de Helm y fija la versión: los nombres de los valores cambian entre versiones menores.

## Primero mirar, luego prohibir

Activa Hubble antes de escribir ninguna política. Escribir reglas a partir de flujos que has visto sale mucho mejor que escribirlas de memoria.

```bash
cilium hubble enable --ui
cilium hubble port-forward &
hubble observe --namespace apps --follow
```

Cada línea dice quién habla con quién, por qué puerto y con qué veredicto: `FORWARDED` o `DROPPED`. Con `--verdict DROPPED` te quedas solo con lo que se ha cortado, que es lo que vas a mirar casi siempre.

## Cerrar la puerta y abrir lo justo

Un namespace sin políticas lo permite todo. Lo sensato es negarlo todo primero, y para eso basta la política estándar de Kubernetes:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: apps
spec:
  podSelector: {}
  policyTypes:
    - Ingress
    - Egress
```

En cuanto la aplicas, los pods ni siquiera resuelven nombres. Ahora supón que tu `backend` solo necesita salir a una API externa. La política estándar no sabe de dominios, así que aquí entra la de Cilium:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: backend-egress
  namespace: apps
spec:
  endpointSelector:
    matchLabels:
      app: backend
  egress:
    # 1) Permitir DNS y que Cilium observe las respuestas
    - toEndpoints:
        - matchLabels:
            k8s:io.kubernetes.pod.namespace: kube-system
            k8s:k8s-app: kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: ANY
          rules:
            dns:
              - matchPattern: "*"
    # 2) Salida solo a este dominio
    - toFQDNs:
        - matchName: "api.example.com"
      toPorts:
        - ports:
            - port: "443"
              protocol: TCP
```

El bloque `rules.dns` es el que más se olvida. Cilium averigua las IP de `api.example.com` leyendo las respuestas DNS, y sin esa regla no tiene de dónde sacarlas, así que descarta todo. Ten presente también que filtra por lo que resolvió el DNS, no mira dentro del TLS.

## Cuando algo sigue sin pasar

Reproduce el fallo con `hubble observe --namespace apps --verdict DROPPED --follow` abierto en otra terminal. La línea que aparezca es, literalmente, la regla que te falta. Si el destino es `kube-dns`, falta la de DNS; si es una IP de fuera, una de salida.

Si no aparece nada raro y aun así la política no hace lo que esperas, revisa las etiquetas con `kubectl get pod --show-labels -n apps`. Un `endpointSelector` con una etiqueta mal escrita no selecciona ningún pod y tampoco protesta. Los manifiestos de arriba no están probados en un clúster; aplícalos primero en un namespace de pruebas.

Las peticiones HTTP (método y ruta) solo se ven cuando hay una regla L7 sobre ese puerto. Las anotaciones de visibilidad que aparecen en tutoriales antiguos [se eliminaron en Cilium 1.17](https://docs.cilium.io/en/stable/observability/visibility/). Y una regla L7 no solo observa: también restringe, y manda el tráfico por un proxy Envoy que añade latencia. Ponla donde quieras de verdad limitar qué se puede pedir.

## Lo que yo dejaría para después

Cilium puede además [sustituir a kube-proxy](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/), y es donde está la mejora de rendimiento, porque deja de recorrer reglas de `iptables` una a una. No lo haría el primer día: hay que decirle la dirección real del API server y retirar kube-proxy, y prefiero cambiar una cosa cada vez. Si lo que buscas es mTLS o despliegues canary, mira antes la comparativa de [service mesh](service_mesh.md).

## Para seguir

- [eBPF y Cilium en la documentación](https://docs.frikiteam.es/doc/kubernetes/ebpf_cilium/), con la sustitución de kube-proxy, reglas L7, Tetragon y herramientas eBPF para un host suelto
- [Seguridad en Kubernetes](../cybersecurity/kubernetes_security.md), para las políticas estándar y RBAC
