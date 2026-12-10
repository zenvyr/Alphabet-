#!/usr/bin/env python3
"""Aplica builder-config.json sobre una copia de la plantilla Capacitor.

Uso:
    python3 apply_config.py --config builder-config.json --root template/

Lee builder-config.json y reescribe en la plantilla:
  - appId / appName: capacitor.config.json (raiz y assets), strings.xml,
    android/app/build.gradle (namespace y applicationId) y el paquete Java
    (mueve el directorio y reescribe los `package ...;`).
  - orientation: android:screenOrientation en MainActivity
    ("auto" = sin atributo, "portrait" / "landscape").
  - fullscreen: windowFullscreen en los estilos AppTheme.NoActionBar y
    AppTheme.NoActionBarLaunch.
  - background: servicio en primer plano y permisos en AndroidManifest,
    y el tipo de servicio + textos de la notificacion en BuilderAudioService.
    Si background.enabled es false, quita el servicio y sus permisos.
  - remoteUpdate: NO se implementa en esta version de la plantilla; si viene
    en true solo se avisa y se deja registrado en builder-config-applied.json.

El script es idempotente respecto a la plantilla original (valores
com.apkbuilder.template / "Plantilla Builder" / "builder-audio"): si se
corre dos veces seguidas sobre el mismo directorio, la segunda vez no
encuentra los valores de la plantilla y falla con un error claro, para
no dejar el proyecto a medias.

Solo usa la biblioteca estandar de Python 3. Sin dependencias.
"""
import argparse
import json
import os
import re
import shutil
import sys

TEMPLATE_PKG = "com.apkbuilder.template"
TEMPLATE_NAME = "Plantilla Builder"
TEMPLATE_CHANNEL = "builder-audio"

PKG_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
ORIENTATIONS = {"auto", "portrait", "landscape"}
BG_TYPES = {"mp3", "multimedia", "location", "special"}

# Tipo de segundo plano -> (foregroundServiceType del manifest,
# constante ServiceInfo en BuilderAudioService, texto de la notificacion,
# nombre del canal, descripcion del canal, permisos extra)
BG_MAP = {
    "mp3": (
        "mediaPlayback",
        "ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK",
        "Reproduciendo música",
        "Reproducción de música",
        "Mantiene la música sonando en segundo plano",
        ["FOREGROUND_SERVICE", "FOREGROUND_SERVICE_MEDIA_PLAYBACK"],
    ),
    "multimedia": (
        "mediaPlayback",
        "ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK",
        "Reproduciendo audio y video",
        "Reproducción multimedia",
        "Mantiene el audio y el video sonando en segundo plano",
        ["FOREGROUND_SERVICE", "FOREGROUND_SERVICE_MEDIA_PLAYBACK"],
    ),
    "location": (
        "location",
        "ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION",
        "Servicio de ubicación activo",
        "Ubicación en segundo plano",
        "Mantiene la ubicación activa en segundo plano",
        ["FOREGROUND_SERVICE", "FOREGROUND_SERVICE_LOCATION",
         "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION"],
    ),
    "special": (
        "dataSync",
        "ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC",
        "Servicio en segundo plano",
        "Servicio en segundo plano",
        "Mantiene la app activa en segundo plano",
        ["FOREGROUND_SERVICE", "FOREGROUND_SERVICE_DATA_SYNC"],
    ),
}


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def replace_or_fail(path, old, new, what):
    text = read(path)
    if old not in text:
        fail(f"no se encontro {what} ({old!r}) en {path}; "
             "¿la plantilla ya fue modificada antes?")
    write(path, text.replace(old, new))


def validate(cfg):
    if not isinstance(cfg, dict):
        fail("builder-config.json debe ser un objeto JSON")
    known = {"name", "package", "orientation", "fullscreen",
             "background", "remoteUpdate"}
    for key in cfg:
        if key not in known:
            print(f"AVISO: clave desconocida en builder-config.json: {key!r} "
                  "(se ignora)")
    name = cfg.get("name")
    if not isinstance(name, str) or not name.strip():
        fail('falta "name": nombre de la app (texto no vacio)')
    package = cfg.get("package")
    if not isinstance(package, str) or not PKG_RE.match(package):
        fail('"package" debe ser un id valido, p. ej. "com.ejemplo.miapp"')
    orientation = cfg.get("orientation", "auto")
    if orientation not in ORIENTATIONS:
        fail(f'"orientation" debe ser una de {sorted(ORIENTATIONS)}')
    fullscreen = cfg.get("fullscreen", False)
    if not isinstance(fullscreen, bool):
        fail('"fullscreen" debe ser true o false')
    bg = cfg.get("background", {})
    if not isinstance(bg, dict):
        fail('"background" debe ser un objeto')
    bg_enabled = bg.get("enabled", False)
    if not isinstance(bg_enabled, bool):
        fail('"background.enabled" debe ser true o false')
    bg_type = bg.get("type", "mp3")
    if bg_enabled and bg_type not in BG_TYPES:
        fail(f'"background.type" debe ser uno de {sorted(BG_TYPES)}')
    remote = cfg.get("remoteUpdate", False)
    if not isinstance(remote, bool):
        fail('"remoteUpdate" debe ser true o false')
    return {
        "name": name.strip(),
        "package": package,
        "orientation": orientation,
        "fullscreen": fullscreen,
        "background_enabled": bg_enabled,
        "background_type": bg_type if bg_enabled else None,
        "remoteUpdate": remote,
    }


