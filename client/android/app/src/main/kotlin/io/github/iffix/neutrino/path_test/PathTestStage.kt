package io.github.iffix.neutrino.path_test

/** The step a path of a running test is in, each worded as `ui.test.stage.<name>`. */
enum class PathTestStage {
    /** Not started: an earlier path runs. */
    WAITING,

    /** Dialling the test connection. */
    HANDSHAKE,

    /** The round trips on the quiet connection. */
    IDLE,

    /** The bench stream from the hub. */
    DOWNLOAD,

    /** The bench stream to the hub. */
    UPLOAD,

    /** Finished, its result kept. */
    DONE,
    ;

    /** The name the catalog's keys and the other clients use. */
    val wireName: String
        get() = name.lowercase()
}
