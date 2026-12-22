# AI STUDIO

AI STUDIO is an Android-first model library with a Windows desktop companion.

## Windows
- Browse and download GGUF models inside the application.
- Load a downloaded GGUF file into the bundled CPU inference runtime (llama-cpp-python).
- Chat locally; inference does not require an API key or internet connection once the model is downloaded.
- Model downloads and inference run in background workers; progress and errors are shown in the GUI.
- The executable is packaged with PyInstaller `--windowed`; no CMD window is opened.

Windows model files are stored in `%USERPROFILE%\\AI-STUDIO\\models`. The initial small models are intended for low-resource testing; actual speed and memory use depend on the computer.

## Android
The Android app currently provides the model catalog and in-app downloads. **Android local inference is not integrated yet.** The Android chat tab must not be described as a working offline model runner until a native llama.cpp Android runtime is added and tested.

## Build
- Android: open `android/` in Android Studio or use GitHub Actions.
- Windows: `python -m pip install -r windows/requirements.txt`, then `pyinstaller --clean --onefile --windowed --collect-all llama_cpp --name AI-STUDIO windows/main.py`.

## Automated builds
GitHub Actions runs on pushes to the default branch, manual dispatch, and version tags. APK and EXE are uploaded as workflow artifacts. A GitHub Release with both files is created for tags such as `v0.1.0`.

## Model licensing
Model weights are hosted by their respective publishers. Review each model's license and terms before use or redistribution. AI STUDIO downloads model files for the user; model weights are not bundled.
