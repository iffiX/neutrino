package io.github.iffix.neutrino.screen

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.iffix.neutrino.CLIENT_BLOB_URL
import io.github.iffix.neutrino.CLIENT_CARRIED_CORES
import io.github.iffix.neutrino.CLIENT_LANGUAGES
import io.github.iffix.neutrino.CLIENT_LICENCE
import io.github.iffix.neutrino.CLIENT_SOURCE_URL
import io.github.iffix.neutrino.CLIENT_THEMES
import io.github.iffix.neutrino.design.AppIcon
import io.github.iffix.neutrino.design.ButtonTier
import io.github.iffix.neutrino.design.CardHeader
import io.github.iffix.neutrino.design.DotTone
import io.github.iffix.neutrino.design.ErrorLine
import io.github.iffix.neutrino.design.NeutrinoButton
import io.github.iffix.neutrino.design.NeutrinoPalette
import io.github.iffix.neutrino.design.NeutrinoTheme
import io.github.iffix.neutrino.design.PickerField
import io.github.iffix.neutrino.design.ProgressTrack
import io.github.iffix.neutrino.design.ScreenColumn
import io.github.iffix.neutrino.design.SectionLabel
import io.github.iffix.neutrino.design.StatusDot
import io.github.iffix.neutrino.design.SurfaceCard
import io.github.iffix.neutrino.design.ToggleSwitch
import io.github.iffix.neutrino.overlay.OverlayRouteChoice
import io.github.iffix.neutrino.overlay.OverlayRouteOverlap
import io.github.iffix.neutrino.overlay.OverlayRoutesState
import io.github.iffix.neutrino.settings.ClientSettings
import io.github.iffix.neutrino.update.ClientUpdate
import io.github.iffix.neutrino.update.ClientUpdateJob
import io.github.iffix.neutrino.update.UpdateDownload
import io.github.iffix.neutrino.words.WordCatalog

/**
 * Four cards, in the panel's order: About, the panel's About card in two groups (this phone's name
 * and platform; the app and each core it carries as a credits row, its name and version, its
 * licence and the Source and Patch links), then Update, then Network: whether the app tries to take the
 * routes of the virtual network in use, saved at each switch, with the routes taken or each route that
 * holds them all back, then Settings: the language and the theme, staged until saved.
 *
 * @param saved The settings in force.
 * @param routes What the routes switch gives on the network that runs, null while none runs.
 * @param deviceName This phone's name.
 * @param platform This phone's platform.
 * @param version The app's version.
 * @param update The app's own update.
 * @param onSave What saving the settings does.
 * @param onCheckUpdate What Check for updates does.
 * @param onUpdate What Update to the newer version does.
 * @param onCancelUpdate What Cancel does while the update downloads.
 */
@Composable
fun SettingsScreen(
    saved: ClientSettings,
    routes: OverlayRouteChoice?,
    deviceName: String,
    platform: String,
    version: String,
    update: ClientUpdate,
    onSave: (ClientSettings) -> Unit,
    onCheckUpdate: () -> Unit,
    onUpdate: () -> Unit,
    onCancelUpdate: () -> Unit,
) {
    val words = NeutrinoTheme.words
    var draft by remember(saved.language, saved.theme) { mutableStateOf(saved) }
    val isDirty = draft.language != saved.language || draft.theme != saved.theme
    ScreenColumn {
        AboutCard(deviceName, platform, version)
        UpdateCard(version, update, onCheckUpdate, onUpdate, onCancelUpdate)
        NetworkCard(saved, routes, onSave)
        SurfaceCard(isDirty = isDirty) {
            CardHeader(words.word("ui.settings_title"), modifier = Modifier.padding(top = 12.dp))
            Column(modifier = Modifier.padding(bottom = 12.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    BasicText(words.word("ui.language"), style = NeutrinoTheme.fieldLabel)
                    PickerField(
                        options = CLIENT_LANGUAGES.map { it to words.word("ui.language_name.$it") },
                        selected = draft.language,
                        onSelect = { draft = draft.copy(language = it) },
                    )
                }
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    BasicText(words.word("ui.theme"), style = NeutrinoTheme.fieldLabel)
                    PickerField(
                        options = CLIENT_THEMES.map { it to words.word("ui.theme_name.$it") },
                        selected = draft.theme,
                        onSelect = { draft = draft.copy(theme = it) },
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.End),
                ) {
                    NeutrinoButton(
                        words.word("ui.cancel"),
                        onClick = { draft = saved },
                        tier = ButtonTier.GHOST,
                        isEnabled = isDirty,
                    )
                    NeutrinoButton(
                        words.word("ui.save"),
                        onClick = { onSave(saved.copy(language = draft.language, theme = draft.theme)) },
                        tier = ButtonTier.PRIMARY,
                        isCommit = true,
                        isEnabled = isDirty,
                    )
                }
            }
        }
    }
}

