import os

def write(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.lstrip("\n"))

write("app/src/main/java/com/pixelvault/app/di/AppContainer.kt", r'''
package com.pixelvault.app.di

import android.content.Context
import androidx.work.WorkManager
import com.pixelvault.app.data.extractor.MediaExtractorRepository
import com.pixelvault.app.data.extractor.YtDlpMediaExtractorRepository
import com.pixelvault.app.data.local.PixelVaultDatabase
import com.pixelvault.app.data.local.VaultStorageManager
import com.pixelvault.app.data.repository.DownloadRepository
import com.pixelvault.app.data.repository.VaultRepository
import com.pixelvault.app.worker.NotificationHelper
import com.pixelvault.app.worker.PixelVaultWorkerFactory

class AppContainer(context: Context) {
    private val appContext = context.applicationContext

    val database: PixelVaultDatabase by lazy { PixelVaultDatabase.build(appContext) }
    val storageManager: VaultStorageManager by lazy { VaultStorageManager(appContext) }
    val notificationHelper: NotificationHelper by lazy { NotificationHelper(appContext) }

    val extractorRepository: MediaExtractorRepository by lazy {
        YtDlpMediaExtractorRepository(appContext, storageManager)
    }

    val vaultRepository: VaultRepository by lazy {
        VaultRepository(database.vaultDao(), storageManager)
    }

    val workerFactory: PixelVaultWorkerFactory by lazy {
        PixelVaultWorkerFactory(
            taskDao = database.downloadTaskDao(),
            vaultRepository = vaultRepository,
            extractor = extractorRepository,
            notificationHelper = notificationHelper
        )
    }

    val workManager: WorkManager by lazy { WorkManager.getInstance(appContext) }

    val downloadRepository: DownloadRepository by lazy {
        DownloadRepository(
            taskDao = database.downloadTaskDao(),
            workManager = workManager,
            extractor = extractorRepository,
            storageManager = storageManager
        )
    }
}
''')

write("app/src/main/java/com/pixelvault/app/PixelVaultApp.kt", r'''
package com.pixelvault.app

import android.app.Application
import androidx.work.Configuration
import com.pixelvault.app.di.AppContainer
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class PixelVaultApp : Application(), Configuration.Provider {

    lateinit var container: AppContainer
        private set

    private val appScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
        appScope.launch {
            runCatching { container.extractorRepository.ensureInitialized() }
        }
    }

    override val workManagerConfiguration: Configuration
        get() = Configuration.Builder()
            .setWorkerFactory(container.workerFactory)
            .build()
}
''')

