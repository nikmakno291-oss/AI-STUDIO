package app.aistudio

import android.app.DownloadManager
import android.content.Context
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

data class Model(val name: String, val details: String, val size: String, val url: String)

private val models = listOf(
    Model("Qwen 2.5 0.5B", "Лёгкая модель · GGUF Q4_K_M", "≈ 400 МБ",
        "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"),
    Model("SmolLM2 360M", "Компактная модель · GGUF Q4_K_M", "≈ 250 МБ",
        "https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/resolve/main/smollm2-360m-instruct-q4_k_m.gguf")
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { StudioScreen(this) }
    }
}

@Composable
private fun StudioScreen(context: Context) {
    var tab by remember { mutableStateOf("Модели") }
    var status by remember { mutableStateOf("Модели скачиваются прямо в приложение") }
    val bg = Brush.verticalGradient(listOf(Color(0xFF17152F), Color(0xFF090B16)))
    MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFF9B8CFF), secondary = Color(0xFF54D6E8))) {
        Column(Modifier.fillMaxSize().background(bg).padding(18.dp)) {
            Text("AI STUDIO", fontSize = 28.sp, color = Color.White)
            Text("Твоя локальная библиотека ИИ", color = Color(0xFFB8B5D2))
            Spacer(Modifier.height(18.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("Модели", "Загрузки", "Чат").forEach { item ->
                    FilterChip(selected = tab == item, onClick = { tab = item }, label = { Text(item) })
                }
            }
            Spacer(Modifier.height(12.dp))
            Text(status, color = Color(0xFFB8B5D2), fontSize = 12.sp)
            if (tab == "Модели") {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    items(models) { model ->
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF24233D)), shape = RoundedCornerShape(18.dp)) {
                            Column(Modifier.padding(16.dp)) {
                                Text(model.name, color = Color.White, fontSize = 19.sp)
                                Text(model.details, color = Color(0xFFB8B5D2))
                                Text(model.size, color = Color(0xFF73DCEB))
                                Spacer(Modifier.height(10.dp))
                                Button(onClick = {
                                    try {
                                        val filename = model.url.substringAfterLast('/').substringBefore('?')
                                        val request = DownloadManager.Request(Uri.parse(model.url))
                                            .setTitle(model.name)
                                            .setDescription("Загрузка модели AI STUDIO")
                                            .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                                            .setDestinationInExternalFilesDir(context, Environment.DIRECTORY_DOWNLOADS, filename)
                                        val manager = context.getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
                                        manager.enqueue(request)
                                        status = "Загрузка добавлена: " + model.name
                                    } catch (e: Exception) {
                                        status = "Не удалось начать загрузку: " + (e.message ?: "ошибка")
                                    }
                                }) { Text("Скачать в приложение") }
                            }
                        }
                    }
                }
            } else {
                Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF24233D))) {
                    Text(
                        if (tab == "Чат") "Чат и запуск моделей появятся после подключения локального движка llama.cpp."
                        else "Загруженные GGUF-файлы сохраняются в приватной папке приложения. Управление загрузками будет расширено.",
                        color = Color.White, modifier = Modifier.padding(18.dp)
                    )
                }
            }
        }
    }
}
