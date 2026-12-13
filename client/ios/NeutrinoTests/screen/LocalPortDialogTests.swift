import XCTest

@testable import Neutrino

final class LocalPortDialogTests: XCTestCase {
    func testSaveWaitsForAFieldThatDiffersFromWhatTheDialogOpenedOn() {
        let opened = ["web": "27311", "ssh": "25001"]
        XCTAssertFalse(LocalPortDialog.isSaveEnabled(typed: opened, opened: opened))
        XCTAssertTrue(LocalPortDialog.isSaveEnabled(typed: ["web": "28080", "ssh": "25001"], opened: opened))
        XCTAssertTrue(LocalPortDialog.isSaveEnabled(typed: ["web": "", "ssh": "25001"], opened: opened))
    }

    func testANumberOutOfRangeKeepsSaveDisabledWithTheRangeAsItsReason() {
        let opened = ["web": "27311"]
        XCTAssertFalse(LocalPortDialog.isSaveEnabled(typed: ["web": "999"], opened: opened))
        XCTAssertEqual(LocalPortDialog.reasonKey(["999"]), "ui.reason.port_range")
        XCTAssertEqual(LocalPortDialog.reasonKey(["27311", "65536"]), "ui.reason.port_range")
        XCTAssertNil(LocalPortDialog.reasonKey(["", "1024", "65535"]))
    }
}
