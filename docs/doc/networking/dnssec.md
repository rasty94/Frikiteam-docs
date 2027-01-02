---
title: DNSSEC
tags: ['networking', 'cybersecurity', 'encryption']
description: Introducción a la firma criptográfica de zonas DNS para evitar envenenamiento de caché.
updated: 2027-01-02
difficulty: intermediate
estimated_time: 12 min
category: Redes
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Fundamentos de redes"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# DNSSEC (Domain Name System Security Extensions)

DNSSEC extiende el protocolo DNS para proporcionar autenticación de origen de datos, integridad de datos y autenticación de existencia (o no existencia) de datos, previniendo ataques como el envenenamiento de caché DNS.

## Conceptos Básicos

### ¿Por qué DNSSEC?

El DNS tradicional no proporciona:

- **Autenticación:** Verificar que la respuesta viene del servidor autorizado
- **Integridad:** Garantizar que los datos no han sido modificados
- **Negación de existencia:** Probar que un nombre no existe

DNSSEC resuelve estos problemas mediante criptografía de clave pública.

### Componentes Principales

#### ZSK (Zone Signing Key)
- **Propósito:** Firmar registros de zona
- **Tamaño:** 2048-4096 bits (RSA)
- **Rotación:** Periódica (3-12 meses)

#### KSK (Key Signing Key)
- **Propósito:** Firmar ZSK y DS records
- **Tamaño:** Mayor que ZSK (2048-4096 bits)
- **Rotación:** Menos frecuente (1-5 años)

#### DS (Delegation Signer) Record
- **Propósito:** Conecta zona padre con hija
- **Contenido:** Hash de la KSK pública
- **Publicación:** En zona padre

## Cómo Funciona DNSSEC

### Proceso de Validación

1. **Consulta DNS:** Cliente solicita `www.example.com`
2. **Respuesta firmada:** Servidor devuelve registros + firma RRSIG
3. **Validación de cadena:**
   - Verificar firma con clave pública (DNSKEY)
   - Validar DS record en zona padre
   - Confirmar confianza hasta root
4. **Resultado:** Datos autenticados o error

### Tipos de Registros DNSSEC

| Registro | Propósito | Descripción |
|----------|-----------|-------------|
| DNSKEY | Claves públicas | Contiene ZSK y KSK públicas |
| RRSIG | Firmas | Firma de registros RRSET |
| NSEC | Prueba de no existencia | Lista siguiente nombre existente |
| NSEC3 | Prueba de no existencia | Versión hasheada de NSEC |
| DS | Delegation Signer | Conecta zonas padre-hija |
| CDS/CDNSKEY | Cambio de claves | Automatiza actualización DS |

## Configuración DNSSEC

### En BIND9

