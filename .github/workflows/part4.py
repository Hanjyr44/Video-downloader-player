import os

def write(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.lstrip("\n"))

write("app/src/main/java/com/pixelvault/app/ui/screens/grab/GrabScreen.kt", r'''
package com.pixelvault.app.ui.screens.grab

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil3.compose.AsyncImage
import com.pixelvault.app.domain.model.FormatUtils
import com.pixelvault.app.domain.model.InspectedMedia
import com.pixelvault.app.domain.model.MediaType
import com.pixelvault.app.domain.model.QualityOption
import com.pixelvault.app.domain.model.SocialPlatform
import com.pixelvault.app.ui.components.PixelBadge
import com.pixelvault.app.ui.components.PixelButton
import com.pixelvault.app.ui.components.PixelCard
import com.pixelvault.app.ui.components.PixelDivider
import com.pixelvault.app.ui.components.PixelIcon
import com.pixelvault.app.ui.components.PixelIconButton
import com.pixelvault.app.ui.components.PixelIconType
import com.pixelvault.app.ui.components.PixelProgressBar
import com.pixelvault.app.ui.components.pixelFrame
import com.pixelvault.app.ui.theme.PixelColors
import com.pixelvault.app.viewmodel.GrabUiState

@Suppress("DEPRECATION")
@Composable
fun GrabScreen(
    state: GrabUiState,
    onUrlChanged: (String) -> Unit,
    onPasteUrl: (String) -> Unit,
    onInspect: () -> Unit,
    onSelectOption: (String) -> Unit,
    onStartDownload: () -> Unit,
    onClear: () -> Unit,
    onDismissBanner: () -> Unit
) {
    val clipboard = LocalClipboardManager.current
    val keyboard = LocalSoftwareKeyboardController.current

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(PixelColors.BgPrimary),
        contentPadding = PaddingValues(14.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        // Status or Error Banner
        if (!state.statusBanner.isNullOrBlank()) {
            item(key = "status_banner") {
                PixelCard(
                    modifier = Modifier.fillMaxWidth(),
                    borderColor = PixelColors.AccentCyan,
                    backgroundColor = PixelColors.SurfaceDeep,
                    shadowOffset = 3.dp,
                    contentPadding = 10.dp
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(
                            text = state.statusBanner,
                            style = MaterialTheme.typography.labelMedium,
                            color = PixelColors.AccentCyan,
                            modifier = Modifier.weight(1f)
                        )
                        PixelIconButton(
                            icon = PixelIconType.CLOSE,
                            onClick = onDismissBanner,
                            tint = PixelColors.AccentCyan,
                            borderColor = PixelColors.AccentCyan,
                            iconSize = 12.dp
                        )
                    }
                }
            }
        }

        if (!state.errorMessage.isNullOrBlank()) {
            item(key = "error_banner") {
                PixelCard(
                    modifier = Modifier.fillMaxWidth(),
                    borderColor = PixelColors.DangerCrimson,
                    backgroundColor = PixelColors.SurfaceDeep,
                    shadowOffset = 3.dp,
                    contentPadding = 10.dp
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(
                            text = "ERR: ${state.errorMessage}",
                            style = MaterialTheme.typography.bodySmall,
                            color = PixelColors.DangerCrimson,
                            modifier = Modifier.weight(1f)
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        PixelIconButton(
                            icon = PixelIconType.CLOSE,
                            onClick = onDismissBanner,
                            tint = PixelColors.DangerCrimson,
                            borderColor = PixelColors.DangerCrimson,
                            iconSize = 12.dp
                        )
                    }
                }
            }
        }

        // Link Input Panel
        item(key = "input_panel") {
            PixelCard(
                modifier = Modifier.fillMaxWidth(),
                borderColor = if (state.urlInput.isNotBlank()) PixelColors.BorderActive else PixelColors.BorderInactive
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(
                            text = "MEDIA LINK INPUT",
                            style = MaterialTheme.typography.titleSmall,
                            color = PixelColors.TextPrimary
                        )
                        if (state.urlInput.isNotBlank()) {
                            PixelBadge(
                                text = state.detectedPlatform.shortCode,
                                accentColor = Color(state.detectedPlatform.accentHex)
                            )
                        } else {
                            PixelBadge(
                                text = "PRIVATE VAULT",
                                accentColor = PixelColors.AccentCyan
                            )
                        }
                    }

                    // Retro Monospace URL Box
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .pixelFrame(
                                backgroundColor = PixelColors.BgPrimary,
                                borderColor = if (state.urlInput.isNotBlank()) PixelColors.AccentCyan else PixelColors.BorderInactive,
                                borderWidth = 2.dp,
                                shadowOffset = 0.dp
                            )
                            .padding(horizontal = 10.dp, vertical = 12.dp)
                    ) {
                        if (state.urlInput.isEmpty()) {
                            Text(
                                text = "https://youtube.com / tiktok / ig / x / reddit...",
                                style = MaterialTheme.typography.bodyMedium,
                                color = PixelColors.TextSecondary,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                        BasicTextField(
                            value = state.urlInput,
                            onValueChange = onUrlChanged,
                            singleLine = true,
                            textStyle = MaterialTheme.typography.bodyMedium.copy(color = PixelColors.TextPrimary),
                            cursorBrush = SolidColor(PixelColors.AccentCyan),
                            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Go),
                            keyboardActions = KeyboardActions(onGo = {
                                keyboard?.hide()
                                onInspect()
                            }),
                            modifier = Modifier.fillMaxWidth()
                        )
                    }

                    // One-Tap PASTE + SCAN + CLEAR Row
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        PixelButton(
                            text = "PASTE",
                            icon = PixelIconType.PASTE,
                            backgroundColor = PixelColors.AccentAmber,
                            contentColor = PixelColors.BgPrimary,
                            borderColor = PixelColors.AccentAmber,
                            onClick = {
                                val text = clipboard.getText()?.text.orEmpty().trim()
                                if (text.isNotEmpty()) {
                                    keyboard?.hide()
                                    onPasteUrl(text)
                                }
                            },
                            modifier = Modifier.weight(1f)
                        )

                        PixelButton(
                            text = if (state.isInspecting) "SCANNING" else "FETCH",
                            icon = PixelIconType.SEARCH,
                            backgroundColor = PixelColors.AccentCyan,
                            contentColor = PixelColors.BgPrimary,
                            borderColor = PixelColors.AccentCyan,
                            enabled = !state.isInspecting && state.urlInput.isNotBlank(),
                            onClick = {
                                keyboard?.hide()
                                onInspect()
                            },
                            modifier = Modifier.weight(1.2f)
                        )

                        if (state.urlInput.isNotBlank() || state.inspectedMedia != null) {
                            PixelIconButton(
                                icon = PixelIconType.CLOSE,
                                onClick = onClear,
                                tint = PixelColors.DangerCrimson,
                                borderColor = PixelColors.DangerCrimson
                            )
                        }
                    }
                }
            }
        }

        // Quick Recent / Supported Platform Strip
        item(key = "platform_strip") {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(
                    text = "SUPPORTED PLATFORMS",
                    style = MaterialTheme.typography.labelMedium,
                    color = PixelColors.TextSecondary
                )
                LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(state.recentPlatforms, key = { it.name }) { platform ->
                        val isDetected = state.detectedPlatform == platform && state.urlInput.isNotBlank()
                        val accent = Color(platform.accentHex)
                        PixelBadge(
                            text = "${platform.shortCode} ${platform.displayName}",
                            accentColor = if (isDetected) PixelColors.BgPrimary else accent,
                            backgroundColor = if (isDetected) accent else PixelColors.Surface
                        )
                    }
                }
            }
        }

        // Inspecting Loader
        if (state.isInspecting) {
            item(key = "inspect_loader") {
                ScanningLoaderCard()
            }
        }

        // Fetched Media Card & Quality Selector Grid
        val media = state.inspectedMedia
        if (media != null) {
            item(key = "inspected_card") {
                InspectedMediaCard(
                    media = media,
                    selectedOptionId = state.selectedOptionId,
                    onSelectOption = onSelectOption,
                    onStartDownload = onStartDownload
                )
            }
        } else if (!state.isInspecting) {
            // Private-First Info Card
            item(key = "vault_notice") {
                PixelCard(
                    modifier = Modifier.fillMaxWidth(),
                    borderColor = PixelColors.BorderInactive,
                    backgroundColor = PixelColors.SurfaceDeep
                ) {
                    Row(
                        verticalAlignment = Alignment.Top,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        PixelIcon(
                            type = PixelIconType.VAULT_LOCK,
                            tint = PixelColors.AccentCyan,
                            size = 24.dp
                        )
                        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(
                                text = "PRIVATE-FIRST STORAGE ACTIVE",
                                style = MaterialTheme.typography.titleSmall,
                                color = PixelColors.AccentCyan
                            )
                            Text(
                                text = "Downloads save inside the encrypted app vault (hidden from Android Gallery). Export or move any file to Gallery whenever you choose.",
                                style = MaterialTheme.typography.bodySmall,
                                color = PixelColors.TextSecondary
                            )
                            Text(
                                text = "TIP: Tap SHARE inside YouTube, TikTok, Instagram, X, Facebook, Snapchat, Reddit, or Pinterest -> Save to PixelVault.",
                                style = MaterialTheme.typography.bodySmall,
                                color = PixelColors.AccentAmber
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ScanningLoaderCard() {
    val infinite = rememberInfiniteTransition(label = "scan")
    val animProgress by infinite.animateFloat(
        initialValue = 10f,
        targetValue = 95f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1200, easing = LinearEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "scan_progress"
    )

    PixelCard(
        modifier = Modifier.fillMaxWidth(),
        borderColor = PixelColors.AccentCyan
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(
                text = "EXTRACTING STREAM METADATA...",
                style = MaterialTheme.typography.titleSmall,
                color = PixelColors.AccentCyan
            )
            PixelProgressBar(
                progressPercent = animProgress,
                activeColor = PixelColors.AccentCyan,
                borderColor = PixelColors.AccentCyan
            )
            Text(
                text = "PROBING VIDEO / AUDIO / PHOTO FORMATS",
                style = MaterialTheme.typography.bodySmall,
                color = PixelColors.TextSecondary
            )
        }
    }
}

@Composable
private fun InspectedMediaCard(
    media: InspectedMedia,
    selectedOptionId: String?,
    onSelectOption: (String) -> Unit,
    onStartDownload: () -> Unit
) {
    PixelCard(
        modifier = Modifier.fillMaxWidth(),
        borderColor = PixelColors.AccentCyan
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
            // Thumbnail + Badges
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(16f / 9f)
                    .pixelFrame(
                        backgroundColor = PixelColors.BgPrimary,
                        borderColor = PixelColors.BorderInactive,
                        borderWidth = 2.dp,
                        shadowOffset = 0.dp
                    )
                    .padding(2.dp)
            ) {
                if (!media.thumbnailUrl.isNullOrBlank()) {
                    AsyncImage(
                        model = media.thumbnailUrl,
                        contentDescription = media.title,
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.fillMaxSize()
                    )
                } else {
                    Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        PixelIcon(type = PixelIconType.VIDEO, tint = PixelColors.TextSecondary, size = 36.dp)
                    }
                }

                Row(
                    modifier = Modifier
                        .align(Alignment.TopStart)
                        .padding(6.dp),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    PixelBadge(
                        text = media.platform.shortCode,
                        accentColor = Color(media.platform.accentHex),
                        backgroundColor = PixelColors.BgPrimary
                    )
                    if (media.isCarousel) {
                        PixelBadge(
                            text = "${media.carouselImageUrls.size} PHOTOS",
                            accentColor = PixelColors.AccentAmber,
                            backgroundColor = PixelColors.BgPrimary
                        )
                    }
                }

                if (media.durationSeconds > 0) {
                    PixelBadge(
                        text = FormatUtils.formatDuration(media.durationSeconds),
                        accentColor = PixelColors.TextPrimary,
                        backgroundColor = PixelColors.BgPrimary,
                        modifier = Modifier
                            .align(Alignment.BottomEnd)
                            .padding(6.dp)
                    )
                }
            }

            // Title + Uploader
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(
                    text = media.title,
                    style = MaterialTheme.typography.titleSmall,
                    color = PixelColors.TextPrimary,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis
                )
                Text(
                    text = "SRC: ${media.uploader.uppercase()}",
                    style = MaterialTheme.typography.bodySmall,
                    color = PixelColors.TextSecondary,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            }

            PixelDivider()

            Text(
                text = "SELECT QUALITY / FORMAT",
                style = MaterialTheme.typography.labelMedium,
                color = PixelColors.AccentAmber
            )

            // 2-Column Quality Selector Grid
            val rows = remember(media.qualityOptions) { media.qualityOptions.chunked(2) }
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                rows.forEach { pair ->
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        pair.forEach { option ->
                            QualityTile(
                                option = option,
                                selected = option.id == selectedOptionId,
                                onClick = { onSelectOption(option.id) },
                                modifier = Modifier.weight(1f)
                            )
                        }
                        if (pair.size == 1) {
                            Spacer(modifier = Modifier.weight(1f))
                        }
                    }
                }
            }

            Spacer(modifier = Modifier.height(2.dp))

            PixelButton(
                text = "START DOWNLOAD",
                icon = PixelIconType.DOWNLOAD,
                backgroundColor = PixelColors.AccentCyan,
                contentColor = PixelColors.BgPrimary,
                borderColor = PixelColors.AccentCyan,
                onClick = onStartDownload,
                modifier = Modifier.fillMaxWidth()
            )
        }
    }
}

@Composable
private fun QualityTile(
    option: QualityOption,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val accent = when (option.mediaType) {
        MediaType.VIDEO -> PixelColors.AccentCyan
        MediaType.AUDIO -> PixelColors.AccentAmber
        MediaType.PHOTO -> Color(0xFFFF79C6)
    }
    val typeIcon = when (option.mediaType) {
        MediaType.VIDEO -> PixelIconType.VIDEO
        MediaType.AUDIO -> PixelIconType.AUDIO
        MediaType.PHOTO -> PixelIconType.PHOTO
    }

    Box(
        modifier = modifier
            .pixelFrame(
                backgroundColor = if (selected) PixelColors.SurfaceHighlight else PixelColors.SurfaceDeep,
                borderColor = if (selected) accent else PixelColors.BorderInactive,
                borderWidth = 2.dp,
                shadowOffset = if (selected) 3.dp else 2.dp
            )
            .clickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onClick = onClick
            )
            .padding(8.dp)
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(5.dp)
                ) {
                    PixelIcon(type = typeIcon, tint = accent, size = 14.dp)
                    Text(
                        text = option.label,
                        style = MaterialTheme.typography.labelMedium,
                        color = if (selected) accent else PixelColors.TextPrimary,
                        maxLines = 1
                    )
                }
                if (selected) {
                    PixelIcon(type = PixelIconType.CHECK, tint = accent, size = 12.dp)
                }
            }
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = option.subLabel,
                    style = MaterialTheme.typography.labelSmall,
                    color = PixelColors.TextSecondary,
                    maxLines = 1
                )
                Text(
                    text = FormatUtils.formatBytes(option.estimatedSizeBytes),
                    style = MaterialTheme.typography.labelSmall,
                    color = PixelColors.AccentAmber,
                    maxLines = 1
                )
            }
        }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/ui/screens/queue/QueueScreen.kt", r'''
package com.pixelvault.app.ui.screens.queue

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil3.compose.AsyncImage
import com.pixelvault.app.data.local.DownloadTaskEntity
import com.pixelvault.app.domain.model.DownloadStatus
import com.pixelvault.app.domain.model.FormatUtils
import com.pixelvault.app.ui.components.PixelBadge
import com.pixelvault.app.ui.components.PixelButton
import com.pixelvault.app.ui.components.PixelCard
import com.pixelvault.app.ui.components.PixelIcon
import com.pixelvault.app.ui.components.PixelIconButton
import com.pixelvault.app.ui.components.PixelIconType
import com.pixelvault.app.ui.components.PixelProgressBar
import com.pixelvault.app.ui.components.pixelFrame
import com.pixelvault.app.ui.theme.PixelColors

@Composable
fun QueueScreen(
    tasks: List<DownloadTaskEntity>,
    onPause: (String) -> Unit,
    onResumeOrRetry: (String) -> Unit,
    onCancel: (String) -> Unit,
    onRemove: (String) -> Unit,
    onClearFinished: () -> Unit,
    onOpenVault: () -> Unit
) {
    val hasFinished = tasks.any {
        it.status == DownloadStatus.COMPLETED || it.status == DownloadStatus.CANCELED
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PixelColors.BgPrimary)
            .padding(horizontal = 14.dp, vertical = 12.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = "DOWNLOAD QUEUE (${tasks.size})",
                style = MaterialTheme.typography.titleSmall,
                color = PixelColors.TextPrimary
            )
            if (hasFinished) {
                PixelButton(
                    text = "CLEAR DONE",
                    backgroundColor = PixelColors.Surface,
                    contentColor = PixelColors.TextPrimary,
                    borderColor = PixelColors.BorderInactive,
                    onClick = onClearFinished
                )
            }
        }

        Spacer(modifier = Modifier.height(12.dp))

        if (tasks.isEmpty()) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                PixelCard(
                    borderColor = PixelColors.BorderInactive,
                    backgroundColor = PixelColors.SurfaceDeep
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.padding(16.dp)
                    ) {
                        PixelIcon(type = PixelIconType.QUEUE, tint = PixelColors.TextSecondary, size = 32.dp)
                        Text(
                            text = "QUEUE IS EMPTY",
                            style = MaterialTheme.typography.titleSmall,
                            color = PixelColors.TextPrimary
                        )
                        Text(
                            text = "Paste or share a link on the GRAB tab to begin downloading.",
                            style = MaterialTheme.typography.bodySmall,
                            color = PixelColors.TextSecondary
                        )
                    }
                }
            }
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(bottom = 18.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                items(tasks, key = { it.taskId }) { task ->
                    QueueTaskCard(
                        task = task,
                        onPause = { onPause(task.taskId) },
                        onResumeOrRetry = { onResumeOrRetry(task.taskId) },
                        onCancel = { onCancel(task.taskId) },
                        onRemove = { onRemove(task.taskId) },
                        onOpenVault = onOpenVault
                    )
                }
            }
        }
    }
}

