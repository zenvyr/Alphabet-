package com.apkbuilder.template;

import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(BuilderAudioPlugin.class);
        super.onCreate(savedInstanceState);
    }
}
