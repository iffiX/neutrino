package io.github.iffix.neutrino

/**
 * One release site.
 *
 * @property files The address of a tag's files, `{tag}` in it.
 * @property latest The address of the site's `latest.json`.
 */
data class ReleaseSite(val files: String, val latest: String)

/**
 * The release sites the app's update reads: every site of both editions, as a tag's build stamps them into
 * `BuildConfig.RELEASE_SITES`; none in any other build.
 */
val CLIENT_RELEASE_SITES: List<ReleaseSite> = releaseSitesOf(BuildConfig.RELEASE_SITES)

/**
 * The sites a stamp names.
 *
 * @param stamp Each site's two addresses, every address parted by a space.
 * @return The sites in the stamp's order; none for an empty stamp.
 */
fun releaseSitesOf(stamp: String): List<ReleaseSite> =
    stamp.split(' ').filter { it.isNotEmpty() }.chunked(2).filter { it.size == 2 }.map { ReleaseSite(it[0], it[1]) }
