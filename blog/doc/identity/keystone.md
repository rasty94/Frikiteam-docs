---
title: "Un 401 en OpenStack: cuatro comandos antes de cambiar la contraseña"
description: "Cómo separar en Keystone un problema de credenciales de uno de dominio, de roles o de un endpoint mal apuntado, sin ir mirando logs al azar."
updated: 2026-12-26
---

`openstack server list` responde `401`. Cambias la contraseña y sigue igual. Vas a los logs de Nova y no encuentras nada, porque la petición puede no haber llegado.

Keystone hace dos cosas: comprueba quién eres y te da un token, y además publica el catálogo, la lista de URL donde vive cada servicio. Un fallo en cualquiera de las dos parece «no puedo entrar». Estos cuatro pasos separan los casos.

## 1. ¿Consigo un token?

```bash
openstack token issue
```

Si falla, el problema está en lo que mandas. Antes de la contraseña, mira los dominios. En Keystone, usuarios y proyectos viven dentro de un dominio, y pueden estar en dominios distintos. Por eso hay dos variables:

```bash
env | grep ^OS_ | grep -v PASSWORD
```

`OS_USER_DOMAIN_NAME` es el dominio de tu usuario y `OS_PROJECT_DOMAIN_NAME`, el del proyecto. Ponerlas iguales por costumbre funciona hasta que no lo son. Si usas `clouds.yaml` son `user_domain_name` y `project_domain_name`.

## 2. ¿El catálogo dice la verdad?

```bash
openstack catalog list
```

Con un token válido, el cliente saca de aquí la URL de cada servicio. Puedes tener `OS_AUTH_URL` perfecto y fallar contra Nova porque su endpoint está mal registrado. Busca direcciones que ya no existan o una IP privada en la interfaz `public`.

Los servicios hablan entre sí por la interfaz `internal`. Si la de Glance apunta a un sitio muerto, lo que ves es una instancia atascada en `BUILD` que acaba en `ERROR`, y nada que señale a Glance.

Para corregirlo, cambia el endpoint con el cliente:

```bash
openstack endpoint list --service glance --interface internal
openstack endpoint set --url https://10.0.20.100:9292 <ENDPOINT_ID>
```

Si despliegas con Kolla-Ansible, arréglalo en `globals.yml`, porque la siguiente reconfiguración pisará el cambio hecho a mano.

## 3. ¿Tengo el rol, y donde toca?

Un `403` con credenciales válidas suele ser esto.

```bash
openstack role assignment list --names --user alice
openstack role assignment list --names --project acme-prod
```

Mira las dos. Un rol que llega a través de un grupo aparece con la columna del usuario vacía, así que buscando solo por usuario no lo verás. Y el token vale para un ámbito concreto: ser `admin` en un proyecto no te hace `admin` en otro.

Si acabas de quitar un rol y el usuario sigue pudiendo, espera unos minutos. Cada servicio guarda en caché los tokens que ya validó, [300 segundos por defecto](https://docs.openstack.org/keystonemiddleware/latest/middlewarearchitecture.html).

## 4. ¿Contra qué URL falla?

```bash
openstack --debug server list
```

Enseña las peticiones HTTP, con la URL real que se está usando. Trae mucho ruido, pero ahí está la respuesta cuando lo anterior parece correcto. Antes de pegar esa salida en un ticket, revísala.

Si el primer paso funciona y este falla, sospecha del catálogo, de la red o del servicio de destino antes que de tus credenciales.

## Cuando falla solo a veces

Un `401` en una de cada tres llamadas, con varios controladores, apunta a las claves Fernet. Son las que cifran los tokens y tienen que estar iguales en todos los nodos:

```bash
sudo md5sum /etc/keystone/fernet-keys/*
```

Compara la salida de cada nodo. La forma segura de [rotarlas](https://docs.openstack.org/keystone/latest/admin/fernet-token-faq.html) es hacerlo en uno solo y copiar el repositorio a los demás. Si es tu despliegue el que las gestiona, deja que lo haga él.

Si todo el mundo pierde la sesión a la vez, mira si se está rotando más rápido de lo que caducan los tokens: se descarta una clave que todavía hacía falta.

## Una cosa que haría hoy

Si tienes un pipeline usando la contraseña de una persona, cámbiala por una credencial de aplicación. Se revoca sin tocar la cuenta, puedes limitar sus roles y ponerle caducidad:

```bash
openstack application credential create ci-deploy \
  --role member --expiration 2027-12-31T00:00:00
```

El secreto solo se muestra una vez.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

Dominios, políticas, federación y alta disponibilidad están en la [página completa de la documentación](https://docs.frikiteam.es/doc/identity/keystone/). Si OpenStack todavía te suena a sopa de nombres, empieza por la [guía de la plataforma](../openstack/openstack_base.md).
