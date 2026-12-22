package io.github.iffix.neutrino.tailscale

import android.app.Activity
import android.net.VpnService
import android.os.Bundle
import io.github.iffix.neutrino.OVERLAY_PROVIDER_TAILSCALE
import io.github.iffix.neutrino.overlay.OverlayVpnService

/**
 * The prototype's trigger in a debug build: started with the extra `stop` set it leaves the network,
 * otherwise it asks for the VPN consent once and runs the Tailscale engine on the probe binding.
 */
class TailscaleProbeActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (intent.getBooleanExtra(EXTRA_STOP, false)) {
            startService(OverlayVpnService.stopIntent(this))
            finish()
            return
        }
        val consent = VpnService.prepare(this)
        if (consent == null) {
            run()
        } else {
            @Suppress("DEPRECATION")
            startActivityForResult(consent, CONSENT_REQUEST)
        }
    }

    @Deprecated("The platform's own result call")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: android.content.Intent?) {
        @Suppress("DEPRECATION")
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == CONSENT_REQUEST && resultCode == RESULT_OK) run() else finish()
    }

    private fun run() {
        startService(OverlayVpnService.startIntent(this, PROBE_BINDING, OVERLAY_PROVIDER_TAILSCALE))
        finish()
    }

    private companion object {
        const val EXTRA_STOP = "stop"
        const val CONSENT_REQUEST = 1
        const val PROBE_BINDING = "probe"
    }
}