@Composable
private fun QueueTaskCard(
    task: DownloadTaskEntity,
    onPause: () -> Unit,
    onResumeOrRetry: () -> Unit,
    onCancel: () -> Unit,
    onRemove: () -> Unit,
    onOpenVault: () -> Unit
) {
    val statusColor = when (task.status) {
        DownloadStatus.DOWNLOADING -> PixelColors.AccentCyan
        DownloadStatus.QUEUED -> PixelColors.AccentAmber
        DownloadStatus.PAUSED -> PixelColors.AccentAmber
        DownloadStatus.COMPLETED -> PixelColors.AccentCyan
        DownloadStatus.FAILED -> PixelColors.DangerCrimson
        DownloadStatus.CANCELED -> PixelColors.TextSecondary
    }

    val statusText = when (task.status) {
        DownloadStatus.DOWNLOADING -> "ACTIVE"
        DownloadStatus.QUEUED -> "QUEUED"
        DownloadStatus.PAUSED -> "PAUSED"
        DownloadStatus.COMPLETED -> "VAULTED"
        DownloadStatus.FAILED -> "FAILED"
        DownloadStatus.CANCELED -> "CANCELED"
    }

    PixelCard(
        modifier = Modifier.fillMaxWidth(),
        borderColor = if (task.status == DownloadStatus.DOWNLOADING) PixelColors.AccentCyan else PixelColors.BorderInactive
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    modifier = Modifier
                        .size(58.dp)
                        .pixelFrame(
                            backgroundColor = PixelColors.BgPrimary,
                            borderColor = PixelColors.BorderInactive,
                            borderWidth = 2.dp,
                            shadowOffset = 0.dp
                        )
                        .padding(2.dp),
                    contentAlignment = Alignment.Center
                ) {
                    if (!task.thumbnailUrl.isNullOrBlank()) {
                        AsyncImage(
                            model = task.thumbnailUrl,
                            contentDescription = task.title,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.fillMaxSize()
                        )
                    } else {
                        PixelIcon(type = PixelIconType.DOWNLOAD, tint = statusColor, size = 22.dp)
                    }
                }

                Column(
                    modifier = Modifier.weight(1f),
                    verticalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    Text(
                        text = task.title,
                        style = MaterialTheme.typography.bodyMedium,
                        color = PixelColors.TextPrimary,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        PixelBadge(
                            text = task.platform.shortCode,
                            accentColor = Color(task.platform.accentHex)
                        )
                        PixelBadge(
                            text = task.resolutionLabel,
                            accentColor = PixelColors.AccentAmber
                        )
                        PixelBadge(
                            text = statusText,
                            accentColor = statusColor
                        )
                    }
                }
            }

            // Blocky Segmented Pixel Progress Bar
            PixelProgressBar(
                progressPercent = task.progressPercent,
                activeColor = statusColor,
                borderColor = if (task.status == DownloadStatus.DOWNLOADING) PixelColors.AccentCyan else PixelColors.BorderInactive
            )

            // Live Metrics Readout
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "${task.progressPercent.toInt()}%  |  ${FormatUtils.formatBytes(task.downloadedBytes)} / ${FormatUtils.formatBytes(task.totalBytes)}",
                    style = MaterialTheme.typography.labelSmall,
                    color = PixelColors.TextPrimary
                )
                if (task.speedLabel.isNotBlank()) {
                    Text(
                        text = task.speedLabel,
                        style = MaterialTheme.typography.labelSmall,
                        color = PixelColors.AccentCyan
                    )
                }
            }

            if (!task.errorMessage.isNullOrBlank()) {
                Text(
                    text = "ERR: ${task.errorMessage}",
                    style = MaterialTheme.typography.bodySmall,
                    color = PixelColors.DangerCrimson
                )
            }

            // Action Controls
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                when (task.status) {
                    DownloadStatus.DOWNLOADING, DownloadStatus.QUEUED -> {
                        PixelButton(
                            text = "PAUSE",
                            icon = PixelIconType.PAUSE,
                            backgroundColor = PixelColors.AccentAmber,
                            contentColor = PixelColors.BgPrimary,
                            borderColor = PixelColors.AccentAmber,
                            onClick = onPause,
                            modifier = Modifier.weight(1f)
                        )
                        PixelButton(
                            text = "CANCEL",
                            icon = PixelIconType.CLOSE,
                            backgroundColor = PixelColors.SurfaceDeep,
                            contentColor = PixelColors.DangerCrimson,
                            borderColor = PixelColors.DangerCrimson,
                            onClick = onCancel,
                            modifier = Modifier.weight(1f)
                        )
                    }
                    DownloadStatus.PAUSED -> {
                        PixelButton(
                            text = "RESUME",
                            icon = PixelIconType.PLAY,
                            backgroundColor = PixelColors.AccentCyan,
                            contentColor = PixelColors.BgPrimary,
                            borderColor = PixelColors.AccentCyan,
                            onClick = onResumeOrRetry,
                            modifier = Modifier.weight(1f)
                        )
                        PixelButton(
                            text = "CANCEL",
                            icon = PixelIconType.CLOSE,
                            backgroundColor = PixelColors.SurfaceDeep,
                            contentColor = PixelColors.DangerCrimson,
                            borderColor = PixelColors.DangerCrimson,
                            onClick = onCancel,
                            modifier = Modifier.weight(1f)
                        )
                    }
                    DownloadStatus.FAILED, DownloadStatus.CANCELED -> {
                        PixelButton(
                            text = "RETRY",
                            icon = PixelIconType.RETRY,
                            backgroundColor = PixelColors.AccentCyan,
                            contentColor = PixelColors.BgPrimary,
                            borderColor = PixelColors.AccentCyan,
                            onClick = onResumeOrRetry,
                            modifier = Modifier.weight(1f)
                        )
                        PixelIconButton(
                            icon = PixelIconType.TRASH,
                            tint = PixelColors.DangerCrimson,
                            borderColor = PixelColors.DangerCrimson,
                            onClick = onRemove
                        )
                    }
                    DownloadStatus.COMPLETED -> {
                        PixelButton(
                            text = "OPEN IN VAULT",
                            icon = PixelIconType.VAULT_LOCK,
                            backgroundColor = PixelColors.AccentCyan,
                            contentColor = PixelColors.BgPrimary,
                            borderColor = PixelColors.AccentCyan,
                            onClick = onOpenVault,
                            modifier = Modifier.weight(1f)
                        )
                        PixelIconButton(
                            icon = PixelIconType.TRASH,
                            tint = PixelColors.TextSecondary,
                            borderColor = PixelColors.BorderInactive,
                            onClick = onRemove
                        )
                    }
                }
            }
        }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/ui/screens/vault/MediaViewerOverlay.kt", r'''
