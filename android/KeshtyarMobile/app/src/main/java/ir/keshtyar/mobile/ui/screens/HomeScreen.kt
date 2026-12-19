package ir.keshtyar.mobile.ui.screens

import androidx.compose.animation.Crossfade
import androidx.compose.foundation.Image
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
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AssistChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import ir.keshtyar.mobile.data.Api
import ir.keshtyar.mobile.data.Content
import ir.keshtyar.mobile.data.Product
import ir.keshtyar.mobile.ui.components.Dots
import ir.keshtyar.mobile.ui.components.ProductCard
import ir.keshtyar.mobile.ui.components.SectionTitle
import ir.keshtyar.mobile.ui.components.Skeleton
import ir.keshtyar.mobile.ui.theme.KstDark
import ir.keshtyar.mobile.ui.theme.KstGold
import kotlinx.coroutines.delay

/** صفحه خانه — بنر چرخان خودکار هر ۴ ثانیه با حرکت نرم، دسته‌ها، منتخب‌ها و آمار برند */
@Composable
fun HomeScreen(onOpenProduct: (Int) -> Unit, onOpenShop: () -> Unit) {
    var content by remember { mutableStateOf<Content?>(null) }
    var prods by remember { mutableStateOf<List<Product>>(emptyList()) }
    var slide by remember { mutableStateOf(0) }

    LaunchedEffect(Unit) {
        runCatching { content = Api.service.content() }
        runCatching { prods = Api.service.products().products }
    }
    val heroItems: List<Product> = content?.featured?.takeIf { it.isNotEmpty() } ?: prods.take(4)
    LaunchedEffect(heroItems) {
        if (heroItems.size > 1) {
            while (true) {
                delay(4000)
                slide = (slide + 1) % heroItems.size
            }
        }
    }

    LazyColumn(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        item {
            if (content == null) {
                Skeleton(Modifier.padding(16.dp).fillMaxWidth().height(220.dp))
            } else if (heroItems.isNotEmpty()) {
                val p = heroItems[slide % heroItems.size]
                Crossfade(targetState = p, animationSpec = androidx.compose.animation.core.tween(650), label = "hero") { h ->
                    Box(Modifier.padding(16.dp).fillMaxWidth().height(230.dp).clip(RoundedCornerShape(20.dp)).background(KstDark)) {
                        AsyncImage(h.images.firstOrNull()?.url, h.name, contentScale = ContentScale.Crop,
                            modifier = Modifier.fillMaxSize())
                        Box(Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color.Transparent, KstDark))))
                        Column(Modifier.align(Alignment.BottomStart).padding(18.dp)) {
                            Text(content?.hero?.title ?: "میوه و زعفران، مستقیم از باغ کشتیار",
                                color = Color.White, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.ExtraBold)
                            Spacer(Modifier.height(4.dp))
                            Text(content?.hero?.sub2 ?: "", color = KstGold, style = MaterialTheme.typography.labelLarge)
                        }
                        Dots(heroItems.size, slide, Modifier.align(Alignment.BottomCenter).padding(bottom = 10.dp))
                    }
                }
            }
        }
        item { SectionTitle("دسته‌های فروشگاه", Modifier.padding(horizontal = 16.dp)) }
        item {
            Row(Modifier.padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                (content?.categories ?: emptyList()).take(3).forEach { c ->
                    AssistChip(onClick = onOpenShop, label = { Text("🧺 $c") })
                }
            }
        }
        item { SectionTitle("محصولات منتخب", Modifier.padding(horizontal = 16.dp)) }
        item {
            if (prods.isEmpty()) {
                Row(Modifier.padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Skeleton(Modifier.size(150.dp, 200.dp)); Skeleton(Modifier.size(150.dp, 200.dp))
                }
            }
        }
        item {
            LazyVerticalGrid(
                columns = GridCells.Fixed(2),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 16.dp, vertical = 6.dp),
                userScrollEnabled = false,
                modifier = Modifier.height(((prods.size + 1) / 2 * 240f).dp),
            ) {
                items(prods.take(4)) { pr ->
                    ProductCard(pr) { onOpenProduct(pr.id) }
                }
            }
        }
        item {
            val st = content?.stats ?: emptyList()
            if (st.isNotEmpty()) {
                Column(Modifier.padding(16.dp)) {
                    SectionTitle(content?.about_title ?: "درباره کشتیار")
                    Text(content?.about_body ?: "", style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant, lineHeight = MaterialTheme.typography.bodyMedium.lineHeight)
                    Spacer(Modifier.height(12.dp))
                    Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                        st.take(4).forEach { (v, l) ->
                            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                Text(v, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold, color = MaterialTheme.colorScheme.primary)
                                Text(l, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                    }
                    Spacer(Modifier.height(20.dp))
                }
            }
        }
    }
}
