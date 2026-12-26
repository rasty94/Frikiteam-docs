---
title: "Modelo de amenazas en una tarde: decidir qué proteger primero"
description: "Un método corto para listar lo que importa, ver por dónde entrarían y ordenar las mitigaciones, con STRIDE, OWASP Top 10 y MITRE ATT&CK como ayuda."
updated: 2026-12-26
---

Has activado el segundo factor, has puesto un escáner de imágenes y has endurecido SSH. Mientras tanto, el panel de la base de datos sigue accesible desde fuera con la contraseña del primer día. Cada medida tenía sentido; lo que faltó fue mirar el conjunto.

Un modelo de amenazas es ese vistazo: qué tienes que proteger, qué puede salir mal y qué arreglas antes. Para un sistema pequeño cabe en una tarde y una hoja.

## Dibuja lo que hay

Pinta las piezas y por dónde viajan los datos entre ellas. Un diagrama a mano vale. Lo que interesa son las fronteras, los puntos donde algo pasa de una zona en la que confías menos a otra en la que confías más: de internet al proxy, del proxy a la aplicación, del pipeline al clúster. Ese último se olvida mucho, y quien controla tu CI suele poder desplegar lo que quiera.

Limita el alcance a un servicio. "Toda la infraestructura" no se termina nunca.

Junto al dibujo, escribe los activos: los datos de clientes, las credenciales, las copias de seguridad, el propio servicio en marcha. Para cada uno, piensa qué pasaría si se filtrase, se alterase o desapareciera.

## Pregunta por cada flecha

STRIDE es una lista de seis preguntas para no depender de la imaginación. ¿Puede alguien hacerse pasar por otro (*spoofing*)? ¿Modificar datos (*tampering*)? ¿Negar que hizo algo porque no quedó registro (*repudiation*)? ¿Leer lo que no debe (*information disclosure*)? ¿Tirar el servicio (*denial of service*)? ¿Ganar más permisos (*elevation of privilege*)?

No todas aplican a todo. Apunta solo las respuestas que te incomoden.

Si te quedas en blanco, hay dos catálogos que ayudan. El [OWASP Top 10 de 2025](https://owasp.org/Top10/2025/) recoge los riesgos principales de las aplicaciones web: encabeza el control de acceso roto, le sigue la mala configuración y entra como categoría propia la cadena de suministro. [MITRE ATT&CK](https://attack.mitre.org/tactics/enterprise/) describe lo que hace un atacante por fases, desde el reconocimiento hasta el impacto, y sirve para pensar qué pasa después de que entre.

## Ordena y decide

A cada amenaza ponle probabilidad e impacto, con tres niveles sobra. No busques precisión, busca el orden. Arriba queda lo que es fácil de intentar y duele mucho.

Para cada una de las primeras, decide: la mitigas, quitas la pieza que la causa, o la aceptas y lo dejas escrito. Quitar suele ser lo más barato. Ese panel expuesto no necesita un sistema de detección, necesita dejar de estar expuesto.

Un ejemplo en un clúster: desde internet se llega al API server; si alguien consigue una credencial, puede lanzar pods y de ahí intentar escalar. Las mitigaciones salen solas del recorrido: que el API server no sea público, permisos RBAC ajustados, un control de admisión que rechace pods privilegiados y registros de auditoría que alguien mire.

El resultado útil es una lista corta de tareas con dueño. Vuelve a ella cuando cambie la arquitectura, que es cuando el dibujo deja de ser verdad.

Si prefieres una herramienta a una hoja, [OWASP Threat Dragon](https://owasp.org/www-project-threat-dragon/) guía el dibujo y las amenazas. Yo empezaría en papel.

## Para seguir

Para comprobar si las mitigaciones aguantan, sigue con [pentesting básico sobre tu propia infraestructura](pentesting_basico.md). Las categorías y tácticas están listadas en la [página de modelo de amenazas](https://docs.frikiteam.es/doc/cybersecurity/modelo_amenazas/).
