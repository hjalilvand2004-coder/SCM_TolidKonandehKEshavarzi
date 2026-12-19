package ir.keshtyar.mobile.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight

/* پالت برند کشتیار — سبز زمردی با طلایی زعفران */
val KstDark = Color(0xFF134E4A)
val KstPrimary = Color(0xFF0F766E)
val KstPrimaryDark = Color(0xFF115E59)
val KstGold = Color(0xFFFDE68A)
val KstInk = Color(0xFF0F172A)
val KstInk2 = Color(0xFF64748B)
val KstSoft = Color(0xFFF1F5F9)
val KstLine = Color(0xFFE2E8F0)
val KstOk = Color(0xFF15803D)
val KstDanger = Color(0xFFDC2626)

private val LightScheme = lightColorScheme(
    primary = KstPrimary, onPrimary = Color.White,
    primaryContainer = Color(0xFFCCFBF1), onPrimaryContainer = KstDark,
    secondary = KstDark, background = KstSoft, surface = Color.White,
    onBackground = KstInk, onSurface = KstInk, outlineVariant = KstLine,
    surfaceVariant = Color(0xFFE7F6F4), onSurfaceVariant = KstInk2,
    error = KstDanger,
)

private val DarkScheme = darkColorScheme(
    primary = Color(0xFF2DD4BF), onPrimary = Color(0xFF04302C),
    primaryContainer = KstDark, onPrimaryContainer = KstGold,
    secondary = KstGold, background = Color(0xFF0B1220), surface = Color(0xFF101B2D),
    onBackground = Color(0xFFE2E8F0), onSurface = Color(0xFFE2E8F0), outlineVariant = Color(0xFF243449),
    surfaceVariant = Color(0xFF16302D), onSurfaceVariant = Color(0xFF9FB6C9),
    error = Color(0xFFF87171),
)

@Composable
fun KeshtyarTheme(dark: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = if (dark) DarkScheme else LightScheme,
        typography = Typography().run { copy(titleLarge = titleLarge.copy(fontWeight = FontWeight.Bold)) },
        content = content,
    )
}
