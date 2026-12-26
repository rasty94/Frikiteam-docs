---
title: "¿Modelo local o API? Haz la cuenta y decide qué va a cada sitio"
description: "El punto de equilibrio entre tu hardware y una API de pago, qué datos no pueden salir de tu red y qué hacer cuando el servidor no responde."
updated: 2026-12-26
---

Llega la factura del mes de la API y alguien dice que con ese dinero se compra una GPU. Otro contesta que el modelo local es gratis pero tonto. Los dos se saltan la cuenta, y además plantean como una elección lo que casi siempre es un reparto.

## La cuenta

Lo local no sale gratis. Pagas el hardware a plazos, la electricidad y las horas de cuidarlo. Divide eso entre los tokens que de verdad generas:

```text
coste_fijo_mes = precio_hardware / meses_de_vida + kWh_mes × precio_kWh + horas_mantenimiento × tu_hora

tokens_equilibrio_mes = coste_fijo_mes / precio_API_por_millon × 1.000.000
```

Con supuestos inventados, solo para ver el orden de la operación: un equipo de 3.000 amortizado en 36 meses, 14 de luz y 100 de mantenimiento suman unos 197 al mes. Con 2 millones de tokens, cada millón te cuesta casi 99. Con 500 millones, unos 0,39. Es la misma máquina.

Pon tus números y la tarifa de tu proveedor consultada el día que hagas el cálculo. Los precios de entrada y salida suelen ser distintos, así que usa la media ponderada de tu tráfico. Si te quedas muy por debajo del equilibrio, montar inferencia propia es una afición (perfectamente respetable).

## Lo que la cuenta no mide

La privacidad puede decidir antes que el precio. Con una API salen de tu red el prompt entero y todo lo que le hayas metido: historial, fragmentos de documentos, logs. Si ahí hay datos personales necesitas base jurídica y un contrato de encargado de tratamiento; si son de un cliente, puede que el contrato prohíba cederlos. Y rara vez vienen en un campo que ponga «DNI»: vienen pegados dentro de un ticket. Un servidor propio al que llamas por `http://` a través de una red compartida tampoco es privado.

La calidad también pesa. En clasificar, extraer campos, reescribir párrafos o generar *embeddings*, un modelo abierto pequeño suele bastar. En razonamiento de varios pasos o código con muchas condiciones, los modelos grandes de pago siguen por delante.

Antes de descartar el local, prueba a trocear la tarea. Este repositorio publicaba en WordPress con un script que pedía a un LLM mejorar el estilo. Al pedirle a un modelo local pequeño que reescribiera el documento entero conservando la estructura, fallaba el 100 % de las veces, incluso escondiéndole la estructura tras marcadores. Limitado a reescribir la introducción, que es donde está el tono y no hay nada que romper, la cosa cambió.

El hardware pone el techo. En un portátil con 18 GB de memoria unificada, el sistema y las aplicaciones se llevan una parte y el contexto otra, así que unos 10 GB de modelo es lo cómodo. Si te pasas, la máquina empieza a paginar y deja de ser usable.

## Qué pasa cuando no responde

Aquel script tenía una cadena de servidores por prioridad: un vLLM remoto potente, un Ollama remoto más modesto y, al final, la propia máquina. Antes de caer en esta última preguntaba:

```text
  Aviso: http://tu-servidor:8000/v1 no responde.
  ¿Ejecutar en local? (S/n):
```

La idea sigue valiendo. Saltar de un servidor a otro puede ser automático. Cuando el siguiente destino es el portátil de quien lanzó el comando, se queda con su memoria, su batería y varios minutos de su tiempo, así que le toca decidir. Sin terminal no hay a quién preguntar, y entonces no se ejecuta en local. Y si no queda nadie, la tarea principal sigue: el documento se publicaba sin reescribir, porque el retoque era opcional.

La versión peligrosa de una cadena así es la que, con el servidor propio caído, manda datos sensibles a una API externa sin avisar. Para ese contenido, el último recurso es fallar.

## El reparto

Yo lo dejaría escrito en configuración así: lo que lleve datos personales o de cliente, solo a modelos propios; el volumen repetitivo y sencillo, también; lo difícil y sin datos sensibles, a una API. El nombre del modelo, en una variable de entorno. Y una batería de casos tuyos para el día en que el proveedor retire el que usas, que ocurrirá.

La fórmula y la regla de reparto son un punto de partida, sin mediciones de rendimiento detrás.

## Para seguir

Para montar la batería, mira [cómo elegir entre dos modelos](model_evaluation.md). El código de la cadena de fallback y la lista de comprobación están en la [página completa de la documentación](https://docs.frikiteam.es/doc/ai/opensource_vs_cloud/), y [LiteLLM](litellm.md) te da el enrutado ya hecho cuando dos destinos se queden cortos.
