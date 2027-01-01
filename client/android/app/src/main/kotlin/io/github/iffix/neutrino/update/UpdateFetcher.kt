package io.github.iffix.neutrino.update

import io.github.iffix.neutrino.channel.ChannelResult
import java.io.File

/** How the app's update reads the release sites. */
interface UpdateFetcher {
    /**
     * Read one small file from every site at once.
     *
     * @param urls The file's address on each site.
     * @param isValid Whether an answer is the file.
     * @return The fastest valid answer; `download_failed {file}` when none came.
     */
    suspend fun document(urls: List<String>, isValid: (ByteArray) -> Boolean): ChannelResult<ByteArray>

    /**
     * Download one file from the sites ranked by a probe of each, moving on at a stall, a failure or
     * a digest that differs. A cancelled caller ends it at the next bytes, or at a stall.
     *
     * @param urls The file's address on each site.
     * @param target Where the file is written.
     * @param sha256 The digest the file must have, lowercase hex.
     * @param progress Told the site and the bytes as they arrive.
     * @return Ok once the file is whole and checked; `download_failed {file}` when no site served it whole.
     */
    suspend fun download(urls: List<String>, target: File, sha256: String, progress: FileProgress): ChannelResult<Unit>
}
