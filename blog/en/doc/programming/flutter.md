---
title: "Flutter beyond the emulator: serving the web, signing the APK and not shipping secrets"
description: "The three stumbles when publishing a Flutter app: the web 404 and cache, Android signing in CI, and the keys that travel inside the binary."
updated: 2026-12-26
---

The app works perfectly in the emulator. You upload it to your server, go to `/pedidos`, hit reload and get a 404. You fix that, deploy a new version and someone tells you they still see yesterday's. And you haven't even started on Android.

Hardly any widget tutorial gets this far. These aren't hard problems, but one of them, losing the signing key or publishing a secret, isn't fixed by another deploy.

## The web: the 404 on reload

`flutter build web` leaves a pile of static files in `build/web/`. By default routes go after a `#`, so the server never sees them and there's nothing to configure. If you want clean URLs, [you enable them in code](https://docs.flutter.dev/ui/navigation/url-strategies), before `runApp`:

```dart
import 'package:flutter_web_plugins/url_strategy.dart';

void main() {
  usePathUrlStrategy();
  runApp(const MyApp());
}
```

`flutter_web_plugins` ships with the SDK and is declared in `pubspec.yaml` as an `sdk: flutter` dependency.

From then on the server does receive `/pedidos`, looks for a file with that name and doesn't find it. You have to tell it to return `index.html`. In Nginx:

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

The `Cache-Control` line solves the second problem. `index.html`, `flutter_bootstrap.js` and `main.dart.js` have the same name in every version, so if the browser keeps them it never learns you deployed. `no-cache` doesn't forbid storing them: it forces a check before using them. If you want long caching, since Flutter 3.50 you can build with [`--web-content-hash`](https://docs.flutter.dev/deployment/web), which puts a hash in the names.

Two more details. If the app lives at `example.com/app/`, build with `--base-href /app/` or you'll get a blank page. And by default part of the rendering engine is downloaded from a Google CDN; for a network without Internet access or a strict CSP, use `--no-web-resources-cdn`.

## Android: the key you can't lose

An unsigned APK won't install, and updates have to be signed like the version already on the phone. You create a keystore once and keep it for as long as the app exists.

The [official guide](https://docs.flutter.dev/deployment/android) has you create `android/key.properties` with the path and passwords. That isn't enough: you also have to make `android/app/build.gradle.kts` read it, because the Flutter template signs release builds with the debug keys. Follow that step all the way.

Neither the keystore nor that file goes into Git. Put them in `.gitignore` before the first commit:

```text
android/key.properties
*.jks
*.keystore
```

In CI, the keystore is stored as a base64 secret and rebuilt just before compiling. In GitHub Actions:

```yaml
- name: Restore the signing material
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

The keystore is written outside the project directory, so it doesn't end up inside an artifact or an image. If the runner is yours and isn't destroyed afterwards, delete it in a step that also runs when the build fails. And keep a copy in your password manager: a CI secret can't be read back.

With Play App Signing, if you lose the upload key [you can ask Google to reset it](https://support.google.com/googleplay/android-developer/answer/9842756). If you distribute the APK yourself, there's nobody to ask.

## What you compile, you publish

To point at production or staging you use `--dart-define`:

```bash
flutter build appbundle --release \
  --dart-define=API_URL=https://api.example.com
```

```dart
const apiUrl = String.fromEnvironment('API_URL');
```

It's fine for a URL. It isn't fine for an API key, because it stays inside the binary and anyone can open it:

```bash
unzip -o app-release.apk -d apk/
strings apk/lib/*/libapp.so | grep -i 'example.com'
```

`--obfuscate` doesn't fix it: [it renames symbols, it doesn't encrypt your data](https://docs.flutter.dev/deployment/obfuscate). Only public values go in the app. The rest stays behind an API of your own, for instance in [FastAPI](fastapi.md), which authenticates the user and holds the credentials itself. If you've already published a secret, rotate it; building another version doesn't erase the one that's installed.

If you still obfuscate to make things awkward, add `--split-debug-info` and keep the symbols for every version you release. Without them the error traces can't be read.

## Where I'd start

With the web, if you have the choice. It's fixed in minutes and there are no keys to guard. For Android, sort out signing and the keystore backup on day one, before handing out the first APK: changing keys later forces an uninstall.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## Further reading

The [Flutter in production page in the documentation](https://docs.frikiteam.es/en/doc/programming/flutter/) covers dependency caching in CI, distribution to testers, artifact size and a troubleshooting table. To put the web build behind a proxy, see [Traefik](../traefik/traefik_base.md).
