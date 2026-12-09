package io.github.iffix.neutrino.update

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG

/**
 * The app was replaced by an update: the system starts its process to deliver this, and the
 * process's start brings the app core back for the hubs joined.
 */
class AppReplacedReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Intent.ACTION_MY_PACKAGE_REPLACED) return
        Log.i(CLIENT_LOG_TAG, "update: this app was replaced; its core starts again")
    }
}