@Composable
private fun NetworkCard(saved: ClientSettings, routes: OverlayRouteChoice?, onSave: (ClientSettings) -> Unit) {
    val words = NeutrinoTheme.words
    val error = NeutrinoTheme.note.copy(color = NeutrinoTheme.palette.warn)
    SurfaceCard {
        CardHeader(words.word("ui.network_title"), modifier = Modifier.padding(top = 12.dp))
        Column(modifier = Modifier.padding(bottom = 12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            ToggleSwitch(
                label = words.word("ui.settings.overlay_routes"),
                isOn = saved.isOverlayRoutesWanted,
                onChange = { onSave(saved.copy(isOverlayRoutesWanted = it)) },
                isLabelAfter = true,
            )
            if (saved.isOverlayRoutesWanted && routes != null) {
                when (routes.state) {
                    OverlayRoutesState.HELD -> {
                        BasicText(words.word("ui.settings.overlay_routes_held"), style = error)
                        for (overlap in routes.overlaps) {
                            BasicText(
                                words.word("ui.settings.overlay_route_overlap", overlap.wordParams),
                                style = error,
                            )
                        }
                        BasicText(words.word("ui.settings.overlay_routes_return"), style = NeutrinoTheme.note)
                    }

                    OverlayRoutesState.ACCEPTED -> BasicText(
                        if (routes.accepted.isEmpty()) {
                            words.word("ui.settings.overlay_routes_none")
                        } else {
                            words.word(
                                "ui.settings.overlay_routes_accepted",
                                mapOf("routes" to routes.accepted.joinToString(", ")),
                            )
                        },
                        style = NeutrinoTheme.note,
                    )

                    OverlayRoutesState.OFF -> Unit
                }
            }
        }
    }
}

@Composable
private fun AboutCard(deviceName: String, platform: String, version: String) {
    val words = NeutrinoTheme.words
    val source = words.word("ui.about_source_link")
    val patch = words.word("ui.about_patch_link")
    val machine = listOf(
        AboutFact(words.word("ui.about_machine"), deviceName),
        AboutFact(words.word("ui.about_platform"), platform),
    )
    val carried = buildList {
        add(
            AboutFact(
                "${words.word("ui.window.title")} $version",
                CLIENT_LICENCE,
                links = listOf(source to CLIENT_SOURCE_URL),
            ),
        )
        for (core in CLIENT_CARRIED_CORES) {
            val links = buildList {
                add(source to core.sourceUrl)
                if (core.patchUrl.isNotEmpty()) {
                    add(patch to core.patchUrl.replace("{blob}", CLIENT_BLOB_URL).replace("{version}", version))
                }
            }
            add(AboutFact("${core.name} ${core.version}", core.licence, links))
        }
    }
    val groups = listOf(
        words.word("ui.about_this_machine") to machine,
        words.word("ui.about_carried") to carried,
    )
    val last = carried.last()
    SurfaceCard {
        Column(modifier = Modifier.padding(vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            CardHeader(words.word("ui.about"))
            for ((index, group) in groups.withIndex()) {
                SectionLabel(group.first, modifier = Modifier.padding(top = if (index == 0) 0.dp else 12.dp))
                for (fact in group.second) AboutRow(fact, hasDivider = fact !== last)
            }
        }
    }
}

@Composable
private fun UpdateCard(
    version: String,
    update: ClientUpdate,
    onCheckUpdate: () -> Unit,
    onUpdate: () -> Unit,
    onCancelUpdate: () -> Unit,
) {
    val words = NeutrinoTheme.words
    val newer = if (update.version.isEmpty()) {
        ""
    } else {
        " · " +
            words.word("ui.update.newer", mapOf("version" to update.version))
    }
    val isNewest = update.version.isEmpty() && update.job == ClientUpdateJob.NONE && update.lastError == null &&
        update.checkedAt != null
    SurfaceCard {
        Column(modifier = Modifier.padding(vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            CardHeader(words.word("ui.update.title"))
            AboutRow(AboutFact(words.word("ui.update.current"), version + newer), hasDivider = false)
            if (isNewest) BasicText(words.word("ui.update.on_newest"), style = NeutrinoTheme.note)
            ErrorLine(update.lastError)
            if (update.download != null) DownloadNumbers(update.download)
            Row(
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                horizontalArrangement = Arrangement.End,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                when {
                    update.download != null -> {
                        StatusDot(DotTone.SPIN, size = 12.dp)
                        BasicText(
                            words.word("ui.job.downloading"),
                            style = NeutrinoTheme.note,
                            modifier = Modifier.weight(1f).padding(start = 8.dp),
                        )
                        NeutrinoButton(words.word("ui.cancel"), onCancelUpdate)
                    }

                    update.version.isNotEmpty() -> {
                        val isUpdating = update.job == ClientUpdateJob.UPDATING
                        NeutrinoButton(
                            if (isUpdating) {
                                words.word("ui.job.updating")
                            } else {
                                words.word("ui.update.to", mapOf("version" to update.version))
                            },
                            onUpdate,
                            tier = ButtonTier.PRIMARY,
                            isBusy = isUpdating,
                            isEnabled = update.job == ClientUpdateJob.NONE,
                        )
                    }

                    update.job == ClientUpdateJob.CHECKING -> NeutrinoButton(
                        words.word("ui.job.checking"),
                        onCheckUpdate,
                        isBusy = true,
                        isEnabled = false,
                    )

                    else -> NeutrinoButton(
                        words.word("ui.update.check"),
                        onCheckUpdate,
                        icon = AppIcon.REFRESH,
                    )
                }
            }
        }
    }
}

/** A package's download: its bar, how much is here with the speed and the time left, and the site. */
@Composable
private fun DownloadNumbers(download: UpdateDownload) {
    val words = NeutrinoTheme.words
    val strong = NeutrinoTheme.note.copy(color = NeutrinoTheme.palette.text)
    val received = detailsBytes(download.receivedBytes)
    val share = if (download.totalBytes > 0) download.receivedBytes.toFloat() / download.totalBytes else 0f
    val done = if (download.totalBytes > 0) {
        words.word(
            "ui.update.progress",
            mapOf("percent" to (100 * share).toInt(), "done" to received, "total" to detailsBytes(download.totalBytes)),
        )
    } else {
        received
    }
    val speed = if (download.speedBytes > 0 && download.totalBytes > 0) {
        val left = (download.totalBytes - download.receivedBytes).toDouble() / download.speedBytes
        words.word(
            "ui.update.speed",
            mapOf("speed" to detailsBytes(download.speedBytes), "left" to detailsDuration(left, words)),
        )
    } else {
        "${detailsBytes(download.speedBytes)}/s"
    }
    Column(modifier = Modifier.padding(top = 6.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        ProgressTrack(share, Modifier.fillMaxWidth())
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            BasicText(done, style = strong)
            BasicText(speed, style = strong)
        }
        if (download.site.isNotEmpty()) {
            BasicText(words.word("ui.update.site", mapOf("site" to download.site)), style = NeutrinoTheme.note)
        }
    }
}

@Composable
private fun AboutRow(fact: AboutFact, hasDivider: Boolean) {
    val palette = NeutrinoTheme.palette
    val uriHandler = LocalUriHandler.current
    val rule = palette.border.copy(alpha = palette.border.alpha * 0.6f)
    val value = NeutrinoTheme.mono.copy(color = palette.text, fontSize = 12.5.sp)
    var row = Modifier.fillMaxWidth()
    if (hasDivider) {
        row = row.drawBehind {
            drawLine(rule, Offset(0f, size.height), Offset(size.width, size.height), 1.dp.toPx())
        }
    }
    Row(
        modifier = row.padding(vertical = 8.dp),
        horizontalArrangement = Arrangement.spacedBy(16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        BasicText(fact.label, style = NeutrinoTheme.note, modifier = Modifier.weight(1f))
        Row(verticalAlignment = Alignment.CenterVertically) {
            BasicText(if (fact.links.isEmpty()) fact.value else "${fact.value} — ", style = value)
            for ((index, link) in fact.links.withIndex()) {
                if (index > 0) BasicText(" · ", style = value)
                BasicText(
                    link.first,
                    style = value.copy(color = palette.accent),
                    modifier = Modifier.clickable(role = Role.Button) { uriHandler.openUri(link.second) },
                )
            }
        }
    }
}

/**
 * One row of the About card.
 *
 * @property label What the row is about, at the left.
 * @property value Its value, at the right.
 * @property links The link words after the value, each with the address it opens.
 */
private data class AboutFact(val label: String, val value: String, val links: List<Pair<String, String>> = emptyList())

@Preview(widthDp = 400, heightDp = 700)
@Composable
private fun SettingsScreenPreview() {
    val words = WordCatalog(
        mapOf(
            "ui.language" to "语言",
            "ui.theme" to "主题",
            "ui.language_name.zh-CN" to "简体中文",
            "ui.theme_name.system" to "跟随系统",
            "ui.cancel" to "取消",
            "ui.save" to "保存",
            "ui.about" to "关于",
            "ui.about_machine" to "本机名称",
            "ui.about_this_machine" to "本机",
            "ui.about_carried" to "携带",
            "ui.about_source_link" to "源码",
        ),
    )
    NeutrinoTheme(NeutrinoPalette.dark, words) {
        SettingsScreen(
            ClientSettings("zh-CN", "system", isOverlayRoutesWanted = true),
            routes = OverlayRouteChoice(
                routes = emptyList(),
                state = OverlayRoutesState.HELD,
                overlaps = listOf(OverlayRouteOverlap("192.168.1.0/24", "192.168.1.0/24", "wlan0")),
            ),
            deviceName = "Pixel 8",
            platform = "android/arm64 · Android 15",
            version = "0.5.0",
            update = ClientUpdate(),
            onSave = {},
            onCheckUpdate = {},
            onUpdate = {},
            onCancelUpdate = {},
        )
    }
}
