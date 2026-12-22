# AI STUDIO

AI STUDIO is an Android-first model manager with a companion Windows desktop app.

## What it does
- Browse a built-in catalog of open-weight GGUF models.
- Download model files directly inside the app (no browser/site hand-off).
- Keep downloaded models on-device and make them available offline.
- Show model size and download status.
- Windows companion app is built as an executable.

## Current implementation status
The starter version implements the in-app catalog and direct model downloads. Local inference is not yet integrated; a downloaded GGUF file is not, by itself, a running model. The next milestone is integrating a compatible llama.cpp runtime and device capability checks.

## Build
- Android: open `android/` in Android Studio and build the app.
- Windows: run `python -m pip install -r windows/requirements.txt`, then `pyinstaller --onefile --windowed --name AI-STUDIO windows/main.py`.

## Releases
GitHub Actions builds the Android APK and Windows EXE when a version tag such as `v0.1.0` is pushed. Release assets are attached to the GitHub Release.

## Model licensing
Model weights are hosted by their respective publishers. Check each model's license and terms before downloading or redistributing it. AI STUDIO downloads model files for the user; it does not bundle model weights.
