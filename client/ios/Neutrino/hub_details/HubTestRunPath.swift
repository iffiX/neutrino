import Foundation

/// One path of the test that runs: `hubs[].test_run.paths[]`.
struct HubTestRunPath: Equatable {
    /// The path's word.
    var path: String

    /// `waiting`, `handshake`, `idle`, `download`, `upload` or `done`.
    var stage = "waiting"

    /// How far through the path's steps, 0 to 1.
    var progress = 0.0
}
