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
import com.arm.aichat.AiChat
import com.arm.aichat.InferenceEngine
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.collect
import kotlinx.coroutines.launch
import java.io.File
import org.json.JSONObject

data class Model(val name: String, val details: String, val size: String, val filename: String, val url: String)

private data class DownloadSnapshot(
    val status: Int,
    val downloaded: Long,
    val total: Long,
    val reason: Int
)

private fun queryModelDownload(context: Context, id: Long): DownloadSnapshot? {
    val manager = context.getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
    val cursor = manager.query(DownloadManager.Query().setFilterById(id))
    return cursor.use { c ->
        if (!c.moveToFirst()) null else DownloadSnapshot(
            status = c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS)),
            downloaded = c.getLong(c.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR)),
            total = c.getLong(c.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES)),
            reason = c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON))
        )
    }
}

private fun downloadFailureText(reason: Int): String = when (reason) {
    DownloadManager.ERROR_CANNOT_RESUME -> "не удалось продолжить загрузку"
    DownloadManager.ERROR_DEVICE_NOT_FOUND -> "память устройства недоступна"
    DownloadManager.ERROR_FILE_ALREADY_EXISTS -> "файл уже существует"
    DownloadManager.ERROR_FILE_ERROR -> "ошибка записи файла"
    DownloadManager.ERROR_HTTP_DATA_ERROR -> "ошибка передачи данных"
    DownloadManager.ERROR_INSUFFICIENT_SPACE -> "недостаточно свободного места"
    DownloadManager.ERROR_TOO_MANY_REDIRECTS -> "слишком много перенаправлений"
    DownloadManager.ERROR_UNHANDLED_HTTP_CODE -> "сервер отклонил запрос"
    else -> "ошибка сети или сервера (код $reason)"
}

