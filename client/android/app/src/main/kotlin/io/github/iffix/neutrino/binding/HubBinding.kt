package io.github.iffix.neutrino.binding

import io.github.iffix.neutrino.channel.ChannelOverlay
import io.github.iffix.neutrino.channel.ChannelPath
import io.github.iffix.neutrino.path_test.PathTest
import java.security.MessageDigest
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/**
 * What this phone keeps of one hub it joined, in the desktop client's binding shape.
 *
 * @property id The key this phone keeps the binding under, made here when the link was read, and
 *   the name the transport knows the hub by.
 * @property name The name this phone joined under.
 * @property hubId The hub's id from its welcome.
 * @property hubName The hub's name from its welcome.
 * @property gatewayUrl The address that last answered.
 * @property gatewayUrls Every address the hub answers on, from the link and then each state.
 * @property sshRelayUrl The member of [gatewayUrls] that is the SSH relay's address, from the last state.
 * @property frpsUrl The member of [gatewayUrls] that is the own frp server's address, from the last state.
 * @property sakurafrpUrl The member of [gatewayUrls] that is SakuraFrp's address, from the last state.
 * @property openfrpUrl The member of [gatewayUrls] that is OpenFrp's address, from the last state.
 * @property chmlfrpUrl The member of [gatewayUrls] that is ChmlFrp's address, from the last state.
 * @property hubKey The hub's static public key, 64 lowercase hex characters; empty in a binding of 0.5.
 * @property privateKey This phone's static private key for the hub, 64 lowercase hex characters,
 *   made when the link was read.
 * @property token The secret the hub keeps by its digest; empty while the ticket is unspent.
 * @property ticket The link's ticket while it is unspent; empty once the join is done.
 * @property hubBindingId The id the hub gave the binding when its ticket was spent.
 * @property overlays What this phone joins the hub's virtual networks with, preferred first.
 * @property isAutoConnect Whether a start connects the hub's virtual network once: Connect at start, on
 *   for one hub at a time.
 * @property overlayChoice The provider the person picked, empty for the hub's first.
 * @property disabledPaths The paths switched off in Configure, which no round dials.
 * @property lastConnectedAt When the last session ended, in seconds since the epoch; null before any.
 * @property lastReachedThrough The way the last session reached the hub, empty before any.
 * @property test The hub's last finished performance test, null before the first.
 */
@Serializable
data class HubBinding(
    val id: String,
    val name: String = "",
    @SerialName("hub_id") val hubId: String = "",
    @SerialName("hub_name") val hubName: String = "",
    @SerialName("gateway_url") val gatewayUrl: String,
    @SerialName("gateway_urls") val gatewayUrls: List<String> = emptyList(),
    @SerialName("ssh_relay_url") val sshRelayUrl: String = "",
    @SerialName("frps_url") val frpsUrl: String = "",
    @SerialName("sakurafrp_url") val sakurafrpUrl: String = "",
    @SerialName("openfrp_url") val openfrpUrl: String = "",
    @SerialName("chmlfrp_url") val chmlfrpUrl: String = "",
    @SerialName("hub_key") val hubKey: String = "",
    @SerialName("private_key") val privateKey: String = "",
    val token: String,
    val ticket: String = "",
    @SerialName("hub_binding_id") val hubBindingId: String = "",
    val overlays: List<ChannelOverlay> = emptyList(),
    @SerialName("is_auto_connect") val isAutoConnect: Boolean = false,
    @SerialName("overlay_choice") val overlayChoice: String = "",
    @SerialName("disabled_paths") val disabledPaths: List<String> = emptyList(),
    @SerialName("last_connected_at") val lastConnectedAt: Double? = null,
    @SerialName("last_reached_through") val lastReachedThrough: String = "",
    val test: PathTest? = null,
) {
    /** Every address the binding holds: the hub's list, and the one that last answered when it is not in it. */
    val storedUrls: List<String>
        get() = if (gatewayUrl in gatewayUrls || gatewayUrl.isEmpty()) gatewayUrls else gatewayUrls + gatewayUrl

    /** The address of each path through a server, empty while the hub names none. */
    val serverUrls: Map<ChannelPath, String>
        get() = mapOf(
            ChannelPath.SSH_RELAY to sshRelayUrl,
            ChannelPath.FRPS to frpsUrl,
            ChannelPath.SAKURAFRP to sakurafrpUrl,
            ChannelPath.OPENFRP to openfrpUrl,
            ChannelPath.CHMLFRP to chmlfrpUrl,
        )

    /** Whether the binding waits for its ticket to be spent: no hello goes before. */
    val isPending: Boolean
        get() = ticket.isNotEmpty()

    /** Whether the binding is of 0.5's shape, pinned by a certificate this build cannot check. */
    val isKeyMissing: Boolean
        get() = hubKey.isEmpty() || privateKey.isEmpty()

    /** The id the hub knows the binding by. */
    val boundId: String
        get() = hubBindingId.ifEmpty { id }

    /** The name a screen shows: the hub's own, else its address. */
    val title: String
        get() = hubName.ifEmpty { gatewayUrl }

    /** The psk a bound knock carries: the SHA-256 of the token, 64 lowercase hex characters. */
    val psk: String
        get() = MessageDigest.getInstance("SHA-256").digest(token.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }
}
