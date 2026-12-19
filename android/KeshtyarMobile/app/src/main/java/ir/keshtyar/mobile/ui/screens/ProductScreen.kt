package ir.keshtyar.mobile.ui.screens

import android.widget.Toast
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import ir.keshtyar.mobile.data.Api
import ir.keshtyar.mobile.data.CartLine
import ir.keshtyar.mobile.data.CartStore
import ir.keshtyar.mobile.data.Product
import ir.keshtyar.mobile.ui.components.Skeleton
import ir.keshtyar.mobile.ui.components.tomanFa
import ir.keshtyar.mobile.ui.theme.KstGold

/** صفحه محصول — گالری، انتخاب تنوع، کد بچ، افزودن به سبد با بازخورد */
@Composable
fun ProductScreen(id: Int, onBack: () -> Unit) {
    var p by remember { mutableStateOf<Product?>(null) }
    var vi by remember { mutableIntStateOf(0) }
    val ctx = LocalContext.current

    LaunchedEffect(id) { runCatching { p = Api.service.product(id) } }
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).verticalScroll(rememberScrollState())) {
        Box {
            if (p == null) {
                Skeleton(Modifier.fillMaxWidth().height(280.dp))
            } else {
                AsyncImage(p!!.images.firstOrNull()?.url, p!!.name, contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxWidth().height(280.dp))
            }
            Surface(color = MaterialTheme.colorScheme.primary, shape = RoundedCornerShape(bottomStart = 18.dp), modifier = Modifier.align(Alignment.TopStart)) {
                IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "بازگشت", tint = MaterialTheme.colorScheme.onPrimary) }
            }
        }
        val prod = p ?: return@Column
        Column(Modifier.padding(16.dp)) {
            Text(prod.brand, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(prod.name, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
            Spacer(Modifier.height(6.dp))
            if (prod.batch_code != null) {
                Text("🔖 کد بچ: ${prod.batch_code} — درجه ${prod.grade ?: "—"}", style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Spacer(Modifier.height(14.dp))
            Text("انتخاب بسته", style = MaterialTheme.typography.titleSmall)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.padding(vertical = 8.dp)) {
                prod.variants.forEachIndexed { i, v ->
                    FilterChip(selected = i == vi, onClick = { vi = i },
                        label = { Text(if (v.in_stock) "${v.label} — ${tomanFa(v.price_rial)}" else "${v.label} — ناموجود") })
                }
            }
            val v = prod.variants.getOrNull(vi)
            Surface(shape = RoundedCornerShape(16.dp), color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp)) {
                    Text("قیمت", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(v?.let { tomanFa(it.price_rial) } ?: "—",
                        style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold,
                        color = MaterialTheme.colorScheme.primary)
                    if (v != null && v.compare_at_rial > 0) {
                        Text("بجای ${tomanFa(v.compare_at_rial)}", style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
            Spacer(Modifier.height(16.dp))
            Button(
                onClick = {
                    if (v != null && v.in_stock) {
                        CartStore.add(
                            CartLine(v.sku, prod.id, prod.name, v.label, v.price_rial, 1, prod.images.firstOrNull()?.url ?: ""), ctx,
                        )
                        Toast.makeText(ctx, "«${prod.name}» به سبد اضافه شد ✓", Toast.LENGTH_SHORT).show()
                    } else {
                        Toast.makeText(ctx, "این تنوع فعلاً ناموجود است", Toast.LENGTH_SHORT).show()
                    }
                },
                modifier = Modifier.fillMaxWidth().height(52.dp),
                shape = RoundedCornerShape(14.dp),
            ) { Text(if (v?.in_stock == true) "افزودن به سبد 🛒" else "ناموجود", fontWeight = FontWeight.Bold) }
            Spacer(Modifier.height(22.dp))
            Text("🚚 ارسال با بسته‌بندی بهداشتی و کد بچ رهگیری‌شده — ضمانت ۷ روزه مرجوعی",
                style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.height(40.dp))
        }
    }
}
