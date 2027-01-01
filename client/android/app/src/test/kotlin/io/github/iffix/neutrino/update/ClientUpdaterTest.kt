package io.github.iffix.neutrino.update

import io.github.iffix.neutrino.ReleaseSite
import io.github.iffix.neutrino.channel.ChannelResult
import java.io.File
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.delay
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

@OptIn(ExperimentalCoroutinesApi::class)
class ClientUpdaterTest {
    @get:Rule
    val folder = TemporaryFolder()

    private val apk = "neutrino-client-0.7.0-android.apk"
    private val digest = "ab".repeat(32)
    private val sites = listOf(
        ReleaseSite("https://github.example/releases/download/{tag}", "https://github.example/latest.json"),
        ReleaseSite("https://cnb.example/releases/download/{tag}/", "https://cnb.example/latest.json"),
    )
    private val documents = mutableMapOf<String, ChannelResult<ByteArray>>()
    private val read = mutableListOf<List<String>>()
    private val downloaded = mutableListOf<Pair<List<String>, String>>()
    private val installed = mutableListOf<File>()
    private var isStalled = false
    private var installAnswer: ChannelResult<Unit> = ChannelResult.Ok(Unit)
    private val fetcher = object : UpdateFetcher {
        override suspend fun document(urls: List<String>, isValid: (ByteArray) -> Boolean): ChannelResult<ByteArray> {
            read += urls
            val answer =
                documents[urls.first().substringAfterLast('/')] ?: return ChannelResult.refused("download_failed")
            return if (answer is ChannelResult.Ok &&
                !isValid(answer.value)
            ) {
                ChannelResult.refused("download_failed")
            } else {
                answer
            }
        }

        override suspend fun download(
            urls: List<String>,
            target: File,
            sha256: String,
            progress: FileProgress,
        ): ChannelResult<Unit> {
            downloaded += urls to sha256
            while (isStalled) {
                progress.site = "cnb.example"
                progress.totalBytes = 1000
                progress.receivedBytes = minOf(progress.receivedBytes + 100, 400)
                delay(500)
            }
            return ChannelResult.Ok(Unit)
        }
    }

    private fun TestScope.updater(sites: List<ReleaseSite> = this@ClientUpdaterTest.sites, version: String = "0.6.0") =
        ClientUpdater(
            sites,
            version,
            "android",
            "arm64",
            fetcher,
            {
                installed += it
                installAnswer
            },
            folder.root.resolve("update"),
            backgroundScope,
            { 1_000_000 },
        )

    @Test
    fun noSiteMeansNoCheckAndAStartClearsTheDownload() = runTest {
        val left = folder.newFolder("update").resolve(apk).apply { writeText("apk") }
        val updater = updater(sites = emptyList())
        updater.start()
        assertEquals(false, left.exists())
        updater.startCheck()
        runCurrent()
        assertEquals("update_not_packaged", updater.state.value.lastError?.code)
        assertEquals(emptyList<List<String>>(), read)
    }

    @Test
    fun aCheckReadsLatestJsonFromEverySiteAndKeepsANewerVersion() = runTest {
        documents["latest.json"] = ChannelResult.Ok("""{"tag": "v0.7.0", "version": "0.7.0"}""".toByteArray())
        val updater = updater()
        updater.startCheck()
        runCurrent()
        assertEquals(listOf(sites.map { it.latest }), read)
        assertEquals("0.7.0", updater.state.value.version)
        assertEquals(1000.0, updater.state.value.checkedAt)
        assertEquals(ClientUpdateJob.NONE, updater.state.value.job)
        val current = updater(version = "0.7.0")
        current.startCheck()
        runCurrent()
        assertEquals("", current.state.value.version)
        assertNull(current.state.value.lastError)
    }

    @Test
    fun aCheckNoSiteAnsweredKeepsItsCode() = runTest {
        val updater = updater()
        updater.startCheck()
        runCurrent()
        assertEquals("download_failed", updater.state.value.lastError?.code)
        assertEquals("", updater.state.value.version)
    }

    @Test
    fun aFailedCheckAtStartIsTriedAgainAndReadsCheckingMeanwhile() = runTest {
        val updater = updater()
        updater.start()
        runCurrent()
        assertEquals(1, read.size)
        assertEquals(ClientUpdateJob.CHECKING, updater.state.value.job)
        assertNull(updater.state.value.lastError)
        advanceTimeBy(9_999)
        runCurrent()
        assertEquals(1, read.size)
        advanceTimeBy(1)
        runCurrent()
        assertEquals(2, read.size)
        assertEquals(ClientUpdateJob.CHECKING, updater.state.value.job)
        documents["latest.json"] = ChannelResult.Ok("""{"tag": "v0.7.0", "version": "0.7.0"}""".toByteArray())
        advanceTimeBy(20_000)
        runCurrent()
        assertEquals(3, read.size)
        assertEquals("0.7.0", updater.state.value.version)
        assertEquals(ClientUpdateJob.NONE, updater.state.value.job)
        assertNull(updater.state.value.lastError)
        advanceTimeBy(DAY_MILLIS - 1)
        runCurrent()
        assertEquals(3, read.size)
        advanceTimeBy(1)
        runCurrent()
        assertEquals(4, read.size)
    }

