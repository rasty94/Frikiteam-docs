---
title: "Probes en Kubernetes: que un arranque lento no acabe en un bucle de reinicios"
description: "Qué pregunta hace cada probe, cómo ajustar los tiempos y por qué la liveness no debe mirar la base de datos."
updated: 2026-12-26
---

Despliegas una versión nueva y el pod entra en bucle: arranca, se reinicia, vuelve a arrancar. Los logs no muestran ningún fallo, solo una aplicación que estaba cargando cuando la mataron. La culpa es de una comprobación de salud que tenía más prisa que ella.

Kubernetes tiene tres comprobaciones y cada una responde a una pregunta distinta. Confundirlas es lo que produce estos bucles.

## Tres preguntas

La **readiness** pregunta si el contenedor puede recibir tráfico ahora. Si dice que no, el pod sale de los endpoints del Service y nada más: sigue vivo y vuelve cuando responda.

La **liveness** pregunta si está atascado sin remedio. Si dice que no, el kubelet mata el contenedor y lo reinicia. Es la peligrosa.

La [**startup**](https://kubernetes.io/docs/concepts/workloads/pods/probes/) pregunta si ya ha terminado de arrancar. Hasta que responde que sí, las otras dos no se ejecutan.

## Las tres juntas

```yaml
containers:
  - name: mi-app
    image: registry.example.com/mi-app:1.0
    startupProbe:
      httpGet:
        path: /health
        port: 8080
      periodSeconds: 5
      failureThreshold: 30
    livenessProbe:
      httpGet:
        path: /health
        port: 8080
      periodSeconds: 10
      timeoutSeconds: 3
      failureThreshold: 3
    readinessProbe:
      httpGet:
        path: /ready
        port: 8080
      periodSeconds: 10
      timeoutSeconds: 3
      failureThreshold: 2
```

El tiempo de arranque que toleras es `periodSeconds` por `failureThreshold`: aquí, 150 segundos. Si la aplicación arranca antes, la liveness empieza antes.

Mucha gente resuelve el arranque lento con un `initialDelaySeconds` grande en la liveness. Funciona, pero es una apuesta fija: si te quedas corto, bucle; si te pasas, un contenedor colgado tarda más en detectarse. Yo usaría la startup.

Ojo con los valores por defecto. Si no pones nada, `timeoutSeconds` es 1 segundo, y una aplicación cargada puede tardar más que eso sin estar rota.

Si tu servicio no habla HTTP, tienes `tcpSocket`, que se conforma con que el puerto acepte la conexión, y `exec`, que ejecuta un comando dentro del contenedor y espera un código de salida 0.

## Lo que no debe mirar la liveness

Es tentador que `/health` compruebe la base de datos, porque así la comprobación es «de verdad». Piensa en lo que pasa cuando la base de datos se cae cinco minutos: todos los pods fallan la liveness, Kubernetes los reinicia todos y, al volver la base de datos, se encuentra una estampida de arranques. Reiniciar tu aplicación no arregla la base de datos.

La liveness debe mirar solo el propio proceso. La [documentación avisa](https://kubernetes.io/docs/concepts/workloads/pods/probes/) de que una liveness mal planteada puede provocar fallos en cascada.

Las dependencias, si acaso, van en la readiness, y con cuidado. Si todas las réplicas dependen de lo mismo, todas saldrán del Service a la vez y el usuario no recibirá ni tu página de error. Para una dependencia compartida suele ser mejor seguir en servicio y devolver un error claro.

## Cuando ya está fallando

Empieza por los eventos, que dicen qué probe falla y con qué respuesta, y por los logs del contenedor anterior, el que murió:

```bash
kubectl describe pod <pod>
kubectl logs <pod> --previous
```

Para probar el endpoint a mano sin depender de que la imagen traiga `curl`:

```bash
kubectl port-forward pod/<pod> 8080:8080
curl -v http://localhost:8080/health
```

Si el pod está en `CrashLoopBackOff` y los eventos no mencionan ninguna probe, deja los tiempos como están: la aplicación se cae sola.

Sin probar en un clúster: contrastado con la documentación de Kubernetes.

## Para seguir

La [página de probes de la documentación](https://docs.frikiteam.es/doc/kubernetes/probes/) tiene la tabla de problemas habituales. Si aún estás montando tu primer despliegue, empieza por [Kubernetes desde cero](kubernetes_base.md).
