package io.github.iffix.neutrino.update

/** The step the app's update runs. */
enum class ClientUpdateJob {
    /** Nothing runs. */
    NONE,

    /** `latest.json` is being read; the button shows `ui.job.checking`. */
    CHECKING,

    /** The package is being fetched, checked and handed to the system's installer; `ui.job.updating`. */
    UPDATING,
}
