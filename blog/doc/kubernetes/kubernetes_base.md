---
title: "Kubernetes desde cero: despliega una aplicación y aprende a ver por qué no arranca"
description: "Un Deployment, un Service y cuatro comandos para entender qué hace Kubernetes y dónde mirar cuando algo se queda a medias."
updated: 2026-12-26
---

Tienes una aplicación en un contenedor y la arrancas con `docker run`. Una noche el proceso muere, o se reinicia la máquina, y te enteras porque alguien te escribe. Quieres que algo la vigile y la vuelva a levantar.

Las políticas de reinicio de Docker ya cubren parte de eso en una sola máquina. Kubernetes va más lejos: tú describes qué quieres que haya en funcionamiento y él se encarga de que siga siendo así, también repartido entre varios servidores. El precio es aprender un puñado de piezas. Para empezar bastan tres.

## Un sitio donde probar

Para aprender no necesitas tres servidores. [kind](https://kind.sigs.k8s.io/docs/user/quick-start/) monta un clúster dentro de Docker en tu equipo:

```bash
kind create cluster
kubectl get nodes
```

`kubectl` es el cliente con el que le hablas al clúster. Cuando el nodo aparezca como `Ready`, sigue.

## Pods, Deployments y Services

Un **pod** es la unidad que Kubernetes ejecuta: uno o varios contenedores que comparten red. Casi nunca creas pods sueltos, porque si uno se borra o su nodo desaparece, nadie lo repone.

De reponerlos se encarga un **Deployment**. Le dices cuántas copias quieres y con qué imagen. Como esos pods van y vienen con nombres e IP distintos, delante pones un **Service**, que da una dirección estable. Guarda esto como `web.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
        - name: nginx
          image: nginx:stable
          ports:
            - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web
  ports:
    - port: 80
      targetPort: 80
```

Lo que une las piezas son las etiquetas. El Service manda tráfico a los pods que llevan `app: web`, y si escribes mal esa palabra no verás ningún error: simplemente no habrá nadie detrás.

## Aplicar y mirar

```bash
kubectl apply -f web.yaml
kubectl get pods
kubectl port-forward service/web 8080:80
```

Con el último comando en marcha, `http://localhost:8080` enseña la página de Nginx.

Ahora borra un pod con `kubectl delete pod <nombre>` y vuelve a listar. Habrá tres otra vez, uno de ellos recién creado. Esa es la idea central: no das órdenes del tipo «arranca un contenedor», declaras un estado y el clúster lo mantiene. Para tener cinco copias, cambia `replicas` en el fichero y vuelve a aplicarlo. Puedes usar `kubectl scale`, pero entonces el fichero deja de decir la verdad.

El Service no es de tipo `LoadBalancer` a propósito. Ese tipo necesita que alguien proporcione el balanceador, normalmente tu proveedor de nube, y en un clúster local se quedará esperando. Para publicar HTTP de verdad mirarás Ingress o Gateway API más adelante.

## Cuando no arranca

La columna `STATUS` de `kubectl get pods` te dice por dónde empezar. `Pending` significa que el pod no se ha podido colocar, a menudo por falta de CPU o memoria. `ImagePullBackOff`, que no consigue descargar la imagen: nombre, etiqueta o credenciales. `CrashLoopBackOff`, que el contenedor arranca y se cae.

Para los dos primeros la explicación está en los eventos, al final de `describe`. Para el tercero, en lo que escribió el contenedor antes de morir:

```bash
kubectl describe pod <nombre>
kubectl logs <nombre> --previous
```

Cuando termines, `kind delete cluster` lo borra todo.

Los manifiestos y comandos están sin probar en una máquina; se han revisado contra la documentación.

## Para seguir

La [página de Kubernetes de la documentación](https://docs.frikiteam.es/doc/kubernetes/kubernetes_base/) repasa la arquitectura del clúster y los conceptos que han quedado fuera. El siguiente paso práctico son las [probes](probes.md), y para un clúster en casa, [k3s con Ingress y cert-manager](k3s_ingress_certmanager.md).
