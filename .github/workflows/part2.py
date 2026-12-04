import os

def write(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.lstrip("\n"))

write("app/src/main/java/com/pixelvault/app/data/extractor/UrlParser.kt", r'''
package com.pixelvault.app.data.extractor

import com.pixelvault.app.domain.model.SocialPlatform
import java.net.URI

object UrlParser {
    private val urlRegex = Regex(
        pattern = """https?://[^\s<>"'\)\]]+""",
        option = RegexOption.IGNORE_CASE
    )

    fun extractFirstUrl(rawInput: String): String? {
        return urlRegex.find(rawInput.trim())?.value?.trimEnd('.', ',', ';', '!', '?')
    }

    fun isValidHttpUrl(input: String): Boolean {
        val trimmed = input.trim()
        if (!trimmed.startsWith("http://", ignoreCase = true) &&
            !trimmed.startsWith("https://", ignoreCase = true)
        ) return false
        return runCatching {
            val uri = URI(trimmed)
            !uri.host.isNullOrBlank() && uri.host.contains(".")
        }.getOrDefault(false)
    }

    fun detectPlatform(input: String): SocialPlatform {
        val extracted = extractFirstUrl(input) ?: input
        val host = runCatching { URI(extracted).host?.lowercase().orEmpty() }.getOrDefault("")
        return when {
            host.contains("youtube.com") || host.contains("youtu.be") -> SocialPlatform.YOUTUBE
            host.contains("tiktok.com") -> SocialPlatform.TIKTOK
            host.contains("instagram.com") || host.contains("instagr.am") -> SocialPlatform.INSTAGRAM
            host.contains("facebook.com") || host.contains("fb.watch") || host.contains("fb.com") -> SocialPlatform.FACEBOOK
            host.contains("snapchat.com") || host.contains("snap.com") -> SocialPlatform.SNAPCHAT
            host.contains("x.com") || host.contains("twitter.com") || host.contains("t.co") -> SocialPlatform.X_TWITTER
            host.contains("reddit.com") || host.contains("redd.it") -> SocialPlatform.REDDIT
            host.contains("pinterest.com") || host.contains("pin.it") || host.contains("pinimg.com") -> SocialPlatform.PINTEREST
            else -> SocialPlatform.UNKNOWN
        }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/data/extractor/MediaExtractorRepository.kt", r'''
package com.pixelvault.app.data.extractor

import com.pixelvault.app.data.local.DownloadTaskEntity
import com.pixelvault.app.domain.model.DownloadProgressUpdate
import com.pixelvault.app.domain.model.DownloadedFileResult
import com.pixelvault.app.domain.model.InspectedMedia

interface MediaExtractorRepository {
    suspend fun ensureInitialized()

    suspend fun inspectMedia(rawUrl: String): Result<InspectedMedia>

    suspend fun downloadTask(
        task: DownloadTaskEntity,
        onProgress: suspend (DownloadProgressUpdate) -> Unit
    ): Result<List<DownloadedFileResult>>

    fun abortProcess(taskId: String)
}
''')

write("app/src/main/java/com/pixelvault/app/data/extractor/YtDlpMediaExtractorRepository.kt", r'''
package com.pixelvault.app.data.extractor

import android.content.Context
import android.webkit.MimeTypeMap
import com.pixelvault.app.data.local.DownloadTaskEntity
import com.pixelvault.app.data.local.VaultStorageManager
import com.pixelvault.app.domain.model.DownloadProgressUpdate
import com.pixelvault.app.domain.model.DownloadedFileResult
import com.pixelvault.app.domain.model.ExtractionError
import com.pixelvault.app.domain.model.InspectedMedia
import com.pixelvault.app.domain.model.MediaType
import com.pixelvault.app.domain.model.QualityOption
import com.pixelvault.app.domain.model.SocialPlatform
import com.yausername.ffmpeg.FFmpeg
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLRequest
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.net.UnknownHostException
import java.util.Locale
import java.util.concurrent.TimeUnit

class YtDlpMediaExtractorRepository(
    private val context: Context,
    private val storageManager: VaultStorageManager
) : MediaExtractorRepository {

    private val initMutex = Mutex()
    @Volatile
    private var isInitialized = false

    private val httpClient: OkHttpClient = OkHttpClient.Builder()
        .followRedirects(true)
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.SECONDS)
        .build()

    override suspend fun ensureInitialized() {
        if (isInitialized) return
        initMutex.withLock {
            if (isInitialized) return
            withContext(Dispatchers.IO) {
                YoutubeDL.getInstance().init(context.applicationContext)
                FFmpeg.getInstance().init(context.applicationContext)
                isInitialized = true
            }
        }
    }

    override suspend fun inspectMedia(rawUrl: String): Result<InspectedMedia> = withContext(Dispatchers.IO) {
        val cleanUrl = UrlParser.extractFirstUrl(rawUrl)
        if (cleanUrl == null || !UrlParser.isValidHttpUrl(cleanUrl)) {
            return@withContext Result.failure(
                ExtractionError.InvalidUrl("INVALID URL. PASTE A VALID HTTP/HTTPS SOCIAL LINK.")
            )
        }

        val platform = UrlParser.detectPlatform(cleanUrl)

        if (isDirectImageUrl(cleanUrl)) {
            return@withContext Result.success(buildDirectPhotoInspection(cleanUrl, platform))
        }

        try {
            ensureInitialized()
            val request = YoutubeDLRequest(cleanUrl).apply {
                addOption("--dump-single-json")
                addOption("--no-playlist")
                addOption("--no-warnings")
                addOption("--socket-timeout", "15")
            }
            val response = YoutubeDL.getInstance().execute(request, "inspect_${System.currentTimeMillis()}", null)
            val jsonText = response.out.trim()
            if (jsonText.isBlank()) {
                throw ExtractionError.EngineFailure("EMPTY METADATA RESPONSE FROM EXTRACTOR.")
            }
            val json = JSONObject(jsonText)
            Result.success(parseJsonToInspectedMedia(cleanUrl, platform, json))
        } catch (e: Exception) {
            val ogResult = runCatching { inspectOpenGraphImages(cleanUrl, platform) }.getOrNull()
            if (ogResult != null) {
                Result.success(ogResult)
            } else {
                Result.failure(mapFriendlyError(e))
            }
        }
    }

    override suspend fun downloadTask(
        task: DownloadTaskEntity,
        onProgress: suspend (DownloadProgressUpdate) -> Unit
    ): Result<List<DownloadedFileResult>> = withContext(Dispatchers.IO) {
        if (task.mediaType == MediaType.PHOTO && task.directImageUrlsCsv.isNotBlank()) {
            return@withContext downloadPhotoCarousel(task, onProgress)
        }

        try {
            ensureInitialized()
            val outputTemplate = "${task.tempOutputBasePath}.%(ext)s"
            val request = YoutubeDLRequest(task.sourceUrl).apply {
                addOption("--continue")
                addOption("--no-mtime")
                addOption("--no-playlist")
                addOption("--newline")
                addOption("-o", outputTemplate)

                when (task.mediaType) {
                    MediaType.VIDEO -> {
                        addOption("-f", task.formatSpec)
                        addOption("--merge-output-format", "mp4")
                    }
                    MediaType.AUDIO -> {
                        addOption("-x")
                        addOption("--audio-format", task.extension)
                        addOption("--audio-quality", "0")
                    }
                    MediaType.PHOTO -> {
                        addOption("-f", task.formatSpec)
                    }
                }
            }

            var lastEmitMs = 0L
            YoutubeDL.getInstance().execute(request, task.taskId) { progress: Float, _: Long, line: String ->
                val now = System.currentTimeMillis()
                if (now - lastEmitMs >= 250L || progress >= 100f) {
                    lastEmitMs = now
                    val parsed = parseProgressLine(line, progress.coerceIn(0f, 100f), task.totalBytes)
                    runBlocking { onProgress(parsed) }
                }
            }

            val baseFile = File(task.tempOutputBasePath)
            val parent = baseFile.parentFile ?: storageManager.tempDir
            val prefix = baseFile.name
            val producedFile = parent.listFiles()
                ?.filter {
                    it.name.startsWith(prefix) &&
                        !it.name.endsWith(".part") &&
                        !it.name.endsWith(".ytdl")
                }
                ?.maxByOrNull { it.length() }
                ?: throw ExtractionError.EngineFailure("DOWNLOAD FINISHED BUT OUTPUT FILE WAS NOT FOUND.")

            val finalExt = producedFile.extension.ifBlank { task.extension }
            val safeFileName = "${task.title.take(40)}.$finalExt"
            val vaultFile = storageManager.buildVaultFile(safeFileName)
            if (!producedFile.renameTo(vaultFile)) {
                producedFile.copyTo(vaultFile, overwrite = true)
                producedFile.delete()
            }
            storageManager.cleanupTempFiles(task.tempOutputBasePath)

            val localThumbPath = downloadThumbnailIfAvailable(task.thumbnailUrl, task.taskId)
            val mimeType = resolveMimeType(finalExt, task.mediaType)

            Result.success(
                listOf(
                    DownloadedFileResult(
                        filePath = vaultFile.absolutePath,
                        thumbnailPath = localThumbPath,
                        mimeType = mimeType,
                        fileSizeBytes = vaultFile.length(),
                        title = task.title,
                        resolutionLabel = task.resolutionLabel,
                        mediaType = task.mediaType
                    )
                )
            )
        } catch (e: Exception) {
            Result.failure(mapFriendlyError(e))
        }
    }

    override fun abortProcess(taskId: String) {
        runCatching { YoutubeDL.getInstance().destroyProcessById(taskId) }
    }

    private suspend fun downloadPhotoCarousel(
        task: DownloadTaskEntity,
        onProgress: suspend (DownloadProgressUpdate) -> Unit
    ): Result<List<DownloadedFileResult>> {
        val urls = task.directImageUrlsCsv.split("|").filter { it.isNotBlank() }
        if (urls.isEmpty()) {
            return Result.failure(ExtractionError.EngineFailure("NO PHOTO URLS FOUND IN TASK."))
        }

        val results = mutableListOf<DownloadedFileResult>()
        val totalCount = urls.size

        try {
            urls.forEachIndexed { index, imageUrl ->
                val req = Request.Builder()
                    .url(imageUrl)
                    .header("User-Agent", USER_AGENT)
                    .build()

                httpClient.newCall(req).execute().use { response ->
                    if (!response.isSuccessful) {
                        throw ExtractionError.NetworkFailure("HTTP ${response.code} FETCHING IMAGE ${index + 1}")
                    }
                    val body = response.body ?: throw ExtractionError.NetworkFailure("EMPTY IMAGE RESPONSE")
                    val contentLength = body.contentLength().coerceAtLeast(0L)
                    val contentType = response.header("Content-Type").orEmpty()
                    val ext = when {
                        contentType.contains("png", true) || imageUrl.contains(".png", true) -> "png"
                        contentType.contains("webp", true) || imageUrl.contains(".webp", true) -> "webp"
                        else -> "jpg"
                    }

                    val itemTitle = if (totalCount > 1) "${task.title} (${index + 1}/$totalCount)" else task.title
                    val vaultFile = storageManager.buildVaultFile("${task.taskId}_${index + 1}.$ext")

                    val buffer = ByteArray(16 * 1024)
                    var bytesReadTotal = 0L
                    val startTime = System.currentTimeMillis()
                    var lastEmit = 0L

                    body.byteStream().use { input ->
                        FileOutputStream(vaultFile).use { output ->
                            while (true) {
                                val read = input.read(buffer)
                                if (read == -1) break
                                output.write(buffer, 0, read)
                                bytesReadTotal += read

                                val now = System.currentTimeMillis()
                                if (now - lastEmit >= 180L) {
                                    lastEmit = now
                                    val itemFraction = if (contentLength > 0L) {
                                        bytesReadTotal.toFloat() / contentLength.toFloat()
                                    } else 0.5f
                                    val overallPercent = ((index + itemFraction) / totalCount) * 100f
                                    val elapsedSec = ((now - startTime).coerceAtLeast(1L)) / 1000.0
                                    val speedBps = (bytesReadTotal / elapsedSec).toLong()
                                    onProgress(
                                        DownloadProgressUpdate(
                                            progressPercent = overallPercent.coerceIn(0f, 99f),
                                            downloadedBytes = bytesReadTotal,
                                            totalBytes = contentLength.coerceAtLeast(bytesReadTotal),
                                            speedLabel = formatSpeed(speedBps)
                                        )
                                    )
                                }
                            }
                        }
                    }

                    results += DownloadedFileResult(
                        filePath = vaultFile.absolutePath,
                        thumbnailPath = vaultFile.absolutePath,
                        mimeType = resolveMimeType(ext, MediaType.PHOTO),
                        fileSizeBytes = vaultFile.length(),
                        title = itemTitle,
                        resolutionLabel = "ORIG ${ext.uppercase(Locale.US)}",
                        mediaType = MediaType.PHOTO
                    )
                }
            }

            onProgress(
                DownloadProgressUpdate(
                    progressPercent = 100f,
                    downloadedBytes = results.sumOf { it.fileSizeBytes },
                    totalBytes = results.sumOf { it.fileSizeBytes },
                    speedLabel = "DONE"
                )
            )
            return Result.success(results)
        } catch (e: Exception) {
            return Result.failure(mapFriendlyError(e))
        }
    }

    private fun parseJsonToInspectedMedia(
        sourceUrl: String,
        platform: SocialPlatform,
        root: JSONObject
    ): InspectedMedia {
        // Handle carousel / multi-entry metadata if present
        val entries = root.optJSONArray("entries")
        val target = if (entries != null && entries.length() > 0) {
            entries.optJSONObject(0) ?: root
        } else {
            root
        }

        val title = root.optString("title").ifBlank {
            target.optString("title").ifBlank { "${platform.displayName} Media" }
        }
        val uploader = root.optString("uploader").ifBlank {
            root.optString("channel").ifBlank { platform.displayName }
        }
        val duration = target.optDouble("duration", 0.0).toInt().coerceAtLeast(0)
        val thumbnail = target.optString("thumbnail").ifBlank { root.optString("thumbnail") }.ifBlank { null }
        val formatsArray = target.optJSONArray("formats") ?: JSONArray()

        val parsedFormats = buildList {
            for (i in 0 until formatsArray.length()) {
                val f = formatsArray.optJSONObject(i) ?: continue
                add(
                    ParsedFormat(
                        height = f.optInt("height", 0),
                        filesize = f.optLong("filesize", 0L).takeIf { it > 0L }
                            ?: f.optLong("filesize_approx", 0L),
                        tbrKbps = f.optDouble("tbr", 0.0),
                        vcodec = f.optString("vcodec", "none"),
                        acodec = f.optString("acodec", "none")
                    )
                )
            }
        }

        val bestAudioSize = estimateAudioSize(parsedFormats, duration)
        val options = mutableListOf<QualityOption>()

        val maxHeight = parsedFormats.mapNotNull { it.height.takeIf { h -> h > 0 } }.maxOrNull() ?: 1080
        val bestVideoSize = estimateVideoSize(parsedFormats, maxHeight, duration) + bestAudioSize

        options += QualityOption(
            id = "vid_best",
            label = "BEST MP4",
            subLabel = "${maxHeight}P MAX",
            formatSpec = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best",
            mediaType = MediaType.VIDEO,
            extension = "mp4",
            resolutionLabel = "${maxHeight}p",
            estimatedSizeBytes = bestVideoSize
        )

        listOf(1080, 720, 480, 360).forEach { targetHeight ->
            val available = parsedFormats.isEmpty() || parsedFormats.any { it.height in 1..targetHeight }
            if (available) {
                val estSize = estimateVideoSize(parsedFormats, targetHeight, duration) + bestAudioSize
                options += QualityOption(
                    id = "vid_$targetHeight",
                    label = "${targetHeight}P MP4",
                    subLabel = "VIDEO+AUDIO",
                    formatSpec = "bestvideo[height<=$targetHeight][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=$targetHeight]+bestaudio/best[height<=$targetHeight]/best",
                    mediaType = MediaType.VIDEO,
                    extension = "mp4",
                    resolutionLabel = "${targetHeight}p",
                    estimatedSizeBytes = estSize
                )
            }
        }

        options += QualityOption(
            id = "aud_mp3",
            label = "AUDIO MP3",
            subLabel = "HIGH 320K",
            formatSpec = "bestaudio/best",
            mediaType = MediaType.AUDIO,
            extension = "mp3",
            resolutionLabel = "MP3 HQ",
            estimatedSizeBytes = bestAudioSize
        )

        options += QualityOption(
            id = "aud_m4a",
            label = "AUDIO M4A",
            subLabel = "NATIVE AAC",
            formatSpec = "bestaudio[ext=m4a]/bestaudio/best",
            mediaType = MediaType.AUDIO,
            extension = "m4a",
            resolutionLabel = "M4A HQ",
            estimatedSizeBytes = (bestAudioSize * 0.85).toLong()
        )

        if (!thumbnail.isNullOrBlank()) {
            options += QualityOption(
                id = "photo_cover",
                label = "COVER JPG",
                subLabel = "ORIG STILL",
                formatSpec = "photo_direct",
                mediaType = MediaType.PHOTO,
                extension = "jpg",
                resolutionLabel = "ORIG JPG",
                estimatedSizeBytes = 0L,
                directImageUrls = listOf(thumbnail)
            )
        }

        return InspectedMedia(
            sourceUrl = sourceUrl,
            platform = platform,
            title = title,
            uploader = uploader,
            thumbnailUrl = thumbnail,
            durationSeconds = duration,
            isCarousel = false,
            carouselImageUrls = emptyList(),
            qualityOptions = options
        )
    }

    private fun inspectOpenGraphImages(url: String, platform: SocialPlatform): InspectedMedia? {
        val req = Request.Builder()
            .url(url)
            .header("User-Agent", USER_AGENT)
            .build()

        val html = httpClient.newCall(req).execute().use { resp ->
            if (!resp.isSuccessful) return null
            resp.body?.string()?.take(250_000) ?: return null
        }

        val ogTitle = Regex(
            """<meta[^>]+property=["']og:title["'][^>]+content=["']([^"']+)["']""",
            RegexOption.IGNORE_CASE
        ).find(html)?.groupValues?.getOrNull(1)?.trim()
            ?: "${platform.displayName} Photo Post"

        val imageMatches = Regex(
            """<meta[^>]+property=["']og:image(?::secure_url)?["'][^>]+content=["']([^"']+)["']""",
            RegexOption.IGNORE_CASE
        ).findAll(html)
            .map { it.groupValues[1].replace("&amp;", "&") }
            .filter { it.startsWith("http", ignoreCase = true) }
            .distinct()
            .toList()

        if (imageMatches.isEmpty()) return null

        val isCarousel = imageMatches.size > 1
        val options = mutableListOf<QualityOption>()
        options += QualityOption(
            id = "photo_all",
            label = if (isCarousel) "ALL ${imageMatches.size} PHOTOS" else "ORIGINAL PHOTO",
            subLabel = "JPG / WEBP",
            formatSpec = "photo_direct",
            mediaType = MediaType.PHOTO,
            extension = "jpg",
            resolutionLabel = "ORIGINAL",
            estimatedSizeBytes = 0L,
            directImageUrls = imageMatches
        )

        if (isCarousel) {
            imageMatches.forEachIndexed { idx, imgUrl ->
                options += QualityOption(
                    id = "photo_${idx + 1}",
                    label = "PHOTO #${idx + 1}",
                    subLabel = "SINGLE FRAME",
                    formatSpec = "photo_direct",
                    mediaType = MediaType.PHOTO,
                    extension = "jpg",
                    resolutionLabel = "ORIGINAL",
                    estimatedSizeBytes = 0L,
                    directImageUrls = listOf(imgUrl)
                )
            }
        }

        return InspectedMedia(
            sourceUrl = url,
            platform = platform,
            title = ogTitle,
            uploader = platform.displayName,
            thumbnailUrl = imageMatches.first(),
            durationSeconds = 0,
            isCarousel = isCarousel,
            carouselImageUrls = imageMatches,
            qualityOptions = options
        )
    }

    private fun buildDirectPhotoInspection(url: String, platform: SocialPlatform): InspectedMedia {
        val ext = when {
            url.contains(".png", true) -> "png"
            url.contains(".webp", true) -> "webp"
            else -> "jpg"
        }
        val name = url.substringAfterLast('/').substringBefore('?').ifBlank { "Direct Photo" }
        return InspectedMedia(
            sourceUrl = url,
            platform = platform,
            title = name,
            uploader = platform.displayName,
            thumbnailUrl = url,
            durationSeconds = 0,
            isCarousel = false,
            carouselImageUrls = listOf(url),
            qualityOptions = listOf(
                QualityOption(
                    id = "photo_direct",
                    label = "ORIG ${ext.uppercase(Locale.US)}",
                    subLabel = "FULL RES",
                    formatSpec = "photo_direct",
                    mediaType = MediaType.PHOTO,
                    extension = ext,
                    resolutionLabel = "ORIG ${ext.uppercase(Locale.US)}",
                    estimatedSizeBytes = 0L,
                    directImageUrls = listOf(url)
                )
            )
        )
    }

    private fun isDirectImageUrl(url: String): Boolean {
        val clean = url.substringBefore('?').lowercase(Locale.US)
        return clean.endsWith(".jpg") || clean.endsWith(".jpeg") ||
            clean.endsWith(".png") || clean.endsWith(".webp")
    }

    private fun downloadThumbnailIfAvailable(thumbUrl: String?, taskId: String): String? {
        if (thumbUrl.isNullOrBlank()) return null
        return runCatching {
            val req = Request.Builder().url(thumbUrl).header("User-Agent", USER_AGENT).build()
            httpClient.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) return null
                val outFile = storageManager.buildThumbnailFile(taskId)
                resp.body?.byteStream()?.use { input ->
                    FileOutputStream(outFile).use { output -> input.copyTo(output) }
                }
                outFile.absolutePath
            }
        }.getOrNull()
    }

    private fun estimateVideoSize(formats: List<ParsedFormat>, maxHeight: Int, durationSec: Int): Long {
        val bestMatch = formats
            .filter { it.vcodec != "none" && it.height in 1..maxHeight }
            .maxWithOrNull(compareBy<ParsedFormat> { it.height }.thenBy { it.filesize })
        if (bestMatch != null) {
            if (bestMatch.filesize > 0L) return bestMatch.filesize
            if (bestMatch.tbrKbps > 0.0 && durationSec > 0) {
                return ((bestMatch.tbrKbps * 1000.0 / 8.0) * durationSec).toLong()
            }
        }
        return if (durationSec > 0) {
            val bitrateKbps = when {
                maxHeight >= 1080 -> 3500.0
                maxHeight >= 720 -> 1800.0
                maxHeight >= 480 -> 900.0
                else -> 500.0
            }
            ((bitrateKbps * 1000.0 / 8.0) * durationSec).toLong()
        } else 0L
    }

    private fun estimateAudioSize(formats: List<ParsedFormat>, durationSec: Int): Long {
        val bestAudio = formats
            .filter { it.vcodec == "none" && it.acodec != "none" }
            .maxByOrNull { it.tbrKbps }
        if (bestAudio != null && bestAudio.filesize > 0L) return bestAudio.filesize
        return if (durationSec > 0) {
            ((160.0 * 1000.0 / 8.0) * durationSec).toLong()
        } else 0L
    }

    private fun parseProgressLine(
        line: String,
        progress: Float,
        fallbackTotalBytes: Long
    ): DownloadProgressUpdate {
        val totalRegex = Regex("""of\s+~?([\d.]+)\s*([KMG]i?B)""", RegexOption.IGNORE_CASE)
        val speedRegex = Regex("""at\s+([\d.]+\s*[KMG]i?B/s)""", RegexOption.IGNORE_CASE)

        val totalMatch = totalRegex.find(line)
        val totalBytes = if (totalMatch != null) {
            parseSizeToBytes(totalMatch.groupValues[1], totalMatch.groupValues[2])
        } else {
            fallbackTotalBytes
        }
        val speedLabel = speedRegex.find(line)?.groupValues?.getOrNull(1)?.uppercase(Locale.US) ?: ""
        val downloadedBytes = if (totalBytes > 0L) {
            ((progress / 100f) * totalBytes).toLong().coerceAtMost(totalBytes)
        } else 0L

        return DownloadProgressUpdate(
            progressPercent = progress,
            downloadedBytes = downloadedBytes,
            totalBytes = totalBytes,
            speedLabel = speedLabel
        )
    }

    private fun parseSizeToBytes(valueStr: String, unitStr: String): Long {
        val value = valueStr.toDoubleOrNull() ?: return 0L
        val mult = when (unitStr.uppercase(Locale.US)) {
            "GIB", "GB" -> 1024.0 * 1024.0 * 1024.0
            "MIB", "MB" -> 1024.0 * 1024.0
            "KIB", "KB" -> 1024.0
            else -> 1.0
        }
        return (value * mult).toLong()
    }

    private fun formatSpeed(bytesPerSec: Long): String {
        val mb = bytesPerSec / (1024.0 * 1024.0)
        val kb = bytesPerSec / 1024.0
        return when {
            mb >= 1.0 -> String.format(Locale.US, "%.1f MB/S", mb)
            kb >= 1.0 -> String.format(Locale.US, "%.0f KB/S", kb)
            else -> "$bytesPerSec B/S"
        }
    }

    private fun resolveMimeType(ext: String, mediaType: MediaType): String {
        val detected = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext.lowercase(Locale.US))
        if (!detected.isNullOrBlank()) return detected
        return when (mediaType) {
            MediaType.VIDEO -> "video/mp4"
            MediaType.AUDIO -> if (ext.equals("m4a", true)) "audio/mp4" else "audio/mpeg"
            MediaType.PHOTO -> if (ext.equals("png", true)) "image/png" else "image/jpeg"
        }
    }

    private fun mapFriendlyError(e: Exception): ExtractionError {
        if (e is ExtractionError) return e
        if (e is UnknownHostException) {
            return ExtractionError.NetworkFailure("NO INTERNET CONNECTION. CHECK NETWORK AND RETRY.")
        }
        val msg = e.message.orEmpty().lowercase(Locale.US)
        return when {
            msg.contains("private") || msg.contains("login required") || msg.contains("sign in") ->
                ExtractionError.PrivateOrDeleted("MEDIA IS PRIVATE OR REQUIRES LOGIN.")
            msg.contains("unavailable") || msg.contains("deleted") || msg.contains("removed") || msg.contains("404") ->
                ExtractionError.PrivateOrDeleted("POST WAS DELETED OR IS UNAVAILABLE.")
            msg.contains("unsupported url") ->
                ExtractionError.UnsupportedPlatform("UNSUPPORTED LINK FORMAT FOR THIS PLATFORM.")
            msg.contains("timed out") || msg.contains("unable to resolve") || msg.contains("connection") ->
                ExtractionError.NetworkFailure("NETWORK TIMEOUT. TAP RETRY.")
            else ->
                ExtractionError.EngineFailure(e.message?.take(140)?.uppercase(Locale.US) ?: "EXTRACTION FAILED.")
        }
    }

    private data class ParsedFormat(
        val height: Int,
        val filesize: Long,
        val tbrKbps: Double,
        val vcodec: String,
        val acodec: String
    )

    companion object {
        private const val USER_AGENT =
            "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
    }
}
''')

write("app/src/main/java/com/pixelvault/app/data/repository/VaultRepository.kt", r'''
package com.pixelvault.app.data.repository

