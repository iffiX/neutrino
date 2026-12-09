package io.github.iffix.neutrino.update

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.os.Build
import io.github.iffix.neutrino.NeutrinoApplication
import io.github.iffix.neutrino.channel.ChannelResult

/**
 * The outcome of an install session the update committed: the system's own screen when the person has
 * to allow or confirm the install; `update_declined` on the Update card when they did not, and
 * `update_install_failed {exit_code}` with the installer's status for any other failure.
 */
class ApkInstallReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)
        when (status) {
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                val confirm = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    intent.getParcelableExtra(Intent.EXTRA_INTENT, Intent::class.java)
                } else {
                    @Suppress("DEPRECATION")
                    intent.getParcelableExtra(Intent.EXTRA_INTENT)
                } ?: return
                context.startActivity(confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            }

            PackageInstaller.STATUS_SUCCESS -> Unit

            else -> {
                val refusal = if (status == PackageInstaller.STATUS_FAILURE_ABORTED) {
                    ChannelResult.refused("update_declined")
                } else {
                    ChannelResult.refused("update_install_failed", "exit_code" to "$status")
                }
                (context.applicationContext as? NeutrinoApplication)?.updater?.installFailed(refusal)
            }
        }
    }
}