write("app/src/main/java/com/pixelvault/app/viewmodel/GrabViewModel.kt", r'''
package com.pixelvault.app.viewmodel

import androidx.compose.runtime.Immutable
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.pixelvault.app.data.extractor.MediaExtractorRepository
import com.pixelvault.app.data.extractor.UrlParser
import com.pixelvault.app.data.repository.DownloadRepository
import com.pixelvault.app.domain.model.InspectedMedia
import com.pixelvault.app.domain.model.SocialPlatform
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

@Immutable
data class GrabUiState(
    val urlInput: String = "",
    val detectedPlatform: SocialPlatform = SocialPlatform.UNKNOWN,
    val recentPlatforms: List<SocialPlatform> = listOf(
        SocialPlatform.YOUTUBE,
        SocialPlatform.TIKTOK,
        SocialPlatform.INSTAGRAM,
        SocialPlatform.FACEBOOK,
        SocialPlatform.SNAPCHAT,
        SocialPlatform.X_TWITTER,
        SocialPlatform.REDDIT,
        SocialPlatform.PINTEREST
    ),
    val isInspecting: Boolean = false,
    val inspectedMedia: InspectedMedia? = null,
    val selectedOptionId: String? = null,
    val errorMessage: String? = null,
    val statusBanner: String? = null
)

class GrabViewModel(
    private val extractor: MediaExtractorRepository,
    private val downloadRepository: DownloadRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(GrabUiState())
    val uiState: StateFlow<GrabUiState> = _uiState.asStateFlow()

    fun onUrlChanged(raw: String) {
        val platform = if (raw.isBlank()) SocialPlatform.UNKNOWN else UrlParser.detectPlatform(raw)
        _uiState.update {
            it.copy(
                urlInput = raw,
                detectedPlatform = platform,
                errorMessage = null
            )
        }
    }

    fun onSharedOrPastedUrl(raw: String, autoInspect: Boolean) {
        val clean = UrlParser.extractFirstUrl(raw) ?: raw.trim()
        val platform = UrlParser.detectPlatform(clean)
        _uiState.update {
            it.copy(
                urlInput = clean,
                detectedPlatform = platform,
                errorMessage = null,
                statusBanner = if (autoInspect) "LINK RECEIVED — SCANNING..." else null
            )
        }
        if (autoInspect && clean.isNotBlank()) {
            inspectCurrentUrl()
        }
    }

    fun inspectCurrentUrl() {
        val currentUrl = _uiState.value.urlInput.trim()
        if (currentUrl.isBlank()) {
            _uiState.update { it.copy(errorMessage = "PASTE OR SHARE A SOCIAL LINK FIRST.") }
            return
        }

        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    isInspecting = true,
                    errorMessage = null,
                    statusBanner = null,
                    inspectedMedia = null,
                    selectedOptionId = null
                )
            }

            val result = extractor.inspectMedia(currentUrl)
            result.fold(
                onSuccess = { media ->
                    _uiState.update { state ->
                        val updatedRecent = if (media.platform != SocialPlatform.UNKNOWN) {
                            (listOf(media.platform) + state.recentPlatforms).distinct()
                        } else {
                            state.recentPlatforms
                        }
                        state.copy(
                            isInspecting = false,
                            detectedPlatform = media.platform,
                            recentPlatforms = updatedRecent,
                            inspectedMedia = media,
                            selectedOptionId = media.qualityOptions.firstOrNull()?.id,
                            errorMessage = null
                        )
                    }
                },
                onFailure = { err ->
                    _uiState.update {
                        it.copy(
                            isInspecting = false,
                            errorMessage = err.message ?: "COULD NOT INSPECT LINK."
                        )
                    }
                }
            )
        }
    }

    fun selectOption(optionId: String) {
        _uiState.update { it.copy(selectedOptionId = optionId) }
    }

    fun startDownload(onEnqueued: () -> Unit) {
        val state = _uiState.value
        val media = state.inspectedMedia ?: return
        val option = media.qualityOptions.firstOrNull { it.id == state.selectedOptionId }
            ?: media.qualityOptions.firstOrNull()
            ?: return

        viewModelScope.launch {
            downloadRepository.enqueueDownload(media, option)
            _uiState.update {
                it.copy(
                    statusBanner = "QUEUED: ${option.label} -> PRIVATE VAULT",
                    urlInput = "",
                    detectedPlatform = SocialPlatform.UNKNOWN,
                    inspectedMedia = null,
                    selectedOptionId = null
                )
            }
            onEnqueued()
        }
    }

    fun clearInspection() {
        _uiState.update {
            it.copy(
                urlInput = "",
                detectedPlatform = SocialPlatform.UNKNOWN,
                inspectedMedia = null,
                selectedOptionId = null,
                errorMessage = null,
                statusBanner = null
            )
        }
    }

    fun dismissBanner() {
        _uiState.update { it.copy(statusBanner = null, errorMessage = null) }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/viewmodel/QueueViewModel.kt", r'''
package com.pixelvault.app.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.pixelvault.app.data.local.DownloadTaskEntity
import com.pixelvault.app.data.repository.DownloadRepository
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

class QueueViewModel(
    private val downloadRepository: DownloadRepository
) : ViewModel() {

    val tasks: StateFlow<List<DownloadTaskEntity>> = downloadRepository
        .observeTasks()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    val activeCount: StateFlow<Int> = downloadRepository
        .observeActiveCount()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), 0)

    fun pause(taskId: String) {
        viewModelScope.launch { downloadRepository.pauseDownload(taskId) }
    }

    fun resumeOrRetry(taskId: String) {
        viewModelScope.launch { downloadRepository.resumeOrRetryDownload(taskId) }
    }

    fun cancel(taskId: String) {
        viewModelScope.launch { downloadRepository.cancelDownload(taskId) }
    }

    fun remove(taskId: String) {
        viewModelScope.launch { downloadRepository.removeTask(taskId) }
    }

    fun clearFinished() {
        viewModelScope.launch { downloadRepository.clearFinished() }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/viewmodel/VaultViewModel.kt", r'''
package com.pixelvault.app.viewmodel

import android.net.Uri
import androidx.compose.runtime.Immutable
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.pixelvault.app.data.local.VaultItemEntity
import com.pixelvault.app.data.repository.VaultRepository
import com.pixelvault.app.domain.model.MediaType
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class VaultFilter(val label: String) {
    ALL("ALL"),
    VIDEO("VIDEO"),
    PHOTO("PHOTO"),
    AUDIO("AUDIO"),
    VAULT_ONLY("VAULT ONLY")
}

@Immutable
data class VaultUiState(
    val items: List<VaultItemEntity> = emptyList(),
    val totalVaultCount: Int = 0,
    val totalVaultBytes: Long = 0L,
    val activeFilter: VaultFilter = VaultFilter.ALL,
    val searchQuery: String = "",
    val isGridView: Boolean = true,
    val selectedIds: Set<Long> = emptySet(),
    val activeViewerItem: VaultItemEntity? = null,
    val toastMessage: String? = null,
    val isBusy: Boolean = false
)

private data class VaultControlState(
    val activeFilter: VaultFilter = VaultFilter.ALL,
    val searchQuery: String = "",
    val isGridView: Boolean = true,
    val selectedIds: Set<Long> = emptySet(),
    val activeViewerItemId: Long? = null,
    val toastMessage: String? = null,
    val isBusy: Boolean = false
)

class VaultViewModel(
    private val vaultRepository: VaultRepository
) : ViewModel() {

    private val controls = MutableStateFlow(VaultControlState())

    val uiState: StateFlow<VaultUiState> = combine(
        vaultRepository.observeVaultItems(),
        controls
    ) { allItems, ctrl ->
        val query = ctrl.searchQuery.trim().lowercase()
        val filtered = allItems.filter { item ->
            val matchesFilter = when (ctrl.activeFilter) {
                VaultFilter.ALL -> true
                VaultFilter.VIDEO -> item.mediaType == MediaType.VIDEO
                VaultFilter.PHOTO -> item.mediaType == MediaType.PHOTO
                VaultFilter.AUDIO -> item.mediaType == MediaType.AUDIO
                VaultFilter.VAULT_ONLY -> !item.isExportedToGallery
            }
            val matchesQuery = query.isEmpty() ||
                item.title.lowercase().contains(query) ||
                item.platform.displayName.lowercase().contains(query) ||
                item.platform.shortCode.lowercase().contains(query) ||
                item.resolution.lowercase().contains(query)
            matchesFilter && matchesQuery
        }

        val validSelected = ctrl.selectedIds.filter { id -> allItems.any { it.id == id } }.toSet()
        val viewerItem = ctrl.activeViewerItemId?.let { id -> allItems.firstOrNull { it.id == id } }

        VaultUiState(
            items = filtered,
            totalVaultCount = allItems.size,
            totalVaultBytes = allItems.sumOf { it.fileSizeBytes },
            activeFilter = ctrl.activeFilter,
            searchQuery = ctrl.searchQuery,
            isGridView = ctrl.isGridView,
            selectedIds = validSelected,
            activeViewerItem = viewerItem,
            toastMessage = ctrl.toastMessage,
            isBusy = ctrl.isBusy
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), VaultUiState())

    fun setFilter(filter: VaultFilter) {
        controls.update { it.copy(activeFilter = filter) }
    }

    fun setSearch(query: String) {
        controls.update { it.copy(searchQuery = query) }
    }

    fun toggleLayoutMode() {
        controls.update { it.copy(isGridView = !it.isGridView) }
    }

    fun toggleSelection(id: Long) {
        controls.update { state ->
            val next = if (id in state.selectedIds) state.selectedIds - id else state.selectedIds + id
            state.copy(selectedIds = next)
        }
    }

    fun clearSelection() {
        controls.update { it.copy(selectedIds = emptySet()) }
    }

    fun selectAllVisible() {
        val visibleIds = uiState.value.items.map { it.id }.toSet()
        controls.update { it.copy(selectedIds = visibleIds) }
    }

    fun openViewer(item: VaultItemEntity) {
        controls.update { it.copy(activeViewerItemId = item.id) }
    }

    fun closeViewer() {
        controls.update { it.copy(activeViewerItemId = null) }
    }

    fun saveToGallery(item: VaultItemEntity) {
        viewModelScope.launch {
            controls.update { it.copy(isBusy = true) }
            val result = vaultRepository.exportToGallery(item)
            controls.update {
                it.copy(
                    isBusy = false,
                    toastMessage = if (result.isSuccess) {
                        "COPIED TO SYSTEM GALLERY (PIXELVAULT)"
                    } else {
                        "EXPORT FAILED: ${result.exceptionOrNull()?.message ?: "ERROR"}"
                    }
                )
            }
        }
    }

    fun moveToGallery(item: VaultItemEntity) {
        viewModelScope.launch {
            controls.update { it.copy(isBusy = true) }
            val result = vaultRepository.moveToGallery(item)
            controls.update {
                it.copy(
                    isBusy = false,
                    activeViewerItemId = if (it.activeViewerItemId == item.id && result.isSuccess) null else it.activeViewerItemId,
                    toastMessage = if (result.isSuccess) {
                        "MOVED TO GALLERY & REMOVED FROM VAULT"
                    } else {
                        "MOVE FAILED: ${result.exceptionOrNull()?.message ?: "ERROR"}"
                    }
                )
            }
        }
    }

    fun batchExportSelected() {
        val ids = uiState.value.selectedIds.toList()
        if (ids.isEmpty()) return
        viewModelScope.launch {
            controls.update { it.copy(isBusy = true) }
            val (ok, fail) = vaultRepository.batchExportToGallery(ids)
            controls.update {
                it.copy(
                    isBusy = false,
                    selectedIds = emptySet(),
                    toastMessage = if (fail == 0) {
                        "EXPORTED $ok FILE(S) TO GALLERY"
                    } else {
                        "EXPORTED $ok, FAILED $fail"
                    }
                )
            }
        }
    }

    fun deleteItem(item: VaultItemEntity) {
        viewModelScope.launch {
            vaultRepository.deleteItem(item)
            controls.update {
                it.copy(
                    activeViewerItemId = if (it.activeViewerItemId == item.id) null else it.activeViewerItemId,
                    toastMessage = "DELETED FROM PRIVATE VAULT"
                )
            }
        }
    }

    fun deleteSelected() {
        val ids = uiState.value.selectedIds.toList()
        if (ids.isEmpty()) return
        viewModelScope.launch {
            vaultRepository.deleteItems(ids)
            controls.update {
                it.copy(
                    selectedIds = emptySet(),
                    toastMessage = "DELETED ${ids.size} VAULT FILE(S)"
                )
            }
        }
    }

    fun getShareUri(item: VaultItemEntity): Uri? = vaultRepository.getShareableUri(item)

    fun consumeToast() {
        controls.update { it.copy(toastMessage = null) }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/viewmodel/AppViewModelFactory.kt", r'''
package com.pixelvault.app.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import com.pixelvault.app.di.AppContainer

class AppViewModelFactory(
    private val container: AppContainer
) : ViewModelProvider.Factory {

    @Suppress("UNCHECKED_CAST")
    override fun <T : ViewModel> create(modelClass: Class<T>): T {
        return when {
            modelClass.isAssignableFrom(GrabViewModel::class.java) ->
                GrabViewModel(container.extractorRepository, container.downloadRepository) as T
            modelClass.isAssignableFrom(QueueViewModel::class.java) ->
                QueueViewModel(container.downloadRepository) as T
            modelClass.isAssignableFrom(VaultViewModel::class.java) ->
                VaultViewModel(container.vaultRepository) as T
            else -> throw IllegalArgumentException("Unknown ViewModel: ${modelClass.name}")
        }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/MainActivity.kt", r'''
package com.pixelvault.app

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import com.pixelvault.app.ui.PixelVaultRoot
import com.pixelvault.app.ui.theme.PixelVaultTheme
import kotlinx.coroutines.flow.MutableStateFlow

class MainActivity : ComponentActivity() {

    private val sharedUrlFlow = MutableStateFlow<String?>(null)

    private val notificationPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val obsidian = Color.parseColor("#0B0C12")
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(obsidian),
            navigationBarStyle = SystemBarStyle.dark(obsidian)
        )

        requestNotificationPermissionIfNeeded()
        handleIncomingIntent(intent)

        val app = application as PixelVaultApp
        setContent {
            PixelVaultTheme {
                PixelVaultRoot(
                    container = app.container,
                    sharedUrlFlow = sharedUrlFlow,
                    onConsumeSharedUrl = { sharedUrlFlow.value = null }
                )
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIncomingIntent(intent)
    }

    private fun handleIncomingIntent(intent: Intent?) {
        if (intent?.action == Intent.ACTION_SEND && intent.type == "text/plain") {
            val sharedText = intent.getStringExtra(Intent.EXTRA_TEXT)
            if (!sharedText.isNullOrBlank()) {
                sharedUrlFlow.value = sharedText
            }
        }
    }

    private fun requestNotificationPermissionIfNeeded() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val granted = ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
            if (!granted) {
                notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
            }
        }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/ui/theme/Color.kt", r'''
package com.pixelvault.app.ui.theme

import androidx.compose.ui.graphics.Color

object PixelColors {
    val BgPrimary = Color(0xFF0B0C12)
    val Surface = Color(0xFF151823)
    val SurfaceDeep = Color(0xFF10121B)
    val SurfaceHighlight = Color(0xFF1E2335)
    val BorderInactive = Color(0xFF2E344D)
    val BorderActive = Color(0xFF39FFCC)
    val AccentCyan = Color(0xFF39FFCC)
    val AccentAmber = Color(0xFFFFB84D)
    val DangerCrimson = Color(0xFFFF4D6D)
    val TextPrimary = Color(0xFFF0F4FF)
    val TextSecondary = Color(0xFF8B93B2)
    val ShadowBlack = Color(0xFF000000)
}
''')

write("app/src/main/java/com/pixelvault/app/ui/theme/Type.kt", r'''
package com.pixelvault.app.ui.theme

import android.content.Context
import androidx.compose.material3.Typography
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

@Immutable
data class PixelFonts(
    val display: FontFamily = FontFamily.Monospace,
    val mono: FontFamily = FontFamily.Monospace
)

val LocalPixelFonts = staticCompositionLocalOf { PixelFonts() }

fun loadPixelFonts(context: Context): PixelFonts {
    val hasRegular = runCatching {
        context.assets.open("fonts/silkscreen_regular.ttf").use { it.available() > 1000 }
    }.getOrDefault(false)

    val hasBold = runCatching {
        context.assets.open("fonts/silkscreen_bold.ttf").use { it.available() > 1000 }
    }.getOrDefault(false)

    val displayFamily = if (hasRegular) {
        val fonts = buildList {
            add(Font(path = "fonts/silkscreen_regular.ttf", assetManager = context.assets, weight = FontWeight.Normal))
            if (hasBold) {
                add(Font(path = "fonts/silkscreen_bold.ttf", assetManager = context.assets, weight = FontWeight.Bold))
            }
        }
        FontFamily(fonts)
    } else {
        FontFamily.Monospace
    }

    return PixelFonts(
        display = displayFamily,
        mono = FontFamily.Monospace
    )
}

fun buildPixelTypography(fonts: PixelFonts): Typography = Typography(
    headlineSmall = TextStyle(
        fontFamily = fonts.display,
        fontWeight = FontWeight.Bold,
        fontSize = 18.sp,
        lineHeight = 22.sp,
        letterSpacing = 1.sp,
        color = PixelColors.TextPrimary
    ),
    titleMedium = TextStyle(
        fontFamily = fonts.display,
        fontWeight = FontWeight.Bold,
        fontSize = 14.sp,
        lineHeight = 18.sp,
        letterSpacing = 0.8.sp,
        color = PixelColors.TextPrimary
    ),
    titleSmall = TextStyle(
        fontFamily = fonts.display,
        fontWeight = FontWeight.Normal,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        letterSpacing = 0.6.sp,
        color = PixelColors.TextPrimary
    ),
    bodyMedium = TextStyle(
        fontFamily = fonts.mono,
        fontWeight = FontWeight.Normal,
        fontSize = 12.sp,
        lineHeight = 17.sp,
        color = PixelColors.TextPrimary
    ),
    bodySmall = TextStyle(
        fontFamily = fonts.mono,
        fontWeight = FontWeight.Normal,
        fontSize = 11.sp,
        lineHeight = 15.sp,
        color = PixelColors.TextSecondary
    ),
    labelLarge = TextStyle(
        fontFamily = fonts.display,
        fontWeight = FontWeight.Bold,
        fontSize = 12.sp,
        lineHeight = 15.sp,
        letterSpacing = 0.8.sp
    ),
    labelMedium = TextStyle(
        fontFamily = fonts.display,
        fontWeight = FontWeight.Normal,
        fontSize = 10.sp,
        lineHeight = 13.sp,
        letterSpacing = 0.5.sp
    ),
    labelSmall = TextStyle(
        fontFamily = fonts.mono,
        fontWeight = FontWeight.Bold,
        fontSize = 10.sp,
        lineHeight = 13.sp
    )
)
''')

write("app/src/main/java/com/pixelvault/app/ui/theme/Theme.kt", r'''
package com.pixelvault.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.platform.LocalContext

private val PixelDarkColorScheme = darkColorScheme(
    primary = PixelColors.AccentCyan,
    onPrimary = PixelColors.BgPrimary,
    secondary = PixelColors.AccentAmber,
    onSecondary = PixelColors.BgPrimary,
    error = PixelColors.DangerCrimson,
    onError = PixelColors.BgPrimary,
    background = PixelColors.BgPrimary,
    onBackground = PixelColors.TextPrimary,
    surface = PixelColors.Surface,
    onSurface = PixelColors.TextPrimary,
    surfaceVariant = PixelColors.SurfaceDeep,
    onSurfaceVariant = PixelColors.TextSecondary,
    outline = PixelColors.BorderInactive
)

private val PixelZeroRadiusShapes = Shapes(
    extraSmall = RectangleShape,
    small = RectangleShape,
    medium = RectangleShape,
    large = RectangleShape,
    extraLarge = RectangleShape
)

@Composable
fun PixelVaultTheme(content: @Composable () -> Unit) {
    val context = LocalContext.current
    val fonts = remember(context) { loadPixelFonts(context) }
    val typography = remember(fonts) { buildPixelTypography(fonts) }

    CompositionLocalProvider(LocalPixelFonts provides fonts) {
        MaterialTheme(
            colorScheme = PixelDarkColorScheme,
            typography = typography,
            shapes = PixelZeroRadiusShapes,
            content = content
        )
    }
}
''')

write("app/src/main/java/com/pixelvault/app/ui/components/PixelModifiers.kt", r'''
package com.pixelvault.app.ui.components

import androidx.compose.foundation.layout.padding
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.pixelvault.app.ui.theme.PixelColors

/**
 * Draws a crisp 16-bit stepped 2dp pixel border with a hard offset solid black drop shadow (zero blur).
 */
fun Modifier.pixelFrame(
    backgroundColor: Color = PixelColors.Surface,
    borderColor: Color = PixelColors.BorderInactive,
    borderWidth: Dp = 2.dp,
    shadowOffset: Dp = 4.dp,
    innerTopHighlight: Color? = null
): Modifier = this
    .padding(end = shadowOffset, bottom = shadowOffset)
    .drawBehind {
        val bw = borderWidth.toPx()
        val sh = shadowOffset.toPx()
        val w = size.width
        val h = size.height

        // Hard 4dp x 4dp solid black drop shadow (zero blur)
        if (sh > 0f) {
            drawRect(
                color = PixelColors.ShadowBlack,
                topLeft = Offset(sh, sh),
                size = Size(w, h)
            )
        }

        // Fill card body
        drawRect(
            color = backgroundColor,
            topLeft = Offset(bw, bw),
            size = Size((w - bw * 2f).coerceAtLeast(0f), (h - bw * 2f).coerceAtLeast(0f))
        )

        // Optional 16-bit top bevel highlight
        if (innerTopHighlight != null && w > bw * 2f) {
            drawRect(
                color = innerTopHighlight,
                topLeft = Offset(bw, bw),
                size = Size(w - bw * 2f, bw * 0.75f)
            )
        }

        // Stepped 2dp pixel border (notched corners)
        drawRect(borderColor, Offset(bw, 0f), Size((w - bw * 2f).coerceAtLeast(0f), bw))
        drawRect(borderColor, Offset(bw, h - bw), Size((w - bw * 2f).coerceAtLeast(0f), bw))
        drawRect(borderColor, Offset(0f, bw), Size(bw, (h - bw * 2f).coerceAtLeast(0f)))
        drawRect(borderColor, Offset(w - bw, bw), Size(bw, (h - bw * 2f).coerceAtLeast(0f)))
    }
''')

write("app/src/main/java/com/pixelvault/app/ui/components/PixelIcons.kt", r'''
package com.pixelvault.app.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

enum class PixelIconType {
    DOWNLOAD,
    QUEUE,
    VAULT_LOCK,
    GALLERY_EXPORT,
    PLAY,
    PAUSE,
    RETRY,
    TRASH,
    SHARE,
    PASTE,
    SEARCH,
    GRID,
    LIST,
    CHECK,
    CLOSE,
    VIDEO,
    AUDIO,
    PHOTO,
    MOVE_OUT
}

private val ICON_GRIDS: Map<PixelIconType, List<String>> = mapOf(
    PixelIconType.DOWNLOAD to listOf(
        "................",
        "......####......",
        "......####......",
        "......####......",
        "......####......",
        "......####......",
        "...##########...",
        "....########....",
        ".....######.....",
        "......####......",
        ".......##.......",
        "..##........##..",
        "..############..",
        "..############..",
        "................",
        "................"
    ),
    PixelIconType.QUEUE to listOf(
        "................",
        "..##..########..",
        "..##..########..",
        "................",
        "..##..########..",
        "..##..########..",
        "................",
        "..##..########..",
        "..##..########..",
        "................",
        "..##..#####.....",
        "..##..#####.....",
        "................",
        "..############..",
        "................",
        "................"
    ),
    PixelIconType.VAULT_LOCK to listOf(
        "................",
        ".....######.....",
        "....##....##....",
        "...##......##...",
        "...##......##...",
        "...##......##...",
        "..############..",
        "..############..",
        "..####....####..",
        "..####.##.####..",
        "..####.##.####..",
        "..####....####..",
        "..############..",
        "..############..",
        "................",
        "................"
    ),
    PixelIconType.GALLERY_EXPORT to listOf(
        "................",
        ".......##.......",
        "......####......",
        ".....######.....",
        ".......##.......",
        "..###..##..###..",
        "..#....##....#..",
        "..#..........#..",
        "..#..##......#..",
        "..#..##....#.#..",
        "..#.......##.#..",
        "..#....#.###.#..",
        "..#..#######.#..",
        "..############..",
        "................",
        "................"
    ),
    PixelIconType.PLAY to listOf(
        "................",
        "....##..........",
        "....####........",
        "....######......",
        "....########....",
        "....##########..",
        "....###########.",
        "....###########.",
        "....##########..",
        "....########....",
        "....######......",
        "....####........",
        "....##..........",
        "................",
        "................",
        "................"
    ),
    PixelIconType.PAUSE to listOf(
        "................",
        "................",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "................",
        "................",
        "................"
    ),
    PixelIconType.RETRY to listOf(
        "................",
        ".....######.....",
        "...###....###...",
        "..##........##..",
        "..##........##..",
        "..##.......####.",
        "..##........##..",
        "..##............",
        "..##............",
        "..##........##..",
        "..###......###..",
        "...##########...",
        ".....######.....",
        "................",
        "................",
        "................"
    ),
    PixelIconType.TRASH to listOf(
        "................",
        ".....######.....",
        "..############..",
        "..############..",
        "................",
        "...##########...",
        "...#.##..##.#...",
        "...#.##..##.#...",
        "...#.##..##.#...",
        "...#.##..##.#...",
        "...#.##..##.#...",
        "...#.##..##.#...",
        "...##########...",
        "....########....",
        "................",
        "................"
    ),
    PixelIconType.SHARE to listOf(
        "................",
        "..........####..",
        "..........####..",
        "........##.##...",
        "......##........",
        "....##..........",
        "..####..........",
        "..####..........",
        "....##..........",
        "......##........",
        "........##......",
        "..........####..",
        "..........####..",
        "................",
        "................",
        "................"
    ),
    PixelIconType.PASTE to listOf(
        "................",
        ".....######.....",
        "...###.##.###...",
        "...#........#...",
        "...#..####..#...",
        "...#........#...",
        "...#..####..#...",
        "...#........#...",
        "...#..####..#...",
        "...#........#...",
        "...#..##....#...",
        "...#........#...",
        "...##########...",
        "................",
        "................",
        "................"
    ),
    PixelIconType.SEARCH to listOf(
        "................",
        "....######......",
        "...##....##.....",
        "..##......##....",
        "..##......##....",
        "..##......##....",
        "..##......##....",
        "...##....##.....",
        "....######......",
        ".........###....",
        "..........###...",
        "...........###..",
        "............##..",
        "................",
        "................",
        "................"
    ),
    PixelIconType.GRID to listOf(
        "................",
        "..#####..#####..",
        "..#####..#####..",
        "..#####..#####..",
        "..#####..#####..",
        "..#####..#####..",
        "................",
        "................",
        "..#####..#####..",
        "..#####..#####..",
        "..#####..#####..",
        "..#####..#####..",
        "..#####..#####..",
        "................",
        "................",
        "................"
    ),
    PixelIconType.LIST to listOf(
        "................",
        "..##..########..",
        "..##..########..",
        "................",
        "..##..########..",
        "..##..########..",
        "................",
        "..##..########..",
        "..##..########..",
        "................",
        "..##..########..",
        "..##..########..",
        "................",
        "................",
        "................",
        "................"
    ),
    PixelIconType.CHECK to listOf(
        "................",
        "................",
        ".............##.",
        "............###.",
        "...........###..",
        "..........###...",
        "..##.....###....",
        "..###...###.....",
        "...###.###......",
        "....#####.......",
        ".....###........",
        "......#.........",
        "................",
        "................",
        "................",
        "................"
    ),
    PixelIconType.CLOSE to listOf(
        "................",
        "................",
        "..##........##..",
        "..###......###..",
        "...###....###...",
        "....###..###....",
        ".....######.....",
        "......####......",
        ".....######.....",
        "....###..###....",
        "...###....###...",
        "..###......###..",
        "..##........##..",
        "................",
        "................",
        "................"
    ),
    PixelIconType.VIDEO to listOf(
        "................",
        "................",
        "..##########....",
        "..##########..##",
        "..##......##.###",
        "..##......######",
        "..##......######",
        "..##......######",
        "..##......##.###",
        "..##########..##",
        "..##########....",
        "................",
        "................",
        "................",
        "................",
        "................"
    ),
    PixelIconType.AUDIO to listOf(
        "................",
        ".......#######..",
        ".......#######..",
        ".......##...##..",
        ".......##...##..",
        ".......##...##..",
        ".......##...##..",
        ".......##...##..",
        ".....####.####..",
        "....#####.####..",
        "....#####..##...",
        ".....###........",
        "................",
        "................",
        "................",
        "................"
    ),
    PixelIconType.PHOTO to listOf(
        "................",
        "..############..",
        "..#..........#..",
        "..#..##......#..",
        "..#..##......#..",
        "..#..........#..",
        "..#........#.#..",
        "..#.......##.#..",
        "..#...#..###.#..",
        "..#..##.####.#..",
        "..#.########.#..",
        "..############..",
        "................",
        "................",
        "................",
        "................"
    ),
    PixelIconType.MOVE_OUT to listOf(
        "................",
        "..######........",
        "..##......####..",
        "..##.......###..",
        "..##......####..",
        "..##.....###.#..",
        "..##....###.....",
        "..##...###......",
        "..##............",
        "..##............",
        "..##......##....",
        "..##########....",
        "................",
        "................",
        "................",
        "................"
    )
)

@Composable
fun PixelIcon(
    type: PixelIconType,
    tint: Color,
    modifier: Modifier = Modifier,
    size: Dp = 18.dp
) {
    val grid = ICON_GRIDS[type] ?: return
    Canvas(modifier = modifier.size(size)) {
        val cellW = this.size.width / 16f
        val cellH = this.size.height / 16f
        for (rowIndex in grid.indices) {
            val row = grid[rowIndex]
            for (colIndex in row.indices) {
                if (row[colIndex] == '#') {
                    drawRect(
                        color = tint,
                        topLeft = Offset(colIndex * cellW, rowIndex * cellH),
                        size = Size(cellW + 0.5f, cellH + 0.5f)
                    )
                }
            }
        }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/ui/components/PixelComponents.kt", r'''
package com.pixelvault.app.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.pixelvault.app.ui.theme.PixelColors

@Composable
fun PixelCard(
    modifier: Modifier = Modifier,
    borderColor: Color = PixelColors.BorderInactive,
    backgroundColor: Color = PixelColors.Surface,
    shadowOffset: Dp = 4.dp,
    contentPadding: Dp = 12.dp,
    content: @Composable BoxScope.() -> Unit
) {
    Box(
        modifier = modifier
            .pixelFrame(
                backgroundColor = backgroundColor,
                borderColor = borderColor,
                borderWidth = 2.dp,
                shadowOffset = shadowOffset,
                innerTopHighlight = PixelColors.SurfaceHighlight.copy(alpha = 0.55f)
            )
            .padding(contentPadding),
        content = content
    )
}

@Composable
fun PixelButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    icon: PixelIconType? = null,
    backgroundColor: Color = PixelColors.AccentCyan,
    contentColor: Color = PixelColors.BgPrimary,
    borderColor: Color = PixelColors.AccentCyan,
    enabled: Boolean = true
) {
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val shift = if (pressed && enabled) 2.dp else 0.dp
    val effectiveShadow = if (pressed && enabled) 2.dp else 4.dp
    val bg = if (enabled) backgroundColor else PixelColors.SurfaceDeep
    val fg = if (enabled) contentColor else PixelColors.TextSecondary
    val border = if (enabled) borderColor else PixelColors.BorderInactive

    Box(
        modifier = modifier
            .offset(x = shift, y = shift)
            .pixelFrame(
                backgroundColor = bg,
                borderColor = border,
                borderWidth = 2.dp,
                shadowOffset = effectiveShadow
            )
            .clickable(
                interactionSource = interactionSource,
                indication = null,
                enabled = enabled,
                onClick = onClick
            )
            .padding(horizontal = 12.dp, vertical = 10.dp),
        contentAlignment = Alignment.Center
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.Center
        ) {
            if (icon != null) {
                PixelIcon(type = icon, tint = fg, size = 16.dp)
                Spacer(modifier = Modifier.width(7.dp))
            }
            Text(
                text = text.uppercase(),
                style = MaterialTheme.typography.labelLarge,
                color = fg,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}

@Composable
fun PixelIconButton(
    icon: PixelIconType,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    tint: Color = PixelColors.TextPrimary,
    backgroundColor: Color = PixelColors.Surface,
    borderColor: Color = PixelColors.BorderInactive,
    iconSize: Dp = 16.dp,
    enabled: Boolean = true
) {
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val shift = if (pressed && enabled) 2.dp else 0.dp
    val shadow = if (pressed && enabled) 1.dp else 3.dp

    Box(
        modifier = modifier
            .offset(x = shift, y = shift)
            .pixelFrame(
                backgroundColor = backgroundColor,
                borderColor = borderColor,
                borderWidth = 2.dp,
                shadowOffset = shadow
            )
            .clickable(
                interactionSource = interactionSource,
                indication = null,
                enabled = enabled,
                onClick = onClick
            )
            .padding(8.dp),
        contentAlignment = Alignment.Center
    ) {
        PixelIcon(
            type = icon,
            tint = if (enabled) tint else PixelColors.TextSecondary,
            size = iconSize
        )
    }
}

@Composable
fun PixelBadge(
    text: String,
    accentColor: Color = PixelColors.AccentAmber,
    backgroundColor: Color = PixelColors.SurfaceDeep,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .pixelFrame(
                backgroundColor = backgroundColor,
                borderColor = accentColor,
                borderWidth = 2.dp,
                shadowOffset = 0.dp
            )
            .padding(horizontal = 6.dp, vertical = 3.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = text.uppercase(),
            style = MaterialTheme.typography.labelMedium,
            color = accentColor,
            maxLines = 1
        )
    }
}

@Composable
fun PixelChip(
    text: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    accentColor: Color = PixelColors.AccentCyan
) {
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val shift = if (pressed) 1.dp else 0.dp

    Box(
        modifier = modifier
            .offset(x = shift, y = shift)
            .pixelFrame(
                backgroundColor = if (selected) accentColor else PixelColors.Surface,
                borderColor = if (selected) accentColor else PixelColors.BorderInactive,
                borderWidth = 2.dp,
                shadowOffset = if (pressed) 1.dp else 2.dp
            )
            .clickable(
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick
            )
            .padding(horizontal = 10.dp, vertical = 6.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = text.uppercase(),
            style = MaterialTheme.typography.labelMedium,
            color = if (selected) PixelColors.BgPrimary else PixelColors.TextPrimary,
            maxLines = 1
        )
    }
}

/**
 * Custom blocky segmented retro pixel progress bar with discrete glowing pixel blocks.
 */
@Composable
fun PixelProgressBar(
    progressPercent: Float,
    modifier: Modifier = Modifier,
    segments: Int = 20,
    activeColor: Color = PixelColors.AccentCyan,
    inactiveColor: Color = PixelColors.SurfaceDeep,
    borderColor: Color = PixelColors.BorderInactive,
    height: Dp = 18.dp
) {
    val clamped = progressPercent.coerceIn(0f, 100f)
    val filledSegments = ((clamped / 100f) * segments).toInt().coerceIn(0, segments)

    Box(
        modifier = modifier
            .fillMaxWidth()
            .height(height)
            .pixelFrame(
                backgroundColor = PixelColors.BgPrimary,
                borderColor = borderColor,
                borderWidth = 2.dp,
                shadowOffset = 0.dp
            )
            .padding(3.dp)
    ) {
        Canvas(modifier = Modifier.fillMaxWidth().height(height - 6.dp)) {
            val gap = 3.dp.toPx()
            val totalGap = gap * (segments - 1)
            val blockW = ((size.width - totalGap) / segments).coerceAtLeast(2f)
            val blockH = size.height

            for (i in 0 until segments) {
                val left = i * (blockW + gap)
                val isFilled = i < filledSegments
                drawRect(
                    color = if (isFilled) activeColor else inactiveColor,
                    topLeft = Offset(left, 0f),
                    size = Size(blockW, blockH)
                )
                if (isFilled) {
                    drawRect(
                        color = Color.White.copy(alpha = 0.28f),
                        topLeft = Offset(left, 0f),
                        size = Size(blockW, (blockH * 0.28f).coerceAtLeast(1.5f))
                    )
                }
            }
        }
    }
}

@Composable
fun PixelDivider(modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .fillMaxWidth()
            .height(2.dp)
            .background(PixelColors.BorderInactive)
    )
}
''')

print("part3 complete")
