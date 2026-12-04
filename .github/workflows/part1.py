import os

def write(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.lstrip("\n"))

write("gradle.properties", r'''
org.gradle.jvmargs=-Xmx4096m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
''')

write("settings.gradle.kts", r'''
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "PixelVault"
include(":app")
''')

write("gradle/libs.versions.toml", r'''
[versions]
agp = "8.7.3"
kotlin = "2.1.20"
ksp = "2.1.20-2.0.1"
coreKtx = "1.15.0"
lifecycle = "2.8.7"
activityCompose = "1.10.1"
composeBom = "2025.05.00"
room = "2.7.2"
work = "2.10.0"
media3 = "1.6.1"
coil = "3.1.0"
okhttp = "4.12.0"
coroutines = "1.10.1"
youtubedlAndroid = "0.17.4"

[libraries]
androidx-core-ktx = { group = "androidx.core", name = "core-ktx", version.ref = "coreKtx" }
androidx-lifecycle-runtime-ktx = { group = "androidx.lifecycle", name = "lifecycle-runtime-ktx", version.ref = "lifecycle" }
androidx-lifecycle-runtime-compose = { group = "androidx.lifecycle", name = "lifecycle-runtime-compose", version.ref = "lifecycle" }
androidx-lifecycle-viewmodel-compose = { group = "androidx.lifecycle", name = "lifecycle-viewmodel-compose", version.ref = "lifecycle" }
androidx-activity-compose = { group = "androidx.activity", name = "activity-compose", version.ref = "activityCompose" }

androidx-compose-bom = { group = "androidx.compose", name = "compose-bom", version.ref = "composeBom" }
androidx-compose-ui = { group = "androidx.compose.ui", name = "ui" }
androidx-compose-ui-graphics = { group = "androidx.compose.ui", name = "ui-graphics" }
androidx-compose-foundation = { group = "androidx.compose.foundation", name = "foundation" }
androidx-compose-material3 = { group = "androidx.compose.material3", name = "material3" }

androidx-room-runtime = { group = "androidx.room", name = "room-runtime", version.ref = "room" }
androidx-room-ktx = { group = "androidx.room", name = "room-ktx", version.ref = "room" }
androidx-room-compiler = { group = "androidx.room", name = "room-compiler", version.ref = "room" }

androidx-work-runtime-ktx = { group = "androidx.work", name = "work-runtime-ktx", version.ref = "work" }

androidx-media3-exoplayer = { group = "androidx.media3", name = "media3-exoplayer", version.ref = "media3" }
androidx-media3-ui = { group = "androidx.media3", name = "media3-ui", version.ref = "media3" }
androidx-media3-common = { group = "androidx.media3", name = "media3-common", version.ref = "media3" }

coil-compose = { group = "io.coil-kt.coil3", name = "coil-compose", version.ref = "coil" }
coil-network-okhttp = { group = "io.coil-kt.coil3", name = "coil-network-okhttp", version.ref = "coil" }
okhttp = { group = "com.squareup.okhttp3", name = "okhttp", version.ref = "okhttp" }
kotlinx-coroutines-android = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-android", version.ref = "coroutines" }

youtubedl-library = { group = "io.github.junkfood02.youtubedl-android", name = "library", version.ref = "youtubedlAndroid" }
youtubedl-ffmpeg = { group = "io.github.junkfood02.youtubedl-android", name = "ffmpeg", version.ref = "youtubedlAndroid" }

[plugins]
android-application = { id = "com.android.application", version.ref = "agp" }
kotlin-android = { id = "org.jetbrains.kotlin.android", version.ref = "kotlin" }
kotlin-compose = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
''')

write("build.gradle.kts", r'''
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.android) apply false
    alias(libs.plugins.kotlin.compose) apply false
    alias(libs.plugins.ksp) apply false
}
''')

