import XCTest

@testable import Neutrino

final class HubPathListTests: XCTestCase {
    private let candidates = [
        ChannelCandidate(address: "tcp://100.88.0.1:8443", path: "netbird"),
        ChannelCandidate(address: "tcp://192.168.1.1:8443", path: "lan"),
        ChannelCandidate(address: "tcp://[2001:db8::1]:8443", path: "direct"),
        ChannelCandidate(address: "tcp://203.0.113.7:8443", path: "direct"),
        ChannelCandidate(address: "tcp://relay.example.net:18443", path: "ssh_relay"),
    ]

    func testOnePathPerKindInRankOrderWithItsFirstAddress() {
        let paths = HubPathList.of(candidates: candidates, disabled: ["ssh_relay"], previous: [])
        XCTAssertEqual(paths.map(\.path), ["lan", "direct", "netbird", "ssh_relay"])
        XCTAssertEqual(
            paths.map(\.address),
            ["192.168.1.1:8443", "[2001:db8::1]:8443", "100.88.0.1:8443", "relay.example.net:18443"])
        XCTAssertEqual(paths.map(\.ipVersion), [4, 6, 0, 0])
        XCTAssertEqual(paths[3].result, HubDetails.resultSwitchedOff)
        XCTAssertFalse(paths[3].isEnabled)
        XCTAssertEqual(HubPathList.ipVersion(path: "direct", url: "tcp://office.example.org:8443"), 0)
    }

    func testARoundDialsThePathsSwitchedOnOrAllWhenNoneIs() {
        XCTAssertEqual(HubPathList.dialled(candidates, disabled: ["ssh_relay"]).count, 4)
        XCTAssertEqual(HubPathList.dialled(candidates, disabled: ["lan", "direct", "netbird", "ssh_relay"]).count, 5)
    }
    func testEachPathTakesTheBestResultOfItsCandidatesAndTheShortestHandshakeOfThatResult() {
        let paths = HubPathList.of(candidates: candidates, disabled: ["ssh_relay"], previous: [])
        let round = HubPathList.results(
            paths,
            candidates: [
                TransportRoundCandidate(address: "tcp://192.168.1.1:8443", path: "lan", result: "won", handshakeMs: 4),
                TransportRoundCandidate(
                    address: "tcp://[2001:db8::1]:8443", path: "direct", result: "no_answer", handshakeMs: nil),
                TransportRoundCandidate(
                    address: "tcp://203.0.113.7:8443", path: "direct", result: "closed", handshakeMs: 41),
                TransportRoundCandidate(
                    address: "tcp://100.88.0.1:8443", path: "netbird", result: "refused", handshakeMs: nil),
            ])
        XCTAssertEqual(round.map(\.result), ["won", "closed", "refused", "switched_off"])
        XCTAssertEqual(round.map(\.handshakeMs), [4, 41, nil, nil])
        let again = HubPathList.of(candidates: candidates, disabled: [], previous: round)
        XCTAssertEqual(again.map(\.result), ["won", "closed", "refused", ""])
        let next = HubPathList.results(again, candidates: [])
        XCTAssertEqual(next.map(\.result), ["", "", "", ""])
    }

    func testConfigureSwitchesAPathOffAndOnAgain() {
        let paths = HubPathList.results(
            HubPathList.of(candidates: candidates, disabled: ["ssh_relay"], previous: []),
            candidates: [
                TransportRoundCandidate(address: "tcp://192.168.1.1:8443", path: "lan", result: "won", handshakeMs: 4)
            ])
        let switched = HubPathList.switched(paths, disabled: ["lan"])
        XCTAssertEqual(switched.map(\.result), ["switched_off", "", "", ""])
        XCTAssertEqual(switched.map(\.isEnabled), [false, true, true, true])
        XCTAssertNil(switched[0].handshakeMs)
    }
}
