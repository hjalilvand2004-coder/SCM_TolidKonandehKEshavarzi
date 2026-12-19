package ir.keshtyar.mobile.data

import android.content.Context
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import com.google.gson.Gson

/** سبد خرید محلی — ذخیره در SharedPreferences و مشاهده‌پذیر در Compose */
data class CartLine(
    val sku: String, val productId: Int, val name: String, val label: String,
    val unitRial: Long, val qty: Int, val img: String,
)

object CartStore {
    private val gson = Gson()
    private val _items = mutableStateListOf<CartLine>()
    val items: List<CartLine> get() = _items
    val count = mutableStateOf(0)
    const val PREF = "kst_cart"

    fun load(ctx: Context) {
        val raw = ctx.getSharedPreferences(PREF, Context.MODE_PRIVATE).getString("lines", null) ?: return
        runCatching {
            _items.clear()
            gson.fromJson(raw, Array<CartLine>::class.java).forEach { _items.add(it) }
            sync()
        }
    }

    private fun persist(ctx: Context) {
        ctx.getSharedPreferences(PREF, Context.MODE_PRIVATE)
            .edit().putString("lines", gson.toJson(_items.toList())).apply()
    }

    private fun sync() { count.value = _items.sumOf { it.qty } }

    fun add(line: CartLine, ctx: Context) {
        val i = _items.indexOfFirst { it.sku == line.sku }
        if (i >= 0) _items[i] = _items[i].copy(qty = _items[i].qty + line.qty) else _items.add(line)
        sync(); persist(ctx)
    }

    fun setQty(sku: String, qty: Int, ctx: Context) {
        if (qty <= 0) { _items.removeAll { it.sku == sku } }
        else { val i = _items.indexOfFirst { it.sku == sku }; if (i >= 0) _items[i] = _items[i].copy(qty = qty) }
        sync(); persist(ctx)
    }

    fun totalRial(): Long = _items.sumOf { it.unitRial * it.qty }

    fun clear(ctx: Context) { _items.clear(); sync(); persist(ctx) }
}