write("app/build.gradle.kts", r'''
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.ksp)
}

android {
    namespace = "com.pixelvault.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.pixelvault.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0"

        ndk {
            abiFilters += listOf("arm64-v8a", "armeabi-v7a")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
    }

    packaging {
        jniLibs {
            useLegacyPackaging = true
        }
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.activity.compose)

    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.graphics)
    implementation(libs.androidx.compose.foundation)
    implementation(libs.androidx.compose.material3)

    implementation(libs.androidx.room.runtime)
    implementation(libs.androidx.room.ktx)
    ksp(libs.androidx.room.compiler)

    implementation(libs.androidx.work.runtime.ktx)

    implementation(libs.androidx.media3.exoplayer)
    implementation(libs.androidx.media3.ui)
    implementation(libs.androidx.media3.common)

    implementation(libs.coil.compose)
    implementation(libs.coil.network.okhttp)
    implementation(libs.okhttp)
    implementation(libs.kotlinx.coroutines.android)

    implementation(libs.youtubedl.library)
    implementation(libs.youtubedl.ffmpeg)
}
''')

write("app/src/main/AndroidManifest.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission
        android:name="android.permission.WRITE_EXTERNAL_STORAGE"
        android:maxSdkVersion="28" />

    <application
        android:name=".PixelVaultApp"
        android:allowBackup="false"
        android:extractNativeLibs="true"
        android:icon="@drawable/ic_launcher"
        android:label="@string/app_name"
        android:supportsRtl="false"
        android:theme="@style/Theme.PixelVault"
        android:usesCleartextTraffic="false">

        <activity
            android:name=".MainActivity"
            android:configChanges="orientation|screenSize|screenLayout|smallestScreenSize"
            android:exported="true"
            android:launchMode="singleTop"
            android:windowSoftInputMode="adjustResize">

            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>

            <intent-filter android:label="Save to PixelVault">
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="text/plain" />
            </intent-filter>
        </activity>

        <provider
            android:name="androidx.startup.InitializationProvider"
            android:authorities="${applicationId}.androidx-startup"
            android:exported="false"
            tools:node="merge">
            <meta-data
                android:name="androidx.work.WorkManagerInitializer"
                android:value="androidx.startup"
                tools:node="remove" />
        </provider>

        <service
            android:name="androidx.work.impl.foreground.SystemForegroundService"
            android:foregroundServiceType="dataSync"
            tools:node="merge" />

        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="${applicationId}.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data
                android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/file_paths" />
        </provider>
    </application>
</manifest>
''')

write("app/src/main/res/drawable/ic_launcher.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="48dp"
    android:height="48dp"
    android:viewportWidth="16"
    android:viewportHeight="16">
    <path android:fillColor="#0B0C12" android:pathData="M0,0h16v16h-16z" />
    <path android:fillColor="#39FFCC" android:pathData="M1,1h14v1h-14z M1,14h14v1h-14z M1,2h1v12h-1z M14,2h1v12h-1z" />
    <path android:fillColor="#151823" android:pathData="M2,2h12v12h-12z" />
    <path android:fillColor="#39FFCC" android:pathData="M5,4h6v1h-6z M4,5h1v2h-1z M11,5h1v2h-1z M3,7h10v6h-10z" />
    <path android:fillColor="#0B0C12" android:pathData="M4,8h8v4h-8z" />
    <path android:fillColor="#FFB84D" android:pathData="M7,8h2v2h-2z M6,10h4v1h-4z M7,11h2v1h-2z" />
</vector>
''')

write("app/src/main/res/xml/file_paths.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<paths>
    <files-path name="vault_media" path="vault/" />
</paths>
''')

write("app/src/main/res/values/strings.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">PIXELVAULT</string>
</resources>
''')