    @Test
    fun aCheckThatKeepsFailingShowsItsErrorAfterTheLastTry() = runTest {
        val updater = updater()
        updater.start()
        runCurrent()
        advanceTimeBy((10 + 20 + 40 + 80) * 1000L)
        runCurrent()
        assertEquals(5, read.size)
        assertEquals(ClientUpdateJob.CHECKING, updater.state.value.job)
        assertNull(updater.state.value.lastError)
        advanceTimeBy(160 * 1000L)
        runCurrent()
        assertEquals(6, read.size)
        assertEquals(ClientUpdateJob.NONE, updater.state.value.job)
        assertEquals("download_failed", updater.state.value.lastError?.code)
        advanceTimeBy(DAY_MILLIS - 1)
        runCurrent()
        assertEquals(6, read.size)
        advanceTimeBy(1)
        runCurrent()
        assertEquals(7, read.size)
    }

    @Test
    fun aPressDuringAWaitReadsAtOnceAndEndsTheCheck() = runTest {
        val updater = updater()
        updater.start()
        runCurrent()
        updater.startCheck()
        runCurrent()
        assertEquals(2, read.size)
        assertEquals(ClientUpdateJob.NONE, updater.state.value.job)
        assertEquals("download_failed", updater.state.value.lastError?.code)
        advanceTimeBy(DAY_MILLIS - 1)
        runCurrent()
        assertEquals(2, read.size)
    }

    @Test
    fun aFailedCheckThePersonStartedIsNotTriedAgain() = runTest {
        val updater = updater()
        updater.startCheck()
        runCurrent()
        advanceTimeBy(DAY_MILLIS)
        runCurrent()
        assertEquals(1, read.size)
    }

    @Test
    fun anUpdateFetchesTheApkByItsDigestAndHandsItToTheInstaller() = runTest {
        documents["latest.json"] = ChannelResult.Ok("""{"tag": "v0.7.0", "version": "0.7.0"}""".toByteArray())
        documents["SHA256SUMS"] = ChannelResult.Ok("$digest  $apk\n".toByteArray())
        val updater = updater()
        updater.startCheck()
        runCurrent()
        updater.startUpdate()
        runCurrent()
        assertEquals(
            listOf(
                "https://github.example/releases/download/v0.7.0/SHA256SUMS",
                "https://cnb.example/releases/download/v0.7.0/SHA256SUMS",
            ),
            read.last(),
        )
        assertEquals(digest, downloaded.single().second)
        assertEquals("https://cnb.example/releases/download/v0.7.0/$apk", downloaded.single().first.last())
        assertEquals(apk, installed.single().name)
        assertNull(updater.state.value.lastError)
        assertEquals(ClientUpdateJob.NONE, updater.state.value.job)
    }

    @Test
    fun aReleaseWithNoApkNamesThisPhoneAndAFailedInstallKeepsItsCode() = runTest {
        documents["latest.json"] = ChannelResult.Ok("""{"tag": "v0.7.0", "version": "0.7.0"}""".toByteArray())
        documents["SHA256SUMS"] = ChannelResult.Ok("$digest  neutrino-client-0.7.0-ios.ipa\n".toByteArray())
        val updater = updater()
        updater.startCheck()
        runCurrent()
        updater.startUpdate()
        runCurrent()
        assertEquals("update_no_package", updater.state.value.lastError?.code)
        assertEquals(mapOf("os" to "android", "arch" to "arm64"), updater.state.value.lastError?.wordParams)
        assertEquals(emptyList<File>(), installed)
        documents["SHA256SUMS"] = ChannelResult.Ok("$digest  $apk\n".toByteArray())
        installAnswer = ChannelResult.refused("update_install_failed", "exit_code" to "1")
        updater.startUpdate()
        runCurrent()
        assertEquals("update_install_failed", updater.state.value.lastError?.code)
        updater.installFailed(ChannelResult.refused("update_declined"))
        assertEquals("update_declined", updater.state.value.lastError?.code)
    }

    private fun TestScope.downloading(): ClientUpdater {
        documents["latest.json"] = ChannelResult.Ok("""{"tag": "v0.7.0", "version": "0.7.0"}""".toByteArray())
        documents["SHA256SUMS"] = ChannelResult.Ok("$digest  $apk\n".toByteArray())
        isStalled = true
        val updater = updater()
        updater.startCheck()
        runCurrent()
        updater.startUpdate()
        runCurrent()
        return updater
    }

    @Test
    fun aRunningDownloadTellsItsNumbersAndReadsZeroOnceNothingComes() = runTest {
        val updater = downloading()
        advanceTimeBy(1_001)
        val moving = updater.state.value.download
        assertEquals("cnb.example", moving?.site)
        assertEquals(1000L, moving?.totalBytes)
        assertEquals(200L, moving?.speedBytes)
        advanceTimeBy(8_000)
        assertEquals(UpdateDownload("cnb.example", 400, 1000, 0), updater.state.value.download)
        isStalled = false
        advanceTimeBy(501)
        assertEquals(1, installed.size)
        assertNull(updater.state.value.download)
        assertEquals(ClientUpdateJob.NONE, updater.state.value.job)
    }

    @Test
    fun aCancelEndsTheUpdateAtOnceAndInstallsNothing() = runTest {
        val updater = downloading()
        updater.cancelUpdate()
        assertEquals(ClientUpdate(version = "0.7.0", checkedAt = 1000.0), updater.state.value)
        isStalled = false
        runCurrent()
        assertEquals(emptyList<File>(), installed)
        assertEquals(emptyList<String>(), folder.root.resolve("update").list().orEmpty().toList())
        updater.startUpdate()
        runCurrent()
        assertEquals(1, installed.size)
    }

    private companion object {
        const val DAY_MILLIS = 24L * 3600 * 1000
    }
}
