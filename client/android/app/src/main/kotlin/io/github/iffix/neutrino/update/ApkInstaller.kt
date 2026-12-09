package io.github.iffix.neutrino.update

import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.channel.ChannelResult
import java.io.File
import java.io.IOException

/**
 * Hands a checked APK to the system's package installer in a session of its own. The system asks
 * the person to allow installs from the app the first time, and to confirm each install;
 * [ApkInstallReceiver] shows those screens and takes the outcome.
 *
 * @param context The app.
 */
class ApkInstaller(private val context: Context) {
    /**
     * Write the APK into an install session and commit it.
     *
     * @param apk The checked APK.
     * @return Ok once committed; `update_install_failed {exit_code}` when the session could not be written.
     */
    fun install(apk: File): ChannelResult<Unit> {
        val installer = context.packageManager.packageInstaller
        val params = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL)
        params.setAppPackageName(context.packageName)
        return try {
            val id = installer.createSession(params)
            installer.openSession(id).use { session ->
                apk.inputStream().use { input ->
                    session.openWrite(apk.name, 0, apk.length()).use { output ->
                        input.copyTo(output)
                        session.fsync(output)
                    }
                }
                val outcome = Intent(context, ApkInstallReceiver::class.java)
                val pending = PendingIntent.getBroadcast(
                    context,
                    id,
                    outcome,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE,
                )
                session.commit(pending.intentSender)
            }
            ChannelResult.Ok(Unit)
        } catch (error: IOException) {
            Log.w(CLIENT_LOG_TAG, "update: the install session was not written: ${error.message}")
            ChannelResult.refused(CODE_INSTALL_FAILED, "exit_code" to "${PackageInstaller.STATUS_FAILURE}")
        } catch (error: SecurityException) {
            Log.w(CLIENT_LOG_TAG, "update: the install session was refused: ${error.message}")
            ChannelResult.refused(CODE_INSTALL_FAILED, "exit_code" to "${PackageInstaller.STATUS_FAILURE}")
        }
    }

    private companion object {
        const val CODE_INSTALL_FAILED = "update_install_failed"
    }
}
