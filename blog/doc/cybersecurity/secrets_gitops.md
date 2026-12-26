---
title: "Contraseñas en un repositorio GitOps: quién guarda la llave"
description: "SOPS, Sealed Secrets o External Secrets Operator según quién tiene la clave y qué pasa si se pierde, con el primer secreto cifrado paso a paso."
updated: 2026-12-26
---

Tienes el cluster entero descrito en Git y solo falta la contraseña de la base de datos. Un `Secret` de Kubernetes parece cifrado, pero es base64: cualquiera lo lee. Y si haces commit, borrarlo después no sirve, porque sigue en el historial.

Hay tres salidas habituales. Para elegir, mira dónde queda la llave.

## Tres sitios para la llave

Con [SOPS](https://getsops.io/), la llave es tuya. Cifras los valores del YAML, el fichero va a Git y quien despliega necesita la clave. No hace falta nada corriendo en el cluster para leerlo, lo que es cómodo y a la vez el riesgo: si la clave se filtra, se lee todo el historial.

Con [Sealed Secrets](https://github.com/bitnami/sealed-secrets), la llave la guarda el cluster. Cualquiera cifra con la clave pública y solo el controlador descifra. Si pierdes el cluster sin copia de esa clave, los ficheros del repositorio no sirven para nada.

Con [External Secrets Operator](https://external-secrets.io/), en Git no hay secreto, solo una referencia a Vault o al gestor de tu nube, de donde el operador lo copia al cluster.

Si ya tienes un Vault o pagas un gestor de secretos, usaría External Secrets: la rotación y la auditoría ya viven ahí. En un equipo pequeño sin nada de eso, Sealed Secrets, porque nadie tiene que repartir claves privadas. Para un homelab, SOPS con [age](https://github.com/FiloSottile/age).

## El primer secreto con SOPS

Crea la clave y guarda una copia fuera del equipo, por ejemplo en tu gestor de contraseñas:

```bash
mkdir -p ~/.config/sops/age
age-keygen -o ~/.config/sops/age/keys.txt
export SOPS_AGE_KEY_FILE=~/.config/sops/age/keys.txt
```

La variable evita sorpresas, porque la ruta que SOPS mira por defecto cambia entre Linux y macOS. `age-keygen` imprime la clave pública, que empieza por `age1`. Ponla en un `.sops.yaml` en la raíz del repositorio:

```yaml
creation_rules:
  - path_regex: \.secret\.yaml$
    encrypted_regex: ^(data|stringData)$
    age: age1tu_clave_publica
```

Ahora genera el manifiesto y cífralo antes de hacer nada con Git:

```bash
kubectl create secret generic db-credentials \
  --dry-run=client --from-literal=password=cambiame -o yaml > db.secret.yaml
sops encrypt --in-place db.secret.yaml
```

Abre el fichero: los nombres se leen y los valores no. Así una revisión sigue mostrando qué campo cambió. Para editarlo usa `sops db.secret.yaml`, y para aplicarlo a mano, `sops decrypt db.secret.yaml | kubectl apply -f -`.

Flux descifra SOPS de serie. ArgoCD no: necesita un plugin como [KSOPS](https://github.com/viaduct-ai/kustomize-sops) y la clave privada dentro del `repo-server`, que pasa a ser una pieza muy delicada.

## Si eliges Sealed Secrets

Haz la copia de la clave del controlador el mismo día que lo instales:

```bash
kubectl get secret -n kube-system \
  -l sealedsecrets.bitnami.com/sealed-secrets-key \
  -o yaml > sealed-secrets-master.key
```

Ese fichero no va a Git. El controlador genera una clave nueva cada 30 días por defecto, así que la copia hay que repetirla, y conviene restaurarla alguna vez en un cluster de pruebas.

## Lo que ninguno arregla

Las tres opciones terminan en un `Secret` normal dentro del cluster. Quien pueda leer Secrets allí, los lee. El RBAC y el cifrado de etcd siguen siendo cosa tuya.

Y si una contraseña se filtra, cambiar la clave de cifrado no basta. Cámbiala en la base de datos o en el servicio que la usa, porque el valor antiguo ya está fuera.

Los comandos no están probados en una máquina; ensáyalos primero con un valor inventado.

## Para seguir

La [comparativa completa en la documentación](https://docs.frikiteam.es/doc/cybersecurity/secrets_gitops/) incluye rotación de claves y los manifiestos de External Secrets. Para elegir el almacén, [gestión de secretos](gestion_secretos.md).
