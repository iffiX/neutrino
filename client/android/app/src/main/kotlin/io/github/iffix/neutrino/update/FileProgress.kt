package io.github.iffix.neutrino.update

/** How far a file's download is: written by the thread that downloads it, read by any other. */
class FileProgress {
    /** The host serving the file. */
    @Volatile
    var site = ""

    /** How many bytes are here. */
    @Volatile
    var receivedBytes = 0L

    /** The whole file's size, 0 while no site named it. */
    @Volatile
    var totalBytes = 0L
}
