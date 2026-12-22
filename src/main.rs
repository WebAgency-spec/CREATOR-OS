use eframe::egui;
use serde::{Deserialize, Serialize};
use std::{
    fs,
    path::PathBuf,
    sync::mpsc::{self, Receiver},
    thread,
};

const BG: egui::Color32 = egui::Color32::from_rgb(12, 15, 22);
const PANEL: egui::Color32 = egui::Color32::from_rgb(19, 24, 34);
const MUTED: egui::Color32 = egui::Color32::from_rgb(143, 154, 174);
const ACCENT: egui::Color32 = egui::Color32::from_rgb(119, 105, 255);
const GROQ_MODEL: &str = "openai/gpt-oss-120b";

#[derive(Default, Serialize, Deserialize)]
struct Settings {
    groq_api_key: String,
}

#[derive(PartialEq, Clone, Copy)]
enum Page {
    Home,
    Studio,
    Calendar,
    Library,
    Settings,
}

impl Page {
    fn label(self) -> &'static str {
        match self {
            Self::Home => "Overview",
            Self::Studio => "AI Studio",
            Self::Calendar => "Content planner",
            Self::Library => "Ideas library",
            Self::Settings => "Settings",
        }
    }
}

struct CreatorApp {
    page: Page,
    settings: Settings,
    prompt: String,
    generated: String,
    status: String,
    busy: bool,
    receiver: Option<Receiver<Result<String, String>>>,
    draft_title: String,
    draft_platform: String,
    drafts: Vec<String>,
}

impl Default for CreatorApp {
    fn default() -> Self {
        let settings = load_settings();
        Self {
            page: Page::Home,
            settings,
            prompt: String::new(),
            generated: String::new(),
            status: "Ready when you are.".into(),
            busy: false,
            receiver: None,
            draft_title: String::new(),
            draft_platform: "Instagram".into(),
            drafts: load_drafts(),
        }
    }
}

fn config_path() -> Option<PathBuf> {
    let root = std::env::var_os("APPDATA").map(PathBuf::from)?;
    Some(root.join("CreatorOS").join("config.json"))
}

fn drafts_path() -> Option<PathBuf> {
    let root = std::env::var_os("APPDATA").map(PathBuf::from)?;
    Some(root.join("CreatorOS").join("drafts.json"))
}

fn load_drafts() -> Vec<String> {
    drafts_path()
        .and_then(|p| fs::read_to_string(p).ok())
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default()
}

fn save_drafts(drafts: &[String]) -> Result<(), String> {
    let path = drafts_path().ok_or("Windows APPDATA folder was not found")?;
    let parent = path.parent().ok_or("Invalid drafts path")?;
    fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    let json = serde_json::to_string_pretty(drafts).map_err(|e| e.to_string())?;
    fs::write(path, json).map_err(|e| e.to_string())
}

fn load_settings() -> Settings {
    config_path()
        .and_then(|p| fs::read_to_string(p).ok())
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default()
}

fn save_settings(settings: &Settings) -> Result<(), String> {
    let path = config_path().ok_or("Windows APPDATA folder was not found")?;
    let parent = path.parent().ok_or("Invalid settings path")?;
    fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    let json = serde_json::to_string_pretty(settings).map_err(|e| e.to_string())?;
    fs::write(path, json).map_err(|e| e.to_string())
}

fn generate_script(api_key: String, prompt: String) -> Result<String, String> {
    let client = reqwest::blocking::Client::new();
    let body = serde_json::json!({
        "model": GROQ_MODEL,
        "temperature": 0.8,
        "messages": [
            {
                "role": "system",
                "content": "You are Creator OS, a practical content strategist for independent creators. Write clear, engaging, platform-aware content. Avoid fake claims, engagement bait, and generic filler. Structure scripts with a hook, main beats, and a closing call to action when appropriate."
            },
            { "role": "user", "content": prompt }
        ]
    });

    let response = client
        .post("https://api.groq.com/openai/v1/chat/completions")
        .bearer_auth(api_key)
        .json(&body)
        .send()
        .map_err(|e| format!("Network error: {e}"))?;

    let status = response.status();
    let data: serde_json::Value = response.json().map_err(|e| format!("Invalid API response: {e}"))?;
    if !status.is_success() {
        let message = data["error"]["message"].as_str().unwrap_or("Groq request failed");
        return Err(format!("Groq ({status}): {message}"));
    }

    data["choices"][0]["message"]["content"]
        .as_str()
        .map(str::to_owned)
        .ok_or_else(|| "The AI returned an empty response.".to_string())
}