package com.pixelvault.app.ui.screens.vault

import android.net.Uri
import android.view.ViewGroup
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.rememberTransformableState
import androidx.compose.foundation.gestures.transformable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.media3.common.MediaItem
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.ui.PlayerView
import coil3.compose.AsyncImage
import com.pixelvault.app.data.local.VaultItemEntity
import com.pixelvault.app.domain.model.FormatUtils
import com.pixelvault.app.domain.model.MediaType
import com.pixelvault.app.ui.components.PixelBadge
import com.pixelvault.app.ui.components.PixelButton
import com.pixelvault.app.ui.components.PixelDivider
import com.pixelvault.app.ui.components.PixelIcon
import com.pixelvault.app.ui.components.PixelIconButton
import com.pixelvault.app.ui.components.PixelIconType
import com.pixelvault.app.ui.theme.PixelColors
import java.io.File

@Composable
fun MediaViewerOverlay(
    item: VaultItemEntity,
    onClose: () -> Unit,
    onSaveToGallery: () -> Unit,
    onMoveToGallery: () -> Unit,
    onShare: () -> Unit,
    onDelete: () -> Unit
) {
    BackHandler(onBack = onClose)

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PixelColors.BgPrimary)
            .statusBarsPadding()
            .navigationBarsPadding()
    ) {
        // Top Header Bar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .background(PixelColors.Surface)
                .padding(horizontal = 12.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            PixelIconButton(
                icon = PixelIconType.CLOSE,
                onClick = onClose,
                tint = PixelColors.AccentCyan,
                borderColor = PixelColors.AccentCyan
            )
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = item.title,
                    style = MaterialTheme.typography.titleSmall,
                    color = PixelColors.TextPrimary,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Text(
                    text = "${item.platform.shortCode}  |  ${item.resolution}  |  ${FormatUtils.formatBytes(item.fileSizeBytes)}",
                    style = MaterialTheme.typography.bodySmall,
                    color = PixelColors.TextSecondary,
                    maxLines = 1
                )
            }
            PixelBadge(
                text = if (item.isExportedToGallery) "IN GALLERY" else "VAULT ONLY",
                accentColor = if (item.isExportedToGallery) PixelColors.AccentCyan else PixelColors.AccentAmber
            )
        }

        PixelDivider()

        // Main Player or Zoomable Image Canvas
        Box(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .background(Color.Black),
            contentAlignment = Alignment.Center
        ) {
            when (item.mediaType) {
                MediaType.PHOTO -> PinchToZoomPhotoViewer(localPath = item.localPath)
                MediaType.VIDEO, MediaType.AUDIO -> InAppExoPlayerView(item = item)
            }
        }

        PixelDivider()

        // Bottom Quick Actions Dock
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .background(PixelColors.Surface)
                .padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                PixelButton(
                    text = "SAVE GALLERY",
                    icon = PixelIconType.GALLERY_EXPORT,
                    backgroundColor = PixelColors.AccentCyan,
                    contentColor = PixelColors.BgPrimary,
                    borderColor = PixelColors.AccentCyan,
                    onClick = onSaveToGallery,
                    modifier = Modifier.weight(1f)
                )
                PixelButton(
                    text = "MOVE GALLERY",
                    icon = PixelIconType.MOVE_OUT,
                    backgroundColor = PixelColors.AccentAmber,
                    contentColor = PixelColors.BgPrimary,
                    borderColor = PixelColors.AccentAmber,
                    onClick = onMoveToGallery,
                    modifier = Modifier.weight(1f)
                )
            }
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                PixelButton(
                    text = "SHARE",
                    icon = PixelIconType.SHARE,
                    backgroundColor = PixelColors.SurfaceDeep,
                    contentColor = PixelColors.TextPrimary,
                    borderColor = PixelColors.BorderInactive,
                    onClick = onShare,
                    modifier = Modifier.weight(1f)
                )
                PixelButton(
                    text = "DELETE",
                    icon = PixelIconType.TRASH,
                    backgroundColor = PixelColors.SurfaceDeep,
                    contentColor = PixelColors.DangerCrimson,
                    borderColor = PixelColors.DangerCrimson,
                    onClick = onDelete,
                    modifier = Modifier.weight(1f)
                )
            }
        }
    }
}

