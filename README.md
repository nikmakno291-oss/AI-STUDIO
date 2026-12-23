# AI STUDIO

AI STUDIO is an Android-first model library with a Windows desktop companion.

## Windows
- Browse and download GGUF models inside the application.
- Load downloaded GGUF files into the local CPU inference runtime (llama-cpp-python).
- Chat locally without an API key or internet connection after the model is downloaded.
- Downloads and inference run in background workers; progress and errors are shown in the GUI.
- The executable is packaged with PyInstaller `--windowed`; it does not open a CMD window.

Windows model files are stored in `%USERPROFILE%\\AI-STUDIO\\models`. Speed and memory use depend on the selected model and computer.

## Android
- The app contains a native llama.cpp runtime module built with the Android NDK and CMake.
- Downloaded GGUF files are stored in the app's private download directory.
- The chat screen loads a downloaded model and generates responses locally.
- The Android native build downloads the llama.cpp source during CMake configuration. The first build therefore needs internet access; model inference after installation and model download is local.

Android native compilation and runtime behavior still require successful CI and on-device verification. Do not treat an unverified build as a tested release.

## Build
- Android: open `android/` in Android Studio or use GitHub Actions.
- Windows: `python -m pip install -r windows/requirements.txt`, then `pyinstaller --clean --onefile --windowed --collect-all llama_cpp --name AI-STUDIO windows/main.py`.

## Automated builds
GitHub Actions runs on pushes to the default branch, manual dispatch, and version tags. APK and EXE are uploaded as workflow artifacts. A GitHub Release with both files is created for tags such as `v0.1.0`.

## Model licensing
Model weights are hosted by their respective publishers. Review each model's license and terms before use or redistribution. AI STUDIO downloads model files for the user; model weights are not bundled.

## AI-generated apps library

AI STUDIO includes a **My Apps / Приложения** section on Windows and Android. It reads generated app folders from:
- Windows: `%USERPROFILE%\\AI-STUDIO\\apps`
- Android: the app-private `files/apps` directory.

Each generated app should have its own folder and an optional `app.json` metadata file, for example:

```json
{
  "name": "Notes",
  "description": "A simple notes application",
  "platform": "Android",
  "status": "Build complete"
}
```

Place the resulting `.apk` or `.exe` in that same folder; the library detects the binary and displays its type. The current library UI is the catalogue/view layer. Natural-language project generation, remote APK/EXE compilation, and in-app binary installation/download are separate build-pipeline work and are not yet claimed as implemented.

## AI groups and task boards

Both app interfaces include a **Группы ИИ** workspace:
- create named groups;
- add model names as participants;
- post messages to the shared group chat;
- create tasks for the whole group or an individual participant;
- keep the Windows group workspace in `%USERPROFILE%\\AI-STUDIO\\groups.json`.

Current scope: group creation, member lists, task boards, and user-authored group messages are implemented as UI/workspace foundations. Autonomous model-to-model conversation, actual task execution/hand-off between separate model instances, and persistent Android group storage still require the multi-agent orchestration layer; they are not represented as completed functionality yet.
