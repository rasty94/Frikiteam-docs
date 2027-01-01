# Textos del blog

`docs/` es la referencia completa. Aquí va el artículo que se lee en `frikiteam.es` cuando no debe ser una copia de esa página.

- `blog/doc/x.md` sustituye en el blog a `docs/doc/x.md`; `blog/en/doc/x.md`, a `docs/en/doc/x.md`. Van siempre los dos.
- Si no hay fichero aquí, el blog usa la página de docs.
- Frontmatter: solo `title`, `description` y `updated`. Serie, fecha y URL siguen viviendo en `frikiteam-astro`; etiquetas, en docs.
- Enlaces e imágenes: relativos, como si el fichero estuviera en el sitio de su página de docs. El generador los lleva al artículo publicado o, si aún no ha salido, a docs. Para enlazar a su propia página de docs, URL completa: `https://docs.frikiteam.es/doc/x/`.
- Un ejemplo YAML o Bash incompleto a propósito lleva `<!-- sin-validar: motivo -->` en la línea anterior; no se ve en la página. Vale igual en `docs/`.
- Lo comprueba `python test_publish_to_astro.py` y lo publica `scripts/publish_to_astro.py --write`.

## Cómo se escribe

Referencias de tono: `doc/networking/certificados_tls.md`, `doc/ansible/ansible_base.md` y `doc/curiosidades/proxmox_vmware_openstack_migration.md`.

1. Un artículo, un hilo. Elige la pregunta que trae al lector y contéstala. Lo que no ayude a contestarla se queda en docs.
2. Empieza por una situación concreta, sin encabezado «Introducción» ni «El problema». Nada de «en este artículo veremos».
3. Entre 400 y 900 palabras de prosa (hasta 1.400 si es un procedimiento largo que no se puede partir), con los comandos justos para seguirlo.
4. Prosa antes que viñetas. Una lista solo si sus elementos son de verdad una lista. Nada de «**Término**: definición» en cadena, tabla de contenidos, emojis, «Buenas prácticas», «Conclusión» ni «Resumen» de relleno.
5. Tutea. Frases de largo variado. Con criterio: di qué elegirías y cuándo no. Sin rayas (—), sin «no es X, es Y», sin adjetivos de folleto (robusto, potente, fundamental, integral).
6. **No inventes nada**: ni vivencias de Antonio, ni cifras, precios, casos, salidas de comando o resultados de pruebas. Las vivencias que ya estén en la página de docs se conservan.
7. Conserva las advertencias que evitan un destrozo. Solo se dice qué está probado cuando lo está expresamente; no se añaden avisos de «sin probar» (decisión de Antonio, 26/12/2026). Tampoco des a entender que algo se ha probado si no es así.
8. Cada dato que pueda haber cambiado se comprueba en la fuente oficial y se enlaza donde se menciona, no en una lista al final.
9. Cierra con «Para seguir»: uno a tres enlaces, y uno de ellos a la página completa de docs.
10. El título dice qué se lleva el lector, no el nombre de la tecnología a secas.
