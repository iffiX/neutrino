import XCTest

@testable import Neutrino

final class ChannelPathTests: XCTestCase {
    private let overlays = [
        ChannelOverlay(provider: "netbird", hubAddress: "100.88.0.1"),
        ChannelOverlay(provider: "easytier", hubAddress: "10.0.0.1"),
    ]
    private let servers: [String: ChannelPath] = [
        "https://relay.example:2222": .sshRelay, "https://frp.example:4000": .sakurafrp,
        "https://frp2.example:4001": .openfrp, "https://frps.example:7443": .frps,
        "https://frp3.example:4002": .chmlfrp,
    ]
    private let networks = [
        ChannelLocalNetwork(address: [192, 168, 1, 20], prefix: 24),
        ChannelLocalNetwork(address: [0xfd, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2], prefix: 64),
    ]

    private func path(_ url: String) -> ChannelPath {
        ChannelPath.of(url: url, overlays: overlays, serverPaths: servers, localNetworks: networks)
    }

    func testEachCandidateKnowsItsPathBeforeItsHello() {
        XCTAssertEqual(path("https://100.88.0.1:8443"), .netbird)
        XCTAssertEqual(path("https://10.0.0.1:8443"), .easytier)
        XCTAssertEqual(path("https://relay.example:2222"), .sshRelay)
        XCTAssertEqual(path("https://frp.example:4000"), .sakurafrp)
        XCTAssertEqual(path("https://frp2.example:4001"), .openfrp)
        XCTAssertEqual(path("cf://hub.example.com"), .cloudflare)
        XCTAssertEqual(path("https://frps.example:7443"), .frps)
        XCTAssertEqual(path("https://frp3.example:4002"), .chmlfrp)
        XCTAssertEqual(path("https://192.168.1.1:8443"), .lan)
        XCTAssertEqual(path("https://[fd00::1]:8443"), .lan)
        XCTAssertEqual(path("https://203.0.113.7:8443"), .direct)
        XCTAssertEqual(path("https://hub.example:8443"), .direct)
    }

    func testTheHubsNameOnAVirtualNetworkTakesThatNetworksPath() {
        let named = [ChannelOverlay(provider: "netbird", hubAddress: "100.88.0.1", fqdn: "neon.netbird.selfhosted.")]
        let of = { (url: String) in
            ChannelPath.of(url: url, overlays: named, serverPaths: [:], localNetworks: self.networks)
        }
        XCTAssertEqual(of("https://neon.netbird.selfhosted:8443"), .netbird)
        XCTAssertEqual(of("https://NEON.netbird.selfhosted.:8443"), .netbird)
        XCTAssertEqual(of("https://other.netbird.selfhosted:8443"), .direct)
    }

    func testThePathsRankLanThenDirectThenTheNetworksThenFrpThenCloudflareThenTheRelay() {
        let ranked: [ChannelPath] = [
            .lan, .direct, .netbird, .easytier, .frps, .sakurafrp, .openfrp, .chmlfrp, .cloudflare, .sshRelay,
        ]
        XCTAssertEqual(ranked.map(\.rank), [1, 2, 3, 3, 4, 4, 4, 4, 5, 6])
        XCTAssertEqual(HubDetails.pathOrder, ranked.map(\.rawValue))
    }

    func testEachPathIsTheHubsWordForIt() {
        let ways: [ChannelPath] = [
            .lan, .netbird, .easytier, .sshRelay, .frps, .direct, .sakurafrp, .openfrp, .chmlfrp, .cloudflare,
        ]
        XCTAssertEqual(ways.map(\.rawValue), Channel.reachedThrough)
    }

    func testARoundDialsTcpAndACloudflareHostnameAndNoOtherScheme() {
        XCTAssertTrue(ChannelAddress.isDialable("tcp://192.168.1.1:8443"))
        XCTAssertTrue(ChannelAddress.isDialable("cf://hub.example.com"))
        XCTAssertFalse(ChannelAddress.isDialable("cf://hub.example.com:443"))
        XCTAssertFalse(ChannelAddress.isDialable("cf://"))
        XCTAssertFalse(ChannelAddress.isDialable("https://hub.example.com:443"))
        XCTAssertEqual(
            ChannelAddress.firstTcp(["cf://hub.example.com", "tcp://192.168.1.1:9443"]), "tcp://192.168.1.1:9443")
        XCTAssertNil(ChannelAddress.firstTcp(["cf://hub.example.com"]))
    }
}
