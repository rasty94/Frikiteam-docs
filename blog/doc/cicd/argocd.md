---
title: "Cambias Git y el clúster obedece: tu primera aplicación en Argo CD"
description: "Instalar Argo CD, apuntarlo a un repositorio y entender qué borra y qué deshace antes de activar la sincronización automática."
updated: 2026-12-26
---

Alguien hizo `kubectl apply` desde su portátil, otro editó un Deployment a mano durante una incidencia y el repositorio de manifiestos ya no se parece a lo que está corriendo. Nadie sabe cuál de las dos versiones es la buena.

Argo CD cierra ese hueco. Vive dentro del clúster, lee un repositorio Git, compara con lo que hay y lo iguala. Cambiar producción pasa a ser fusionar un commit.

## Instalarlo

```bash
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.7/manifests/install.yaml
```

El `--server-side` hace falta porque algunas definiciones de Argo CD son demasiado grandes para un `apply` normal, como explica su [guía de instalación](https://argo-cd.readthedocs.io/en/stable/getting_started/). La 3.6.7 es la última publicada a 26 de diciembre de 2026; fija siempre una versión en lugar de seguir `stable`.

Para entrar, abre un túnel y saca la contraseña inicial del usuario `admin`:

```bash
kubectl port-forward svc/argocd-server -n argocd 8080:443
kubectl -n argocd get secret argocd-initial-admin-secret \
  -o jsonpath="{.data.password}" | base64 -d
```

La interfaz queda en `https://localhost:8080`, con un certificado propio que el navegador no conocerá. Cambia la contraseña y borra ese Secret.

## Decirle qué desplegar

Una `Application` une un origen en Git con un destino en el clúster. Guárdala como `app.yaml`:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: my-app
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/myorg/gitops-repo
    targetRevision: main
    path: overlays/prod
  destination:
    server: https://kubernetes.default.svc
    namespace: prod
  syncPolicy:
    syncOptions:
      - CreateNamespace=true
```

Aplícala con `kubectl apply -f app.yaml`. Si el repositorio es privado, antes hay que registrar sus credenciales en Argo CD.

Tal como está, no toca nada solo. La aplicación aparece como `OutOfSync`, puedes mirar las diferencias y pulsar `Sync`. Haría así las primeras veces, sobre todo si vas a adoptar algo que ya está en marcha: esa vista de diferencias te enseña cuánto se había separado el clúster de Git.

## Soltarle las manos

Cuando las diferencias dejen de sorprenderte, añade `automated` dentro de `syncPolicy`:

```yaml
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
```

Conviene saber qué concede cada línea, porque por defecto [la sincronización automática es prudente](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/). `prune` le permite borrar del clúster lo que desaparezca de Git. Un fichero eliminado o movido por error se convierte en un recurso borrado, así que protege `main` con revisiones. `selfHeal` revierte lo que alguien cambie a mano. Ese `kubectl edit` de madrugada durará unos segundos, y el equipo tiene que saberlo antes de la próxima incidencia.

También cambia la vuelta atrás: con la sincronización automática activa no se puede usar el rollback de Argo CD. Se deshace con `git revert`, que además deja escrito qué pasó.

Argo CD revisa el repositorio cada pocos minutos. Si la espera molesta, un webhook desde tu servidor Git a `/api/webhook` lo avisa al momento; protégelo con un secreto si la instancia es pública.

## Antes de meter la segunda

El proyecto `default` permite desplegar desde cualquier repositorio a cualquier namespace. Para varios equipos o entornos, crea un `AppProject` que limite orígenes y destinos. Y no guardes secretos en claro en ese repositorio: decide cómo los vas a [cifrar o traer de fuera](../cybersecurity/secrets_gitops.md) antes de que haga falta el primero.

Estos manifiestos están contrastados con la documentación y sin probar en un clúster. Empieza por uno que puedas romper.

## Para seguir

La estructura de carpetas con bases y overlays, los proyectos y los fallos habituales están en la [página de Argo CD de la documentación](https://docs.frikiteam.es/doc/cicd/argocd/).
