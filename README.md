# CREATOR OS

A native Windows desktop creator workspace built with **Python + PySide6**. This is a real desktop app, not a website or Electron wrapper.

## Features in this build

- Dark native desktop interface: Overview, AI Studio, Content Planner, Ideas Library and Settings.
- Groq-powered content generation using the Chat Completions API.
- Editable AI output, copy-to-clipboard and save-to-planner actions.
- Local persistent drafts and API settings.

## Download

Open the repository's **Actions** tab, select the latest successful **Windows Python build**, and download the `Creator-OS-Windows-x64` artifact. Extract the ZIP and run `CreatorOS.exe`.

## Run from source

Install Python 3.10+ and run:

```cmd
python -m pip install -r requirements.txt
python main.py
```

## Connect Groq

1. Create an API key at https://console.groq.com/keys
2. Open Creator OS → Settings.
3. Paste the key, choose **Save API key**, then **Test connection**.
4. Open AI Studio and describe the content you want.

The key is stored locally at `%APPDATA%\CreatorOS\config.json`. Drafts are stored at `%APPDATA%\CreatorOS\drafts.json`. The key is not embedded in the executable or committed to GitHub. It is sent to Groq only when you request generation or test the connection.

## Not implemented yet

Desktop automation, media searching, Clipchamp editing, reminders and social publishing are future modules. Public publishing will require a visible review-and-confirm step. The model is accessed through Groq's API; it is not being trained.
