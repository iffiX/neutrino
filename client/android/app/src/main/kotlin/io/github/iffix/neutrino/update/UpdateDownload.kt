package io.github.iffix.neutrino.update

/**
 * The numbers of the update's download: the state document's `client_update.download`.
 *
 * @property site The host serving it, empty before the first answer.
 * @property receivedBytes How many bytes are here.
 * @property totalBytes The whole file's size, 0 while no site named it.
 * @property speedBytes Bytes per second over the last seconds.
 */
data class UpdateDownload(
    val site: String = "",
    val receivedBytes: Long = 0,
    val totalBytes: Long = 0,
    val speedBytes: Long = 0,
)
