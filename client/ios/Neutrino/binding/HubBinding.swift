import Foundation

/// What this phone keeps of one hub it joined, in the desktop client's binding shape.
struct HubBinding: Codable, Equatable {
    /// The key this phone keeps the binding under, made here when the link was read, and the name the transport
    /// knows the hub by.
    var id: String

    /// The name this phone joined under.
    var name: String = ""

    /// The hub's id from its welcome.
    var hubId: String = ""

    /// The hub's name from its welcome.
    var hubName: String = ""

    /// The address that last answered.
    var gatewayUrl: String

    /// Every address the hub answers on, from the link and then each state.
    var gatewayUrls: [String] = []

    /// The member of `gatewayUrls` that is the SSH relay's address, from the last state.
    var sshRelayUrl = ""

    /// The member of `gatewayUrls` that is the own frp server's address, from the last state.
    var frpsUrl = ""

    /// The member of `gatewayUrls` that is SakuraFrp's address, from the last state.
    var sakurafrpUrl = ""

    /// The member of `gatewayUrls` that is OpenFrp's address, from the last state.
    var openfrpUrl = ""

    /// The member of `gatewayUrls` that is ChmlFrp's address, from the last state.
    var chmlfrpUrl = ""

    /// The hub's static public key, 64 lowercase hex characters; empty in a binding of 0.5.
    var hubKey: String = ""

    /// This phone's static private key for the hub, 64 lowercase hex characters, made when the link was read.
    var privateKey: String = ""

    /// The secret the hub keeps by its digest; empty while the ticket is unspent.
    var token: String

    /// The link's ticket while it is unspent; empty once the join is done.
    var ticket: String = ""

    /// The id the hub gave the binding when its ticket was spent.
    var hubBindingId: String = ""

    /// The hub's virtual networks, preferred first.
    var overlays: [ChannelOverlay] = []

    /// The paths switched off in Configure, which no round dials.
    var disabledPaths: [String] = []

    /// When the last session ended, in wall seconds; 0 before any session.
    var lastConnectedAt: Double = 0

    /// The way the last session reached the hub, empty before any session.
    var lastReachedThrough = ""

    /// The last finished performance test, nil before the first.
    var test: HubTest?

    private enum CodingKeys: String, CodingKey {
        case id
        case name
        case hubId = "hub_id"
        case hubName = "hub_name"
        case gatewayUrl = "gateway_url"
        case gatewayUrls = "gateway_urls"
        case sshRelayUrl = "ssh_relay_url"
        case frpsUrl = "frps_url"
        case sakurafrpUrl = "sakurafrp_url"
        case openfrpUrl = "openfrp_url"
        case chmlfrpUrl = "chmlfrp_url"
        case hubKey = "hub_key"
        case privateKey = "private_key"
        case token
        case ticket
        case hubBindingId = "hub_binding_id"
        case overlays
        case disabledPaths = "disabled_paths"
        case lastConnectedAt = "last_connected_at"
        case lastReachedThrough = "last_reached_through"
        case test
    }

    /// Every address the binding holds: the hub's list, and the one that last answered when it is not in it.
    var storedUrls: [String] {
        if gatewayUrl.isEmpty || gatewayUrls.contains(gatewayUrl) { return gatewayUrls }
        return gatewayUrls + [gatewayUrl]
    }

    /// The path each server's address stands for.
    var serverPaths: [String: ChannelPath] {
        var paths: [String: ChannelPath] = [:]
        let servers: [(String, ChannelPath)] = [
            (sshRelayUrl, .sshRelay), (frpsUrl, .frps), (sakurafrpUrl, .sakurafrp), (openfrpUrl, .openfrp),
            (chmlfrpUrl, .chmlfrp),
        ]
        for (url, path) in servers where !url.isEmpty {
            paths[url] = path
        }
        return paths
    }

    /// Whether the binding waits for its ticket to be spent: no hello goes before.
    var isPending: Bool { !ticket.isEmpty }

    /// Whether the binding is of 0.5's shape, pinned by a certificate this build cannot check.
    var isKeyMissing: Bool { hubKey.isEmpty || privateKey.isEmpty }

    /// The id the hub knows the binding by.
    var boundId: String { hubBindingId.isEmpty ? id : hubBindingId }

    /// The name a page shows: the hub's own, else its address.
    var title: String { hubName.isEmpty ? gatewayUrl : hubName }

    /// The hub's address on each of its virtual networks, as a round dials it: the stored address with that host,
    /// else the host at the port of the first `tcp://` address.
    var overlayUrls: [(url: String, provider: String)] {
        overlays.compactMap { overlay in
            guard !overlay.hubAddress.isEmpty else { return nil }
            if let stored = storedUrls.first(where: { ChannelAddress.host(of: $0) == overlay.hubAddress }) {
                return (stored, overlay.provider)
            }
            let port = ChannelAddress.firstTcp(storedUrls).flatMap(ChannelAddress.port(of:)) ?? Channel.agentPortDefault
            let address = "\(Channel.addressScheme)://\(ChannelAddress.bracketed(overlay.hubAddress)):\(port)"
            return (address, overlay.provider)
        }
    }
}

extension HubBinding {
    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        id = try container.decode(String.self, forKey: .id)
        name = try container.decodeIfPresent(String.self, forKey: .name) ?? ""
        hubId = try container.decodeIfPresent(String.self, forKey: .hubId) ?? ""
        hubName = try container.decodeIfPresent(String.self, forKey: .hubName) ?? ""
        gatewayUrl = try container.decode(String.self, forKey: .gatewayUrl)
        gatewayUrls = try container.decodeIfPresent([String].self, forKey: .gatewayUrls) ?? []
        sshRelayUrl = try container.decodeIfPresent(String.self, forKey: .sshRelayUrl) ?? ""
        frpsUrl = try container.decodeIfPresent(String.self, forKey: .frpsUrl) ?? ""
        sakurafrpUrl = try container.decodeIfPresent(String.self, forKey: .sakurafrpUrl) ?? ""
        openfrpUrl = try container.decodeIfPresent(String.self, forKey: .openfrpUrl) ?? ""
        chmlfrpUrl = try container.decodeIfPresent(String.self, forKey: .chmlfrpUrl) ?? ""
        hubKey = try container.decodeIfPresent(String.self, forKey: .hubKey) ?? ""
        privateKey = try container.decodeIfPresent(String.self, forKey: .privateKey) ?? ""
        token = try container.decodeIfPresent(String.self, forKey: .token) ?? ""
        ticket = try container.decodeIfPresent(String.self, forKey: .ticket) ?? ""
        hubBindingId = try container.decodeIfPresent(String.self, forKey: .hubBindingId) ?? ""
        overlays = try container.decodeIfPresent([ChannelOverlay].self, forKey: .overlays) ?? []
        disabledPaths = try container.decodeIfPresent([String].self, forKey: .disabledPaths) ?? []
        lastConnectedAt = try container.decodeIfPresent(Double.self, forKey: .lastConnectedAt) ?? 0
        lastReachedThrough = try container.decodeIfPresent(String.self, forKey: .lastReachedThrough) ?? ""
        test = (try? container.decodeIfPresent(HubTest.self, forKey: .test)) ?? nil
    }
}
