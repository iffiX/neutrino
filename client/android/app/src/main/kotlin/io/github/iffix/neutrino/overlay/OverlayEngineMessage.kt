package io.github.iffix.neutrino.overlay

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonElement

/**
 * One line of the control channel between the app and an engine program, in either direction, as
 * `client/android/engine/control_message.go` defines it; a field holds a value only for the kinds that
 * name it.
 *
 * @property kind What the line is.
 * @property overlay `start`: the hub's overlay object.
 * @property hostname `start`: the name the phone registers under.
 * @property version `start`: the app's version.
 * @property sdkInt `start`: Android's API level.
 * @property hostDns `start` and `host_dns`: the phone's own resolvers.
 * @property config `start`: the engine's configuration where the app renders one, EasyTier's TOML.
 * @property isOk `tun` and `protected`: whether the app did it.
 * @property text `interfaces` from the app: the phone's interfaces, one per line.
 * @property addresses `tun_request`: the device's addresses with their prefixes.
 * @property routes `tun_request`: the networks routed into it.
 * @property dnsServers `tun_request`: the resolvers the phone asks while it is up.
 * @property searchDomains `tun_request`: the domains a bare name is tried in.
 * @property mtu `tun_request`: the device's MTU.
 * @property phase `status`: `joining`, `waiting` or `on`.
 * @property address `status`: this phone's address with its prefix length.
 * @property peers `status`: the other members.
 * @property code `failed`: the refusal the engine stops on.
 * @property detail `failed`: the engine's own words.
 */
@Serializable
data class OverlayEngineMessage(
    val kind: String,
    val overlay: JsonElement? = null,
    val hostname: String = "",
    val version: String = "",
    @SerialName("sdk_int") val sdkInt: Int = 0,
    @SerialName("host_dns") val hostDns: List<String> = emptyList(),
    val config: String = "",
    @SerialName("is_ok") val isOk: Boolean = false,
    val text: String = "",
    val addresses: List<String> = emptyList(),
    val routes: List<String> = emptyList(),
    @SerialName("dns_servers") val dnsServers: List<String> = emptyList(),
    @SerialName("search_domains") val searchDomains: List<String> = emptyList(),
    val mtu: Int = 0,
    val phase: String = "",
    val address: String = "",
    val peers: List<String> = emptyList(),
    val code: String = "",
    val detail: String = "",
) {
    companion object {
        const val KIND_START = "start"
        const val KIND_TUN = "tun"
        const val KIND_PROTECTED = "protected"
        const val KIND_INTERFACES = "interfaces"
        const val KIND_HOST_DNS = "host_dns"
        const val KIND_RENEW = "renew"
        const val KIND_STOP = "stop"
        const val KIND_TUN_REQUEST = "tun_request"
        const val KIND_PROTECT = "protect"
        const val KIND_STATUS = "status"
        const val KIND_FAILED = "failed"
        const val PHASE_ON = "on"
        const val PHASE_WAITING = "waiting"
    }
}
