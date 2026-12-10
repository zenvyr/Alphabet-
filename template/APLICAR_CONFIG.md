# Plantilla Capacitor (template/)

Plantilla genérica basada en el proyecto Capacitor ya verificado de
`~/workspace/capacitor-zenvyr/` (Capacitor 7.6.11, appId original
`com.zenvyr.music`, SDK 35, Java). El proyecto original **no se tocó**: se
copió y se generalizó aquí.

## Identidad de la plantilla (valores que el script sustituye)

- Paquete Java / appId: `com.apkbuilder.template`
- Nombre: `Plantilla Builder`
- Canal de notificación: `builder-audio`
- Plugin Capacitor: `BuilderAudio` (clases `BuilderAudioPlugin` /
  `BuilderAudioService`)

## Qué se reutilizó de capacitor-zenvyr (sin cambios de lógica)

- `capacitor.config.json`, `package.json` (+ `package-lock.json` para
  `npm ci` reproducible), `android/build.gradle`,
  `android/settings.gradle`, `android/capacitor.settings.gradle`,
  `android/variables.gradle`, `android/gradle.properties`,
  `android/capacitor-cordova-android-plugins/`.
- `android/app/build.gradle`, `capacitor.build.gradle`,
  `proguard-rules.pro`, `res/layout/activity_main.xml`,
  `res/xml/config.xml`, `res/xml/file_paths.xml`, los tests de ejemplo
  (`com/getcapacitor/myapp/`).
- `MainActivity.java` (solo cambia el plugin que registra),
  `BuilderAudioPlugin.java` y `BuilderAudioService.java` (antes
  `ZenvyrAudio*`, misma lógica: `start()` / `stop()` + notificación
  persistente; solo cambian paquete, nombres y los textos, que el script
  sustituye con el nombre de la app y el tipo de segundo plano).
- `AndroidManifest.xml` (misma estructura; el servicio y los permisos de
  segundo plano van entre marcadores `BUILDER:...` que el script reescribe).

## Qué se cambió para generalizarla

1. **Paquete y nombres:** `com.zenvyr.music` → `com.apkbuilder.template`;
   `ZenvyrAudio*` → `BuilderAudio*`; plugin `"ZenvyrAudio"` →
   `"BuilderAudio"`; textos "Zenvyr" → "Plantilla Builder".
2. **La web no viene en la plantilla:** `www/` (con los MP3, PNG y WebP
   de la app personal) no se copió. La web la trae cada proyecto en
   `projects/<nombre>/web/` y el workflow la copia a `template/www`
   antes de `npx cap sync android`.
3. **Sin binarios** (la subida al repo es por snapshot, solo texto UTF-8):
   - `gradle-wrapper.jar` y `gradlew` / `gradlew.bat`: eliminados. El
     workflow instala Gradle 8.11.1 con `gradle/actions/setup-gradle`.
   - Los 11 `splash.png` (`drawable*/`): eliminados. El splash ahora es
     un color sólido (`@color/splash_background`, `#111111`) en
     `styles.xml` (`AppTheme.NoActionBarLaunch`).
   - Los 15 PNG de `mipmap-*/` (`ic_launcher*.png`): eliminados. El
     icono ahora es vectorial: `drawable/ic_launcher.xml` (cuadrado rojo
     + triángulo de play blanco), `drawable/ic_launcher_foreground.xml`
     (triángulo blanco) y `drawable/ic_launcher_background.xml` (fondo
     rojo). El manifest apunta a `@drawable/ic_launcher` y los
     adaptive-icon de `mipmap-anydpi-v26/` al vector de primer plano.
     La notificación del servicio usa `R.drawable.ic_launcher`.
   - `android/app/src/main/assets/public/` (copia generada de la web):
     no se copió; la regenera `npx cap sync android` en el workflow.
   - `node_modules/`: no se copió; el workflow hace `npm ci`.
   - `NOTAS.md` (notas de la app personal): no se copió.
4. **Colores propios** (`res/values/colors.xml`, nuevo): rojo `#D32F2F`,
   rojo oscuro `#7F0000`, acento `#FF5252` y fondo de splash `#111111`
   (estilo rojo/negro/blanco del Builder). Antes los colores venían de la
   librería de Capacitor (`#3F51B5` y compañía).
5. **Marcadores para el script** en `AndroidManifest.xml`:
   `<!-- BUILDER:BACKGROUND-SERVICE:START/END -->` y
   `<!-- BUILDER:BACKGROUND-PERMISSIONS:START/END -->`.

## Cómo se aplica la config (scripts/apply_config.py)

```
python3 scripts/apply_config.py --config builder-config.json --root template/
```

El script (Python 3, solo biblioteca estándar):

1. Valida `builder-config.json` (nombre no vacío, paquete con formato
   `com.algo.app`, orientación `auto|portrait|landscape`, segundo plano
   `mp3|multimedia|location|special`).
2. Sustituye appId/appName en `capacitor.config.json` (raíz y assets),
   `res/values/strings.xml` y `android/app/build.gradle`
   (`namespace` y `applicationId`).
3. Mueve el paquete Java (`com/apkbuilder/template` → el del paquete
   nuevo) y reescribe los `package ...;`.
4. Orientación: agrega (o quita) `android:screenOrientation` en
   `MainActivity` (`auto` = sin atributo).
5. Pantalla completa: agrega/quita `android:windowFullscreen` en los
   estilos `AppTheme.NoActionBar` y `AppTheme.NoActionBarLaunch`.
6. Segundo plano: reescribe el bloque del servicio y los permisos entre
   los marcadores del manifest, y en `BuilderAudioService.java` el
   título, el texto y el canal de la notificación, el id del canal
   (`<paquete-con-guiones>-audio`) y la constante `ServiceInfo.*`
   según el tipo. Si está desactivado, quita el servicio y los permisos.
7. Deja constancia en `template/builder-config-applied.json`.

Si `remoteUpdate` viene en `true`, el script avisa: la actualización
remota **no está implementada** en esta versión de la plantilla.

El script falla con un error claro si se corre dos veces sobre la misma
copia (ya no encuentra los valores de la plantilla): el workflow siempre
trabaja sobre una copia fresca del checkout.

## Mapeo de segundo plano (lo aplica el script)

| Tipo | `foregroundServiceType` | Constante `ServiceInfo` | Permisos extra |
|---|---|---|---|
| `mp3` | `mediaPlayback` | `FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK` | `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_MEDIA_PLAYBACK` |
| `multimedia` | `mediaPlayback` | `FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK` | los mismos que `mp3` |
| `location` | `location` | `FOREGROUND_SERVICE_TYPE_LOCATION` | `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION`, `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION` |
| `special` | `dataSync` | `FOREGROUND_SERVICE_TYPE_DATA_SYNC` | `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_DATA_SYNC` |

En todos los casos se agrega además `POST_NOTIFICATIONS` (Android 13+
exige permiso en tiempo de ejecución para mostrar la notificación del
servicio; si el usuario lo niega, el servicio sigue corriendo pero sin
notificación visible). `INTERNET` va siempre, fuera de los marcadores.

## API del plugin para la web

```js
var p = window.Capacitor && window.Capacitor.Plugins &&
  window.Capacitor.Plugins.BuilderAudio;
if (p) { p.start(); }  // al empezar a sonar
if (p) { p.stop(); }   // al pausar o terminar
```

El plugin solo existe dentro del APK. En el navegador hay que comprobar
que exista antes de llamarlo.