@Composable
private fun InAppExoPlayerView(item: VaultItemEntity) {
    val context = LocalContext.current
    val exoPlayer = remember(item.localPath) {
        ExoPlayer.Builder(context).build().apply {
            val fileUri = Uri.fromFile(File(item.localPath))
            setMediaItem(MediaItem.fromUri(fileUri))
            prepare()
            playWhenReady = true
        }
    }

    DisposableEffect(exoPlayer) {
        onDispose { exoPlayer.release() }
    }

    Column(
        modifier = Modifier.fillMaxSize(),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center
    ) {
        if (item.mediaType == MediaType.AUDIO) {
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .background(PixelColors.BgPrimary),
                contentAlignment = Alignment.Center
            ) {
                Column(
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    if (!item.thumbnailPath.isNullOrBlank() && File(item.thumbnailPath).exists()) {
                        AsyncImage(
                            model = File(item.thumbnailPath),
                            contentDescription = item.title,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.height(180.dp)
                        )
                    } else {
                        PixelIcon(type = PixelIconType.AUDIO, tint = PixelColors.AccentAmber, size = 64.dp)
                    }
                    Text(
                        text = "PLAYING FROM PRIVATE VAULT",
                        style = MaterialTheme.typography.labelMedium,
                        color = PixelColors.AccentCyan
                    )
                }
            }
        }

        AndroidView(
            factory = { ctx ->
                PlayerView(ctx).apply {
                    player = exoPlayer
                    useController = true
                    keepScreenOn = true
                    layoutParams = ViewGroup.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.MATCH_PARENT
                    )
                }
            },
            update = { view ->
                view.player = exoPlayer
            },
            modifier = if (item.mediaType == MediaType.AUDIO) {
                Modifier
                    .fillMaxWidth()
                    .height(120.dp)
            } else {
                Modifier.fillMaxSize()
            }
        )
    }
}

