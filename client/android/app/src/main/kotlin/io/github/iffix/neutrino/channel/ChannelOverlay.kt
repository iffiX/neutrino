package io.github.iffix.neutrino.channel

import io.github.iffix.neutrino.OVERLAY_EASYTIER_MODE_CONSOLE
import io.github.iffix.neutrino.OVERLAY_EASYTIER_MODE_MANUAL
import io.github.iffix.neutrino.OVERLAY_PROVIDER_EASYTIER
import io.github.iffix.neutrino.OVERLAY_PROVIDER_NETBIRD
import io.github.iffix.neutrino.OVERLAY_PROVIDER_TAILSCALE
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/**
 * What this phone joins one of a hub's virtual networks with, from the link and each `state`.
 *
 * @property provider `netbird`, `easytier` or `tailscale`.
 * @property mode EasyTier's mode, `manual` or `console`; empty for NetBird.
 * @property setupKey NetBird's reusable setup key.
 * @property managementUrl NetBird's management plane; empty for NetBird's own.
 * @property fqdn The hub's name on the NetBird network, or its MagicDNS name on the tailnet.
 * @property networkName The EasyTier network, in manual mode.
 * @property networkSecret Its secret.
 * @property peer The address the EasyTier network is met at, in manual mode.
 * @property configServer The EasyTier console with its account token, in console mode.
 * @property isSecureMode Whether the console is spoken to over its secure tunnel.
 * @property hubAddress The hub's own address on the network, empty when not known.
 * @property hubNetwork The network of the hub's address with its prefix, as `100.88.0.0/16`, empty when
 *   not known.
 * @property tailnet The tailnet, by its MagicDNS suffix.
 * @property authKey A one-time key to join the tailnet with, carried by a link alone and kept on the binding.
 */
@Serializable
data class ChannelOverlay(
    val provider: String,
    val mode: String = "",
    @SerialName("setup_key") val setupKey: String = "",
    @SerialName("management_url") val managementUrl: String = "",
    val fqdn: String = "",
    @SerialName("network_name") val networkName: String = "",
    @SerialName("network_secret") val networkSecret: String = "",
    val peer: String = "",
    @SerialName("config_server") val configServer: String = "",
    @SerialName("is_secure_mode") val isSecureMode: Boolean = false,
    @SerialName("hub_address") val hubAddress: String = "",
    @SerialName("hub_network") val hubNetwork: String = "",
    val tailnet: String = "",
    @SerialName("auth_key") val authKey: String = "",
) {
    /** The EasyTier mode this object runs, `manual` when a hub named none. */
    val easyTierMode: String
        get() = mode.ifEmpty { OVERLAY_EASYTIER_MODE_MANUAL }

    /** Whether this object carries everything its provider and mode need. */
    val isUsable: Boolean
        get() = when (provider) {
            OVERLAY_PROVIDER_NETBIRD -> setupKey.isNotBlank()

            OVERLAY_PROVIDER_TAILSCALE -> tailnet.isNotBlank()

            OVERLAY_PROVIDER_EASYTIER -> when (easyTierMode) {
                OVERLAY_EASYTIER_MODE_MANUAL -> networkName.isNotBlank() && networkSecret.isNotBlank() &&
                    peer.isNotBlank()

                OVERLAY_EASYTIER_MODE_CONSOLE -> configServer.isNotBlank()

                else -> false
            }

            else -> false
        }

    /** The name the picker shows it by. */
    val title: String
        get() = when (provider) {
            OVERLAY_PROVIDER_NETBIRD -> "NetBird"
            OVERLAY_PROVIDER_EASYTIER -> "EasyTier"
            OVERLAY_PROVIDER_TAILSCALE -> "Tailscale"
            else -> provider
        }
}