import android.net.Uri
import com.pixelvault.app.data.local.DownloadTaskEntity
import com.pixelvault.app.data.local.VaultDao
import com.pixelvault.app.data.local.VaultItemEntity
import com.pixelvault.app.data.local.VaultStorageManager
import com.pixelvault.app.domain.model.DownloadedFileResult
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.withContext

class VaultRepository(
    private val vaultDao: VaultDao,
    private val storageManager: VaultStorageManager
) {
    fun observeVaultItems(): Flow<List<VaultItemEntity>> = vaultDao.observeAll()

    suspend fun saveDownloadedFiles(
        task: DownloadTaskEntity,
        results: List<DownloadedFileResult>
    ) = withContext(Dispatchers.IO) {
        val now = System.currentTimeMillis()
        val entities = results.mapIndexed { index, res ->
            VaultItemEntity(
                title = res.title,
                platform = task.platform,
                originalUrl = task.sourceUrl,
                mediaType = res.mediaType,
                resolution = res.resolutionLabel,
                mimeType = res.mimeType,
                fileSizeBytes = res.fileSizeBytes,
                durationSeconds = task.durationSeconds,
                localPath = res.filePath,
                thumbnailPath = res.thumbnailPath,
                createdAt = now + index,
                isExportedToGallery = false,
                exportedGalleryUri = null
            )
        }
        vaultDao.insertAll(entities)
    }

    suspend fun exportToGallery(item: VaultItemEntity): Result<Uri> = withContext(Dispatchers.IO) {
        val exportResult = storageManager.exportToGallery(item)
        exportResult.onSuccess { uri ->
            vaultDao.markExported(item.id, uri.toString())
        }
        exportResult
    }

    suspend fun moveToGallery(item: VaultItemEntity): Result<Uri> = withContext(Dispatchers.IO) {
        val exportResult = storageManager.exportToGallery(item)
        exportResult.onSuccess {
            storageManager.deleteInternalMedia(item.localPath, item.thumbnailPath)
            vaultDao.deleteById(item.id)
        }
        exportResult
    }

    suspend fun batchExportToGallery(ids: List<Long>): Pair<Int, Int> = withContext(Dispatchers.IO) {
        val items = vaultDao.getByIds(ids)
        var ok = 0
        var fail = 0
        for (item in items) {
            val res = exportToGallery(item)
            if (res.isSuccess) ok++ else fail++
        }
        ok to fail
    }

    suspend fun deleteItem(item: VaultItemEntity) = withContext(Dispatchers.IO) {
        storageManager.deleteInternalMedia(item.localPath, item.thumbnailPath)
        vaultDao.deleteById(item.id)
    }

    suspend fun deleteItems(ids: List<Long>) = withContext(Dispatchers.IO) {
        val items = vaultDao.getByIds(ids)
        items.forEach { storageManager.deleteInternalMedia(it.localPath, it.thumbnailPath) }
        vaultDao.deleteByIds(ids)
    }

    fun getShareableUri(item: VaultItemEntity): Uri? = storageManager.getShareableUri(item.localPath)
}
''')

write("app/src/main/java/com/pixelvault/app/data/repository/DownloadRepository.kt", r'''
package com.pixelvault.app.data.repository

