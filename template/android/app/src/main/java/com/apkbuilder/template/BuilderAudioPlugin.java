package com.apkbuilder.template;

import android.content.Intent;
import android.os.Build;

import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Plugin Capacitor para mantener el audio sonando en segundo plano.
 *
 * El WebView de la app se suspende al salir con la pantalla prendida y el
 * audio muere. start() levanta un ForegroundService con notificacion
 * persistente (BuilderAudioService) y stop() lo baja.
 *
 * Lado web: desde JavaScript se llama a
 *   window.Capacitor.Plugins.BuilderAudio.start()  (al empezar a sonar)
 *   window.Capacitor.Plugins.BuilderAudio.stop()   (al pausar / terminar)
 * Si el plugin no existe (navegador), esas llamadas no se hacen: el codigo
 * web debe comprobar que window.Capacitor.Plugins.BuilderAudio exista.
 */
@CapacitorPlugin(name = "BuilderAudio")
public class BuilderAudioPlugin extends Plugin {

    @PluginMethod
    public void start(PluginCall call) {
        try {
            Intent intent = new Intent(getContext(), BuilderAudioService.class);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                getContext().startForegroundService(intent);
            } else {
                getContext().startService(intent);
            }
            call.resolve();
        } catch (Exception e) {
            call.reject("No se pudo iniciar el audio en primer plano", e);
        }
    }

    @PluginMethod
    public void stop(PluginCall call) {
        try {
            getContext().stopService(new Intent(getContext(), BuilderAudioService.class));
            call.resolve();
        } catch (Exception e) {
            call.reject("No se pudo detener el audio en primer plano", e);
        }
    }
}
