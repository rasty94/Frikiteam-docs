---
title: "De un k3s recién instalado a tu primera web con HTTPS válido"
description: "Qué pone k3s de serie, cómo añadir cert-manager, por qué probar antes contra staging y dónde mirar cuando el certificado no llega."
updated: 2026-12-26
---

Montas el clúster, despliegas la aplicación, accedes por `http://192.168.1.50:31874` y funciona. Luego quieres un nombre de dominio, el candado y un segundo servicio en el mismo puerto 443, y descubres que Kubernetes no trae nada de eso. En la nube lo pone el proveedor. En tu rack lo pones tú.

k3s te ahorra buena parte del camino, porque ya viene con Traefik como puerta de entrada y con ServiceLB para publicar puertos en el propio nodo. Faltan los certificados.

Antes de empezar necesitas un dominio tuyo y que los puertos 80 y 443 de tu router lleguen al nodo. Si no puedes abrirlos, salta a la parte de DNS.

## El clúster

```bash
curl -sfL https://get.k3s.io | sh -
sudo k3s kubectl get nodes
```

Ese comando ejecuta como root un script descargado, así que léelo antes. Cuando pases del experimento, fija la versión con `INSTALL_K3S_VERSION` para que la misma receta dé el mismo clúster.

Para trabajar desde tu equipo, copia `/etc/rancher/k3s/k3s.yaml`, cambia `127.0.0.1` por la IP del servidor y apunta `KUBECONFIG` a la copia. Ese fichero da control total del clúster: trátalo como una contraseña.

Con un solo nodo no hace falta instalar MetalLB. [ServiceLB](https://docs.k3s.io/networking/networking-services) reserva el 80 y el 443 en la máquina y Traefik reparte por nombre. MetalLB empieza a tener sentido cuando quieres IPs propias para varios servicios o que otro nodo tome el relevo.

## cert-manager

cert-manager pide los certificados, los guarda en un `Secret` y los renueva. Se instala con Helm desde su [registro OCI](https://cert-manager.io/docs/installation/helm/):

```bash
helm install cert-manager oci://quay.io/jetstack/charts/cert-manager \
  --version v1.22.0 \
  --namespace cert-manager --create-namespace \
  --set crds.enabled=true
kubectl get pods -n cert-manager
```

Después hay que decirle quién firma. Eso es un `ClusterIssuer`, y conviene crear dos. Empieza por el de pruebas:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-staging
spec:
  acme:
    server: https://acme-staging-v02.api.letsencrypt.org/directory
    email: tu-correo@ejemplo.com
    privateKeySecretRef:
      name: letsencrypt-staging-account-key
    solvers:
      - http01:
          ingress:
            ingressClassName: traefik
```

El de producción es igual cambiando el nombre y el `Secret` por `letsencrypt-prod`, y el servidor por `https://acme-v02.api.letsencrypt.org/directory`.

El orden importa porque Let's Encrypt [limita cuántas veces puedes pedir](https://letsencrypt.org/docs/rate-limits/), y una configuración mal puesta que reintenta en bucle te puede dejar fuera varios días. Staging tiene mucho más margen. Sus certificados no los acepta ningún navegador, y eso es justo lo que esperas ver en la primera prueba.

## Publicar

```bash
kubectl create deployment whoami --image=traefik/whoami --port=80
kubectl expose deployment whoami --port=80
```

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: whoami
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-staging
spec:
  ingressClassName: traefik
  tls:
    - hosts:
        - whoami.ejemplo.com
      secretName: whoami-tls
  rules:
    - host: whoami.ejemplo.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: whoami
                port:
                  number: 80
```

La anotación une las dos piezas. cert-manager la ve, lee el bloque `tls`, crea un `Certificate` y deja el resultado en `whoami-tls`. Cuando `kubectl get certificate` diga `True`, cambia la anotación a `letsencrypt-prod`, aplica y borra el `Secret` para que se emita el bueno:

```bash
kubectl delete secret whoami-tls
```

Si desde casa no carga y desde el móvil con datos sí, tu router no devuelve el tráfico hacia dentro. Se resuelve con un DNS interno que apunte ese nombre a la IP del nodo.

## Si el certificado no llega

La emisión es una cadena: `Certificate`, `CertificateRequest`, `Order` y `Challenge`. El motivo suele estar en el último eslabón:

```bash
kubectl get certificate,certificaterequest,order,challenge -A
kubectl describe challenge -A
```

Un error de conexión o un 404 casi siempre significa que Let's Encrypt no llega a tu puerto 80: DNS que apunta a otro sitio, redirección sin hacer en el router o un operador que te tiene detrás de CGNAT. Repetir la emisión no lo arregla y gasta cupo.

Para esos casos, o para un comodín, o para servicios que nunca quieres abrir a Internet, existe [DNS-01](https://cert-manager.io/docs/configuration/acme/dns01/). cert-manager crea un registro TXT por la API de tu proveedor, con un token limitado a esa zona.

Si has visto guías con ingress-nginx, no empieces por ahí: el proyecto [anunció su retirada](https://www.kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/) y desde marzo de 2026 ya no recibe correcciones de seguridad.

Los manifiestos se han contrastado con la documentación, sin un clúster de prueba detrás. Y apunta la caducidad en algún monitor, porque Let's Encrypt ya no avisa por correo.

## Para seguir

La [página completa en la documentación](https://docs.frikiteam.es/doc/kubernetes/k3s_ingress_certmanager/) añade MetalLB, más nodos y el solver de Cloudflare. Para entender qué estás pidiendo, mira [certificados TLS](../networking/certificados_tls.md).