private val models = listOf(
    Model("Qwen 2.5 0.5B", "Лёгкая модель · GGUF Q4_K_M", "≈ 400 МБ",
        "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"),
    Model("SmolLM2 360M", "Компактная модель · GGUF Q4_K_M", "≈ 250 МБ",
        "smollm2-360m-instruct-q4_k_m.gguf",
        "https://huggingface.co/bartowski/SmolLM2-360M-Instruct-GGUF/resolve/main/SmolLM2-360M-Instruct-Q4_K_M.gguf")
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
    var groupNameInput by remember { mutableStateOf("") }
    var activeGroup by remember { mutableStateOf("") }
    var groupTaskInput by remember { mutableStateOf("") }
    var groupMessageInput by remember { mutableStateOf("") }
    var selectedMember by remember { mutableStateOf(models.first().name) }
    val groups = remember { mutableStateListOf<String>() }
    val groupMembers = remember { mutableStateMapOf<String, MutableList<String>>() }
    val groupTasks = remember { mutableStateMapOf<String, MutableList<String>>() }
    val groupMessages = remember { mutableStateMapOf<String, MutableList<Pair<String, String>>>() }
    var status by remember { mutableStateOf("Модели скачиваются прямо в приложение") }
    var engine by remember { mutableStateOf<InferenceEngine?>(null) }
    var selectedModel by remember { mutableStateOf<String?>(null) }
    var prompt by remember { mutableStateOf("") }
    var generating by remember { mutableStateOf(false) }
    var refreshTick by remember { mutableIntStateOf(0) }
    val messages = remember { mutableStateListOf<Pair<String, String>>() }
    val downloadPrefs = remember { context.getSharedPreferences("model_downloads", Context.MODE_PRIVATE) }
    val scope = rememberCoroutineScope()
    val bg = Brush.verticalGradient(listOf(Color(0xFF17152F), Color(0xFF090B16)))

    LaunchedEffect(Unit) {
        while (true) {
            delay(1500)
            refreshTick++
        }
    }

    LaunchedEffect(Unit) {
        try {
            engine = AiChat.getInferenceEngine(context.applicationContext)
            status = "Локальный движок запускается…"
        } catch (e: Exception) {
            status = "Ошибка запуска движка: " + (e.message ?: "неизвестная ошибка")
        }
    }

    MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFF9B8CFF), secondary = Color(0xFF54D6E8))) {
        Column(Modifier.fillMaxSize().background(bg).padding(18.dp)) {
            Text("AI STUDIO", fontSize = 28.sp, color = Color.White)
            Text("Локальная библиотека ИИ", color = Color(0xFFB8B5D2))
            Spacer(Modifier.height(16.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("Модели", "Загрузки", "Приложения", "Группы", "Чат").forEach { item ->
                    FilterChip(selected = tab == item, onClick = { tab = item }, label = { Text(item) })
                }
            }
            Spacer(Modifier.height(10.dp))
            Text(status, color = Color(0xFF73DCEB), fontSize = 12.sp)
            when (tab) {
                "Модели" -> LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    items(models) { model ->
                        val file = File(context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), model.filename)
                        val downloadId = downloadPrefs.getLong("download_" + model.filename, -1L)
                        val download = if (downloadId > 0L) queryModelDownload(context, downloadId) else null
                        val downloading = download != null && (
                            download.status == DownloadManager.STATUS_PENDING ||
                            download.status == DownloadManager.STATUS_RUNNING ||
                            download.status == DownloadManager.STATUS_PAUSED
                        )
                        val failed = download?.status == DownloadManager.STATUS_FAILED
                        val downloaded = download?.status == DownloadManager.STATUS_SUCCESSFUL &&
                            file.exists() && file.length() > 0L
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF24233D)), shape = RoundedCornerShape(18.dp)) {
                            Column(Modifier.padding(16.dp)) {
                                Text(model.name, color = Color.White, fontSize = 19.sp)
                                Text(model.details, color = Color(0xFFB8B5D2))
                                Text(model.size + when {
                                    downloaded -> " · Скачана"
                                    downloading -> " · Загружается"
                                    failed -> " · Ошибка загрузки"
                                    else -> " · Не скачана"
                                }, color = Color(0xFF73DCEB))
                                if (downloading && download != null && download.total > 0L) {
                                    val percent = (download.downloaded * 100L / download.total).toInt().coerceIn(0, 100)
                                    Text("Загрузка: $percent% · ${download.downloaded / 1024 / 1024} из ${download.total / 1024 / 1024} МБ",
                                        color = Color(0xFFB8B5D2), fontSize = 12.sp)
                                }
                                if (failed && download != null) {
                                    Text("Причина: " + downloadFailureText(download.reason),
                                        color = Color(0xFFFF9B9B), fontSize = 12.sp)
                                }
                                Spacer(Modifier.height(10.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Button(enabled = !downloading && !downloaded, onClick = {
                                        try {
                                            file.delete()
                                            val request = DownloadManager.Request(Uri.parse(model.url))
                                                .setTitle(model.name)
                                                .setDescription("Загрузка модели AI STUDIO")
                                                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                                                .setAllowedOverMetered(true)
                                                .setAllowedOverRoaming(false)
                                                .addRequestHeader("User-Agent", "AI-STUDIO/0.1")
                                                .setDestinationInExternalFilesDir(context, Environment.DIRECTORY_DOWNLOADS, model.filename)
                                            val manager = context.getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
                                            val newId = manager.enqueue(request)
                                            downloadPrefs.edit().putLong("download_" + model.filename, newId).apply()
                                            status = "Загрузка началась: " + model.name
                                        } catch (e: Exception) {
                                            status = "Ошибка загрузки: " + (e.message ?: "ошибка")
                                        }
                                    }) {
                                        Text(when {
                                            downloaded -> "Скачано"
                                            downloading -> "Загружается…"
                                            failed -> "Повторить"
                                            else -> "Скачать"
                                        })
                                    }
                                    Button(enabled = downloaded && !generating, onClick = {
                                        scope.launch {
                                            val localEngine = engine
                                            if (localEngine == null) {
                                                status = "Движок ещё запускается"
                                                return@launch
                                            }
                                            try {
                                                status = "Ожидание готовности движка…"
                                                while (localEngine.state.value is InferenceEngine.State.Uninitialized ||
                                                    localEngine.state.value is InferenceEngine.State.Initializing) delay(250)
                                                if (localEngine.state.value is InferenceEngine.State.Error) {
                                                    error("Не удалось инициализировать llama.cpp")
                                                }
                                                status = "Загрузка модели в память…"
                                                localEngine.loadModel(file.absolutePath)
                                                localEngine.setSystemPrompt("Ты — локальный помощник AI STUDIO. Отвечай полезно и понятно.")
                                                selectedModel = model.name
                                                messages.clear()
                                                messages.add("AI STUDIO" to ("Модель " + model.name + " загружена. Можно общаться офлайн."))
                                                status = "Модель готова · работает без интернета"
                                                tab = "Чат"
                                            } catch (e: Exception) {
                                                status = "Ошибка загрузки модели: " + (e.message ?: "неизвестная ошибка")
                                            }
                                        }
                                    }) { Text("Запустить") }
                                }
                            }
                        }
                    }
                }
                "Приложения" -> {
                    val appsRoot = File(context.filesDir, "apps")
                    val appFolders = appsRoot.listFiles()?.filter { it.isDirectory } ?: emptyList()
                    LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        item {
                            Text("Мои приложения", color = Color.White, fontSize = 20.sp)
                            Text("Приложения, созданные ИИ. Готовые APK и EXE будут отображаться в этой библиотеке.",
                                color = Color(0xFFB8B5D2), fontSize = 12.sp)
                        }
                        if (appFolders.isEmpty()) {
                            item {
                                Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF24233D))) {
                                    Column(Modifier.padding(18.dp)) {
                                        Text("Пока здесь пусто", color = Color.White, fontSize = 17.sp)
                                        Text("Когда ИИ создаст проект и он будет собран, приложение появится в этом разделе.",
                                            color = Color(0xFFB8B5D2))
                                    }
                                }
                            }
                        } else {
                            items(appFolders) { folder ->
                                val metadata = try {
                                    val meta = File(folder, "app.json")
                                    if (meta.exists()) JSONObject(meta.readText()) else JSONObject()
                                } catch (_: Exception) { JSONObject() }
                                val title = metadata.optString("name", folder.name)
                                val description = metadata.optString("description", "Приложение, созданное в AI STUDIO")
                                val binaries = folder.listFiles()?.filter {
                                    it.isFile && (it.extension.equals("apk", true) || it.extension.equals("exe", true))
                                } ?: emptyList()
                                val state = if (binaries.isNotEmpty()) "Готово · " + binaries.joinToString { it.extension.uppercase() }
                                    else metadata.optString("status", "Проект ещё не собран")
                                Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF24233D)),
                                    shape = RoundedCornerShape(18.dp)) {
                                    Column(Modifier.padding(16.dp)) {
                                        Text(title, color = Color.White, fontSize = 18.sp)
                                        Text(description, color = Color(0xFFB8B5D2))
                                        Text(metadata.optString("platform", "Платформа не указана") + " · " + state,
                                            color = Color(0xFF73DCEB), fontSize = 12.sp)
                                        binaries.forEach { binary ->
                                            Text(binary.name, color = Color(0xFFB8B5D2), fontSize = 12.sp)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                "Группы" -> {
                    LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        item {
                            Text("Группы ИИ", color = Color.White, fontSize = 20.sp)
                            Text("Создавай команды моделей, назначай задачи и веди общий чат.",
                                color = Color(0xFFB8B5D2), fontSize = 12.sp)
                            Spacer(Modifier.height(8.dp))
                            OutlinedTextField(value = groupNameInput, onValueChange = { groupNameInput = it },
                                modifier = Modifier.fillMaxWidth(), placeholder = { Text("Название новой группы") },
                                singleLine = true)
                            Button(enabled = groupNameInput.isNotBlank(), onClick = {
                                val name = groupNameInput.trim()
                                if (name !in groups) {
                                    groups.add(name)
                                    groupMembers[name] = mutableListOf()
                                    groupTasks[name] = mutableListOf()
                                    groupMessages[name] = mutableListOf()
                                }
                                activeGroup = name
                                groupNameInput = ""
                            }) { Text("Создать группу") }
                        }
                        items(groups) { name ->
                            Card(onClick = { activeGroup = name },
                                colors = CardDefaults.cardColors(containerColor =
                                    if (activeGroup == name) Color(0xFF39345F) else Color(0xFF24233D))) {
                                Text(name, color = Color.White, modifier = Modifier.padding(14.dp))
                            }
                        }
                        if (activeGroup.isNotBlank()) {
                            item {
                                Divider(color = Color(0xFF45435F))
                                Text("Группа: " + activeGroup, color = Color.White, fontSize = 18.sp)
                                Text("Участники", color = Color(0xFF73DCEB))
                                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    var memberChoice by remember(activeGroup) { mutableStateOf(models.first().name) }
                                    var expanded by remember { mutableStateOf(false) }
                                    Box {
                                        OutlinedButton(onClick = { expanded = true }) { Text(memberChoice) }
                                        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
                                            models.forEach { model ->
                                                DropdownMenuItem(text = { Text(model.name) }, onClick = {
                                                    memberChoice = model.name
                                                    expanded = false
                                                })
                                            }
                                        }
                                    }
                                    Button(onClick = {
                                        val list = groupMembers[activeGroup] ?: mutableListOf<String>().also { groupMembers[activeGroup] = it }
                                        if (memberChoice !in list) groupMembers[activeGroup] = (list + memberChoice).toMutableList()
                                    }) { Text("Добавить ИИ") }
                                }
                                Text((groupMembers[activeGroup] ?: emptyList<String>()).joinToString().ifBlank { "Участников пока нет" },
                                    color = Color(0xFFB8B5D2))
                                Spacer(Modifier.height(8.dp))
                                Text("Задачи", color = Color(0xFF73DCEB))
                                OutlinedTextField(value = groupTaskInput, onValueChange = { groupTaskInput = it },
                                    modifier = Modifier.fillMaxWidth(), placeholder = { Text("Например: придумай структуру приложения") })
                                Button(enabled = groupTaskInput.isNotBlank(), onClick = {
                                    val list = groupTasks[activeGroup] ?: mutableListOf<String>().also { groupTasks[activeGroup] = it }
                                    groupTasks[activeGroup] = (list + ("Ожидает · " + groupTaskInput.trim())).toMutableList()
                                    groupTaskInput = ""
                                }) { Text("Поставить задачу группе") }
                                (groupTasks[activeGroup] ?: emptyList<String>()).forEach { task ->
                                    Text("• " + task, color = Color(0xFFB8B5D2))
                                }
                                Spacer(Modifier.height(8.dp))
                                Text("Общий чат", color = Color(0xFF73DCEB))
                                (groupMessages[activeGroup] ?: emptyList<Pair<String, String>>()).forEach { (sender, message) ->
                                    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF24233D))) {
                                        Column(Modifier.fillMaxWidth().padding(10.dp)) {
                                            Text(sender, color = Color(0xFF73DCEB), fontSize = 12.sp)
                                            Text(message, color = Color.White)
                                        }
                                    }
                                }
                                OutlinedTextField(value = groupMessageInput, onValueChange = { groupMessageInput = it },
                                    modifier = Modifier.fillMaxWidth(), placeholder = { Text("Сообщение группе") })
                                Button(enabled = groupMessageInput.isNotBlank(), onClick = {
                                    val list = groupMessages[activeGroup] ?: mutableListOf<Pair<String, String>>().also { groupMessages[activeGroup] = it }
                                    groupMessages[activeGroup] = (list + ("Ты" to groupMessageInput.trim())).toMutableList()
                                    groupMessageInput = ""
                                }) { Text("Отправить") }
                                Text("Пока доступна рабочая доска и общий чат. Автоматический диалог моделей и выполнение задач участниками будут подключены к оркестратору ИИ следующим этапом.",
                                    color = Color(0xFFB8B5D2), fontSize = 11.sp)
                            }
                        }
                    }
                }
                "Загрузки" -> Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF24233D))) {
                    Column(Modifier.padding(18.dp)) {
                        Text("Файлы моделей", color = Color.White)
                        models.forEach { model ->
                            val file = File(context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), model.filename)
                            Text(model.name + if (file.exists()) " · " + (file.length() / 1024 / 1024) + " МБ" else " · нет файла",
                                color = Color(0xFFB8B5D2), modifier = Modifier.padding(top = 8.dp))
                        }
                    }
                }
                else -> {
                    Text(selectedModel?.let { "Модель: " + it } ?: "Сначала скачай и запусти модель во вкладке «Модели».",
                        color = Color.White)
                    Spacer(Modifier.height(8.dp))
                    LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        items(messages) { (speaker, message) ->
                            Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF24233D))) {
                                Column(Modifier.padding(12.dp)) {
                                    Text(speaker, color = Color(0xFF73DCEB), fontSize = 12.sp)
                                    Text(message, color = Color.White)
                                }
                            }
                        }
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedTextField(value = prompt, onValueChange = { prompt = it },
                            modifier = Modifier.weight(1f), placeholder = { Text("Напиши сообщение…") },
                            enabled = selectedModel != null && !generating, maxLines = 3)
                        Button(enabled = selectedModel != null && !generating && prompt.isNotBlank(), onClick = {
                            val userText = prompt.trim()
                            prompt = ""
                            messages.add("Ты" to userText)
                            messages.add("ИИ" to "")
                            generating = true
                            scope.launch {
                                try {
                                    val localEngine = engine ?: error("Движок не готов")
                                    val answer = StringBuilder()
                                    localEngine.sendUserPrompt(userText, 384).collect { token ->
                                        answer.append(token)
                                        messages[messages.lastIndex] = "ИИ" to answer.toString()
                                    }
                                    status = "Ответ создан локально"
                                } catch (e: Exception) {
                                    status = "Ошибка генерации: " + (e.message ?: "ошибка")
                                    messages[messages.lastIndex] = "AI STUDIO" to ("Не удалось создать ответ: " + (e.message ?: "ошибка"))
                                } finally {
                                    generating = false
                                }
                            }
                        }) { Text("Отправить") }
                    }
                }
            }
        }
    }
}
