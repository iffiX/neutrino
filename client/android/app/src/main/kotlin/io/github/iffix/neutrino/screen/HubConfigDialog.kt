package io.github.iffix.neutrino.screen

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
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
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import io.github.iffix.neutrino.channel.ChannelOverlay
import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.design.ButtonTier
import io.github.iffix.neutrino.design.DialogFrame
import io.github.iffix.neutrino.design.NeutrinoButton
import io.github.iffix.neutrino.design.NeutrinoTheme
import io.github.iffix.neutrino.design.PickerField
import io.github.iffix.neutrino.design.ReasonLine
import io.github.iffix.neutrino.design.SectionLabel
import io.github.iffix.neutrino.design.ToggleSwitch
import io.github.iffix.neutrino.overlay.OverlayJob
import io.github.iffix.neutrino.overlay.OverlayState
import io.github.iffix.neutrino.words.WordCatalog

/**
 * A hub's Configure: one switch per path with its address, the last one left on held on; for a hub
 * with a virtual network, its Connect, its picker with two engines or more, and Connect at start,
 * which one hub at a time may have on. Nothing acts before Save, which hands what differs to
 * [onSave] and closes the dialog; Cancel, Back and a press outside it keep nothing.
 *
 * @param hub The hub.
 * @param hubs Every hub joined, for the network and Connect at start another hub holds.
 * @param onSave What Save does, with what the dialog opened on and what it holds.
 * @param onClose What closing the dialog does.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun HubConfigDialog(
    hub: HubView,
    hubs: List<HubView>,
    onSave: (HubConfigDraft, HubConfigDraft) -> Unit,
    onClose: () -> Unit,
) {
    val words = NeutrinoTheme.words
    val saved = remember(hub.binding.id) { HubConfigDraft.of(hub) }
    var draft by remember(hub.binding.id) { mutableStateOf(saved) }
    val isChanged = draft != saved
    DialogFrame(
        title = words.word("ui.configure"),
        subject = hub.binding.title,
        onDismiss = onClose,
        isDirty = isChanged,
        buttons = {
            NeutrinoButton(words.word("ui.cancel"), onClose, tier = ButtonTier.GHOST)
            NeutrinoButton(
                words.word("ui.save"),
                {
                    onClose()
                    onSave(saved, draft)
                },
                tier = ButtonTier.PRIMARY,
                isCommit = true,
                isEnabled = isChanged,
            )
        },
    ) {
        SectionLabel(words.word("ui.config.paths"))
        val onCount = hub.paths.count { it.path !in draft.disabledPaths }
        for (path in hub.paths) {
            val isOn = path.path !in draft.disabledPaths
            val isLast = isOn && onCount == 1
            ConfigLine(
                switch = {
                    ToggleSwitch(
                        label = words.word("ui.through.${path.path}"),
                        isOn = isOn,
                        onChange = { on ->
                            draft = draft.copy(
                                disabledPaths = if (on) {
                                    draft.disabledPaths - path.path
                                } else {
                                    draft.disabledPaths +
                                        path.path
                                },
                            )
                        },
                        isEnabled = !isLast,
                        isLabelAfter = true,
                    )
                },
                beside = { BasicText(path.address, style = NeutrinoTheme.mono) },
                reason = words.word("ui.reason.last_path").takeIf { isLast },
            )
        }
        val networks = hub.binding.overlays
        if (networks.isNotEmpty()) {
            SectionLabel(words.word("ui.overlay"), modifier = Modifier.padding(top = 4.dp))
            val reason = hubConnectReason(hub, hubs, words)
            ConfigLine(
                switch = {
                    ToggleSwitch(
                        label = words.word("ui.network_connect"),
                        isOn = draft.isConnected,
                        onChange = { draft = draft.copy(isConnected = it) },
                        isEnabled = reason == null && !hub.jobs.isLeaving,
                        isLabelAfter = true,
                    )
                },
                beside = {
                    val line = hub.overlay
                    if (networks.size >= 2) {
                        PickerField(
                            options = networks.map { it.provider to it.title },
                            selected = draft.network,
                            onSelect = { draft = draft.copy(network = it) },
                            isEnabled = line.state == OverlayState.OFF && line.job == OverlayJob.NONE &&
                                !hub.isDisabled && !hub.jobs.isLeaving,
                            isWide = false,
                        )
                    } else {
                        BasicText(ChannelOverlay(draft.network).title, style = NeutrinoTheme.mono)
                    }
                },
                reason = reason,
            )
            val holder = hubs.firstOrNull { it.binding.id != hub.binding.id && it.binding.isAutoConnect }
            ConfigLine(
                switch = {
                    ToggleSwitch(
                        label = words.word("ui.config.auto_connect"),
                        isOn = draft.isAutoConnect,
                        onChange = { draft = draft.copy(isAutoConnect = it) },
                        isEnabled = holder == null,
                        isLabelAfter = true,
                    )
                },
                beside = {},
                reason = holder?.let { words.word("ui.reason.auto_connect_other", mapOf("hub" to it.binding.title)) },
            )
        }
    }
}

/**
 * Why a hub's Connect cannot act: the hub switched this client off, or another hub's network holds the phone.
 *
 * @param hub The hub.
 * @param hubs Every hub joined.
 * @param words The catalog.
 * @return The sentence, or null when Connect can act.
 */
fun hubConnectReason(hub: HubView, hubs: List<HubView>, words: WordCatalog): String? {
    val line = hub.overlay
    val isInUse = line.state != OverlayState.OFF || line.job != OverlayJob.NONE
    val other = hubs.firstOrNull {
        it.binding.id != hub.binding.id && (it.overlay.state != OverlayState.OFF || it.overlay.job != OverlayJob.NONE)
    }
    return when {
        hub.isDisabled -> words.word("ui.reason.disabled")

        other != null && !isInUse -> {
            val chosen = HubConfigDraft.of(hub).network
            words.refusal("overlay_other_network", mapOf("network" to ChannelOverlay(chosen).title))
        }

        else -> null
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ConfigLine(switch: @Composable () -> Unit, beside: @Composable () -> Unit, reason: String?) {
    Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(2.dp)) {
        FlowRow(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(16.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
            itemVerticalAlignment = Alignment.CenterVertically,
        ) {
            switch()
            beside()
        }
        ReasonLine(reason)
    }
}

@Preview(widthDp = 400, heightDp = 700)
@Composable
private fun HubConfigDialogPreview() {
    PreviewHubs.Frame(mapOf("ui.configure" to "配置", "ui.config.paths" to "通路")) {
        HubConfigDialog(PreviewHubs.all.first(), PreviewHubs.all, { _, _ -> }, {})
    }
}
