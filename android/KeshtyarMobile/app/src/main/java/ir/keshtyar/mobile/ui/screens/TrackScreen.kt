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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import ir.keshtyar.mobile.data.Api
import ir.keshtyar.mobile.data.TrackResp
import ir.keshtyar.mobile.ui.components.StatusPill
import ir.keshtyar.mobile.ui.components.tomanFa
import ir.keshtyar.mobile.ui.theme.KstOk
import ir.keshtyar.mobile.ui.theme.KstPrimary
import kotlinx.coroutines.launch
import androidx.compose.runtime.rememberCoroutineScope

/** پیگیری سفارش — کد + تلفن با احراز مالکیت، نمایش تایم‌لاین مراحل */
@Composable
fun TrackScreen() {
    var code by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var res by remember { mutableStateOf<TrackResp?>(null) }
    var err by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).verticalScroll(rememberScrollState()).padding(16.dp)) {
        Text("پیگیری سفارش", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.ExtraBold)
        Text("با کد سفارش و شماره تلفن ثبت‌شده — بدون تماس با پشتیبانی", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(14.dp))
        OutlinedTextField(value = code, onValueChange = { code = it }, placeholder = { Text("کد سفارش (مثال: SO2-201)") }, singleLine = true, shape = RoundedCornerShape(12.dp), modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(value = phone, onValueChange = { phone = it }, placeholder = { Text("شماره تلفن ثبت‌شده") }, singleLine = true, shape = RoundedCornerShape(12.dp), modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(12.dp))
        Button(
            onClick = {
                busy = true; err = ""; res = null
                scope.launch {
                    runCatching { res = Api.service.track(code.trim(), phone.trim()) }
                        .onFailure { err = "سفارشی با این کد و تلفن پیدا نشد — مقدارها را دوباره ببینید" }
                    busy = false
                }
            },
            enabled = code.isNotBlank() && phone.isNotBlank() && !busy,
            modifier = Modifier.fillMaxWidth().height(50.dp),
            shape = RoundedCornerShape(12.dp),
        ) { Text(if (busy) "در حال بررسی…" else "پیگیری سفارش", fontWeight = FontWeight.Bold) }
        if (err.isNotBlank()) {
            Spacer(Modifier.height(10.dp))
            Text(err, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        }
        val r = res
        if (r != null) {
            Spacer(Modifier.height(18.dp))
            Column(Modifier.clip(RoundedCornerShape(16.dp)).background(MaterialTheme.colorScheme.surface).padding(16.dp)) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Text("سفارش ${r.code}", fontWeight = FontWeight.ExtraBold)
                    StatusPill(r.status_fa, ok = r.status_fa.contains("تحویل") || r.status_fa.contains("ارسال"))
                }
                Spacer(Modifier.height(8.dp))
                Text("مبلغ کل: ${tomanFa(r.total_rial)}", color = KstPrimary, fontWeight = FontWeight.Bold)
                if (r.tracking_code.isNotBlank()) Text("کد رهگیری مرسوله: ${r.tracking_code}", style = MaterialTheme.typography.bodySmall)
                Spacer(Modifier.height(14.dp))
                r.steps.forEach { s ->
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 6.dp)) {
                        Box(Modifier.size(14.dp).clip(RoundedCornerShape(99.dp)).background(if (s.done) KstOk else MaterialTheme.colorScheme.outlineVariant))
                        Spacer(Modifier.size(10.dp))
                        Text(s.name, color = if (s.done) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.bodyMedium, fontWeight = if (s.mark == "current") FontWeight.Bold else FontWeight.Normal)
                    }
                }
            }
        }
        Spacer(Modifier.height(30.dp))
    }
}