impl CreatorApp {
    fn nav_button(&mut self, ui: &mut egui::Ui, page: Page, icon: &str) {
        let selected = self.page == page;
        let text = format!("{icon}   {}", page.label());
        let button = egui::Button::new(egui::RichText::new(text).color(if selected {
            egui::Color32::WHITE
        } else {
            MUTED
        }))
        .fill(if selected { egui::Color32::from_rgb(43, 43, 76) } else { PANEL })
        .corner_radius(9)
        .min_size(egui::vec2(190.0, 39.0));
        if ui.add(button).clicked() {
            self.page = page;
        }
    }

    fn section_title(ui: &mut egui::Ui, title: &str, subtitle: &str) {
        ui.label(egui::RichText::new(title).size(25.0).strong().color(egui::Color32::WHITE));
        ui.add_space(4.0);
        ui.label(egui::RichText::new(subtitle).size(13.0).color(MUTED));
        ui.add_space(20.0);
    }

    fn card<R>(ui: &mut egui::Ui, add: impl FnOnce(&mut egui::Ui) -> R) -> R {
        egui::Frame::new()
            .fill(PANEL)
            .stroke(egui::Stroke::new(1.0, egui::Color32::from_rgb(39, 46, 61)))
            .corner_radius(13)
            .inner_margin(egui::Margin::same(17))
            .show(ui, add)
            .inner
    }

    fn start_generation(&mut self) {
        if self.settings.groq_api_key.trim().is_empty() {
            self.status = "Add your Groq API key in Settings first.".into();
            self.page = Page::Settings;
            return;
        }
        if self.prompt.trim().is_empty() {
            self.status = "Describe the content you want to create first.".into();
            return;
        }

        let (tx, rx) = mpsc::channel();
        let key = self.settings.groq_api_key.clone();
        let prompt = self.prompt.clone();
        thread::spawn(move || {
            let result = generate_script(key, prompt);
            let _ = tx.send(result);
        });
        self.receiver = Some(rx);
        self.busy = true;
        self.status = "Creator OS is thinking…".into();
    }

    fn home(&mut self, ui: &mut egui::Ui) {
        Self::section_title(ui, "Your creator workspace", "One place to plan, write, and prepare your content.");
        ui.horizontal_wrapped(|ui| {
            Self::card(ui, |ui| {
                ui.label(egui::RichText::new("01").color(ACCENT).strong());
                ui.add_space(8.0);
                ui.label(egui::RichText::new("AI scripts").size(19.0).strong());
                ui.label(egui::RichText::new("Turn a rough idea into a ready-to-edit script.").color(MUTED));
                ui.add_space(12.0);
                if ui.button("Open AI Studio  →").clicked() { self.page = Page::Studio; }
            });
            Self::card(ui, |ui| {
                ui.label(egui::RichText::new("02").color(ACCENT).strong());
                ui.add_space(8.0);
                ui.label(egui::RichText::new("Content planner").size(19.0).strong());
                ui.label(egui::RichText::new("Keep upcoming posts and drafts in view.").color(MUTED));
                ui.add_space(12.0);
                if ui.button("Open planner  →").clicked() { self.page = Page::Calendar; }
            });
            Self::card(ui, |ui| {
                ui.label(egui::RichText::new("03").color(ACCENT).strong());
                ui.add_space(8.0);
                ui.label(egui::RichText::new("Ideas library").size(19.0).strong());
                ui.label(egui::RichText::new("A home for your next good idea.").color(MUTED));
                ui.add_space(12.0);
                if ui.button("Explore ideas  →").clicked() { self.page = Page::Library; }
            });
        });
        ui.add_space(18.0);
        Self::card(ui, |ui| {
            ui.label(egui::RichText::new("YOUR WORKFLOW").size(11.0).strong().color(MUTED));
            ui.add_space(9.0);
            ui.label("Idea  →  Script  →  Edit  →  Review  →  Publish");
            ui.add_space(7.0);
            ui.label(egui::RichText::new("Publishing and desktop actions will require your approval before they happen.").color(MUTED));
        });
    }

