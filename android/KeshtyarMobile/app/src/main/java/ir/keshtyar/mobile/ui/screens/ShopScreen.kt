package ir.keshtyar.mobile.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import ir.keshtyar.mobile.data.Api
import ir.keshtyar.mobile.data.Product
import ir.keshtyar.mobile.ui.components.EmptyBox
import ir.keshtyar.mobile.ui.components.ProductCard

/** صفحه فروشگاه — جستجوی زنده، فیلتر دسته، شبکه محصولات */
@Composable
fun ShopScreen(onOpenProduct: (Int) -> Unit) {
    var q by remember { mutableStateOf("") }
    var cat by remember { mutableStateOf("") }
    var cats by remember { mutableStateOf<List<String>>(emptyList()) }
    var prods by remember { mutableStateOf<List<Product>?>(null) }

    LaunchedEffect(Unit) {
        runCatching { cats = Api.service.content().categories }
    }
    LaunchedEffect(q, cat) {
        prods = null
        runCatching { prods = Api.service.products(q = q.trim(), cat = cat).products }
    }

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        OutlinedTextField(
            value = q, onValueChange = { q = it },
            placeholder = { Text("جستجوی محصول…") },
            singleLine = true, shape = RoundedCornerShape(14.dp),
            colors = OutlinedTextFieldDefaults.colors(),
            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp),
        )
        Row(Modifier.padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = cat.isEmpty(), onClick = { cat = "" }, label = { Text("همه") })
            cats.take(4).forEach { c ->
                FilterChip(selected = cat == c, onClick = { cat = if (cat == c) "" else c }, label = { Text(c) })
            }
        }
        val list = prods
        when {
            list == null -> EmptyBox("در حال بارگذاری…", Modifier.padding(16.dp))
            list.isEmpty() -> EmptyBox("کالایی با این جستجو پیدا نشد — عبارت دیگری امتحان کنید", Modifier.padding(16.dp))
            else -> LazyVerticalGrid(
                columns = GridCells.Adaptive(160.dp),
                contentPadding = PaddingValues(16.dp),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
                modifier = Modifier.fillMaxSize(),
            ) {
                items(list) { p -> ProductCard(p) { onOpenProduct(p.id) } }
            }
        }
    }
}