import androidx.work.Constraints
import androidx.work.Data
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import com.pixelvault.app.data.extractor.MediaExtractorRepository
import com.pixelvault.app.data.local.DownloadTaskDao
import com.pixelvault.app.data.local.DownloadTaskEntity
import com.pixelvault.app.data.local.VaultStorageManager
import com.pixelvault.app.domain.model.DownloadStatus
import com.pixelvault.app.domain.model.InspectedMedia
import com.pixelvault.app.domain.model.QualityOption
import com.pixelvault.app.worker.MediaDownloadWorker
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.withContext
import java.util.UUID

class DownloadRepository(
    private val taskDao: DownloadTaskDao,
    private val workManager: WorkManager,
    private val extractor: MediaExtractorRepository,
    private val storageManager: VaultStorageManager
) {
    fun observeTasks(): Flow<List<DownloadTaskEntity>> = taskDao.observeAll()

    fun observeActiveCount(): Flow<Int> = taskDao.observeActiveCount()

    suspend fun enqueueDownload(
        media: InspectedMedia,
        option: QualityOption
    ): String = withContext(Dispatchers.IO) {
        val taskId = UUID.randomUUID().toString().replace("-", "").take(12)
        val tempBase = storageManager.createTempBasePath(taskId)
        val task = DownloadTaskEntity(
            taskId = taskId,
            title = media.title,
            sourceUrl = media.sourceUrl,
            platform = media.platform,
            mediaType = option.mediaType,
            formatSpec = option.formatSpec,
            extension = option.extension,
            resolutionLabel = option.resolutionLabel,
            thumbnailUrl = media.thumbnailUrl,
            durationSeconds = media.durationSeconds,
            directImageUrlsCsv = option.directImageUrls.joinToString("|"),
            status = DownloadStatus.QUEUED,
            totalBytes = option.estimatedSizeBytes,
            tempOutputBasePath = tempBase
        )
        taskDao.upsert(task)
        scheduleWorker(taskId)
        taskId
    }

    suspend fun pauseDownload(taskId: String) = withContext(Dispatchers.IO) {
        val task = taskDao.getById(taskId) ?: return@withContext
        taskDao.updateError(taskId, DownloadStatus.PAUSED, null)
        extractor.abortProcess(taskId)
        task.workRequestId?.let { id ->
            runCatching { workManager.cancelWorkById(UUID.fromString(id)) }
        }
        workManager.cancelUniqueWork(uniqueWorkName(taskId))
    }

    suspend fun resumeOrRetryDownload(taskId: String) = withContext(Dispatchers.IO) {
        val task = taskDao.getById(taskId) ?: return@withContext
        if (task.status == DownloadStatus.DOWNLOADING) return@withContext
        scheduleWorker(taskId)
    }

    suspend fun cancelDownload(taskId: String) = withContext(Dispatchers.IO) {
        val task = taskDao.getById(taskId) ?: return@withContext
        taskDao.updateError(taskId, DownloadStatus.CANCELED, null)
        extractor.abortProcess(taskId)
        task.workRequestId?.let { id ->
            runCatching { workManager.cancelWorkById(UUID.fromString(id)) }
        }
        workManager.cancelUniqueWork(uniqueWorkName(taskId))
        storageManager.cleanupTempFiles(task.tempOutputBasePath)
    }

    suspend fun removeTask(taskId: String) = withContext(Dispatchers.IO) {
        cancelDownload(taskId)
        taskDao.deleteById(taskId)
    }

    suspend fun clearFinished() = withContext(Dispatchers.IO) {
        taskDao.clearFinished()
    }

    private suspend fun scheduleWorker(taskId: String) {
        val constraints = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build()

        val input = Data.Builder()
            .putString(MediaDownloadWorker.KEY_TASK_ID, taskId)
            .build()

        val request = OneTimeWorkRequestBuilder<MediaDownloadWorker>()
            .setConstraints(constraints)
            .setInputData(input)
            .addTag("download_$taskId")
            .build()

        taskDao.updateWorkAndStatus(taskId, request.id.toString(), DownloadStatus.QUEUED)
        workManager.enqueueUniqueWork(
            uniqueWorkName(taskId),
            ExistingWorkPolicy.REPLACE,
            request
        )
    }

    private fun uniqueWorkName(taskId: String): String = "pixelvault_dl_$taskId"
}
''')

write("app/src/main/java/com/pixelvault/app/worker/NotificationHelper.kt", r'''
package com.pixelvault.app.worker

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.work.ForegroundInfo
import com.pixelvault.app.MainActivity