    fn studio(&mut self, ui: &mut egui::Ui) {
        Self::section_title(ui, "AI Studio", "Give the assistant a brief. Get a useful first draft.");
        Self::card(ui, |ui| {
            ui.label(egui::RichText::new("WHAT ARE WE MAKING?").size(11.0).strong().color(MUTED));
            ui.add_space(8.0);
            ui.add(egui::TextEdit::multiline(&mut self.prompt)
                .hint_text("Example: Write a 45-second Instagram Reel script about 3 useful Windows shortcuts. Audience: students. Tone: energetic, clear, not cringe.")
                .desired_rows(5)
                .desired_width(f32::INFINITY));
            ui.add_space(12.0);
            ui.horizontal(|ui| {
                if ui.add_enabled(!self.busy, egui::Button::new(egui::RichText::new(if self.busy { "Generating…" } else { "✦  Generate draft" }).strong().color(egui::Color32::WHITE).size(14.0)).fill(ACCENT).corner_radius(8)).clicked() {
                    self.start_generation();
                }
                ui.label(egui::RichText::new(&self.status).color(MUTED).size(12.0));
            });
        });
        ui.add_space(14.0);
        Self::card(ui, |ui| {
            ui.horizontal(|ui| {
                ui.label(egui::RichText::new("YOUR DRAFT").size(11.0).strong().color(MUTED));
                if ui.button("Clear").clicked() { self.generated.clear(); }
            });
            ui.add_space(8.0);
            ui.add(egui::TextEdit::multiline(&mut self.generated)
                .hint_text("Your generated script will appear here. You can edit it freely.")
                .desired_rows(14)
                .desired_width(f32::INFINITY));
            ui.add_space(8.0);
            if ui.add_enabled(!self.generated.trim().is_empty(), egui::Button::new("＋  Save script to planner")).clicked() {
                let title = self.generated.lines().next().unwrap_or("AI-generated script").trim();
                let preview = if title.chars().count() > 90 {
                    title.chars().take(90).collect::<String>()
                } else {
                    title.to_string()
                };
                self.drafts.push(format!("{}  ·  {}", self.draft_platform, preview));
                self.status = match save_drafts(&self.drafts) {
                    Ok(()) => "Script saved to your local planner.".into(),
                    Err(e) => format!("Draft created, but could not save it: {e}"),
                };
            }
        });
    }

    fn planner(&mut self, ui: &mut egui::Ui) {
        Self::section_title(ui, "Content planner", "Capture what you intend to publish. Nothing is posted automatically.");
        Self::card(ui, |ui| {
            ui.label(egui::RichText::new("NEW CONTENT DRAFT").size(11.0).strong().color(MUTED));
            ui.add_space(8.0);
            ui.add(egui::TextEdit::singleline(&mut self.draft_title).hint_text("Post or video idea…").desired_width(f32::INFINITY));
            ui.add_space(8.0);
            egui::ComboBox::from_label("Platform")
                .selected_text(&self.draft_platform)
                .show_ui(ui, |ui| {
                    for p in ["Instagram", "YouTube", "TikTok", "Other"] {
                        ui.selectable_value(&mut self.draft_platform, p.to_string(), p);
                    }
                });
            if ui.button("＋  Save draft").clicked() && !self.draft_title.trim().is_empty() {
                self.drafts.push(format!("{}  ·  {}", self.draft_platform, self.draft_title.trim()));
                self.status = match save_drafts(&self.drafts) {
                    Ok(()) => "Draft saved on this computer.".into(),
                    Err(e) => format!("Draft added for this session, but could not save it: {e}"),
                };
                self.draft_title.clear();
            }
        });
        ui.add_space(14.0);
        Self::card(ui, |ui| {
            ui.label(egui::RichText::new(format!("SAVED DRAFTS  ·  {}", self.drafts.len())).size(11.0).strong().color(MUTED));
            ui.add_space(8.0);
            if self.drafts.is_empty() {
                ui.label(egui::RichText::new("No drafts yet. Add your next post idea above.").color(MUTED));
            } else {
                for (i, draft) in self.drafts.iter().enumerate() {
                    ui.horizontal(|ui| {
                        ui.label(egui::RichText::new(format!("{:02}", i + 1)).color(ACCENT));
                        ui.label(draft);
                    });
                }
            }
        });
    }

    fn library(&mut self, ui: &mut egui::Ui) {
        Self::section_title(ui, "Ideas library", "A few prompts to get the creative gears moving.");
        for (title, desc) in [
            ("Teach something tiny", "A quick tutorial that solves one annoying problem."),
            ("Behind the scenes", "Show how a project went from rough idea to finished result."),
            ("One tool worth knowing", "Introduce a genuinely useful app, shortcut, or website."),
            ("Myth vs. reality", "Take a common tech assumption and test it."),
        ] {
            Self::card(ui, |ui| {
                ui.label(egui::RichText::new(title).size(17.0).strong());
                ui.label(egui::RichText::new(desc).color(MUTED));
                ui.add_space(6.0);
            });
            ui.add_space(8.0);
        }
    }

