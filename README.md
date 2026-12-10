# APK Builder — servidor de compilación

Este repositorio compila APKs de Android con GitHub Actions. La app
constructora del teléfono **no compila nada**: arma un proyecto (página web
+ configuración) y este servidor lo convierte en APK en la nube.

## Flujo completo

1. **En el teléfono (app constructora):** eliges tu archivo (HTML o ZIP),
   pones nombre, icono y paquete, eliges orientación, pantalla completa y
   segundo plano, y la app genera un proyecto listo para compilar.
2. **Descargas el proyecto** del teléfono (un ZIP con la web y el archivo
   `builder-config.json`).
3. **Subes el proyecto** a este repositorio, dentro de `projects/<nombre>/`,
   o se lo mandas a Muse para que lo suba por ti.
4. **GitHub Actions compila:** al hacer push a `projects/` se compila solo
   cada proyecto que cambió; también se puede lanzar a mano desde la
   pestaña *Actions → Compilar APK → Run workflow* eligiendo el proyecto.
5. **Descargas el APK:** en la pestaña *Releases* del repositorio aparece
   un Release `build-<proyecto>-<número>` con el APK como archivo, y
   también queda guardado como artefacto de la corrida (*Actions → la
   corrida → Artifacts*).

## Cómo es un proyecto

Una carpeta en `projects/<nombre>/` con:

```
projects/mi-app/
├── builder-config.json   ← configuración (nombre, paquete, orientación...)
└── web/                  ← tu página web (index.html en la raíz)
    └── index.html
```

Si el proyecto no trae carpeta `web/`, se usan todos sus archivos (menos
`builder-config.json`) como la web.

Ejemplo mínimo listo para probar: `projects/_ejemplo/`.

### builder-config.json

```json
{
  "name": "Mi App",
  "package": "com.ejemplo.miapp",
  "orientation": "auto",
  "fullscreen": false,
  "background": { "enabled": true, "type": "mp3" },
  "remoteUpdate": false
}
```

| Campo | Qué hace |
|---|---|
| `name` | Nombre de la app (se ve en el teléfono y en la notificación). |
| `package` | Identificador único, formato `com.algo.app`. No puede repetirse con otra app instalada. |
| `orientation` | `"auto"` (gira con el teléfono), `"portrait"` (siempre vertical) o `"landscape"` (siempre horizontal). |
| `fullscreen` | `true` oculta la barra de estado y la barra de navegación. |
| `background.enabled` | `true` activa el servicio en primer plano para que la app siga viva en segundo plano. |
| `background.type` | Qué tipo de servicio: ver la tabla de abajo. |
| `remoteUpdate` | Por ahora **no hace nada**: la actualización remota no está implementada en esta versión de la plantilla. El APK compilado no se actualizará solo. |

## Segundo plano: qué servicio y qué permisos pone cada tipo

| Tipo | Para qué | Servicio en primer plano | Permisos que agrega |
|---|---|---|---|
| `mp3` | Música / audio | `mediaPlayback` | `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_MEDIA_PLAYBACK`, `POST_NOTIFICATIONS` |
| `multimedia` | Audio y video | `mediaPlayback` | Los mismos que `mp3` |
| `location` | Ubicación (GPS) | `location` | `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION`, `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION`, `POST_NOTIFICATIONS` |
| `special` | Otros usos en segundo plano | `dataSync` | `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_DATA_SYNC`, `POST_NOTIFICATIONS` |

Con `background.enabled: false` no se agrega ningún servicio ni permiso de
segundo plano (solo queda `INTERNET`, que todas las apps llevan).

### Cómo lo usa tu página web

La plantilla trae el plugin Capacitor **BuilderAudio**. Desde tu JavaScript:

```js
var p = window.Capacitor && window.Capacitor.Plugins &&
  window.Capacitor.Plugins.BuilderAudio;
if (p) { p.start(); }  // al empezar a sonar
if (p) { p.stop(); }   // al pausar o terminar
```

En el navegador `window.Capacitor` no existe y no pasa nada: el código debe
comprobar que el plugin exista antes de llamarlo, como en el ejemplo de
`projects/_ejemplo/web/index.html`.

> **Ubicación:** el tipo `location` solo mantiene el servicio vivo; tu web
> sigue necesitando pedir el permiso de ubicación al usuario y leer el GPS
> con la API web (`navigator.geolocation`). Si el usuario no concede el
> permiso, Android puede detener el servicio.

## Qué es la plantilla (`template/`)

Una app Capacitor 7.6.11 genérica (appId `com.apkbuilder.template`, nombre
"Plantilla Builder") con:

- Un `ForegroundService` (`BuilderAudioService`) + plugin (`BuilderAudio`)
  que mantienen la app viva en segundo plano con una notificación.
- Icono y splash como **vectores XML** (nada de PNG): el icono es un
  triángulo de "play" blanco sobre rojo.
- Sin `gradle-wrapper.jar`: el workflow instala Gradle 8.11.1 y el Android
  SDK 35 en el runner.

El script `scripts/apply_config.py` aplica el `builder-config.json` sobre
la plantilla (nombre, paquete, orientación, pantalla completa y segundo
plano). Está documentado en `template/APLICAR_CONFIG.md`.

## Nota honesta sobre el costo

La compilación corre en **GitHub Actions con los minutos gratis del plan
free** (2,000 minutos al mes en repositorios públicos; en privados, 2,000
minutos para cuentas free). Cada compilación tarda unos minutos (instalar
JDK, SDK, Node y dependencias). Si se acaban los minutos gratis del mes,
GitHub cobra por minuto extra: no hay que poner tarjeta si no se quiere
pagar, simplemente las compilaciones se quedan en espera hasta el mes
siguiente. Este repositorio **no guarda claves ni tarjetas**.

## El APK que sale

- Es un APK **debug, sin firmar**: se instala en Android activando
  "instalar apps desconocidas" para esa fuente. Funciona igual que uno
  firmado para uso personal.
- **No sirve para subir a Google Play**: Play exige APK/AAB firmado en
  release con una clave (keystore). Eso no está en este workflow.

## Archivos del repositorio

```
.github/workflows/build-apk.yml   ← el workflow que compila
scripts/apply_config.py           ← aplica builder-config.json a la plantilla
template/                         ← plantilla Capacitor generalizada
projects/_ejemplo/                ← proyecto mínimo de ejemplo
```

## Probar que el servidor funciona

Sube este repositorio tal cual a GitHub y lanza el workflow a mano
(*Actions → Compilar APK → Run workflow*, proyecto `_ejemplo`). Si todo va
bien, en unos minutos aparece el Release `build-_ejemplo-1` con el APK del
ejemplo ("Hola mundo").