class NotificationHelper(private val context: Context) {

    private val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

    init {
        createChannels()
    }

    private fun createChannels() {
        val downloadChannel = NotificationChannel(
            CHANNEL_DOWNLOADS,
            "PixelVault Downloads",
            NotificationManager.IMPORTANCE_LOW
        ).apply {
            description = "Live background download progress"
            setShowBadge(false)
        }

        val completeChannel = NotificationChannel(
            CHANNEL_COMPLETED,
            "Vault Saved Alerts",
            NotificationManager.IMPORTANCE_DEFAULT
        ).apply {
            description = "Notifications when media is saved into the private vault"
        }

        manager.createNotificationChannel(downloadChannel)
        manager.createNotificationChannel(completeChannel)
    }

    fun createForegroundInfo(
        taskId: String,
        title: String,
        progress: Int,
        speedLabel: String
    ): ForegroundInfo {
        val notificationId = taskId.hashCode() and 0x7FFFFFFF
        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP
        }
        val pendingIntent = PendingIntent.getActivity(
            context,
            notificationId,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val contentText = buildString {
            append("${progress.coerceIn(0, 100)}%")
            if (speedLabel.isNotBlank()) append("  |  $speedLabel")
        }

        val notification = NotificationCompat.Builder(context, CHANNEL_DOWNLOADS)
            .setSmallIcon(android.R.drawable.stat_sys_download)
            .setContentTitle("GRABBING: ${title.take(36)}")
            .setContentText(contentText)
            .setProgress(100, progress.coerceIn(0, 100), progress <= 0)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setContentIntent(pendingIntent)
            .build()

        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            ForegroundInfo(
                notificationId,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
            )
        } else {
            ForegroundInfo(notificationId, notification)
        }
    }

    fun notifyCompleted(taskId: String, title: String, count: Int) {
        val notificationId = (taskId.hashCode() xor 0x5A5A) and 0x7FFFFFFF
        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP
        }
        val pendingIntent = PendingIntent.getActivity(
            context,
            notificationId,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val subtitle = if (count > 1) {
            "$count FILES LOCKED IN PRIVATE VAULT"
        } else {
            "LOCKED IN PRIVATE VAULT (HIDDEN FROM GALLERY)"
        }

        val notification = NotificationCompat.Builder(context, CHANNEL_COMPLETED)
            .setSmallIcon(android.R.drawable.stat_sys_download_done)
            .setContentTitle(title.take(44))
            .setContentText(subtitle)
            .setAutoCancel(true)
            .setContentIntent(pendingIntent)
            .build()

        runCatching { manager.notify(notificationId, notification) }
    }

    companion object {
        const val CHANNEL_DOWNLOADS = "pixelvault_downloads"
        const val CHANNEL_COMPLETED = "pixelvault_completed"
    }
}
''')

write("app/src/main/java/com/pixelvault/app/worker/MediaDownloadWorker.kt", r'''
package com.pixelvault.app.worker

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.ListenableWorker
import androidx.work.WorkerParameters
import com.pixelvault.app.data.extractor.MediaExtractorRepository
import com.pixelvault.app.data.local.DownloadTaskDao
import com.pixelvault.app.data.repository.VaultRepository
import com.pixelvault.app.domain.model.DownloadStatus
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class MediaDownloadWorker(
    appContext: Context,
    params: WorkerParameters,
    private val taskDao: DownloadTaskDao,
    private val vaultRepository: VaultRepository,
    private val extractor: MediaExtractorRepository,
    private val notificationHelper: NotificationHelper
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): ListenableWorker.Result = withContext(Dispatchers.IO) {
        val taskId = inputData.getString(KEY_TASK_ID) ?: return@withContext ListenableWorker.Result.failure()
        val task = taskDao.getById(taskId) ?: return@withContext ListenableWorker.Result.failure()

        if (task.status == DownloadStatus.CANCELED || task.status == DownloadStatus.PAUSED) {
            return@withContext ListenableWorker.Result.success()
        }

        runCatching {
            setForeground(notificationHelper.createForegroundInfo(taskId, task.title, 0, "INIT"))
        }

        taskDao.updateProgress(
            taskId = taskId,
            status = DownloadStatus.DOWNLOADING,
            progress = task.progressPercent,
            downloadedBytes = task.downloadedBytes,
            totalBytes = task.totalBytes,
            speedLabel = "CONNECTING"
        )

        var lastNotifyMs = 0L
        val downloadResult = extractor.downloadTask(task) { update ->
            val current = taskDao.getById(taskId)
            if (current?.status == DownloadStatus.PAUSED || current?.status == DownloadStatus.CANCELED) {
                return@downloadTask
            }
            taskDao.updateProgress(
                taskId = taskId,
                status = DownloadStatus.DOWNLOADING,
                progress = update.progressPercent,
                downloadedBytes = update.downloadedBytes,
                totalBytes = update.totalBytes.coerceAtLeast(task.totalBytes),
                speedLabel = update.speedLabel
            )
            val now = System.currentTimeMillis()
            if (now - lastNotifyMs >= 900L) {
                lastNotifyMs = now
                runCatching {
                    setForeground(
                        notificationHelper.createForegroundInfo(
                            taskId = taskId,
                            title = task.title,
                            progress = update.progressPercent.toInt(),
                            speedLabel = update.speedLabel
                        )
                    )
                }
            }
        }

        val postState = taskDao.getById(taskId)?.status
        if (postState == DownloadStatus.PAUSED || postState == DownloadStatus.CANCELED) {
            return@withContext ListenableWorker.Result.success()
        }

        downloadResult.fold(
            onSuccess = { files ->
                vaultRepository.saveDownloadedFiles(task, files)
                val finalBytes = files.sumOf { it.fileSizeBytes }
                taskDao.updateProgress(
                    taskId = taskId,
                    status = DownloadStatus.COMPLETED,
                    progress = 100f,
                    downloadedBytes = finalBytes,
                    totalBytes = finalBytes,
                    speedLabel = "VAULTED"
                )
                notificationHelper.notifyCompleted(taskId, task.title, files.size)
                ListenableWorker.Result.success()
            },
            onFailure = { error ->
                taskDao.updateError(
                    taskId = taskId,
                    status = DownloadStatus.FAILED,
                    error = error.message ?: "DOWNLOAD FAILED"
                )
                ListenableWorker.Result.failure()
            }
        )
    }

    companion object {
        const val KEY_TASK_ID = "task_id"
    }
}
''')

write("app/src/main/java/com/pixelvault/app/worker/PixelVaultWorkerFactory.kt", r'''
package com.pixelvault.app.worker

import android.content.Context
import androidx.work.ListenableWorker
import androidx.work.WorkerFactory
import androidx.work.WorkerParameters
import com.pixelvault.app.data.extractor.MediaExtractorRepository
import com.pixelvault.app.data.local.DownloadTaskDao
import com.pixelvault.app.data.repository.VaultRepository

class PixelVaultWorkerFactory(
    private val taskDao: DownloadTaskDao,
    private val vaultRepository: VaultRepository,
    private val extractor: MediaExtractorRepository,
    private val notificationHelper: NotificationHelper
) : WorkerFactory() {

    override fun createWorker(
        appContext: Context,
        workerClassName: String,
        workerParameters: WorkerParameters
    ): ListenableWorker? {
        return when (workerClassName) {
            MediaDownloadWorker::class.java.name -> MediaDownloadWorker(
                appContext = appContext,
                params = workerParameters,
                taskDao = taskDao,
                vaultRepository = vaultRepository,
                extractor = extractor,
                notificationHelper = notificationHelper
            )
            else -> null
        }
    }
}
''')

print("part2 complete")
