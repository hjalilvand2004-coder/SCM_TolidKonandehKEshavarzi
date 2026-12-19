package ir.keshtyar.mobile.ui

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Inventory2
import androidx.compose.material.icons.filled.LocalShipping
import androidx.compose.material.icons.filled.ShoppingCart
import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import ir.keshtyar.mobile.data.CartStore
import ir.keshtyar.mobile.ui.screens.CartScreen
import ir.keshtyar.mobile.ui.screens.HomeScreen
import ir.keshtyar.mobile.ui.screens.ProductScreen
import ir.keshtyar.mobile.ui.screens.ShopScreen
import ir.keshtyar.mobile.ui.screens.TrackScreen

/** ناوبری اصلی — چهار تب با نوار پایین و نشان تعداد سبد */
@Composable
fun AppNav() {
    val ctx = LocalContext.current
    LaunchedEffect(Unit) { CartStore.load(ctx) }
    val nav = rememberNavController()
    val back by nav.currentBackStackEntryAsState()
    val route = back?.destination?.route ?: "home"

    Scaffold(
        bottomBar = {
            if (route != "product/{id}") NavigationBar {
                NavigationBarItem(selected = route == "home", onClick = { nav.navigate("home") { launchSingleTop = true } },
                    icon = { Icon(Icons.Default.Home, null) }, label = { Text("خانه") })
                NavigationBarItem(selected = route.startsWith("shop"), onClick = { nav.navigate("shop") { launchSingleTop = true } },
                    icon = { Icon(Icons.Default.Inventory2, null) }, label = { Text("فروشگاه") })
                NavigationBarItem(selected = route == "cart", onClick = { nav.navigate("cart") { launchSingleTop = true } },
                    icon = {
                        BadgedBox(badge = { if (CartStore.count.value > 0) Badge { Text(CartStore.count.value.toString()) } }) {
                            Icon(Icons.Default.ShoppingCart, null)
                        }
                    }, label = { Text("سبد") })
                NavigationBarItem(selected = route == "track", onClick = { nav.navigate("track") { launchSingleTop = true } },
                    icon = { Icon(Icons.Default.LocalShipping, null) }, label = { Text("پیگیری") })
            }
        },
    ) { pad ->
        NavHost(nav, startDestination = "home", modifier = Modifier.padding(pad)) {
            composable("home") { HomeScreen(onOpenProduct = { nav.navigate("product/$it") }, onOpenShop = { nav.navigate("shop") { launchSingleTop = true } }) }
            composable("shop") { ShopScreen(onOpenProduct = { nav.navigate("product/$it") }) }
            composable(
                "product/{id}",
                arguments = listOf(navArgument("id") { type = NavType.IntType }),
            ) { e -> ProductScreen(e.arguments?.getInt("id") ?: 0, onBack = { nav.popBackStack() }) }
            composable("cart") { CartScreen(onOpenShop = { nav.navigate("shop") { launchSingleTop = true } }) }
            composable("track") { TrackScreen() }
        }
    }
}
