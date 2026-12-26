---
title: "Hashear, cifrar o ninguna: cómo guardar algo sensible sin estropearlo"
description: "Qué usar para contraseñas, para datos cifrados y para tokens, con los ejemplos en Python justos y los fallos que no dan ningún error"
updated: 2026-12-26
---

Estás montando un servicio y llega el momento de guardar algo que no debería verse: las contraseñas de los usuarios, el token de una API de terceros, un documento de identidad. La librería de criptografía ofrece veinte cosas con nombres parecidos y casi cualquiera «funciona». Ahí está el problema: en criptografía, el código mal hecho cifra, descifra, pasa los tests y es inseguro.

La primera pregunta que hay que hacerse es si alguna vez necesitarás recuperar el valor original.

## Si no necesitas recuperarlo: es una contraseña y se hashea

Para comprobar un login no hace falta saber la contraseña, solo si la que llega produce el mismo resultado que la guardada. Así que no se cifra. Si puedes descifrarla tú, puede hacerlo quien se lleve tu clave.

Tampoco sirve SHA-256. Está diseñado para ser rápido, y eso es justo lo que quiere alguien con tu base de datos y una GPU. Lo que buscas es un algoritmo lento y que gaste memoria a propósito. Para un proyecto nuevo, Argon2id; si tu entorno no lo tiene, scrypt, o bcrypt sabiendo que ignora lo que pase de 72 bytes en las implementaciones habituales.

```python
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError

ph = PasswordHasher()

def registrar(password: str) -> str:
    # La cadena incluye algoritmo, parámetros, salt y hash. Guárdala entera.
    return ph.hash(password)

def verificar(hash_guardado: str, password: str) -> bool:
    try:
        ph.verify(hash_guardado, password)
    except (VerifyMismatchError, VerificationError):
        return False
    if ph.check_needs_rehash(hash_guardado):
        guardar_nuevo_hash(ph.hash(password))  # tu función de guardado
    return True
```

No generes el salt a mano: la librería ya lo hace. Y no te saltes `check_needs_rehash`, que es lo que sube los parámetros de los hashes antiguos cada vez que alguien entra. Los valores concretos cambian con el hardware, así que no los copio aquí: parte de la [guía de OWASP sobre almacenamiento de contraseñas](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) y mide cuánto tarda en tu servidor.

## Si necesitas recuperarlo: cifra, y que además autentique

El token de una API de terceros sí tienes que poder leerlo. Aquí la trampa es pensar que cifrar impide manipular. Con un modo antiguo como CBC sin MAC, alguien que no puede leer el dato puede alterarlo y tú descifrarás lo alterado sin enterarte.

Usa cifrado autenticado (AEAD): AES-GCM o ChaCha20-Poly1305. Si cambia un solo bit, el descifrado falla.

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

key = AESGCM.generate_key(bit_length=256)  # guárdala en un gestor de secretos
aesgcm = AESGCM(key)

def cifrar(mensaje: bytes, contexto: bytes) -> bytes:
    nonce = os.urandom(12)  # uno nuevo por mensaje
    return nonce + aesgcm.encrypt(nonce, mensaje, contexto)

def descifrar(blob: bytes, contexto: bytes) -> bytes:
    nonce, ct = blob[:12], blob[12:]
    return aesgcm.decrypt(nonce, ct, contexto)  # InvalidTag si algo cambió
```

El `contexto` no se cifra, pero sí se autentica. Si pones ahí el identificador del cliente, nadie podrá mover un registro cifrado de un cliente a otro y que siga descifrando.

El nonce no es secreto y viaja con el mensaje. Lo que no puede pasar es repetirlo con la misma clave: en AES-GCM eso permite falsificar mensajes válidos. Un contador parece buena idea hasta que restauras un backup o clonas una VM y vuelve atrás. Aleatorio es más difícil de romper; si vas a cifrar cantidades enormes con la misma clave, XChaCha20-Poly1305 (en libsodium) tiene un nonce mucho más largo.

## La clave es lo que de verdad atacan

Nadie va a romper AES para llegar a tus datos. Irán a por la clave, así que decide dónde vive antes de escribir código: un KMS, un HSM o un Vault, y no el repositorio ni una variable de entorno del Dockerfile, que se queda en las capas de la imagen.

Hay un detalle barato que conviene meter desde el primer día: un byte delante de cada texto cifrado que diga con qué versión de la clave se hizo. El día que toque rotar, cifras lo nuevo con la nueva, sigues leyendo lo viejo con la vieja y re-cifras con calma. Sin ese byte te espera una migración de golpe. Y si lo que se ha filtrado es la credencial en sí, rotar tu clave de cifrado no arregla nada: hay que cambiar la credencial en origen.

## «Ya tengo el disco cifrado»

LUKS protege discos apagados: un portátil robado, un disco que sale por garantía. Con el sistema arrancado y el volumen montado, cualquier proceso con permisos ve los ficheros en claro, y un backup hecho desde ahí se los lleva sin cifrar. Ponlo, porque cuesta poco, y cifra además en la aplicación los campos que de verdad lo pidan. A cambio pierdes `WHERE`, `LIKE` y ordenación sobre esas columnas, así que elige cuáles.

## Dos fallos de una línea

Los tokens y las claves salen de `secrets`, nunca de `random`, que es predecible. Y los secretos se comparan con `hmac.compare_digest`, porque `==` tarda distinto según cuántos caracteres acierten.

```python
import hmac
import secrets

token = secrets.token_urlsafe(32)

def token_valido(recibido: str, esperado: str) -> bool:
    return hmac.compare_digest(recibido, esperado)
```

Todo lo anterior usa librerías hechas por otros. Que siga así: no escribas tu propio cifrado ni le añadas «una vuelta más».

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

- [La página completa, con la tabla de qué usar para cada cosa y la migración de hashes antiguos](https://docs.frikiteam.es/doc/cybersecurity/criptografia_aplicada/)
- [Dónde guardar claves y secretos](gestion_secretos.md)
- [Certificados TLS](../networking/certificados_tls.md)
