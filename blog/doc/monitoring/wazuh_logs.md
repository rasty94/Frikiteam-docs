---
title: "Tu primera regla de Wazuh: menos ruido y un aviso que sí mirarás"
description: "Cómo subir el nivel de lo que importa, silenciar lo que no y probar cada regla con wazuh-logtest antes de tocar producción. Para Wazuh 4.14."
updated: 2026-12-26
---

Instalas Wazuh, despliegas los agentes y a los pocos días el panel está lleno de alertas que nadie lee. La que importaba, un acceso por SSH desde una dirección que no conoces, está enterrada entre avisos de ficheros que cambiaron porque actualizaste paquetes. A mí me ha avisado de intentos de intrusión, y esos son los que no quieres perderte.

Las reglas de fábrica están pensadas para cualquier entorno. Para que sirvan en el tuyo tienes que decirle qué merece atención. Vamos a hacerlo con el caso más fácil de entender, el SSH.

Una advertencia antes: esto es para Wazuh 4.14. La [versión 5.0 salió el 15 de diciembre de 2026](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html) y cambia el motor de análisis, las reglas y las rutas. No es una actualización en sitio, así que si estás en 4.14, sigue aquí y lee su [guía de migración](https://documentation.wazuh.com/current/migration-guide/index.html) con calma.

## Dónde se escriben las reglas

El agente recoge los logs y el manager decide. Por eso las reglas van siempre en el manager, y en un fichero concreto: `/var/ossec/etc/rules/local_rules.xml`. Los ficheros de reglas que trae el paquete se sobrescriben al actualizar. Las tuyas llevan identificadores a partir de 100000 para no chocar con las oficiales.

```xml
<group name="local,sshd,">
  <rule id="100010" level="10">
    <if_sid>5715</if_sid>
    <srcip>!192.168.0.0/16</srcip>
    <description>SSH: login correcto desde IP externa</description>
    <group>authentication_success,</group>
  </rule>

  <rule id="100011" level="12" frequency="5" timeframe="120">
    <if_matched_sid>5760</if_matched_sid>
    <same_source_ip />
    <description>SSH: posible fuerza bruta</description>
    <group>authentication_failures,</group>
  </rule>
</group>
```

La primera regla no detecta nada nuevo. Parte de la [5715 de fábrica](https://github.com/wazuh/wazuh/blob/v4.14.1/ruleset/rules/0095-sshd_rules.xml), que es un login correcto, y le sube el nivel cuando la dirección no es de tu red. Cambia `192.168.0.0/16` por la tuya.

La segunda cuenta. Si la regla 5760, contraseña fallida, salta cinco veces en dos minutos desde el mismo origen, genera una alerta distinta y más alta. Sin `same_source_ip`, cinco fallos de cinco personas distintas contarían como un ataque.

## Qué nivel interrumpe a alguien

Cada alerta tiene un nivel y el manager usa dos umbrales distintos, en su `ossec.conf`:

```xml
<ossec_config>
  <alerts>
    <log_alert_level>3</log_alert_level>
    <email_alert_level>12</email_alert_level>
  </alerts>
</ossec_config>
```

El primero decide qué se guarda. El segundo, qué te manda un correo, si tienes el envío configurado. Guardar es barato; interrumpir, no. Si te llegan avisos cada día y no haces nada con ellos, sube el umbral o corrige la regla.

Para callar una alerta concreta no comentes la regla original. Crea una hija con `<if_sid>` apuntando a la ruidosa, ponle `level="0"` y escribe en la descripción por qué la ignoras. Sobrevive a las actualizaciones y dentro de un año sabrás qué pensabas.

## Probar antes de reiniciar

Abre `/var/ossec/bin/wazuh-logtest`, pega una línea real de tu `auth.log` y mira qué sale: qué decodificador la ha leído, qué campos ha sacado y qué regla ha coincidido. Cada sesión [carga las reglas por su cuenta](https://documentation.wazuh.com/4.14/user-manual/ruleset/testing.html), así que puedes probar tu cambio antes de que afecte al análisis en marcha.

Si no aparecen campos, el problema está en el decodificador. Si aparecen pero no salta tu regla, está en la regla. Para probar la correlación, pega la línea del fallo varias veces en la misma sesión.

Cuando responda lo que esperas:

```bash
sudo systemctl restart wazuh-manager
```

Un XML mal cerrado impide que el manager arranque y te deja sin análisis, así que no te saltes la prueba.

## El aviso que falta

Queda un hueco que ninguna de estas reglas cubre. Un agente que deja de reportar produce exactamente lo mismo que un día tranquilo: nada. De vez en cuando lanza `/var/ossec/bin/agent_control -l` en el manager, o mejor, crea una alerta para los agentes desconectados. Es el primer sitio donde miraría si de repente todo está muy limpio.

Y si con estas dos reglas funciona, no escribas veinte más de golpe. Mira una semana qué alertas se repiten sin que hagas nada con ellas y silencia o sube de una en una.

## Para seguir

La recogida de logs, la vigilancia de ficheros, los grupos de agentes y la retención están en la [página completa de la documentación](https://docs.frikiteam.es/doc/monitoring/wazuh_logs/). Qué hacer cuando la alerta es de verdad, en [Respuesta a Incidentes](../cybersecurity/respuesta_incidentes.md).

Pasa las reglas antes por `wazuh-logtest`.
