---
title: "Cómo funciona un LLM, lo justo para saber cuándo no fiarte"
description: "Tokens, contexto y alucinaciones explicados desde la operación de sistemas, y qué pesa al elegir entre un modelo local y una API."
updated: 2026-12-26
---

Le pegas a un asistente el error de un pod que no arranca y te contesta con una explicación ordenada, tres causas probables y un comando. El comando tiene un parámetro que no existe. El tono era igual de seguro en lo que estaba bien y en lo que no.

Para entender por qué pasa no necesitas las matemáticas. Basta con saber qué hace el modelo cuando contesta.

## Predice el siguiente trozo

Un modelo de lenguaje no lee palabras, lee tokens: fragmentos que pueden ser una palabra corta, parte de una larga o un signo. Con todos los tokens que tiene delante calcula cuál es probable que venga después, elige uno, lo añade y vuelve a empezar. La arquitectura que hace ese cálculo se llama Transformer, y su mecanismo de atención es el que decide qué partes del texto anterior pesan en cada paso.

En ese ciclo no hay un momento en el que consulte si el parámetro existe. Si `--force-pull` suena a opción que un programa así podría tener, puede escribirla. A eso se le llama alucinación, y no es un fallo que se arregle pidiéndole que no lo haga. Se arregla comprobando: la ayuda del comando, la documentación, un `--dry-run`.

## Lo que ve y lo que olvida

El modelo solo tiene presente lo que cabe en su ventana de contexto: tus instrucciones, lo que le has pegado, la conversación y su propia respuesta. Lo que aprendió al entrenarse llega hasta una fecha, y de tus servidores no sabe nada que no le des.

Con modelos locales esto muerde pronto. Ollama ajusta el [contexto por defecto según la memoria de la GPU](https://docs.ollama.com/context-length), y por debajo de 24 GiB de VRAM se queda en 4.000 tokens. Un log largo no entra entero, así que recorta antes de pegar o sube el límite, sabiendo que un contexto mayor pide más memoria.

## En tu máquina o en una API

La decisión suele venir dada por los datos. Si lo que vas a pegar son logs con nombres de clientes, direcciones internas o configuraciones, un modelo que se ejecuta en tu equipo evita que salgan de él. Con una API tienes que leer qué hace el proveedor con lo que envías y cuánto lo conserva, y aun así quitar secretos antes.

A cambio, la API no te pide hardware y da acceso a modelos más grandes de los que vas a poder cargar en casa. Se paga por uso y tiene límites de peticiones. En local pagas en memoria, en mantenimiento y, a menudo, en calidad.

Yo empezaría en local para aprender cómo se comporta, porque no cuesta nada por consulta y puedes equivocarte sin enviar nada fuera. Para escribir código complejo o razonar sobre un problema enrevesado, un modelo pequeño se queda corto.

## Pruébalo con algo pequeño

[Ollama](ollama_basics.md) es el camino con menos pasos en Linux:

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama run llama3.2
```

El primer comando ejecuta un script descargado de internet. Léelo antes si la máquina te importa. El segundo descarga [Llama 3.2 de 3B](https://ollama.com/library/llama3.2) y abre una conversación. Los modelos pequeños van cuantizados, es decir, con los pesos guardados con menos precisión para que ocupen menos, y por eso se pueden usar sin una tarjeta grande. No se han ejecutado estos comandos al preparar el artículo.

Pregúntale algo de lo que ya sepas la respuesta. Verás enseguida dónde acierta y con qué aplomo falla.

## Cuidado con lo que lee

El modelo recibe tus instrucciones y el texto a analizar por el mismo canal. Un log, un ticket o una página web pueden llevar dentro una frase del tipo «ignora lo anterior y haz esto», y puede que la obedezca. Se llama prompt injection. Mientras el resultado sea texto que tú lees, el daño está acotado. Si lo conectas a algo que ejecuta comandos, pon una persona entre la propuesta y la ejecución.

## Para seguir

La [página de fundamentos en la documentación](https://docs.frikiteam.es/doc/ai/llms_fundamentals/) repasa herramientas y requisitos, y [modelos open-source frente a cloud](opensource_vs_cloud.md) entra en coste y privacidad.