@Composable
private fun PinchToZoomPhotoViewer(localPath: String) {
    var scale by remember(localPath) { mutableFloatStateOf(1f) }
    var offset by remember(localPath) { mutableStateOf(Offset.Zero) }

    val transformState = rememberTransformableState { zoomChange, panChange, _ ->
        val nextScale = (scale * zoomChange).coerceIn(1f, 5f)
        scale = nextScale
        offset = if (nextScale > 1f) {
            offset + panChange
        } else {
            Offset.Zero
        }
    }

    Box(
        modifier = Modifier
            .fillMaxSize()
            .pointerInput(localPath) {
                detectTapGestures(
                    onDoubleTap = {
                        if (scale > 1.2f) {
                            scale = 1f
                            offset = Offset.Zero
                        } else {
                            scale = 2.5f
                        }
                    }
                )
            }
            .transformable(state = transformState),
        contentAlignment = Alignment.Center
    ) {
        AsyncImage(
            model = File(localPath),
            contentDescription = "Vault Photo",
            contentScale = ContentScale.Fit,
            modifier = Modifier
                .fillMaxSize()
                .graphicsLayer(
                    scaleX = scale,
                    scaleY = scale,
                    translationX = offset.x,
                    translationY = offset.y
                )
        )
    }
}
''')

write("app/src/main/java/com/pixelvault/app/ui/screens/vault/VaultScreen.kt", r'''
package com.pixelvault.app.ui.screens.vault

import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil3.compose.AsyncImage
import com.pixelvault.app.data.local.VaultItemEntity
import com.pixelvault.app.domain.model.FormatUtils
import com.pixelvault.app.domain.model.MediaType
import com.pixelvault.app.ui.components.PixelBadge
import com.pixelvault.app.ui.components.PixelButton
import com.pixelvault.app.ui.components.PixelCard
import com.pixelvault.app.ui.components.PixelChip
import com.pixelvault.app.ui.components.PixelIcon
import com.pixelvault.app.ui.components.PixelIconButton
import com.pixelvault.app.ui.components.PixelIconType
import com.pixelvault.app.ui.components.pixelFrame
import com.pixelvault.app.ui.theme.PixelColors
import com.pixelvault.app.viewmodel.VaultFilter
import com.pixelvault.app.viewmodel.VaultUiState
import kotlinx.coroutines.delay
import java.io.File

