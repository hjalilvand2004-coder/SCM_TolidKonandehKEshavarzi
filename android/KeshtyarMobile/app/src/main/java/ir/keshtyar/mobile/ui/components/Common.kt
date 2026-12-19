package ir.keshtyar.mobile.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import ir.keshtyar.mobile.data.Product
import ir.keshtyar.mobile.ui.theme.KstDanger
import ir.keshtyar.mobile.ui.theme.KstOk
import ir.keshtyar.mobile.ui.theme.KstPrimary

/* ابزارهای فارسی — ارقام و مبلغ تومان */
private val FA = mapOf('0' to '۰', '1' to '۱', '2' to '۲', '3' to '۳', '4' to '۴',
    '5' to '۵', '6' to '۶', '7' to '۷', '8' to '۸', '9' to '۹')

fun faNum(s: String): String = s.map { FA[it] ?: it }.joinToString("")

fun tomanFa(rial: Long): String {
    val t = rial / 10
    val groups = java.text.DecimalFormat("#,###").format(t)
    return faNum(groups).replace(",", "٬") + " تومان"
}

@Composable
fun SectionTitle(title: String, modifier: Modifier = Modifier) {
    Text(
        title, style = MaterialTheme.typography.titleLarge,
        color = MaterialTheme.colorScheme.onBackground, modifier = modifier.padding(vertical = 10.dp),
    )
}

/** اسکلت بارگذاری — جای‌نگهدار با انیمیشن تا رسیدن داده */
@Composable
fun Skeleton(modifier: Modifier = Modifier) {
    val a by animateFloatAsState(if (System.nanoTime() / 400_000_000 % 2 == 0L) .25f else .55f,
        animationSpec = tween(350), label = "sk")
    Box(modifier.clip(RoundedCornerShape(14.dp)).background(MaterialTheme.colorScheme.outlineVariant.copy(alpha = a)))
        .then(modifier)
}

/** کارت محصول — عکس، نام برند، وضعیت موجودی، قیمت از پایین‌ترین تنوع */
@Composable
fun ProductCard(p: Product, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Card(
        modifier = modifier.clickable(onClick = onClick),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        elevation = CardDefaults.cardElevation(defaultElevation = 1.dp),
    ) {
        Column {
            AsyncImage(
                model = p.images.firstOrNull()?.url, contentDescription = p.name,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxWidth().aspectRatio(1f).clip(RoundedCornerShape(topStart = 16.dp, topEnd = 16.dp)),
            )
            Column(Modifier.padding(12.dp)) {
                Text(p.brand, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text(p.name, style = MaterialTheme.typography.titleSmall, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Spacer(Modifier.height(6.dp))
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                    Text(
                        if (p.low_stock) "⚠️ موجودی محدود" else "✓ موجود",
                        style = MaterialTheme.typography.labelSmall,
                        color = if (p.low_stock) KstDanger else KstOk,
                    )
                    Text(tomanFa(p.price_rial), style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.ExtraBold, color = KstPrimary)
                }
            }
        }
    }
}

/** نشان وضعیت گرد */
@Composable
fun StatusPill(text: String, ok: Boolean, modifier: Modifier = Modifier) {
    Box(
        modifier
            .clip(RoundedCornerShape(99.dp))
            .background(if (ok) KstOk.copy(alpha = .14f) else KstDanger.copy(alpha = .14f))
            .padding(horizontal = 12.dp, vertical = 6.dp),
    ) { Text(text, style = MaterialTheme.typography.labelSmall, color = if (ok) KstOk else KstDanger, fontWeight = FontWeight.Bold) }
}

/** نقطه‌های نشانگر اسلایدر */
@Composable
fun Dots(count: Int, active: Int, modifier: Modifier = Modifier) {
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        repeat(count) { i ->
            Box(
                Modifier
                    .size(if (i == active) 22.dp else 8.dp, 8.dp)
                    .clip(RoundedCornerShape(99.dp))
                    .background(if (i == active) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onPrimary.copy(alpha = .45f)),
            )
        }
    }
}

@Composable
fun EmptyBox(text: String, modifier: Modifier = Modifier) {
    Box(modifier.fillMaxWidth().height(180.dp), contentAlignment = Alignment.Center) {
        Text(text, color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
    }
}