    fn settings_page(&mut self, ui: &mut egui::Ui) {
        Self::section_title(ui, "Settings", "Connect the AI engine. Your key stays on this computer.");
        Self::card(ui, |ui| {
            ui.label(egui::RichText::new("GROQ API KEY").size(11.0).strong().color(MUTED));
            ui.add_space(8.0);
            ui.add(egui::TextEdit::singleline(&mut self.settings.groq_api_key)
                .password(true)
                .hint_text("Paste your Groq API key")
                .desired_width(f32::INFINITY));
            ui.add_space(10.0);
            if ui.button("Save settings").clicked() {
                self.status = match save_settings(&self.settings) {
                    Ok(()) => "Settings saved locally.".into(),
                    Err(e) => format!("Could not save settings: {e}"),
                };
            }
            ui.add_space(6.0);
            ui.label(egui::RichText::new("The key is stored in %APPDATA%\\CreatorOS\\config.json. It is not written into the source code or GitHub repository.").size(12.0).color(MUTED));
            ui.label(egui::RichText::new(format!("AI model: {GROQ_MODEL}")).size(12.0).color(MUTED));
        });
    }
}

impl eframe::App for CreatorApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        if let Some(rx) = &self.receiver {
            if let Ok(result) = rx.try_recv() {
                match result {
                    Ok(text) => {
                        self.generated = text;
                        self.status = "Draft generated. Make it yours.".into();
                    }
                    Err(error) => self.status = error,
                }
                self.busy = false;
                self.receiver = None;
            }
        }

        egui::SidePanel::left("sidebar")
            .exact_width(225.0)
            .frame(egui::Frame::new().fill(BG).inner_margin(egui::Margin::same(16)))
            .show(ctx, |ui| {
                ui.add_space(7.0);
                ui.horizontal(|ui| {
                    ui.label(egui::RichText::new("✦").size(25.0).color(ACCENT).strong());
                    ui.label(egui::RichText::new("CREATOR OS").size(17.0).strong().color(egui::Color32::WHITE));
                });
                ui.label(egui::RichText::new("THE CREATOR WORKSPACE").size(9.0).color(MUTED));
                ui.add_space(28.0);
                self.nav_button(ui, Page::Home, "⌂");
                ui.add_space(5.0);
                self.nav_button(ui, Page::Studio, "✦");
                ui.add_space(5.0);
                self.nav_button(ui, Page::Calendar, "▦");
                ui.add_space(5.0);
                self.nav_button(ui, Page::Library, "◇");
                ui.add_space(5.0);
                self.nav_button(ui, Page::Settings, "⚙");
                ui.with_layout(egui::Layout::bottom_up(egui::Align::Min), |ui| {
                    ui.label(egui::RichText::new("LOCAL DESKTOP BUILD  ·  0.1.0").size(9.0).color(MUTED));
                    ui.label(egui::RichText::new("Made for creators, not clicks.").size(10.0).color(MUTED));
                });
            });

        egui::CentralPanel::default()
            .frame(egui::Frame::new().fill(BG).inner_margin(egui::Margin { left: 26, right: 26, top: 24, bottom: 24 }))
            .show(ctx, |ui| {
                ui.horizontal(|ui| {
                    ui.label(egui::RichText::new(self.page.label()).size(12.0).color(MUTED));
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        let connected = !self.settings.groq_api_key.is_empty();
                        let color = if connected { egui::Color32::from_rgb(94, 201, 147) } else { MUTED };
                        ui.label(egui::RichText::new(if connected { "● AI KEY SAVED" } else { "○ AI NOT CONNECTED" }).size(10.0).color(color));
                    });
                });
                ui.add_space(22.0);
                egui::ScrollArea::vertical().show(ui, |ui| {
                    match self.page {
                        Page::Home => self.home(ui),
                        Page::Studio => self.studio(ui),
                        Page::Calendar => self.planner(ui),
                        Page::Library => self.library(ui),
                        Page::Settings => self.settings_page(ui),
                    }
                });
            });

        if self.busy { ctx.request_repaint_after(std::time::Duration::from_millis(100)); }
    }
}

fn main() -> eframe::Result<()> {
    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([1120.0, 760.0])
            .with_min_inner_size([850.0, 600.0])
            .with_title("CREATOR OS"),
        ..Default::default()
    };
    eframe::run_native("CREATOR OS", options, Box::new(|_cc| Ok(Box::new(CreatorApp::default()))))
}