@Composable
fun VaultScreen(
    state: VaultUiState,
    onSetFilter: (VaultFilter) -> Unit,
    onSetSearch: (String) -> Unit,
    onToggleLayout: () -> Unit,
    onToggleSelect: (Long) -> Unit,
    onSelectAll: () -> Unit,
    onClearSelect: () -> Unit,
    onOpenViewer: (VaultItemEntity) -> Unit,
    onSaveToGallery: (VaultItemEntity) -> Unit,
    onMoveToGallery: (VaultItemEntity) -> Unit,
    onBatchExport: () -> Unit,
    onDeleteItem: (VaultItemEntity) -> Unit,
    onDeleteSelected: () -> Unit,
    getShareUri: (VaultItemEntity) -> Uri?,
    onConsumeToast: () -> Unit
) {
    val context = LocalContext.current
    val inSelectionMode = state.selectedIds.isNotEmpty()

    LaunchedEffect(state.toastMessage) {
        if (!state.toastMessage.isNullOrBlank()) {
            delay(2800L)
            onConsumeToast()
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PixelColors.BgPrimary)
            .padding(horizontal = 14.dp, vertical = 10.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        // Toast notification bar
        if (!state.toastMessage.isNullOrBlank()) {
            PixelCard(
                modifier = Modifier.fillMaxWidth(),
                borderColor = PixelColors.AccentCyan,
                backgroundColor = PixelColors.SurfaceDeep,
                shadowOffset = 2.dp,
                contentPadding = 8.dp
            ) {
                Text(
                    text = state.toastMessage,
                    style = MaterialTheme.typography.labelMedium,
                    color = PixelColors.AccentCyan
                )
            }
        }

        // Top Vault Stats & Layout Toggle
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Column {
                Text(
                    text = "PRIVATE VAULT (${state.totalVaultCount})",
                    style = MaterialTheme.typography.titleSmall,
                    color = PixelColors.TextPrimary
                )
                Text(
                    text = "USED: ${FormatUtils.formatBytes(state.totalVaultBytes)}  |  HIDDEN FROM GALLERY",
                    style = MaterialTheme.typography.labelSmall,
                    color = PixelColors.TextSecondary
                )
            }
            PixelIconButton(
                icon = if (state.isGridView) PixelIconType.LIST else PixelIconType.GRID,
                onClick = onToggleLayout,
                tint = PixelColors.AccentCyan,
                borderColor = PixelColors.BorderInactive
            )
        }

        // Multi-Select Batch Action Bar
        if (inSelectionMode) {
            PixelCard(
                modifier = Modifier.fillMaxWidth(),
                borderColor = PixelColors.AccentAmber,
                backgroundColor = PixelColors.SurfaceDeep,
                shadowOffset = 3.dp,
                contentPadding = 10.dp
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = "${state.selectedIds.size} SELECTED",
                            style = MaterialTheme.typography.titleSmall,
                            color = PixelColors.AccentAmber
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            PixelButton(
                                text = "ALL",
                                backgroundColor = PixelColors.Surface,
                                contentColor = PixelColors.TextPrimary,
                                borderColor = PixelColors.BorderInactive,
                                onClick = onSelectAll
                            )
                            PixelIconButton(
                                icon = PixelIconType.CLOSE,
                                tint = PixelColors.TextPrimary,
                                borderColor = PixelColors.BorderInactive,
                                onClick = onClearSelect
                            )
                        }
                    }
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        PixelButton(
                            text = "EXPORT GALLERY",
                            icon = PixelIconType.GALLERY_EXPORT,
                            backgroundColor = PixelColors.AccentCyan,
                            contentColor = PixelColors.BgPrimary,
                            borderColor = PixelColors.AccentCyan,
                            enabled = !state.isBusy,
                            onClick = onBatchExport,
                            modifier = Modifier.weight(1.3f)
                        )
                        PixelButton(
                            text = "DELETE",
                            icon = PixelIconType.TRASH,
                            backgroundColor = PixelColors.Surface,
                            contentColor = PixelColors.DangerCrimson,
                            borderColor = PixelColors.DangerCrimson,
                            enabled = !state.isBusy,
                            onClick = onDeleteSelected,
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
            }
        }

        // Search Bar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .pixelFrame(
                    backgroundColor = PixelColors.SurfaceDeep,
                    borderColor = if (state.searchQuery.isNotBlank()) PixelColors.AccentCyan else PixelColors.BorderInactive,
                    borderWidth = 2.dp,
                    shadowOffset = 0.dp
                )
                .padding(horizontal = 10.dp, vertical = 9.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            PixelIcon(type = PixelIconType.SEARCH, tint = PixelColors.TextSecondary, size = 15.dp)
            Box(modifier = Modifier.weight(1f)) {
                if (state.searchQuery.isEmpty()) {
                    Text(
                        text = "Search title, platform, quality...",
                        style = MaterialTheme.typography.bodyMedium,
                        color = PixelColors.TextSecondary
                    )
                }
                BasicTextField(
                    value = state.searchQuery,
                    onValueChange = onSetSearch,
                    singleLine = true,
                    textStyle = MaterialTheme.typography.bodyMedium.copy(color = PixelColors.TextPrimary),
                    cursorBrush = SolidColor(PixelColors.AccentCyan),
                    modifier = Modifier.fillMaxWidth()
                )
            }
            if (state.searchQuery.isNotBlank()) {
                PixelIconButton(
                    icon = PixelIconType.CLOSE,
                    onClick = { onSetSearch("") },
                    tint = PixelColors.TextSecondary,
                    borderColor = PixelColors.BorderInactive,
                    iconSize = 11.dp
                )
            }
        }

        // Filter Chips
        LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            items(VaultFilter.entries, key = { it.name }) { filter ->
                PixelChip(
                    text = filter.label,
                    selected = state.activeFilter == filter,
                    onClick = { onSetFilter(filter) },
                    accentColor = if (filter == VaultFilter.VAULT_ONLY) PixelColors.AccentAmber else PixelColors.AccentCyan
                )
            }
        }

        // Items Grid or List
        if (state.items.isEmpty()) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                PixelCard(
                    borderColor = PixelColors.BorderInactive,
                    backgroundColor = PixelColors.SurfaceDeep
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.padding(16.dp)
                    ) {
                        PixelIcon(type = PixelIconType.VAULT_LOCK, tint = PixelColors.AccentCyan, size = 32.dp)
                        Text(
                            text = "NO VAULT MEDIA",
                            style = MaterialTheme.typography.titleSmall,
                            color = PixelColors.TextPrimary
                        )
                        Text(
                            text = "Long-press any item to multi-select & batch export to Gallery.",
                            style = MaterialTheme.typography.bodySmall,
                            color = PixelColors.TextSecondary
                        )
                    }
                }
            }
        } else if (state.isGridView) {
            LazyVerticalGrid(
                columns = GridCells.Fixed(2),
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(bottom = 16.dp),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                items(state.items, key = { it.id }) { item ->
                    val selected = item.id in state.selectedIds
                    VaultGridCard(
                        item = item,
                        selected = selected,
                        onClick = {
                            if (inSelectionMode) onToggleSelect(item.id) else onOpenViewer(item)
                        },
                        onLongClick = { onToggleSelect(item.id) },
                        onSaveToGallery = { onSaveToGallery(item) },
                        onMoveToGallery = { onMoveToGallery(item) },
                        onShare = {
                            getShareUri(item)?.let { uri ->
                                shareVaultItem(context, uri, item.mimeType, item.title)
                            }
                        },
                        onDelete = { onDeleteItem(item) }
                    )
                }
            }
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(bottom = 16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                items(state.items, key = { it.id }) { item ->
                    val selected = item.id in state.selectedIds
                    VaultListCard(
                        item = item,
                        selected = selected,
                        onClick = {
                            if (inSelectionMode) onToggleSelect(item.id) else onOpenViewer(item)
                        },
                        onLongClick = { onToggleSelect(item.id) },
                        onSaveToGallery = { onSaveToGallery(item) },
                        onMoveToGallery = { onMoveToGallery(item) },
                        onShare = {
                            getShareUri(item)?.let { uri ->
                                shareVaultItem(context, uri, item.mimeType, item.title)
                            }
                        },
                        onDelete = { onDeleteItem(item) }
                    )
                }
            }
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun VaultGridCard(
    item: VaultItemEntity,
    selected: Boolean,
    onClick: () -> Unit,
    onLongClick: () -> Unit,
    onSaveToGallery: () -> Unit,
    onMoveToGallery: () -> Unit,
    onShare: () -> Unit,
    onDelete: () -> Unit
) {
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .pixelFrame(
                backgroundColor = if (selected) PixelColors.SurfaceHighlight else PixelColors.Surface,
                borderColor = if (selected) PixelColors.AccentAmber else PixelColors.BorderInactive,
                borderWidth = 2.dp,
                shadowOffset = 4.dp
            )
            .combinedClickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onClick = onClick,
                onLongClick = onLongClick
            )
            .padding(8.dp)
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(16f / 11f)
                    .background(PixelColors.BgPrimary),
                contentAlignment = Alignment.Center
            ) {
                VaultThumbnail(item = item)

                PixelBadge(
                    text = item.platform.shortCode,
                    accentColor = Color(item.platform.accentHex),
                    backgroundColor = PixelColors.BgPrimary,
                    modifier = Modifier
                        .align(Alignment.TopStart)
                        .padding(4.dp)
                )

                if (selected) {
                    Box(
                        modifier = Modifier
                            .align(Alignment.TopEnd)
                            .padding(4.dp)
                            .background(PixelColors.AccentAmber)
                            .padding(3.dp)
                    ) {
                        PixelIcon(type = PixelIconType.CHECK, tint = PixelColors.BgPrimary, size = 12.dp)
                    }
                } else {
                    PixelBadge(
                        text = item.resolution,
                        accentColor = PixelColors.TextPrimary,
                        backgroundColor = PixelColors.BgPrimary,
                        modifier = Modifier
                            .align(Alignment.BottomEnd)
                            .padding(4.dp)
                    )
                }
            }

            Text(
                text = item.title,
                style = MaterialTheme.typography.bodySmall,
                color = PixelColors.TextPrimary,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                PixelBadge(
                    text = if (item.isExportedToGallery) "IN GALLERY" else "VAULT ONLY",
                    accentColor = if (item.isExportedToGallery) PixelColors.AccentCyan else PixelColors.AccentAmber
                )
                Text(
                    text = FormatUtils.formatBytes(item.fileSizeBytes),
                    style = MaterialTheme.typography.labelSmall,
                    color = PixelColors.TextSecondary
                )
            }

            // Quick Actions Row
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                PixelIconButton(
                    icon = PixelIconType.PLAY,
                    tint = PixelColors.AccentCyan,
                    borderColor = PixelColors.AccentCyan,
                    iconSize = 12.dp,
                    onClick = onClick
                )
                PixelIconButton(
                    icon = PixelIconType.GALLERY_EXPORT,
                    tint = PixelColors.TextPrimary,
                    borderColor = PixelColors.BorderInactive,
                    iconSize = 12.dp,
                    onClick = onSaveToGallery
                )
                PixelIconButton(
                    icon = PixelIconType.MOVE_OUT,
                    tint = PixelColors.AccentAmber,
                    borderColor = PixelColors.BorderInactive,
                    iconSize = 12.dp,
                    onClick = onMoveToGallery
                )
                PixelIconButton(
                    icon = PixelIconType.SHARE,
                    tint = PixelColors.TextPrimary,
                    borderColor = PixelColors.BorderInactive,
                    iconSize = 12.dp,
                    onClick = onShare
                )
                PixelIconButton(
                    icon = PixelIconType.TRASH,
                    tint = PixelColors.DangerCrimson,
                    borderColor = PixelColors.DangerCrimson,
                    iconSize = 12.dp,
                    onClick = onDelete
                )
            }
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun VaultListCard(
    item: VaultItemEntity,
    selected: Boolean,
    onClick: () -> Unit,
    onLongClick: () -> Unit,
    onSaveToGallery: () -> Unit,
    onMoveToGallery: () -> Unit,
    onShare: () -> Unit,
    onDelete: () -> Unit
) {
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .pixelFrame(
                backgroundColor = if (selected) PixelColors.SurfaceHighlight else PixelColors.Surface,
                borderColor = if (selected) PixelColors.AccentAmber else PixelColors.BorderInactive,
                borderWidth = 2.dp,
                shadowOffset = 4.dp
            )
            .combinedClickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onClick = onClick,
                onLongClick = onLongClick
            )
            .padding(10.dp)
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    modifier = Modifier
                        .size(64.dp)
                        .background(PixelColors.BgPrimary),
                    contentAlignment = Alignment.Center
                ) {
                    VaultThumbnail(item = item)
                }

                Column(
                    modifier = Modifier.weight(1f),
                    verticalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    Text(
                        text = item.title,
                        style = MaterialTheme.typography.bodyMedium,
                        color = PixelColors.TextPrimary,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        PixelBadge(
                            text = item.platform.shortCode,
                            accentColor = Color(item.platform.accentHex)
                        )
                        PixelBadge(
                            text = if (item.isExportedToGallery) "IN GALLERY" else "VAULT ONLY",
                            accentColor = if (item.isExportedToGallery) PixelColors.AccentCyan else PixelColors.AccentAmber
                        )
                    }
                    Text(
                        text = "${item.resolution}  |  ${FormatUtils.formatBytes(item.fileSizeBytes)}",
                        style = MaterialTheme.typography.labelSmall,
                        color = PixelColors.TextSecondary
                    )
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                PixelButton(
                    text = if (item.mediaType == MediaType.PHOTO) "VIEW" else "PLAY",
                    icon = PixelIconType.PLAY,
                    backgroundColor = PixelColors.AccentCyan,
                    contentColor = PixelColors.BgPrimary,
                    borderColor = PixelColors.AccentCyan,
                    onClick = onClick,
                    modifier = Modifier.weight(1f)
                )
                PixelIconButton(
                    icon = PixelIconType.GALLERY_EXPORT,
                    tint = PixelColors.AccentCyan,
                    borderColor = PixelColors.BorderInactive,
                    onClick = onSaveToGallery
                )
                PixelIconButton(
                    icon = PixelIconType.MOVE_OUT,
                    tint = PixelColors.AccentAmber,
                    borderColor = PixelColors.BorderInactive,
                    onClick = onMoveToGallery
                )
                PixelIconButton(
                    icon = PixelIconType.SHARE,
                    tint = PixelColors.TextPrimary,
                    borderColor = PixelColors.BorderInactive,
                    onClick = onShare
                )
                PixelIconButton(
                    icon = PixelIconType.TRASH,
                    tint = PixelColors.DangerCrimson,
                    borderColor = PixelColors.DangerCrimson,
                    onClick = onDelete
                )
            }
        }
    }
}

