# CREATOR OS

A native desktop workspace for creators, built with Rust and egui.

## Current prototype

- Native Windows/Linux desktop UI (not a web app)
- Overview dashboard
- AI Studio for script generation through the Groq Chat Completions API
- Local content draft planner
- Starter ideas library
- Local settings storage for the Groq API key

## Requirements

- Rust stable toolchain
- A working system graphics stack
- A Groq API key for AI script generation

## Run

```bash
cargo run
```

On Windows, the app stores its settings at:

`%APPDATA%\CreatorOS\config.json`

The API key is entered in the app's Settings screen. It is not embedded in the source code and should never be committed to GitHub.

## Roadmap

1. Native desktop foundation and AI script studio
2. Persistent projects, drafts, and creator profiles
3. Content calendar and reminders
4. Permissioned local desktop agent for file discovery and editing workflows
5. Platform integrations using official APIs where available
6. Review-and-confirm publishing workflow

Desktop actions and public publishing must remain user-authorized. The app will show the target account, media, caption, and other details for approval before publishing.

## Status

Early prototype. Social publishing, desktop automation, notifications, and persistent draft storage are not implemented yet.
