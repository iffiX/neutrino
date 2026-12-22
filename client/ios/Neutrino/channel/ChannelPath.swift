import Foundation

/// The way a candidate address reaches a hub, known before its hello, with the rank a round on a connected hub
/// compares: `lan`, then `direct`, then the virtual networks, then the frp tunnels, then the hub's Cloudflare Tunnel,
/// then the SSH relay.
enum ChannelPath: String {
    /// An address inside a network this phone holds an address in.
    case lan
    /// Any other address of the hub's.
    case direct
    /// The hub's address on its NetBird network.
    case netbird
    /// The hub's address on its EasyTier network.
    case easytier
    /// The own frp server's address the hub's state names.
    case frps
    /// SakuraFrp's address the hub's state names.
    case sakurafrp
    /// OpenFrp's address the hub's state names.
    case openfrp
    /// ChmlFrp's address the hub's state names.
    case chmlfrp
    /// The hub's Cloudflare Tunnel hostname, any `cf://` address.
    case cloudflare
    /// The SSH relay's address the hub's state names.
    case sshRelay = "ssh_relay"

    /// The path's place, 1 the best.
    var rank: Int {
        switch self {
        case .lan: return 1
        case .direct: return 2
        case .netbird, .easytier: return 3
        case .frps, .sakurafrp, .openfrp, .chmlfrp: return 4
        case .cloudflare: return 5
        case .sshRelay: return 6
        }
    }

    /// The path of one candidate address.
    ///
    /// - Parameters:
    ///   - url: The address, `tcp://host:port` or `cf://hostname`.
    ///   - overlays: The hub's virtual networks, whose hub address and hub name are that engine's path.
    ///   - serverPaths: The SSH relay's, the own frp server's, SakuraFrp's, OpenFrp's and ChmlFrp's addresses from
    ///     the hub's last state.
    ///   - localNetworks: The networks this phone holds an address in.
    /// - Returns: `cloudflare` for a `cf://` address, the engine for the hub's address or name on a virtual network,
    ///   the server's path for its address, `lan` inside a local network, else `direct`.
    static func of(
        url: String, overlays: [ChannelOverlay], serverPaths: [String: ChannelPath],
        localNetworks: [ChannelLocalNetwork]
    ) -> ChannelPath {
        if ChannelAddress.isCloudflare(url) { return .cloudflare }
        let host = ChannelAddress.host(of: url)
        if !host.isEmpty, let overlay = overlays.first(where: { $0.hubAddress == host }) {
            return ChannelPath(rawValue: overlay.provider) ?? .direct
        }
        let name = bare(host)
        if !name.isEmpty, let overlay = overlays.first(where: { bare($0.fqdn) == name }) {
            return ChannelPath(rawValue: overlay.provider) ?? .direct
        }
        if let path = serverPaths[url] { return path }
        if let address = ChannelLocalNetwork.bytes(of: host), localNetworks.contains(where: { $0.holds(address) }) {
            return .lan
        }
        return .direct
    }

    /// A name in lower case without its final dot.
    private static func bare(_ name: String) -> String {
        var bare = name.lowercased()
        while bare.hasSuffix(".") { bare.removeLast() }
        return bare
    }
}