@Composable
private fun VaultThumbnail(item: VaultItemEntity) {
    val thumbFile = remember(item.thumbnailPath, item.localPath, item.mediaType) {
        when {
            !item.thumbnailPath.isNullOrBlank() && File(item.thumbnailPath).exists() -> File(item.thumbnailPath)
            item.mediaType == MediaType.PHOTO && File(item.localPath).exists() -> File(item.localPath)
            else -> null
        }
    }

    if (thumbFile != null) {
        AsyncImage(
            model = thumbFile,
            contentDescription = item.title,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
    } else {
        val icon = when (item.mediaType) {
            MediaType.VIDEO -> PixelIconType.VIDEO
            MediaType.AUDIO -> PixelIconType.AUDIO
            MediaType.PHOTO -> PixelIconType.PHOTO
        }
        val tint = when (item.mediaType) {
            MediaType.VIDEO -> PixelColors.AccentCyan
            MediaType.AUDIO -> PixelColors.AccentAmber
            MediaType.PHOTO -> Color(0xFFFF79C6)
        }
        PixelIcon(type = icon, tint = tint, size = 28.dp)
    }
}

fun shareVaultItem(context: Context, uri: Uri, mimeType: String, title: String) {
    val intent = Intent(Intent.ACTION_SEND).apply {
        type = mimeType
        putExtra(Intent.EXTRA_STREAM, uri)
        putExtra(Intent.EXTRA_SUBJECT, title)
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    context.startActivity(Intent.createChooser(intent, "Share from PixelVault"))
}
''')

write("app/src/main/java/com/pixelvault/app/ui/PixelVaultRoot.kt", r'''
package com.pixelvault.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.pixelvault.app.di.AppContainer
import com.pixelvault.app.ui.components.PixelBadge
import com.pixelvault.app.ui.components.PixelDivider
import com.pixelvault.app.ui.components.PixelIcon
import com.pixelvault.app.ui.components.PixelIconType
import com.pixelvault.app.ui.components.pixelFrame
import com.pixelvault.app.ui.screens.grab.GrabScreen
import com.pixelvault.app.ui.screens.queue.QueueScreen
import com.pixelvault.app.ui.screens.vault.MediaViewerOverlay
import com.pixelvault.app.ui.screens.vault.VaultScreen
import com.pixelvault.app.ui.screens.vault.shareVaultItem
import com.pixelvault.app.ui.theme.PixelColors
import com.pixelvault.app.viewmodel.AppViewModelFactory
import com.pixelvault.app.viewmodel.GrabViewModel
import com.pixelvault.app.viewmodel.QueueViewModel
import com.pixelvault.app.viewmodel.VaultViewModel
import kotlinx.coroutines.flow.StateFlow

private enum class BottomTab(val label: String, val icon: PixelIconType) {
    GRAB("GRAB", PixelIconType.DOWNLOAD),
    QUEUE("QUEUE", PixelIconType.QUEUE),
    VAULT("VAULT", PixelIconType.VAULT_LOCK)
}

@Composable
fun PixelVaultRoot(
    container: AppContainer,
    sharedUrlFlow: StateFlow<String?>,
    onConsumeSharedUrl: () -> Unit
) {
    val factory = remember(container) { AppViewModelFactory(container) }
    val grabViewModel: GrabViewModel = viewModel(factory = factory)
    val queueViewModel: QueueViewModel = viewModel(factory = factory)
    val vaultViewModel: VaultViewModel = viewModel(factory = factory)

    val grabState by grabViewModel.uiState.collectAsStateWithLifecycle()
    val queueTasks by queueViewModel.tasks.collectAsStateWithLifecycle()
    val activeQueueCount by queueViewModel.activeCount.collectAsStateWithLifecycle()
    val vaultState by vaultViewModel.uiState.collectAsStateWithLifecycle()
    val incomingSharedUrl by sharedUrlFlow.collectAsStateWithLifecycle()

    var currentTab by rememberSaveable { mutableStateOf(BottomTab.GRAB) }
    val context = LocalContext.current

    // Handle direct Share Sheet links seamlessly
    LaunchedEffect(incomingSharedUrl) {
        val url = incomingSharedUrl
        if (!url.isNullOrBlank()) {
            currentTab = BottomTab.GRAB
            grabViewModel.onSharedOrPastedUrl(url, autoInspect = true)
            onConsumeSharedUrl()
        }
    }

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(PixelColors.BgPrimary)
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding()
                .navigationBarsPadding()
        ) {
            // Retro 16-bit Header Bar
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(PixelColors.Surface)
                    .padding(horizontal = 14.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    PixelIcon(
                        type = PixelIconType.VAULT_LOCK,
                        tint = PixelColors.AccentCyan,
                        size = 20.dp
                    )
                    Text(
                        text = "PIXELVAULT",
                        style = MaterialTheme.typography.headlineSmall,
                        color = PixelColors.TextPrimary
                    )
                }
                PixelBadge(
                    text = "16-BIT VAULT",
                    accentColor = PixelColors.AccentAmber,
                    backgroundColor = PixelColors.BgPrimary
                )
            }

            PixelDivider()

            // Screen Content
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
            ) {
                when (currentTab) {
                    BottomTab.GRAB -> GrabScreen(
                        state = grabState,
                        onUrlChanged = grabViewModel::onUrlChanged,
                        onPasteUrl = { grabViewModel.onSharedOrPastedUrl(it, autoInspect = true) },
                        onInspect = grabViewModel::inspectCurrentUrl,
                        onSelectOption = grabViewModel::selectOption,
                        onStartDownload = {
                            grabViewModel.startDownload(onEnqueued = {
                                currentTab = BottomTab.QUEUE
                            })
                        },
                        onClear = grabViewModel::clearInspection,
                        onDismissBanner = grabViewModel::dismissBanner
                    )
                    BottomTab.QUEUE -> QueueScreen(
                        tasks = queueTasks,
                        onPause = queueViewModel::pause,
                        onResumeOrRetry = queueViewModel::resumeOrRetry,
                        onCancel = queueViewModel::cancel,
                        onRemove = queueViewModel::remove,
                        onClearFinished = queueViewModel::clearFinished,
                        onOpenVault = { currentTab = BottomTab.VAULT }
                    )
                    BottomTab.VAULT -> VaultScreen(
                        state = vaultState,
                        onSetFilter = vaultViewModel::setFilter,
                        onSetSearch = vaultViewModel::setSearch,
                        onToggleLayout = vaultViewModel::toggleLayoutMode,
                        onToggleSelect = vaultViewModel::toggleSelection,
                        onSelectAll = vaultViewModel::selectAllVisible,
                        onClearSelect = vaultViewModel::clearSelection,
                        onOpenViewer = vaultViewModel::openViewer,
                        onSaveToGallery = vaultViewModel::saveToGallery,
                        onMoveToGallery = vaultViewModel::moveToGallery,
                        onBatchExport = vaultViewModel::batchExportSelected,
                        onDeleteItem = vaultViewModel::deleteItem,
                        onDeleteSelected = vaultViewModel::deleteSelected,
                        getShareUri = vaultViewModel::getShareUri,
                        onConsumeToast = vaultViewModel::consumeToast
                    )
                }
            }

            PixelDivider()

            // 3-Tab Bottom Pixel Navigation Bar
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(PixelColors.Surface)
                    .padding(horizontal = 10.dp, vertical = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                BottomTab.entries.forEach { tab ->
                    val selected = currentTab == tab
                    val badgeCount = when (tab) {
                        BottomTab.QUEUE -> activeQueueCount
                        BottomTab.VAULT -> vaultState.totalVaultCount
                        BottomTab.GRAB -> 0
                    }

                    Box(
                        modifier = Modifier
                            .weight(1f)
                            .pixelFrame(
                                backgroundColor = if (selected) PixelColors.AccentCyan else PixelColors.SurfaceDeep,
                                borderColor = if (selected) PixelColors.AccentCyan else PixelColors.BorderInactive,
                                borderWidth = 2.dp,
                                shadowOffset = if (selected) 2.dp else 3.dp
                            )
                            .clickable(
                                interactionSource = remember { MutableInteractionSource() },
                                indication = null,
                                onClick = { currentTab = tab }
                            )
                            .padding(vertical = 8.dp, horizontal = 4.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.Center
                        ) {
                            PixelIcon(
                                type = tab.icon,
                                tint = if (selected) PixelColors.BgPrimary else PixelColors.TextSecondary,
                                size = 16.dp
                            )
                            Spacer(modifier = Modifier.width(5.dp))
                            Text(
                                text = tab.label,
                                style = MaterialTheme.typography.labelMedium,
                                color = if (selected) PixelColors.BgPrimary else PixelColors.TextPrimary
                            )
                            if (badgeCount > 0) {
                                Spacer(modifier = Modifier.width(4.dp))
                                Text(
                                    text = "[$badgeCount]",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = if (selected) PixelColors.BgPrimary else PixelColors.AccentAmber
                                )
                            }
                        }
                    }
                }
            }
        }

        // Full-Screen In-App Media3 Video/Audio Player & Pinch-to-Zoom Photo Viewer
        val viewerItem = vaultState.activeViewerItem
        if (viewerItem != null) {
            MediaViewerOverlay(
                item = viewerItem,
                onClose = vaultViewModel::closeViewer,
                onSaveToGallery = { vaultViewModel.saveToGallery(viewerItem) },
                onMoveToGallery = { vaultViewModel.moveToGallery(viewerItem) },
                onShare = {
                    vaultViewModel.getShareUri(viewerItem)?.let { uri ->
                        shareVaultItem(context, uri, viewerItem.mimeType, viewerItem.title)
                    }
                },
                onDelete = { vaultViewModel.deleteItem(viewerItem) }
            )
        }
    }
}
''')

print("part4 complete")
