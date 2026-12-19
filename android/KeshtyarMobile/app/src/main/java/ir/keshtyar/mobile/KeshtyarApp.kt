package ir.keshtyar.mobile

import android.app.Application
import coil.ImageLoader
import coil.ImageLoaderFactory
import coil.disk.DiskCache

/** اپلیکیشن کشتیار — پیکربندی بارگذار تصاویر با کش روی دیسک */
class KeshtyarApp : Application(), ImageLoaderFactory {
    override fun newImageLoader(): ImageLoader =
        ImageLoader.Builder(this)
            .diskCache { DiskCache.Builder().directory(cacheDir.resolve("img_cache")).maxSizeBytes(80L * 1024 * 1024).build() }
            .crossfade(240)
            .build()
}
