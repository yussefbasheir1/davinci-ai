# ◈ Davinci — AI Game Design Platform

> Your local AI-powered game design companion. Build worlds, create characters, and design games with the help of a local AI model — no internet required.

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python)
![Tkinter](https://img.shields.io/badge/UI-Tkinter-informational?style=flat-square)
![Ollama](https://img.shields.io/badge/AI-Ollama-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

---

## What is Davinci?

Davinci is a full-featured desktop application for game designers. It combines a local AI assistant (powered by Ollama) with a structured project workspace — giving you a creative partner that helps you build game worlds, develop characters, generate ideas, and export a complete Game Design Document (GDD).

Everything runs locally. No subscriptions. No internet required for AI.

---

## Features

### 🏠 Project Management
- Create and manage multiple game projects
- Each project has isolated chat history, world data, characters, and ideas
- Project cards with genre, description, and last opened date

### 💬 AI Chat (Powered by Ollama)
- Chat with a local AI model (llama3.2, qwen2.5-coder, etc.)
- Full conversation history saved and restored between sessions
- Streaming-style responses with animated status indicator
- Web search via DuckDuckGo — AI can search the internet in real time
- Fetch content from trusted game dev sites (Unity, Godot, Unreal, Ren'Py docs)
- Paste any URL in chat — AI reads and summarizes it

### 🌍 World Builder
- Auto-populated from AI responses using structured tags
- 5 categories: Regions, Factions, History, Magic & Rules, Tone & Atmosphere
- Add, delete, and clear entries
- Persists to `world.json`

### 👤 Character Sheets
- 7 fields per character: Name & Role, Appearance, Personality, Backstory, Abilities, Relationships, Arc
- Auto-filled by AI or manually edited
- Multiple characters per project
- Persists to `characters.json`

### 💡 Idea Board
- Auto-saved ideas from AI responses
- Manual save via click
- Delete individual ideas or clear all
- Persists to `ideas.json`

### 📄 GDD Export
- One-click export of full Game Design Document as PDF
- Dark themed, professional layout
- Sections: World Building, Characters, Idea Board, Design Notes

### 📊 Visualizations
- 5 chart types: Character Relationships, Faction Hierarchy, Story Arc Timeline, Skill Tree, World Map
- Generated from your project data using Matplotlib and NetworkX

### 🎓 Learning Hub
- Separate learning chat for studying Python, Unity, C#, Spanish, and more
- Model selector (switch between general and coding specialist models)
- Trusted sites panel — click any site to fetch and summarize
- Persistent chat history across sessions

---

## Tech Stack

| Component | Technology |
|---|---|
| UI | Python Tkinter (custom dark theme) |
| AI | Ollama (local LLMs — llama3.2, qwen2.5-coder) |
| Web Search | DuckDuckGo Search API |
| Web Fetching | Requests + BeautifulSoup4 |
| PDF Export | ReportLab |
| Visualizations | Matplotlib + NetworkX |
| Data Storage | JSON files |
| Packaging | PyInstaller |

---

## Installation

### Prerequisites
- Python 3.10+
- [Ollama](https://ollama.com) installed and running
- At least one model pulled: `ollama pull llama3.2`

### Install Dependencies
```bash
pip install requests beautifulsoup4 duckduckgo-search reportlab matplotlib networkx pillow ollama
```

### Run
```bash
python davinci.py
```

### Package as .exe
```bash
pyinstaller --onefile --windowed --add-data "gdd_export.py;." --add-data "visuals.py;." davinci.py
```

---

## Project Structure

```
davinci/
├── davinci.py          # Main application
├── gdd_export.py       # PDF GDD generator
├── visuals.py          # Chart generators
└── projects/           # Auto-created on first run
    └── my_project/
        ├── chat_history.json
        ├── world.json
        ├── characters.json
        └── ideas.json
```

---

## Screenshots

> Dashboard with project cards, cyberpunk dark theme, AI chat with world builder panel

---

## Roadmap

- [ ] Streaming AI responses
- [ ] Model switcher in project workspace
- [ ] RAG with Unity/Godot documentation
- [ ] Export individual character sheets as PDF
- [ ] Project notes scratchpad

---

## Author

**Yussef Bashir** — Computer Science Graduate, Digital Media Technology
Cairo, Egypt | yussefbasheir1912@gmail.com

---

## License

MIT License — free to use, modify, and distribute.
