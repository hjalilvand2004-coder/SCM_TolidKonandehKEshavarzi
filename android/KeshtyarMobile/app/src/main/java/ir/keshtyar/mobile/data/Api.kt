package ir.keshtyar.mobile.data

import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Path
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

/**
 * آدرس پایه سرویس:
 *  • شبیه‌ساز اندروید:  http://10.0.2.2:8076  → وب‌سرورِ همان رایانه
 *  • گوشی واقعی: آدرس LAN رایانه، مثل http://192.168.1.10:8076 (هر دو در همان شبکه)
 *  • انتشار: https://دامنه-یا-IP-سرور
 */
const val BASE_URL = "http://10.0.2.2:8076"

interface KeshtyarApi {
    @GET("/api/shop/content")
    suspend fun content(): Content

    @GET("/api/shop/products")
    suspend fun products(
        @Query("q") q: String = "",
        @Query("cat") cat: String = "",
        @Query("sort") sort: String = "pop",
    ): ProductsResp

    @GET("/api/shop/product/{id}")
    suspend fun product(@Path("id") id: Int): Product

    @GET("/api/shop/track/{code}")
    suspend fun track(@Path("code") code: String, @Query("phone") phone: String): TrackResp
}

object Api {
    val service: KeshtyarApi by lazy {
        val client = OkHttpClient.Builder()
            .connectTimeout(12, TimeUnit.SECONDS)
            .readTimeout(20, TimeUnit.SECONDS)
            .build()
        Retrofit.Builder()
            .baseUrl(BASE_URL)
            .client(client)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(KeshtyarApi::class.java)
    }
}
