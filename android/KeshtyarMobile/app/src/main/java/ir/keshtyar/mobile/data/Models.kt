package ir.keshtyar.mobile.data

/* مدل‌های داده فروشگاه — همان قرارداد API وب (قیمت‌ها ریال) */

data class Hero(val title: String? = null, val sub: String? = null, val sub2: String? = null, val cta: String? = null)

data class Contact(val phone: String? = null, val hours: String? = null, val address: String? = null)

data class Content(
    val hero: Hero? = null,
    val categories: List<String> = emptyList(),
    val services: List<List<String>> = emptyList(),
    val about_title: String? = null,
    val about_body: String? = null,
    val stats: List<List<String>> = emptyList(),
    val featured: List<Product> = emptyList(),
    val contact: Contact? = null,
)

data class Img(val url: String = "", val alt: String? = null)

data class Variant(
    val id: Int = 0, val label: String = "", val sku: String = "",
    val price_rial: Long = 0, val compare_at_rial: Long = 0,
    val stock_kg: Double = 0.0, val in_stock: Boolean = false,
)

data class Product(
    val id: Int = 0, val name: String = "", val emoji: String? = null,
    val brand: String = "کشتیار", val price_rial: Long = 0,
    val stock_kg: Double = 0.0, val category: String = "",
    val low_stock: Boolean = false, val batch_code: String? = null,
    val grade: String? = null, val images: List<Img> = emptyList(),
    val variants: List<Variant> = emptyList(),
)

data class ProductsResp(val products: List<Product> = emptyList())

data class Step(val id: String = "", val name: String = "", val done: Boolean = false, val mark: String = "todo")

data class TrackItem(val name: String = "", val sku: String = "", val qty: Int = 1, val line_total_rial: Long = 0)

data class TrackResp(
    val code: String = "", val status_fa: String = "", val payment_status: String = "",
    val created: String = "", val items: List<TrackItem> = emptyList(),
    val shipping_name: String = "", val shipping_cost_rial: Long = 0,
    val tracking_code: String = "", val total_rial: Long = 0,
    val steps: List<Step> = emptyList(),
)
