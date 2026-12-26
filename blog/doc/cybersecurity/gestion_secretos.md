---
title: "Dónde guardar las contraseñas de tus despliegues: Secrets, Vault o el gestor de tu nube"
description: "Qué protege de verdad un Secret de Kubernetes, cuándo compensa Vault o AWS Secrets Manager y qué hacer si una clave ya acabó en Git."
updated: 2026-12-26
---

La contraseña de la base de datos está en un `.env`, el `.env` está en el portátil de dos personas y, desde un commit con prisas, también en Git. Funciona todo, y por eso nadie lo toca.

Sacarla de ahí tiene varias respuestas. La buena depende de dónde corren tus cosas y de cuánto estás dispuesto a mantener.

## Si ya se subió a Git

Cambia la contraseña. Borrar el fichero en un commit nuevo la deja en el historial, y reescribir el historial no retira las copias que ya se clonaron. Lo primero es que esa clave deje de valer; la limpieza viene después.

## El Secret de Kubernetes no cifra nada por sí mismo

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: my-secret
type: Opaque
data:
  username: YWRtaW4=
  password: c2VjcmV0
```

Esos valores están en base64, que se deshace con `base64 -d`. Además, [por defecto se guardan sin cifrar en etcd](https://kubernetes.io/docs/concepts/configuration/secret/). Siguen siendo útiles, porque es la forma en que un pod recibe credenciales, pero hay que hacer dos cosas: activar el [cifrado en reposo](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) y limitar con RBAC quién puede leerlos. Y un manifiesto como el de arriba nunca va al repositorio.

## Cuándo pongo algo delante

Si todo está en AWS, usaría Secrets Manager. No tienes nada que mantener, el acceso se controla con IAM, puede rotar credenciales de bases de datos y CloudTrail registra quién pidió qué. A cambio se paga por uso y te ata a ese proveedor. Azure y Google tienen su equivalente.

```bash
aws secretsmanager get-secret-value --secret-id my-secret
```

Si repartes cargas entre tu hierro y varias nubes, o quieres credenciales de base de datos que se generen para cada cliente y caduquen solas, ahí entra Vault. Es bastante más que un almacén, y también bastante más trabajo: hay que inicializarlo, desbloquearlo tras cada reinicio (o configurar el desbloqueo automático), hacer copias y actualizarlo. Desde la versión 1.15 se distribuye con [licencia BSL 1.1](https://github.com/hashicorp/vault/blob/main/LICENSE), así que ya no es open source.

Para curiosear basta el modo de desarrollo, que guarda todo en memoria y va sin TLS. Arráncalo en una terminal:

```bash
vault server -dev
```

Y en otra:

```bash
export VAULT_ADDR='http://127.0.0.1:8200'
vault kv put secret/myapp db_password="supersecret"
vault kv get secret/myapp
```

Para un clúster pequeño sin equipo que cuide de eso, no montaría Vault. Cifrar los secretos y guardarlos en Git, con SOPS o Sealed Secrets, da mucho menos que hacer.

## Cómo llega el secreto a la aplicación

Con Vault o el gestor de la nube no hace falta que tu código aprenda su API. [External Secrets Operator](https://external-secrets.io/) lee el valor fuera y crea un Secret normal en el clúster, que la aplicación consume como siempre. Vault tiene además su propio operador, Vault Secrets Operator.

Ten en cuenta que la copia sigue siendo un Secret de Kubernetes, así que el cifrado en reposo y el RBAC de antes siguen haciendo falta. Y si rotas una clave, una variable de entorno no se actualiza en un pod que ya está en marcha: tendrás que reiniciarlo o leer el secreto desde un fichero montado.

Lo que no resuelve ninguna herramienta es el inventario. Antes de elegir, apunta qué secretos tienes, quién los usa y cómo se cambia cada uno. Si alguno no sabes cambiarlo sin parar el servicio, empieza por ese.

Los comandos no están probados en una máquina; se han contrastado con la documentación.

## Para seguir

Si tu despliegue va por GitOps, lee [secretos en GitOps con SOPS, Sealed Secrets y ESO](secrets_gitops.md). La comparativa completa está en la [página de gestión de secretos](https://docs.frikiteam.es/doc/cybersecurity/gestion_secretos/).