def java_dir(root, package):
    return os.path.join(root, "android/app/src/main/java",
                        *package.split("."))


def apply_identity(root, name, package):
    """appId / appName en config, strings, gradle y paquete Java."""
    # capacitor.config.json (raiz y assets generados por `npx cap sync`)
    for rel in ["capacitor.config.json",
                "android/app/src/main/assets/capacitor.config.json"]:
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            print(f"AVISO: no existe {rel}, se omite")
            continue
        replace_or_fail(path, TEMPLATE_PKG, package, "appId de la plantilla")
        replace_or_fail(path, TEMPLATE_NAME, name, "appName de la plantilla")

    # strings.xml
    strings = os.path.join(root,
                           "android/app/src/main/res/values/strings.xml")
    text = read(strings)
    for tag in ("app_name", "title_activity_main"):
        text = re.sub(r'(<string name="%s">).*?(</string>)' % tag,
                      lambda m: m.group(1) + name + m.group(2),
                      text, count=1)
    text = text.replace(TEMPLATE_PKG, package)
    write(strings, text)

    # android/app/build.gradle: namespace y applicationId
    gradle = os.path.join(root, "android/app/build.gradle")
    replace_or_fail(gradle, f'namespace "{TEMPLATE_PKG}"',
                    f'namespace "{package}"', "namespace")
    replace_or_fail(gradle, f'applicationId "{TEMPLATE_PKG}"',
                    f'applicationId "{package}"', "applicationId")

    # Paquete Java: mover directorio y reescribir `package ...;`
    src_dir = java_dir(root, TEMPLATE_PKG)
    dst_dir = java_dir(root, package)
    if not os.path.isdir(src_dir):
        fail(f"no existe el paquete Java de la plantilla: {src_dir}")
    if os.path.abspath(src_dir) != os.path.abspath(dst_dir):
        os.makedirs(os.path.dirname(dst_dir), exist_ok=True)
        shutil.move(src_dir, dst_dir)
        # Limpia directorios padres vacios (com/apkbuilder)
        parent = os.path.dirname(src_dir)
        while parent.startswith(os.path.join(root, "android/app/src/main/java")) \
                and os.path.isdir(parent) and not os.listdir(parent):
            os.rmdir(parent)
            parent = os.path.dirname(parent)
    for fn in os.listdir(dst_dir):
        if fn.endswith(".java"):
            p = os.path.join(dst_dir, fn)
            replace_or_fail(p, f"package {TEMPLATE_PKG};",
                            f"package {package};", "declaracion de paquete")


def apply_orientation(root, orientation):
    manifest = os.path.join(root, "android/app/src/main/AndroidManifest.xml")
    text = read(manifest)
    # Quita cualquier screenOrientation previo en la actividad principal
    text = re.sub(r'\s*android:screenOrientation="[^"]*"', "", text)
    if orientation != "auto":
        text = text.replace(
            'android:name=".MainActivity"',
            f'android:name=".MainActivity"\n            android:screenOrientation="{orientation}"',
            1)
    write(manifest, text)
    print(f"  orientacion: {orientation}")


def apply_fullscreen(root, fullscreen):
    styles = os.path.join(root, "android/app/src/main/res/values/styles.xml")
    text = read(styles)
    item = '\n        <item name="android:windowFullscreen">true</item>'
    text = text.replace(item, "")  # quita el valor previo, si lo habia
    if fullscreen:
        # Agrega windowFullscreen a los dos estilos de actividad
        for style in ("AppTheme.NoActionBarLaunch", "AppTheme.NoActionBar"):
            pat = re.compile(
                r'(<style name="%s"[^>]*>.*?)(\n    </style>)' % re.escape(style),
                re.S)
            text, n = pat.subn(r"\g<1>" + item + r"\g<2>", text, count=1)
            if n == 0:
                fail(f"no se encontro el estilo {style} en styles.xml")
    write(styles, text)
    print(f"  pantalla completa: {'si' if fullscreen else 'no'}")


