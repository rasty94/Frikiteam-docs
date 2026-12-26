---
title: "Flutter fuera del emulador: servir la web, firmar el APK y no publicar secretos"
description: "Los tres tropiezos al publicar una app Flutter: el 404 y la caché de la web, la firma de Android en CI y las claves que viajan dentro del binario."
updated: 2026-12-26
---

La aplicación va perfecta en el emulador. La subes a tu servidor, entras en `/pedidos`, pulsas recargar y te contesta un 404. Arreglas eso, despliegas una versión nueva y alguien te dice que sigue viendo la de ayer. Y todavía no has empezado con Android.

Casi ningún tutorial de widgets llega hasta aquí. No son problemas difíciles, pero uno de ellos, perder la clave de firma o publicar un secreto, no se arregla con otro despliegue.

## La web: el 404 al recargar

`flutter build web` deja en `build/web/` un montón de ficheros estáticos. Por defecto las rutas van detrás de un `#`, así que el servidor no las ve y no hay nada que configurar. Si quieres URLs limpias, [lo activas en el código](https://docs.flutter.dev/ui/navigation/url-strategies), antes de `runApp`:

```dart
import 'package:flutter_web_plugins/url_strategy.dart';

void main() {
  usePathUrlStrategy();
  runApp(const MyApp());
}
```

`flutter_web_plugins` viene con el SDK y se declara en `pubspec.yaml` como dependencia `sdk: flutter`.

A partir de ahí el servidor sí recibe `/pedidos`, busca un fichero con ese nombre y no lo encuentra. Hay que decirle que devuelva `index.html`. En Nginx:

```nginx
server {
    listen 80;
    root /usr/share/nginx/html;

    add_header Cache-Control "no-cache" always;

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

La línea de `Cache-Control` resuelve el segundo problema. `index.html`, `flutter_bootstrap.js` y `main.dart.js` se llaman igual en todas las versiones, así que si el navegador se los guarda no se entera de que has desplegado. `no-cache` no prohíbe guardarlos: obliga a preguntar antes de usarlos. Si quieres caché larga, desde Flutter 3.50 puedes compilar con [`--web-content-hash`](https://docs.flutter.dev/deployment/web), que mete un hash en los nombres.

Dos detalles más. Si la app vive en `example.com/app/`, compila con `--base-href /app/` o verás una página en blanco. Y por defecto parte del motor de dibujo se descarga de un CDN de Google; para una red sin salida a Internet o una CSP estricta, usa `--no-web-resources-cdn`.

## Android: la clave que no puedes perder

Un APK sin firmar no se instala, y las actualizaciones tienen que ir firmadas como la versión que ya está en el móvil. Creas un keystore una vez y lo conservas mientras exista la app.

La [guía oficial](https://docs.flutter.dev/deployment/android) te hace crear `android/key.properties` con la ruta y las contraseñas. Con eso no basta: hay que hacer que `android/app/build.gradle.kts` lo lea, porque la plantilla de Flutter firma el release con las claves de depuración. Sigue ese paso entero.

Ni el keystore ni ese fichero entran en Git. Ponlos en `.gitignore` antes del primer commit:

```text
android/key.properties
*.jks
*.keystore
```

En CI, el keystore se guarda como secreto en base64 y se reconstruye justo antes de compilar. En GitHub Actions:

```yaml
- name: Restaurar el material de firma
  run: |
    echo "$KEYSTORE_B64" | base64 -d > "$RUNNER_TEMP/upload.jks"
    cat > android/key.properties <<EOF
    storeFile=$RUNNER_TEMP/upload.jks
    storePassword=$STORE_PASSWORD
    keyPassword=$KEY_PASSWORD
    keyAlias=upload
    EOF
  env:
    KEYSTORE_B64: ${{ secrets.ANDROID_KEYSTORE_B64 }}
    STORE_PASSWORD: ${{ secrets.ANDROID_STORE_PASSWORD }}
    KEY_PASSWORD: ${{ secrets.ANDROID_KEY_PASSWORD }}
```

El keystore se escribe fuera del directorio del proyecto, para que no acabe dentro de un artefacto o de una imagen. Si el runner es tuyo y no se destruye al terminar, bórralo en un paso que se ejecute también cuando falle el build. Y guarda una copia en tu gestor de contraseñas: un secreto de CI no se puede volver a leer.

Con Play App Signing, si pierdes la clave de subida [puedes pedir a Google que la restablezca](https://support.google.com/googleplay/android-developer/answer/9842756). Si repartes el APK por tu cuenta, no hay a quién pedírselo.

## Lo que compilas, se publica

Para apuntar a producción o a pruebas se usa `--dart-define`:

```bash
flutter build appbundle --release \
  --dart-define=API_URL=https://api.example.com
```

```dart
const apiUrl = String.fromEnvironment('API_URL');
```

Vale para una URL. No vale para una clave de API, porque queda dentro del binario y cualquiera puede abrirlo:

```bash
unzip -o app-release.apk -d apk/
strings apk/lib/*/libapp.so | grep -i 'example.com'
```

`--obfuscate` no lo arregla: [cambia nombres de símbolos, no cifra tus datos](https://docs.flutter.dev/deployment/obfuscate). En la app solo van valores públicos. Lo demás se queda detrás de una API tuya, por ejemplo en [FastAPI](fastapi.md), que autentique al usuario y guarde ella las credenciales. Si ya has publicado un secreto, rótalo; compilar otra versión no borra la que está instalada.

Si aun así ofuscas para incomodar, añade `--split-debug-info` y guarda los símbolos de cada versión que publiques. Sin ellos las trazas de error no se pueden leer.

## Por dónde empezaría

Por la web, si tienes elección. Se corrige en minutos y no hay claves que custodiar. Para Android, resuelve la firma y la copia del keystore el primer día, antes de repartir el primer APK: cambiar de clave después obliga a desinstalar.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

La [página de Flutter en producción de la documentación](https://docs.frikiteam.es/doc/programming/flutter/) tiene la caché de dependencias en CI, la distribución a testers, el tamaño del artefacto y una tabla de fallos. Para poner la web detrás de un proxy, mira [Traefik](../traefik/traefik_base.md).
