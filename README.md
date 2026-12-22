# AI STUDIO

AI STUDIO is an Android-first desktop companion project for downloading and managing open-weight GGUF language models.

## Current features
- Model catalog with compact starter models.
- Downloads begin inside the application; no browser hand-off.
- Windows model files are saved to `%USERPROFILE%\\AI-STUDIO\\models`.
- Windows downloads run in the background with progress shown in the GUI.
- Windows executable is packaged with PyInstaller's `--windowed` option, so it does not open a CMD window.
- Android downloads use Android DownloadManager and are stored in the app's private external-files directory.

## Important status
This repository currently provides the model catalog and download manager. **Local AI inference/chat is not yet implemented.** Downloading a GGUF file does not mean the model can already answer prompts. The next engineering milestone is integrating llama.cpp on Windows and Android, then adding real chat, model loading/unloading, memory checks, and multi-model conversations. Do not rely on the app as an offline chatbot until that integration is complete.

The listed Hugging Face model URLs are example sources and should be tested in CI/device testing before treating downloads as verified.

## Build
- Android: open `android/` in Android Studio, or use the GitHub Actions workflow.
- Windows: `python -m pip install -r windows/requirements.txt`, then `pyinstaller --clean --onefile --windowed --name AI-STUDIO windows/main.py`.

## Automated builds
GitHub Actions runs on pushes to the default branch, manual dispatch, and version tags. APK and EXE are uploaded as workflow artifacts. A GitHub Release with both files is created for tags such as `v0.1.0`.

## Model licensing
Model weights are hosted by their respective publishers. Review each model's license and terms before use or redistribution. AI STUDIO does not bundle model weights.
