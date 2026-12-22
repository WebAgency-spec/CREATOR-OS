# CREATOR OS

A native desktop creator workspace built with Rust, eframe, and egui. This is a Windows-first desktop application — **not a website or Electron wrapper**.

## What works in this prototype

- Native desktop shell with Overview, AI Studio, Content Planner, Ideas Library, and Settings.
- Groq-powered script generation using the Chat Completions API.
- API key entry and local settings storage.
- Editable AI output.
- Save generated scripts and manual ideas to a local content planner.
- Drafts persist between launches on the same Windows account.

## Run on Windows

Install the stable Rust toolchain, then open this repository folder in VS Code or CMD and run:

```cmd
cargo run
```

The first build downloads Rust dependencies. Later builds reuse Cargo's cache.

## Local data and API key

The app stores its settings and draft list under:

```text
%APPDATA%\CreatorOS\config.json
%APPDATA%\CreatorOS\drafts.json
```

Enter the Groq API key inside the app's Settings page. Never paste a real key into source code, issues, screenshots, or GitHub. The app sends prompts to Groq when you explicitly generate a script.

## Current limits

- The planner is a local draft list, not a calendar sync or notification service yet.
- The app does not control the desktop, upload media, or publish posts yet.
- Social publishing and desktop actions are planned as permissioned workflows with a visible review-and-confirm step before any public action.
- The AI model is called through its API; it is not being trained.

## Roadmap

1. Native desktop foundation and Groq AI Studio.
2. Persistent drafts and creator profiles.
3. Content calendar and reminders.
4. Permissioned local desktop agent for file discovery and editing workflows.
5. Platform integrations using official APIs where available.
6. Review-and-confirm publishing workflow.

## Project status

Early prototype — UI, Groq script generation, local settings, and persistent draft planning are implemented. Desktop automation and publishing are not implemented yet.