def replace_marker_block(text, marker, new_inner):
    """Reemplaza el contenido entre los marcadores BUILDER:<marker>:START/END."""
    pat = re.compile(
        r"(<!-- BUILDER:%s:START -->).*?(<!-- BUILDER:%s:END -->)" % (marker, marker),
        re.S)
    if not pat.search(text):
        fail(f"no se encontraron los marcadores BUILDER:{marker} "
             "en AndroidManifest.xml")
    return pat.sub(lambda m: m.group(1) + new_inner + m.group(2), text, count=1)


def apply_background(root, name, package, enabled, bg_type):
    manifest = os.path.join(root, "android/app/src/main/AndroidManifest.xml")
    text = read(manifest)
    service_java = os.path.join(
        root, "android/app/src/main/java", *package.split("."),
        "BuilderAudioService.java")
    if not os.path.exists(service_java):
        fail(f"no existe BuilderAudioService.java en {service_java}")

    if not enabled:
        text = replace_marker_block(text, "BACKGROUND-SERVICE", "\n        ")
        text = replace_marker_block(text, "BACKGROUND-PERMISSIONS", "\n    ")
        write(manifest, text)
        print("  segundo plano: desactivado (sin servicio ni permisos)")
        return

    fg_type, constant, notif_text, ch_name, ch_desc, perms = BG_MAP[bg_type]
    service_block = (
        "\n        <service\n"
        '            android:name=".BuilderAudioService"\n'
        '            android:exported="false"\n'
        f'            android:foregroundServiceType="{fg_type}" />\n        '
    )
    text = replace_marker_block(text, "BACKGROUND-SERVICE", service_block)
    perms_block = "".join(
        f'\n    <uses-permission android:name="android.permission.{p}" />'
        for p in perms + ["POST_NOTIFICATIONS"])
    text = replace_marker_block(text, "BACKGROUND-PERMISSIONS",
                                perms_block + "\n    ")
    write(manifest, text)

    # BuilderAudioService: titulo, texto, canal y constante del tipo
    svc = read(service_java)
    svc = svc.replace(TEMPLATE_NAME, name)
    svc = svc.replace(TEMPLATE_CHANNEL,
                      package.replace(".", "-") + "-audio")
    svc = re.sub(r'(\.setContentText\(").*?("\))',
                 lambda m: m.group(1) + notif_text + m.group(2),
                 svc, count=1)
    svc = re.sub(r'(new NotificationChannel\(\s*CHANNEL_ID,\s*")[^"]*(")',
                 lambda m: m.group(1) + ch_name + m.group(2),
                 svc, count=1)
    svc = re.sub(r'(channel\.setDescription\(")[^"]*(")',
                 lambda m: m.group(1) + ch_desc + m.group(2),
                 svc, count=1)
    svc = re.sub(r"ServiceInfo\.FOREGROUND_SERVICE_TYPE_\w+",
                 constant, svc, count=1)
    write(service_java, svc)
    print(f"  segundo plano: {bg_type} "
          f"(servicio {fg_type}, permisos: {', '.join(perms)})")


def main():
    ap = argparse.ArgumentParser(
        description="Aplica builder-config.json sobre la plantilla Capacitor.")
    ap.add_argument("--config", required=True,
                    help="ruta a builder-config.json")
    ap.add_argument("--root", required=True,
                    help="directorio de la plantilla (copia de template/)")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = validate(json.load(f))
    root = args.root
    if not os.path.isfile(os.path.join(root, "capacitor.config.json")):
        fail(f"no parece una plantilla Capacitor: {root}")

    print(f"Aplicando config a {root}:")
    print(f"  nombre: {cfg['name']}")
    print(f"  paquete: {cfg['package']}")
    apply_identity(root, cfg["name"], cfg["package"])
    apply_orientation(root, cfg["orientation"])
    apply_fullscreen(root, cfg["fullscreen"])
    apply_background(root, cfg["name"], cfg["package"],
                     cfg["background_enabled"], cfg["background_type"])

    if cfg["remoteUpdate"]:
        print("  AVISO: remoteUpdate=true, pero la actualizacion remota NO "
              "esta implementada en esta version de la plantilla: el APK "
              "compilado no se actualizara solo. Se deja registrado.")
    with open(os.path.join(root, "builder-config-applied.json"),
              "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    print("Listo.")


if __name__ == "__main__":
    main()
