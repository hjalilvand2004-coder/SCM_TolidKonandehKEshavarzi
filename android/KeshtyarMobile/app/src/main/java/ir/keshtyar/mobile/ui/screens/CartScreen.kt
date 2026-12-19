package ir.keshtyar.mobile.ui.screens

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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import ir.keshtyar.mobile.data.CartStore
import ir.keshtyar.mobile.ui.components.EmptyBox
import ir.keshtyar.mobile.ui.components.tomanFa
import ir.keshtyar.mobile.ui.theme.KstPrimary

/** سبد خرید — تعداد ±، حذف، مبلغ نهایی شفاف */
@Composable
fun CartScreen(onOpenShop: () -> Unit) {
    val ctx = LocalContext.current
    var ver by remember { mutableIntStateOf(0) }
    LaunchedEffect(ver) { CartStore.count.value }

    if (CartStore.items.isEmpty()) {
        Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background), verticalArrangement = Arrangement.Center) {
            EmptyBox("سبد شما خالی است — از فروشگاه شروع کنید 🌾")
            Button(onClick = onOpenShop, modifier = Modifier.align(Alignment.CenterHorizontally)) { Text("رفتن به فروشگاه") }
        }
        return
    }
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        LazyColumn(Modifier.weight(1f), contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            items(CartStore.items) { line ->
                Card(shape = RoundedCornerShape(16.dp)) {
                    Row(Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                        AsyncImage(line.img, line.name, contentScale = ContentScale.Crop,
                            modifier = Modifier.size(64.dp).clip(RoundedCornerShape(12.dp)))
                        Column(Modifier.weight(1f).padding(horizontal = 10.dp)) {
                            Text(line.name, style = MaterialTheme.typography.titleSmall, maxLines = 1)
                            Text(line.label, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            Text(tomanFa(line.unitRial), style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold, color = KstPrimary)
                        }
                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                IconButton(onClick = { CartStore.setQty(line.sku, line.qty + 1, ctx); ver++ }) {
                                    Icon(Icons.Default.Add, "افزایش", tint = MaterialTheme.colorScheme.primary)
                                }
                                Text("${line.qty}", fontWeight = FontWeight.Bold)
                                IconButton(onClick = { CartStore.setQty(line.sku, line.qty - 1, ctx); ver++ }) {
                                    Icon(Icons.Default.Remove, "کاهش")
                                }
                            }
                            IconButton(onClick = { CartStore.setQty(line.sku, 0, ctx); ver++ }) {
                                Icon(Icons.Default.Close, "حذف")
                            }
                        }
                    }
                }
            }
        }
        Box(
            Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surface).padding(16.dp),
        ) {
            Column {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("مبلغ قابل پرداخت", style = MaterialTheme.typography.bodyMedium)
                    Text(tomanFa(CartStore.totalRial()), style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold, color = KstPrimary)
                }
                Spacer(Modifier.height(6.dp))
                Text("تکمیل پرداخت در نسخه وب انجام می‌شود — سبد شما در همین حساب حفظ می‌ماند",
                    style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
    }
}
