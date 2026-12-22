import Foundation

/// The parts of a hub's address, `tcp://host:port` with an IPv6 host written in brackets, or `cf://hostname`.
enum ChannelAddress {
    /// Whether a round dials an address.
    ///
    /// - Parameter url: An address the binding holds.
    /// - Returns: True for a `tcp://` address and for a `cf://` address with a hostname and no port.
    static func isDialable(_ url: String) -> Bool {
        guard let parts = URLComponents(string: url) else { return false }
        switch parts.scheme?.lowercased() {
        case Channel.addressScheme: return true
        case Channel.cloudflareScheme: return !(parts.host ?? "").isEmpty && parts.port == nil
        default: return false
        }
    }

    /// Whether an address is the hub's Cloudflare Tunnel hostname.
    ///
    /// - Parameter url: An address.
    /// - Returns: True for a `cf://` address.
    static func isCloudflare(_ url: String) -> Bool {
        URLComponents(string: url)?.scheme?.lowercased() == Channel.cloudflareScheme
    }

    /// The first `tcp://` address of a list, whose port is the hub's.
    ///
    /// - Parameter urls: Addresses as a binding keeps them.
    /// - Returns: The address, or nil when the list holds none.
    static func firstTcp(_ urls: [String]) -> String? {
        urls.first { $0.hasPrefix(Channel.addressScheme + "://") }
    }

    /// The host of an address.
    ///
    /// - Parameter url: The address.
    /// - Returns: The host without brackets, or empty when the address does not read.
    static func host(of url: String) -> String {
        guard let host = URLComponents(string: url)?.host else { return "" }
        return host.trimmingCharacters(in: CharacterSet(charactersIn: "[]"))
    }

    /// The port of an address.
    ///
    /// - Parameter url: The address.
    /// - Returns: The port it names, else its scheme's, or nil when the address does not read.
    static func port(of url: String) -> Int? {
        guard let parts = URLComponents(string: url), let scheme = parts.scheme?.lowercased() else { return nil }
        if let port = parts.port { return port }
        return scheme == "https" ? Channel.httpsDefaultPort : Channel.httpDefaultPort
    }

    /// A host as an address writes it.
    ///
    /// - Parameter host: The host.
    /// - Returns: An IPv6 address in brackets, any other host as it is.
    static func bracketed(_ host: String) -> String {
        host.contains(":") ? "[\(host)]" : host
    }

    /// The same address with another host.
    ///
    /// - Parameters:
    ///   - url: The address.
    ///   - host: The new host.
    /// - Returns: `<scheme>://<host>:<port>`, or empty when the address does not read.
    static func url(_ url: String, onHost host: String) -> String {
        guard let parts = URLComponents(string: url), let scheme = parts.scheme, let port = port(of: url) else {
            return ""
        }
        return "\(scheme)://\(bracketed(host)):\(port)"
    }
}