write("app/src/main/res/values/themes.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.PixelVault" parent="android:Theme.Material.NoActionBar">
        <item name="android:windowBackground">#0B0C12</item>
        <item name="android:statusBarColor">#0B0C12</item>
        <item name="android:navigationBarColor">#0B0C12</item>
    </style>
</resources>
''')

write("app/src/main/java/com/pixelvault/app/domain/model/SocialPlatform.kt", r'''
package com.pixelvault.app.domain.model

import androidx.compose.runtime.Immutable

@Immutable
enum class SocialPlatform(
    val shortCode: String,
    val displayName: String,
    val accentHex: Long,
    val sampleHint: String
) {
    YOUTUBE("YT", "YouTube", 0xFFFF4D6D, "youtube.com / youtu.be"),
    TIKTOK("TT", "TikTok", 0xFF39FFCC, "tiktok.com / vm.tiktok.com"),
    INSTAGRAM("IG", "Instagram", 0xFFFF79C6, "instagram.com/reel/..."),
    FACEBOOK("FB", "Facebook", 0xFF5C9DFF, "facebook.com / fb.watch"),
    SNAPCHAT("SNAP", "Snapchat", 0xFFFFE66D, "snapchat.com/spotlight/..."),
    X_TWITTER("X", "X / Twitter", 0xFFF0F4FF, "x.com / twitter.com"),
    REDDIT("RDDT", "Reddit", 0xFFFF8C42, "reddit.com / redd.it"),
    PINTEREST("PIN", "Pinterest", 0xFFFF5964, "pinterest.com / pin.it"),
    UNKNOWN("WEB", "Direct Link", 0xFF8B93B2, "Paste supported link")
}
''')

write("app/src/main/java/com/pixelvault/app/domain/model/MediaModels.kt", r'''
package com.pixelvault.app.domain.model

import androidx.compose.runtime.Immutable
import java.util.Locale

enum class MediaType {
    VIDEO, AUDIO, PHOTO
}

enum class DownloadStatus {
    QUEUED,
    DOWNLOADING,
    PAUSED,
    COMPLETED,
    FAILED,
    CANCELED
}

@Immutable
data class QualityOption(
    val id: String,
    val label: String,
    val subLabel: String,
    val formatSpec: String,
    val mediaType: MediaType,
    val extension: String,
    val resolutionLabel: String,
    val estimatedSizeBytes: Long,
    val directImageUrls: List<String> = emptyList()
)

@Immutable
data class InspectedMedia(
    val sourceUrl: String,
    val platform: SocialPlatform,
    val title: String,
    val uploader: String,
    val thumbnailUrl: String?,
    val durationSeconds: Int,
    val isCarousel: Boolean,
    val carouselImageUrls: List<String>,
    val qualityOptions: List<QualityOption>
)

@Immutable
data class DownloadProgressUpdate(
    val progressPercent: Float,
    val downloadedBytes: Long,
    val totalBytes: Long,
    val speedLabel: String
)

@Immutable
data class DownloadedFileResult(
    val filePath: String,
    val thumbnailPath: String?,
    val mimeType: String,
    val fileSizeBytes: Long,
    val title: String,
    val resolutionLabel: String,
    val mediaType: MediaType
)

sealed class ExtractionError(message: String) : Exception(message) {
    class InvalidUrl(msg: String) : ExtractionError(msg)
    class PrivateOrDeleted(msg: String) : ExtractionError(msg)
    class UnsupportedPlatform(msg: String) : ExtractionError(msg)
    class NetworkFailure(msg: String) : ExtractionError(msg)
    class EngineFailure(msg: String) : ExtractionError(msg)
}

object FormatUtils {
    fun formatBytes(bytes: Long): String {
        if (bytes <= 0L) return "--"
        val kb = bytes / 1024.0
        val mb = kb / 1024.0
        val gb = mb / 1024.0
        return when {
            gb >= 1.0 -> String.format(Locale.US, "%.2f GB", gb)
            mb >= 1.0 -> String.format(Locale.US, "%.1f MB", mb)
            kb >= 1.0 -> String.format(Locale.US, "%.0f KB", kb)
            else -> "$bytes B"
        }
    }

    fun formatDuration(seconds: Int): String {
        if (seconds <= 0) return "--:--"
        val h = seconds / 3600
        val m = (seconds % 3600) / 60
        val s = seconds % 60
        return if (h > 0) {
            String.format(Locale.US, "%d:%02d:%02d", h, m, s)
        } else {
            String.format(Locale.US, "%02d:%02d", m, s)
        }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/data/local/VaultItemEntity.kt", r'''
package com.pixelvault.app.data.local

import androidx.compose.runtime.Immutable
import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey
import com.pixelvault.app.domain.model.MediaType
import com.pixelvault.app.domain.model.SocialPlatform

@Immutable
@Entity(
    tableName = "vault_items",
    indices = [Index(value = ["createdAt"]), Index(value = ["mediaType"])]
)
data class VaultItemEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0L,
    val title: String,
    val platform: SocialPlatform,
    val originalUrl: String,
    val mediaType: MediaType,
    val resolution: String,
    val mimeType: String,
    val fileSizeBytes: Long,
    val durationSeconds: Int,
    val localPath: String,
    val thumbnailPath: String?,
    val createdAt: Long,
    val isExportedToGallery: Boolean = false,
    val exportedGalleryUri: String? = null
)
''')

write("app/src/main/java/com/pixelvault/app/data/local/DownloadTaskEntity.kt", r'''
package com.pixelvault.app.data.local

import androidx.compose.runtime.Immutable
import androidx.room.Entity
import androidx.room.PrimaryKey
import com.pixelvault.app.domain.model.DownloadStatus
import com.pixelvault.app.domain.model.MediaType
import com.pixelvault.app.domain.model.SocialPlatform

@Immutable
@Entity(tableName = "download_tasks")
data class DownloadTaskEntity(
    @PrimaryKey val taskId: String,
    val workRequestId: String? = null,
    val title: String,
    val sourceUrl: String,
    val platform: SocialPlatform,
    val mediaType: MediaType,
    val formatSpec: String,
    val extension: String,
    val resolutionLabel: String,
    val thumbnailUrl: String?,
    val durationSeconds: Int,
    val directImageUrlsCsv: String = "",
    val status: DownloadStatus = DownloadStatus.QUEUED,
    val progressPercent: Float = 0f,
    val downloadedBytes: Long = 0L,
    val totalBytes: Long = 0L,
    val speedLabel: String = "",
    val errorMessage: String? = null,
    val tempOutputBasePath: String,
    val createdAt: Long = System.currentTimeMillis()
)
''')

write("app/src/main/java/com/pixelvault/app/data/local/VaultDao.kt", r'''
package com.pixelvault.app.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import kotlinx.coroutines.flow.Flow

@Dao
interface VaultDao {
    @Query("SELECT * FROM vault_items ORDER BY createdAt DESC")
    fun observeAll(): Flow<List<VaultItemEntity>>

    @Query("SELECT * FROM vault_items WHERE id = :id LIMIT 1")
    suspend fun getById(id: Long): VaultItemEntity?

    @Query("SELECT * FROM vault_items WHERE id IN (:ids)")
    suspend fun getByIds(ids: List<Long>): List<VaultItemEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(item: VaultItemEntity): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAll(items: List<VaultItemEntity>)

    @Query("UPDATE vault_items SET isExportedToGallery = 1, exportedGalleryUri = :galleryUri WHERE id = :id")
    suspend fun markExported(id: Long, galleryUri: String)

    @Query("DELETE FROM vault_items WHERE id = :id")
    suspend fun deleteById(id: Long)

    @Query("DELETE FROM vault_items WHERE id IN (:ids)")
    suspend fun deleteByIds(ids: List<Long>)
}
''')

write("app/src/main/java/com/pixelvault/app/data/local/DownloadTaskDao.kt", r'''
package com.pixelvault.app.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.pixelvault.app.domain.model.DownloadStatus
import kotlinx.coroutines.flow.Flow

@Dao
interface DownloadTaskDao {
    @Query("SELECT * FROM download_tasks ORDER BY createdAt DESC")
    fun observeAll(): Flow<List<DownloadTaskEntity>>

    @Query("SELECT COUNT(*) FROM download_tasks WHERE status IN ('QUEUED', 'DOWNLOADING', 'PAUSED')")
    fun observeActiveCount(): Flow<Int>

    @Query("SELECT * FROM download_tasks WHERE taskId = :taskId LIMIT 1")
    suspend fun getById(taskId: String): DownloadTaskEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(task: DownloadTaskEntity)

    @Query("UPDATE download_tasks SET workRequestId = :workId, status = :status, errorMessage = NULL WHERE taskId = :taskId")
    suspend fun updateWorkAndStatus(taskId: String, workId: String?, status: DownloadStatus)

    @Query(
        """
        UPDATE download_tasks
        SET status = :status,
            progressPercent = :progress,
            downloadedBytes = :downloadedBytes,
            totalBytes = :totalBytes,
            speedLabel = :speedLabel
        WHERE taskId = :taskId
        """
    )
    suspend fun updateProgress(
        taskId: String,
        status: DownloadStatus,
        progress: Float,
        downloadedBytes: Long,
        totalBytes: Long,
        speedLabel: String
    )

    @Query("UPDATE download_tasks SET status = :status, errorMessage = :error, speedLabel = '' WHERE taskId = :taskId")
    suspend fun updateError(taskId: String, status: DownloadStatus, error: String?)

    @Query("DELETE FROM download_tasks WHERE taskId = :taskId")
    suspend fun deleteById(taskId: String)

    @Query("DELETE FROM download_tasks WHERE status IN ('COMPLETED', 'CANCELED')")
    suspend fun clearFinished()
}
''')

write("app/src/main/java/com/pixelvault/app/data/local/PixelVaultDatabase.kt", r'''
package com.pixelvault.app.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.TypeConverter
import androidx.room.TypeConverters
import com.pixelvault.app.domain.model.DownloadStatus
import com.pixelvault.app.domain.model.MediaType
import com.pixelvault.app.domain.model.SocialPlatform

class PixelVaultConverters {
    @TypeConverter
    fun fromPlatform(value: SocialPlatform): String = value.name

    @TypeConverter
    fun toPlatform(value: String): SocialPlatform =
        SocialPlatform.entries.firstOrNull { it.name == value } ?: SocialPlatform.UNKNOWN

    @TypeConverter
    fun fromMediaType(value: MediaType): String = value.name

    @TypeConverter
    fun toMediaType(value: String): MediaType =
        MediaType.entries.firstOrNull { it.name == value } ?: MediaType.VIDEO

    @TypeConverter
    fun fromDownloadStatus(value: DownloadStatus): String = value.name

    @TypeConverter
    fun toDownloadStatus(value: String): DownloadStatus =
        DownloadStatus.entries.firstOrNull { it.name == value } ?: DownloadStatus.QUEUED
}

@Database(
    entities = [VaultItemEntity::class, DownloadTaskEntity::class],
    version = 1,
    exportSchema = false
)
@TypeConverters(PixelVaultConverters::class)
abstract class PixelVaultDatabase : RoomDatabase() {
    abstract fun vaultDao(): VaultDao
    abstract fun downloadTaskDao(): DownloadTaskDao

    companion object {
        fun build(context: Context): PixelVaultDatabase {
            return Room.databaseBuilder(
                context.applicationContext,
                PixelVaultDatabase::class.java,
                "pixelvault.db"
            ).build()
        }
    }
}
''')

write("app/src/main/java/com/pixelvault/app/data/local/VaultStorageManager.kt", r'''
package com.pixelvault.app.data.local

import android.content.ContentValues
import android.content.Context
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import androidx.core.content.FileProvider
import com.pixelvault.app.domain.model.MediaType
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream

class VaultStorageManager(private val context: Context) {

    val vaultDir: File
        get() = File(context.filesDir, "vault").apply {
            if (!exists()) mkdirs()
            val noMedia = File(this, ".nomedia")
            if (!noMedia.exists()) runCatching { noMedia.createNewFile() }
        }

    val thumbsDir: File
        get() = File(vaultDir, ".thumbs").apply {
            if (!exists()) mkdirs()
        }

    val tempDir: File
        get() = File(vaultDir, ".tmp").apply {
            if (!exists()) mkdirs()
        }

    fun createTempBasePath(taskId: String): String {
        return File(tempDir, "dl_$taskId").absolutePath
    }

    fun buildVaultFile(fileName: String): File {
        val safeName = fileName.replace(Regex("[^a-zA-Z0-9._-]"), "_").take(80)
        return File(vaultDir, "${System.currentTimeMillis()}_$safeName")
    }

    fun buildThumbnailFile(baseId: String): File {
        return File(thumbsDir, "thumb_$baseId.jpg")
    }

    fun cleanupTempFiles(tempBasePath: String) {
        val parent = File(tempBasePath).parentFile ?: return
        val prefix = File(tempBasePath).name
        parent.listFiles()?.forEach { file ->
            if (file.name.startsWith(prefix)) {
                runCatching { file.delete() }
            }
        }
    }

    fun deleteInternalMedia(localPath: String, thumbnailPath: String?) {
        runCatching { File(localPath).takeIf { it.exists() }?.delete() }
        if (!thumbnailPath.isNullOrBlank()) {
            runCatching { File(thumbnailPath).takeIf { it.exists() }?.delete() }
        }
    }

    fun getShareableUri(localPath: String): Uri? {
        val file = File(localPath)
        if (!file.exists()) return null
        return FileProvider.getUriForFile(
            context,
            "${context.packageName}.fileprovider",
            file
        )
    }

    suspend fun exportToGallery(item: VaultItemEntity): Result<Uri> = withContext(Dispatchers.IO) {
        runCatching {
            val sourceFile = File(item.localPath)
            require(sourceFile.exists()) { "Vault file no longer exists on device." }

            val extension = sourceFile.extension.ifBlank {
                when (item.mediaType) {
                    MediaType.VIDEO -> "mp4"
                    MediaType.AUDIO -> "mp3"
                    MediaType.PHOTO -> "jpg"
                }
            }
            val cleanTitle = item.title
                .replace(Regex("[^a-zA-Z0-9 _-]"), "")
                .trim()
                .ifBlank { "PixelVault_${item.id}" }
                .take(64)
            val displayName = "${cleanTitle}_${item.id}.$extension"

            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                exportViaScopedMediaStore(sourceFile, displayName, item.mediaType, item.mimeType)
            } else {
                exportLegacyPreQ(sourceFile, displayName, item.mediaType, item.mimeType)
            }
        }
    }

    private fun exportViaScopedMediaStore(
        sourceFile: File,
        displayName: String,
        mediaType: MediaType,
        mimeType: String
    ): Uri {
        val (collection, relativePath) = when (mediaType) {
            MediaType.VIDEO -> MediaStore.Video.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY) to
                "${Environment.DIRECTORY_MOVIES}/PixelVault"
            MediaType.PHOTO -> MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY) to
                "${Environment.DIRECTORY_PICTURES}/PixelVault"
            MediaType.AUDIO -> MediaStore.Audio.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY) to
                "${Environment.DIRECTORY_MUSIC}/PixelVault"
        }

        val values = ContentValues().apply {
            put(MediaStore.MediaColumns.DISPLAY_NAME, displayName)
            put(MediaStore.MediaColumns.MIME_TYPE, mimeType)
            put(MediaStore.MediaColumns.RELATIVE_PATH, relativePath)
            put(MediaStore.MediaColumns.IS_PENDING, 1)
        }

        val resolver = context.contentResolver
        val targetUri = resolver.insert(collection, values)
            ?: throw IllegalStateException("MediaStore failed to allocate output URI.")

        try {
            resolver.openOutputStream(targetUri)?.use { outStream ->
                FileInputStream(sourceFile).use { inStream ->
                    inStream.copyTo(outStream, bufferSize = 64 * 1024)
                }
            } ?: throw IllegalStateException("Unable to open MediaStore output stream.")

            val publishValues = ContentValues().apply {
                put(MediaStore.MediaColumns.IS_PENDING, 0)
            }
            resolver.update(targetUri, publishValues, null, null)
            return targetUri
        } catch (e: Exception) {
            resolver.delete(targetUri, null, null)
            throw e
        }
    }

    @Suppress("DEPRECATION")
    private fun exportLegacyPreQ(
        sourceFile: File,
        displayName: String,
        mediaType: MediaType,
        mimeType: String
    ): Uri {
        val baseDir = when (mediaType) {
            MediaType.VIDEO -> Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MOVIES)
            MediaType.PHOTO -> Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_PICTURES)
            MediaType.AUDIO -> Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MUSIC)
        }
        val targetDir = File(baseDir, "PixelVault").apply { if (!exists()) mkdirs() }
        val outFile = File(targetDir, displayName)
        FileInputStream(sourceFile).use { input ->
            FileOutputStream(outFile).use { output ->
                input.copyTo(output, bufferSize = 64 * 1024)
            }
        }
        val values = ContentValues().apply {
            put(MediaStore.MediaColumns.DATA, outFile.absolutePath)
            put(MediaStore.MediaColumns.DISPLAY_NAME, displayName)
            put(MediaStore.MediaColumns.MIME_TYPE, mimeType)
        }
        val collection = when (mediaType) {
            MediaType.VIDEO -> MediaStore.Video.Media.EXTERNAL_CONTENT_URI
            MediaType.PHOTO -> MediaStore.Images.Media.EXTERNAL_CONTENT_URI
            MediaType.AUDIO -> MediaStore.Audio.Media.EXTERNAL_CONTENT_URI
        }
        return context.contentResolver.insert(collection, values) ?: Uri.fromFile(outFile)
    }
}
''')

print("part1 complete")
