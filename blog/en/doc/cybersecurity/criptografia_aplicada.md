---
title: "Hash it, encrypt it or neither: storing something sensitive without ruining it"
description: "What to use for passwords, encrypted data and tokens, with just enough Python and the mistakes that raise no error at all"
updated: 2026-12-26
---

You are building a service and the moment comes to store something that should not be seen: user passwords, a third-party API token, an ID document. The crypto library offers twenty things with similar names and almost any of them "works". That is the problem: in cryptography, badly written code encrypts, decrypts, passes the tests and is insecure.

The first question to ask is whether you will ever need the original value back.

## If you do not need it back: it is a password, and you hash it

To check a login you do not need to know the password, only whether the one coming in produces the same result as the stored one. So you do not encrypt it. If you can decrypt it, so can whoever walks off with your key.

SHA-256 will not do either. It is designed to be fast, which is exactly what someone holding your database and a GPU wants. You are looking for an algorithm that is slow and hungry for memory on purpose. For a new project, Argon2id; if your environment lacks it, scrypt, or bcrypt knowing that common implementations ignore anything past 72 bytes.

```python
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError

ph = PasswordHasher()

def register(password: str) -> str:
    # The string holds algorithm, parameters, salt and hash. Store all of it.
    return ph.hash(password)

def verify(stored_hash: str, password: str) -> bool:
    try:
        ph.verify(stored_hash, password)
    except (VerifyMismatchError, VerificationError):
        return False
    if ph.check_needs_rehash(stored_hash):
        store_new_hash(ph.hash(password))  # your storage function
    return True
```

Do not generate the salt by hand: the library already does it. And do not skip `check_needs_rehash`, which is what raises the parameters of old hashes each time someone signs in. The actual values change with hardware, so I am not copying them here: start from the [OWASP password storage guide](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) and measure how long it takes on your server.

## If you do need it back: encrypt, and authenticate too

A third-party API token you do have to read. The trap here is thinking that encryption prevents tampering. With an old mode such as CBC without a MAC, someone who cannot read the data can alter it and you will decrypt the altered version without noticing.

Use authenticated encryption (AEAD): AES-GCM or ChaCha20-Poly1305. If a single bit changes, decryption fails.

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

key = AESGCM.generate_key(bit_length=256)  # keep it in a secrets manager
aesgcm = AESGCM(key)

def encrypt(message: bytes, context: bytes) -> bytes:
    nonce = os.urandom(12)  # a new one per message
    return nonce + aesgcm.encrypt(nonce, message, context)

def decrypt(blob: bytes, context: bytes) -> bytes:
    nonce, ct = blob[:12], blob[12:]
    return aesgcm.decrypt(nonce, ct, context)  # InvalidTag if anything changed
```

The `context` is not encrypted, but it is authenticated. Put the customer identifier there and nobody can move an encrypted record from one customer to another and still have it decrypt.

The nonce is not secret and travels with the message. What must never happen is repeating it with the same key: in AES-GCM that allows forging valid messages. A counter looks like a good idea until you restore a backup or clone a VM and it goes backwards. Random is harder to break; if you are going to encrypt huge amounts with one key, XChaCha20-Poly1305 (in libsodium) has a much longer nonce.

## The key is what really gets attacked

Nobody is going to break AES to reach your data. They will go for the key, so decide where it lives before writing code: a KMS, an HSM or a Vault, and not the repository or an environment variable in the Dockerfile, which stays in the image layers.

There is a cheap detail worth adding from day one: a byte in front of each ciphertext saying which key version produced it. When it is time to rotate, you encrypt new data with the new key, keep reading old data with the old one and re-encrypt at your own pace. Without that byte, a big-bang migration is waiting for you. And if what leaked is the credential itself, rotating your encryption key fixes nothing: you have to change the credential at the source.

## "My disk is already encrypted"

LUKS protects powered-off disks: a stolen laptop, a drive going back under warranty. With the system running and the volume mounted, any process with permissions sees the files in the clear, and a backup taken from there carries them unencrypted. Turn it on, because it costs little, and also encrypt in the application the fields that really call for it. In exchange you lose `WHERE`, `LIKE` and sorting on those columns, so choose which.

## Two one-line mistakes

Tokens and keys come from `secrets`, never from `random`, which is predictable. And secrets are compared with `hmac.compare_digest`, because `==` takes a different time depending on how many characters match.

```python
import hmac
import secrets

token = secrets.token_urlsafe(32)

def token_is_valid(received: str, expected: str) -> bool:
    return hmac.compare_digest(received, expected)
```

Everything above uses libraries written by other people. Keep it that way: do not write your own cipher or add "one more round" to it.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Keep going

- [The full page, with the what-to-use-for-what table and the migration of old hashes](https://docs.frikiteam.es/en/doc/cybersecurity/criptografia_aplicada/)
- [Where to keep keys and secrets](gestion_secretos.md)
- [TLS certificates](../networking/certificados_tls.md)
