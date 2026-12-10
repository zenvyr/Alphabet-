package com.apkbuilder.template;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;

import androidx.core.app.NotificationCompat;

/**
 * ForegroundService que mantiene vivo el proceso de la app mientras suena
 * musica, para que el WebView no se suspenda en segundo plano con la
 * pantalla prendida.
 *
 * Muestra una notificacion persistente ("Plantilla Builder" /
 * "Reproduciendo musica"; el titulo y el texto se sustituyen con el nombre
 * de la app y el tipo de segundo plano al aplicar builder-config.json).
 * El tipo de servicio (mediaPlayback, location o dataSync) se declara en el
 * AndroidManifest (android:foregroundServiceType), como exige Android 14+.
 * startForeground se llama en onStartCommand, dentro de los primeros
 * segundos tras startForegroundService.
 */
public class BuilderAudioService extends Service {

    public static final String CHANNEL_ID = "builder-audio";
    private static final int NOTIFICATION_ID = 1;

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        createNotificationChannel();
        Notification notification = new NotificationCompat.Builder(this, CHANNEL_ID)
                .setContentTitle("Plantilla Builder")
                .setContentText("Reproduciendo música")
                .setSmallIcon(R.drawable.ic_launcher)
                .setOngoing(true)
                .setCategory(Notification.CATEGORY_SERVICE)
                .setPriority(NotificationCompat.PRIORITY_LOW)
                .build();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(NOTIFICATION_ID, notification,
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        } else {
            startForeground(NOTIFICATION_ID, notification);
        }
        return START_STICKY;
    }

    @Override
    public void onDestroy() {
        stopForeground(true);
        super.onDestroy();
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID,
                    "Reproducción de música",
                    NotificationManager.IMPORTANCE_LOW);
            channel.setDescription("Mantiene la música sonando en segundo plano");
            NotificationManager nm = getSystemService(NotificationManager.class);
            if (nm != null) {
                nm.createNotificationChannel(channel);
            }
        }
    }
}