Con BIND 9.16 o posterior la firma se declara con [`dnssec-policy`](https://bind9.readthedocs.io/en/latest/dnssec-guide.html): `named` genera las claves, firma y renueva las firmas solo.

```text
zone "example.com" {
    type primary;
    file "/var/lib/bind/db.example.com";
    dnssec-policy default;
    inline-signing yes;
};
```

La política `default` usa una sola clave (CSK) ECDSAP256SHA256 sin caducidad. En Debian, deja la zona en `/var/lib/bind`, donde `named` puede escribir.

```bash
named-checkconf
sudo rndc reconfig
sudo rndc dnssec -status example.com

# Obtener el DS para el registrador
dig @127.0.0.1 example.com DNSKEY | dnssec-dsfromkey -f - example.com
```

Publica ese DS en el registrador cuando la zona ya se sirva firmada. Un DS que no corresponde a tus claves deja el dominio en `SERVFAIL` para quien valide.

!!! warning "Para desactivar DNSSEC"
    Primero quita el DS en el registrador y espera a que caduque su TTL. Solo después deja de firmar (en BIND, con `dnssec-policy insecure`). Al revés, el dominio deja de resolver.

## Validación del Lado Cliente

La validación la hace el resolutor, no `resolv.conf`: apuntar a un resolutor que valida protege solo si el camino hasta él es de confianza.

#### En BIND

```text
options {
    dnssec-validation auto;
};
```

#### En Unbound

```text
server:
    auto-trust-anchor-file: "/var/lib/unbound/root.key"
```

El paquete de Debian ya lo trae configurado.

### Verificación de Validación

```bash
# Un resolutor que valida responde SERVFAIL
dig @127.0.0.1 www.dnssec-failed.org

# Ver claves y firmas
dig example.com DNSKEY +dnssec
dig example.com A +dnssec
```

## NSEC vs NSEC3

### NSEC (Next Secure)

- **Funcionamiento:** Lista el siguiente nombre existente
- **Ventaja:** Simple y eficiente
- **Desventaja:** Permite enumeración de zona

```text
www.example.com. NSEC mail.example.com. A RRSIG NSEC
```

### NSEC3

- **Funcionamiento:** Usa hash del nombre de dominio
- **Ventaja:** Previene enumeración de zona
- **Desventaja:** Más complejo y overhead

```text
7P5G3N8A1E8B4C2D6F9H0J5K.example.com. NSEC3 1 0 0 - L8R4M6N2P0Q5S7T9V1W3X5Y7Z
```

### Configuración NSEC3
```text
# En BIND se activa dentro de una dnssec-policy propia
# (sin sal y sin iteraciones, como pide el RFC 9276)
dnssec-policy "con-nsec3" {
    keys { csk lifetime unlimited algorithm ecdsap256sha256; };
    nsec3param iterations 0 optout no salt-length 0;
};
```

Si no necesitas evitar la enumeración de la zona, [quédate con NSEC](https://www.rfc-editor.org/rfc/rfc9276).

## Rotación de Claves

### Proceso de Rotación ZSK

1. **Generar nueva ZSK**
2. **Añadir a zona y firmar**
3. **Esperar propagación (TTL)**
4. **Remover antigua ZSK**

### Proceso de Rotación KSK

1. **Generar nueva KSK**
2. **Añadirla a la zona, firmar el DNSKEY y esperar su TTL**
3. **Crear nuevo DS record**
4. **Sustituir el DS en la zona padre**
5. **Esperar a que caduque el TTL del DS antiguo**
6. **Remover antigua KSK**

### Automatización

Con `dnssec-policy`, BIND hace la rotación según los `lifetime` de la política. En un cambio de KSK tienes que publicar el nuevo DS y avisarle con `rndc dnssec -checkds published example.com`.

## Monitoreo y Troubleshooting

### Herramientas de Diagnóstico

#### Verificación Básica
```bash
# Verificar firma de zona
# BIND guarda la zona firmada en formato raw; -z porque la política default usa una sola clave
sudo rndc sync example.com
dnssec-verify -z -I raw -o example.com /var/lib/bind/db.example.com.signed

# Probar resolución DNSSEC
dig @127.0.0.1 example.com A +dnssec

# Ver estado de validación
delv example.com
```

#### Scripts de Monitoreo
```bash
#!/bin/bash
# Falla si un resolutor que valida no devuelve la respuesta autenticada (flag ad)
DOMAIN="example.com"
if dig @1.1.1.1 "$DOMAIN" SOA +dnssec | grep -q "flags:[^;]* ad"; then
    echo "DNSSEC OK"
else
    echo "Problemas con DNSSEC en $DOMAIN"
    exit 1
fi
```

### Problemas Comunes

#### 1. SERVFAIL
- **Causa:** Error de validación
- **Solución:** Verificar claves y firmas

#### 2. Falta DS Record
- **Causa:** No publicado en zona padre
- **Solución:** Contactar registrador

#### 3. Claves Expiradas
- **Causa:** RRSIG expirado
- **Solución:** Refirmar zona

#### 4. Inconsistencia de Serial
- **Causa:** Serial no incrementado
- **Solución:** Actualizar serial antes de firmar

## DNSSEC en la Práctica

### Casos de Uso

#### Dominios Públicos
- **Ventaja:** Protección contra cache poisoning
- **Complejidad:** Requiere coordinación con registrador

#### Redes Corporativas
- **Uso:** DNSSEC interno para Active Directory
- **Implementación:** Políticas de grupo

#### Servicios Cloud
- **AWS Route 53:** Soporte nativo DNSSEC
- **Cloudflare:** DNSSEC automático

### Mejores Prácticas

1. **Empezar pequeño:** Probar con subdominio
2. **Automatizar:** Scripts para rotación de claves
3. **Monitorear:** Alertas de fallos de validación
4. **Documentar:** Procedimientos de recuperación

### Consideraciones de Rendimiento

- **Overhead:** las respuestas firmadas son más grandes
- **Latencia:** Consultas adicionales para validación
- **CPU:** Costo criptográfico en servidores

## Referencias

- [RFC 4033: DNS Security Introduction and Requirements](https://www.rfc-editor.org/rfc/rfc4033)
- [RFC 4034: Resource Records for the DNS Security Extensions](https://www.rfc-editor.org/rfc/rfc4034)
- [RFC 4035: Protocol Modifications for the DNS Security Extensions](https://www.rfc-editor.org/rfc/rfc4035)
- [RFC 5155: DNS Security (DNSSEC) Hashed Authenticated Denial of Existence](https://www.rfc-editor.org/rfc/rfc5155)
- [RFC 6781: DNSSEC Operational Practices, Version 2](https://www.rfc-editor.org/rfc/rfc6781)
- [RFC 8624: Algoritmos DNSSEC](https://www.rfc-editor.org/rfc/rfc8624)
- [BIND 9: guía de DNSSEC](https://bind9.readthedocs.io/en/latest/dnssec-guide.html)
- [DNS propio: resolutor y servidor autoritativo](dns_selfhosted.md)
- [Registros PTR y Zonas Inversas](registros_ptr_zonas_inversas.md)
- [Certificados TLS](certificados_tls.md)
