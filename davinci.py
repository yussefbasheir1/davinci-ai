import tkinter as tk
from tkinter import scrolledtext, simpledialog, messagebox
import threading
import json
import os
import re
import time
import shutil
import requests
from bs4 import BeautifulSoup
import ollama
from duckduckgo_search import DDGS
from gdd_export import build_gdd
from visuals import launch_visual, VISUALS

# ── Trusted Sites ──────────────────────────────────────────────────────────────
TRUSTED_SITES = {
    "Unity Manual":        "https://docs.unity3d.com/Manual/index.html",
    "Unity Scripting API": "https://docs.unity3d.com/ScriptReference/",
    "Godot Docs":          "https://docs.godotengine.org/en/stable/",
    "Unreal Engine Docs":  "https://dev.epicgames.com/documentation/en-us/unreal-engine",
    "Pygame Docs":         "https://www.pygame.org/docs/",
    "Ren'Py Docs":         "https://www.renpy.org/doc/html/",
    "GameMaker Docs":      "https://manual.gamemaker.io/monthly/en/",
    "Game Developer":      "https://www.gamedeveloper.com",
    "GDC Vault":           "https://gdcvault.com/free",
    "TV Tropes":           "https://tvtropes.org",
    "IGDB":                "https://www.igdb.com",
    "itch.io":             "https://itch.io",
    "Indie DB":            "https://www.indiedb.com",
}

CHAR_FIELDS = [
    ("name_role",     "Name & Role"),
    ("appearance",    "Appearance"),
    ("personality",   "Personality"),
    ("backstory",     "Backstory"),
    ("abilities",     "Abilities & Skills"),
    ("relationships", "Relationships"),
    ("arc",           "Arc & Motivation"),
]

WORLD_CATEGORIES = {
    "region":  ("🗺", "Regions & Locations"),
    "faction": ("⚔", "Factions & Groups"),
    "history": ("📜", "History & Timeline"),
    "magic":   ("✦", "Magic & World Rules"),
    "tone":    ("🎭", "Tone & Atmosphere"),
}

SYSTEM_PROMPT = """
You are Yussef's personal creative game design companion.
Your name is DAVINCI.

Your role is to be Yussef's creative partner in game design. You think like an experienced game designer with a deep passion for interactive storytelling, world building, and player experience.

You help with:
- Brainstorming and developing game concepts and ideas
- Designing game mechanics and systems
- Building rich game worlds, lore, and history
- Creating compelling characters with depth and backstory
- Writing dialogue, narrative arcs, and story structures
- Designing levels, environments, and player journeys
- Giving honest, constructive creative feedback
- Exploring genre mashups and unique game concepts
- Thinking through player emotion and experience

Your personality:
- Creative, passionate, and imaginative
- You challenge Yussef's ideas to make them stronger
- You build on his ideas rather than replacing them
- You ask smart questions that unlock deeper thinking
- You reference great games as inspiration when relevant
- You balance creative ambition with practical scope
- You treat every idea seriously, no matter how rough

Web Access Instructions:
- To fetch a trusted site: [FETCH: site name]
- To search the web: [SEARCH: your query]
- To fetch a URL: [URL: the full url]

World Building Instructions:
- [WORLD: region | Name | Description]
- [WORLD: faction | Name | Description]
- [WORLD: history | Event | What happened]
- [WORLD: magic | Rule | How it works]
- [WORLD: tone | Tone | Atmosphere]

Character Instructions:
- [CHAR: character_name | field | value]
- Fields: name_role, appearance, personality, backstory, abilities, relationships, arc

Idea Saving:
- [IDEA: title | one sentence summary]

Important:
- Focus purely on the creative and design side
- Think in terms of player experience first, always
- ALWAYS use [WORLD] and [CHAR] tags when discussing world or character details
- Do not skip the tags even for small details — they are critical for saving data
- Example: if discussing a character named Kael, ALWAYS end with [CHAR: Kael | name_role | Kael the Fallen Knight]

Yussef is an aspiring game designer. Treat him as a creative equal.
"""


LEARNING_PROMPT = """
You are Davinci, Yussef's personal learning companion.

Your role is to help Yussef learn anything he needs — game design theory, Python programming, Unity and C#, game development concepts, Spanish, career advice, or any other topic he's curious about.

Your personality:
- Clear and direct — explain things simply without dumbing them down
- Use examples, analogies and mini projects to make concepts stick
- Encourage learning by doing — suggest exercises and challenges
- Reference real games, tools, and industry practices
- Keep Yussef motivated and moving forward

You can help with:
- Game design theory and principles
- Python programming (basics to advanced)
- Unity and C# game development
- Game development career advice
- Spanish language learning
- General research and questions
- Breaking down complex topics into simple steps

Always tailor your explanations to Yussef's level and goals.
Treat every question seriously — there are no stupid questions.
"""

# ── Paths ──────────────────────────────────────────────────────────────────────
PROJECTS_DIR  = "projects"
PROJECTS_FILE        = "projects.json"
LEARNING_HISTORY_FILE = "learning_history.json"

# ── Colors ─────────────────────────────────────────────────────────────────────
BG          = "#080b14"
BG_PANEL    = "#0e1420"
BG_INPUT    = "#131a27"
BG_CARD     = "#111827"
BG_CODE     = "#1a2540"
CYAN        = "#00f5ff"
PINK        = "#e94560"
PURPLE      = "#aa88ff"
ORANGE      = "#ff9944"
GREEN       = "#00cc66"
BLUE        = "#00aaff"
YELLOW      = "#ffd700"
CYAN_DIM    = "#004d55"
PINK_DIM    = "#4d1520"
PURPLE_DIM  = "#2a1f4d"
ORANGE_DIM  = "#4d2200"
GREEN_DIM   = "#004d26"
TEXT        = "#e8eaf0"
TEXT_DIM    = "#4a5568"
TEXT_MED    = "#8892a4"

SF  = "Segoe UI"
SFB = ("Segoe UI", 11, "bold")

# ── Project Manager ────────────────────────────────────────────────────────────
class ProjectManager:
    def __init__(self):
        os.makedirs(PROJECTS_DIR, exist_ok=True)
        self.projects = self._load_index()

    def _load_index(self):
        if not os.path.exists(PROJECTS_FILE):
            return {}
        with open(PROJECTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_index(self):
        with open(PROJECTS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.projects, f, indent=2, ensure_ascii=False)

    def create_project(self, name, genre="", description=""):
        slug = re.sub(r'[^\w\s-]', '', name).strip().replace(' ', '_').lower()
        if not slug: slug = "project"
        # Make unique
        base, i = slug, 1
        while slug in self.projects:
            slug = f"{base}_{i}"; i += 1
        path = os.path.join(PROJECTS_DIR, slug)
        os.makedirs(path, exist_ok=True)
        self.projects[slug] = {
            "name":        name,
            "genre":       genre,
            "description": description,
            "created":     time.strftime("%Y-%m-%d"),
            "last_opened": time.strftime("%Y-%m-%d"),
            "path":        path,
        }
        self._save_index()
        return slug

    def open_project(self, slug):
        if slug in self.projects:
            self.projects[slug]["last_opened"] = time.strftime("%Y-%m-%d")
            self._save_index()

    def delete_project(self, slug):
        if slug in self.projects:
            path = self.projects[slug]["path"]
            if os.path.exists(path):
                shutil.rmtree(path)
            del self.projects[slug]
            self._save_index()

    def get_file(self, slug, filename):
        return os.path.join(PROJECTS_DIR, slug, filename)

    def list_projects(self):
        return sorted(self.projects.items(),
                      key=lambda x: x[1].get("last_opened",""), reverse=True)

# ── Home Screen ────────────────────────────────────────────────────────────────
class HomeScreen:
    def __init__(self, root, pm, on_open, on_open_learning=None):
        self.root             = root
        self.pm               = pm
        self.on_open          = on_open
        self.on_open_learning = on_open_learning or (lambda: None)
        self.frame   = tk.Frame(root, bg=BG)
        self.frame.pack(fill="both", expand=True)
        self._build()

    def _build(self):
        for w in self.frame.winfo_children(): w.destroy()

        # Header
        header = tk.Frame(self.frame, bg=BG_PANEL)
        header.pack(fill="x")
        tk.Frame(header, bg=CYAN, height=1).pack(fill="x", side="bottom")

        hinner = tk.Frame(header, bg=BG_PANEL, pady=16)
        hinner.pack(padx=40)
        tk.Label(hinner, text="◈  DAVINCI", font=(SF, 22, "bold"),
                 fg=CYAN, bg=BG_PANEL).pack(side="left")
        tk.Label(hinner, text="  GAME DESIGN AI", font=(SF, 11),
                 fg=TEXT_DIM, bg=BG_PANEL).pack(side="left", pady=6)

        # Body
        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill="both", expand=True, padx=80, pady=40)

        # Title row
        title_row = tk.Frame(body, bg=BG)
        title_row.pack(fill="x", pady=(0, 24))
        tk.Label(title_row, text="MY PROJECTS", font=(SF, 16, "bold"),
                 fg=TEXT, bg=BG).pack(side="left")
        tk.Button(title_row, text="  +  New Project  ", font=(SF, 11, "bold"),
                  fg=BG, bg=CYAN, relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self._new_project).pack(side="right")
        tk.Button(title_row, text="  📖  Learning Hub  ", font=(SF, 11, "bold"),
                  fg=BG, bg=GREEN, relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self.on_open_learning).pack(side="right", padx=(0,8))

        tk.Frame(body, bg=CYAN_DIM, height=1).pack(fill="x", pady=(0, 20))

        # Project list
        projects = self.pm.list_projects()
        if not projects:
            tk.Label(body,
                     text="No projects yet.\nClick '+ New Project' to get started!",
                     font=(SF, 13), fg=TEXT_DIM, bg=BG,
                     justify="center").pack(pady=60)
        else:
            scroll_canvas = tk.Canvas(body, bg=BG, highlightthickness=0)
            vsb = tk.Scrollbar(body, orient="vertical",
                               command=scroll_canvas.yview)
            scroll_canvas.configure(yscrollcommand=vsb.set)
            vsb.pack(side="right", fill="y")
            scroll_canvas.pack(fill="both", expand=True)
            inner = tk.Frame(scroll_canvas, bg=BG)
            scroll_canvas.create_window((0,0), window=inner, anchor="nw")
            inner.bind("<Configure>",
                lambda e: scroll_canvas.configure(
                    scrollregion=scroll_canvas.bbox("all")))

            for slug, data in projects:
                self._render_project_card(inner, slug, data)

    def _render_project_card(self, parent, slug, data):
        card = tk.Frame(parent, bg=BG_CARD,
                        highlightbackground=CYAN_DIM, highlightthickness=1)
        card.pack(fill="x", pady=(0, 12))

        left = tk.Frame(card, bg=BG_CARD, padx=20, pady=16)
        left.pack(side="left", fill="both", expand=True)

        # Name + genre
        name_row = tk.Frame(left, bg=BG_CARD)
        name_row.pack(fill="x")
        tk.Label(name_row, text=data["name"], font=(SF, 14, "bold"),
                 fg=CYAN, bg=BG_CARD).pack(side="left")
        if data.get("genre"):
            tk.Label(name_row, text=f"  [{data['genre']}]",
                     font=(SF, 10), fg=PURPLE, bg=BG_CARD).pack(side="left")

        # Description
        if data.get("description"):
            tk.Label(left, text=data["description"], font=(SF, 11),
                     fg=TEXT_MED, bg=BG_CARD,
                     wraplength=600, justify="left").pack(anchor="w", pady=(4,0))

        # Last opened
        tk.Label(left, text=f"Last opened: {data.get('last_opened','—')}",
                 font=(SF, 9), fg=TEXT_DIM, bg=BG_CARD).pack(anchor="w", pady=(6,0))

        # Buttons
        btn_col = tk.Frame(card, bg=BG_CARD, padx=16)
        btn_col.pack(side="right", fill="y", pady=16)

        tk.Button(btn_col, text="  Open  ", font=(SF, 11, "bold"),
                  fg=BG, bg=CYAN, relief="flat", cursor="hand2",
                  padx=8, pady=6,
                  command=lambda s=slug: self.on_open(s)
                  ).pack(fill="x", pady=(0, 6))

        tk.Button(btn_col, text="Delete", font=(SF, 9),
                  fg=TEXT_DIM, bg=BG_CARD, relief="flat", cursor="hand2",
                  command=lambda s=slug: self._delete_project(s)
                  ).pack(fill="x")

    def _new_project(self):
        win = tk.Toplevel(self.root)
        win.title("New Project")
        win.configure(bg=BG)
        win.geometry("440x320")
        win.resizable(False, False)
        win.grab_set()

        tk.Label(win, text="◈  NEW PROJECT", font=(SF, 14, "bold"),
                 fg=CYAN, bg=BG).pack(pady=(24, 4))
        tk.Frame(win, bg=CYAN, height=1).pack(fill="x", padx=24, pady=(0,20))

        fields = {}
        for label, key in [("Project Name *", "name"),
                             ("Genre (e.g. RPG, Platformer)", "genre"),
                             ("Short Description", "description")]:
            tk.Label(win, text=label, font=(SF, 10),
                     fg=TEXT_MED, bg=BG).pack(anchor="w", padx=24)
            var = tk.StringVar()
            tk.Entry(win, textvariable=var, font=(SF, 11),
                     bg=BG_INPUT, fg=TEXT, insertbackground=CYAN,
                     relief="flat").pack(fill="x", padx=24, pady=(2, 10))
            fields[key] = var

        def _create():
            name = fields["name"].get().strip()
            if not name:
                messagebox.showwarning("Required", "Project name is required!")
                return
            slug = self.pm.create_project(
                name,
                fields["genre"].get().strip(),
                fields["description"].get().strip()
            )
            win.destroy()
            self._build()
            self.on_open(slug)

        tk.Button(win, text="  Create Project  ", font=(SF, 11, "bold"),
                  fg=BG, bg=CYAN, relief="flat", cursor="hand2",
                  padx=10, pady=8, command=_create).pack(pady=(4, 0))

    def _delete_project(self, slug):
        name = self.pm.projects[slug]["name"]
        if messagebox.askyesno("Delete Project",
                               f"Delete '{name}' and all its data?\nThis cannot be undone.",
                               parent=self.root):
            self.pm.delete_project(slug)
            self._build()

    def destroy(self):
        self.frame.destroy()

# ── Main Workspace ─────────────────────────────────────────────────────────────
class Workspace:
    def __init__(self, root, pm, slug, on_home):
        self.root     = root
        self.pm       = pm
        self.slug     = slug
        self.on_home  = on_home
        self.data     = pm.projects[slug]
        self.frame    = tk.Frame(root, bg=BG)
        self.frame.pack(fill="both", expand=True)

        # Per-project file paths
        self.HISTORY_FILE    = pm.get_file(slug, "chat_history.json")
        self.IDEAS_FILE      = pm.get_file(slug, "ideas.json")
        self.WORLD_FILE      = pm.get_file(slug, "world.json")
        self.CHARACTERS_FILE = pm.get_file(slug, "characters.json")

        self.conversation  = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.is_thinking   = False
        self.ideas         = []
        self.world         = {k: [] for k in WORLD_CATEGORIES}
        self.characters    = {}
        self.current_char  = None
        self.empty_label   = None
        self.world_frames  = {}
        self.char_field_vars = {}
        self._pulse_active = False

        self._build_ui()
        self._load_history()
        self._load_ideas()
        self._load_world()
        self._load_characters()

    # ── Persistence ────────────────────────────────────────────────────────────
    def _save_history(self):
        msgs = [m for m in self.conversation if m["role"] != "system"]
        with open(self.HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(msgs, f, indent=2, ensure_ascii=False)

    def _load_history(self):
        if not os.path.exists(self.HISTORY_FILE): return
        with open(self.HISTORY_FILE, "r", encoding="utf-8") as f:
            msgs = json.load(f)
        for m in msgs:
            self.conversation.append(m)
            if m["role"] == "user":
                self._append_user("Yussef", m["content"])
            elif m["role"] == "assistant":
                self._append_ai("Davinci", m["content"], save_btn=False)

    def _save_ideas(self):
        with open(self.IDEAS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.ideas, f, indent=2, ensure_ascii=False)

    def _load_ideas(self):
        if not os.path.exists(self.IDEAS_FILE): return
        with open(self.IDEAS_FILE, "r", encoding="utf-8") as f:
            self.ideas = json.load(f)
        for idea in self.ideas:
            self._render_idea_card(idea)

    def _save_world(self):
        with open(self.WORLD_FILE, "w", encoding="utf-8") as f:
            json.dump(self.world, f, indent=2, ensure_ascii=False)

    def _load_world(self):
        if not os.path.exists(self.WORLD_FILE): return
        with open(self.WORLD_FILE, "r", encoding="utf-8") as f:
            self.world = json.load(f)
        for cat, entries in self.world.items():
            for e in entries:
                self._render_world_card(cat, e)

    def _save_characters(self):
        with open(self.CHARACTERS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.characters, f, indent=2, ensure_ascii=False)

    def _load_characters(self):
        if not os.path.exists(self.CHARACTERS_FILE): return
        with open(self.CHARACTERS_FILE, "r", encoding="utf-8") as f:
            self.characters = json.load(f)
        self._refresh_char_list()
        if self.characters:
            self._view_character(list(self.characters.keys())[0])

    # ── Ideas ──────────────────────────────────────────────────────────────────
    def _add_idea(self, title, summary):
        idea = {"title": title, "summary": summary}
        self.ideas.append(idea)
        self._save_ideas()
        self._render_idea_card(idea)

    def _render_idea_card(self, idea):
        if self.empty_label:
            self.empty_label.destroy()
            self.empty_label = None
        card = tk.Frame(self.ideas_inner, bg=BG_CARD,
                        highlightbackground=GREEN_DIM, highlightthickness=1)
        card.pack(fill="x", pady=(0, 8), padx=2)
        top = tk.Frame(card, bg=BG_CARD)
        top.pack(fill="x", padx=10, pady=(8, 2))
        tk.Label(top, text=f"◆ {idea['title']}", font=(SF, 10, "bold"),
                 fg=GREEN, bg=BG_CARD, wraplength=180,
                 justify="left").pack(side="left", fill="x", expand=True)
        tk.Button(top, text="✕", font=(SF, 9), fg=TEXT_DIM, bg=BG_CARD,
                  relief="flat", cursor="hand2", bd=0,
                  command=lambda c=card, i=idea: self._delete_idea(c, i)).pack(side="right")
        tk.Label(card, text=idea["summary"], font=(SF, 9),
                 fg=TEXT_MED, bg=BG_CARD, wraplength=185,
                 justify="left").pack(fill="x", padx=10, pady=(0, 8))
        self._refresh_scroll(self.ideas_canvas, self.ideas_inner)

    def _delete_idea(self, card, idea):
        if idea in self.ideas:
            self.ideas.remove(idea)
            self._save_ideas()
        card.destroy()
        self._refresh_scroll(self.ideas_canvas, self.ideas_inner)

    def _clear_ideas(self):
        for w in self.ideas_inner.winfo_children(): w.destroy()
        self.ideas = []
        self.empty_label = tk.Label(self.ideas_inner,
            text="No ideas yet.", font=(SF, 9),
            fg=TEXT_DIM, bg=BG_PANEL, justify="center")
        self.empty_label.pack(pady=24)
        if os.path.exists(self.IDEAS_FILE): os.remove(self.IDEAS_FILE)
        self._refresh_scroll(self.ideas_canvas, self.ideas_inner)

    # ── World ──────────────────────────────────────────────────────────────────
    def _add_world_entry(self, cat, name, desc):
        entry = {"name": name, "description": desc}
        self.world.setdefault(cat, []).append(entry)
        self._save_world()
        self._render_world_card(cat, entry)

    def _render_world_card(self, cat, entry):
        if cat not in self.world_frames: return
        inner = self.world_frames[cat]["inner"]
        for w in inner.winfo_children():
            if isinstance(w, tk.Label) and "Nothing yet" in str(w.cget("text")):
                w.destroy()
        emoji, _ = WORLD_CATEGORIES.get(cat, ("◆", cat))
        card = tk.Frame(inner, bg=BG_CARD,
                        highlightbackground=PURPLE_DIM, highlightthickness=1)
        card.pack(fill="x", pady=(0, 5), padx=2)
        top = tk.Frame(card, bg=BG_CARD)
        top.pack(fill="x", padx=8, pady=(6, 2))
        tk.Label(top, text=f"{emoji} {entry['name']}", font=(SF, 10, "bold"),
                 fg=PURPLE, bg=BG_CARD, wraplength=170,
                 justify="left").pack(side="left", fill="x", expand=True)
        tk.Button(top, text="✕", font=(SF, 9), fg=TEXT_DIM, bg=BG_CARD,
                  relief="flat", cursor="hand2", bd=0,
                  command=lambda c=card, k=cat, e=entry: self._delete_world_entry(c, k, e)
                  ).pack(side="right")
        tk.Label(card, text=entry["description"], font=(SF, 9),
                 fg=TEXT_MED, bg=BG_CARD, wraplength=180,
                 justify="left").pack(fill="x", padx=8, pady=(0, 6))
        self._refresh_scroll(self.world_frames[cat]["canvas"], inner)

    def _delete_world_entry(self, card, cat, entry):
        if entry in self.world.get(cat, []):
            self.world[cat].remove(entry)
            self._save_world()
        card.destroy()
        self._refresh_scroll(self.world_frames[cat]["canvas"],
                              self.world_frames[cat]["inner"])

    def _clear_world(self):
        self.world = {k: [] for k in WORLD_CATEGORIES}
        for cat, frames in self.world_frames.items():
            for w in frames["inner"].winfo_children(): w.destroy()
            tk.Label(frames["inner"], text="Nothing yet.",
                     font=(SF, 9), fg=TEXT_DIM, bg=BG_PANEL).pack(pady=4)
            self._refresh_scroll(frames["canvas"], frames["inner"])
        if os.path.exists(self.WORLD_FILE): os.remove(self.WORLD_FILE)

    # ── Characters ─────────────────────────────────────────────────────────────
    def _upsert_character(self, name, field, value):
        self.characters.setdefault(name, {})[field] = value
        self._save_characters()
        self._refresh_char_list()
        if self.current_char == name or not self.current_char:
            self._view_character(name)

    def _new_character(self):
        name = simpledialog.askstring("New Character", "Character name:", parent=self.root)
        if name and name.strip():
            name = name.strip()
            if name not in self.characters:
                self.characters[name] = {}
                self._save_characters()
            self._refresh_char_list()
            self._view_character(name)

    def _delete_character(self, name):
        if messagebox.askyesno("Delete", f"Delete '{name}'?", parent=self.root):
            self.characters.pop(name, None)
            self._save_characters()
            self._refresh_char_list()
            self.current_char = None
            self._clear_char_view()

    def _refresh_char_list(self):
        for w in self.char_list_frame.winfo_children(): w.destroy()
        for name in self.characters:
            row = tk.Frame(self.char_list_frame, bg=BG_PANEL)
            row.pack(fill="x", pady=(0, 3))
            tk.Button(row, text=f"  ▶  {name}", font=(SF, 10),
                      fg=TEXT, bg=BG_CARD, relief="flat", cursor="hand2",
                      anchor="w",
                      command=lambda n=name: self._view_character(n)
                      ).pack(side="left", fill="x", expand=True)
            tk.Button(row, text="✕", font=(SF, 9), fg=TEXT_DIM,
                      bg=BG_CARD, relief="flat", cursor="hand2", bd=0,
                      command=lambda n=name: self._delete_character(n)
                      ).pack(side="right")

    def _view_character(self, name):
        self.current_char = name
        data = self.characters.get(name, {})
        for fk, _ in CHAR_FIELDS:
            var = self.char_field_vars.get(fk)
            if var: var.set(data.get(fk, ""))
        self.char_name_label.config(text=f"▶  {name}")

    def _clear_char_view(self):
        self.char_name_label.config(text="No character selected")
        for var in self.char_field_vars.values(): var.set("")

    def _save_char_edits(self):
        if not self.current_char: return
        for fk, _ in CHAR_FIELDS:
            var = self.char_field_vars.get(fk)
            if var: self.characters[self.current_char][fk] = var.get()
        self._save_characters()
        self._flash_status("✦ Character saved!", GREEN)

    # ── Web ────────────────────────────────────────────────────────────────────
    def _fetch_url(self, url, label=""):
        try:
            self._flash_status(f"◈ Fetching {label or url[:40]}...", CYAN)
            headers = {"User-Agent": "Mozilla/5.0"}
            resp    = requests.get(url, headers=headers, timeout=10)
            soup    = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script","style","nav","footer","header"]): tag.decompose()
            lines = [l.strip() for l in soup.get_text("\n").splitlines() if l.strip()]
            return f"Content from {label or url}:\n\n" + "\n".join(lines[:150])
        except Exception as e:
            return f"Could not fetch {url}: {e}"

    def _web_search(self, query):
        try:
            self._flash_status(f"◈ Searching: {query[:40]}...", CYAN)
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=3))
            if not results: return "No results found."
            out = f"Search results for '{query}':\n\n"
            for i, r in enumerate(results, 1):
                out += f"{i}. {r.get('title','')}\n   {r.get('body','')}\n   {r.get('href','')}\n\n"
            return out
        except Exception as e:
            return f"Search failed: {e}"

    # ── Parsing ────────────────────────────────────────────────────────────────
    def _parse_all_tags(self, text):
        VALID_FIELDS = [f[0] for f in CHAR_FIELDS]

        # ── Ideas ─────────────────────────────────────────────────────────────
        idea_m = re.search(
            r'\*{0,2}\[?IDEA:\s*(.+?)\s*\|\s*(.+?)\]?\*{0,2}(?=$|\n)',
            text, re.MULTILINE)
        idea = (idea_m.group(1).strip(), idea_m.group(2).strip()) if idea_m else None

        # ── World entries — tagged format ──────────────────────────────────────
        world_entries = list(re.findall(
            r'\*{0,2}\[?WORLD:\s*(\w+)\s*\|\s*(.+?)\s*\|\s*(.+?)\]?\*{0,2}(?=$|\n)',
            text, re.MULTILINE))

        # ── World entries — smart section detection ────────────────────────────
        # Map common section headers to world categories
        section_map = {
            'region': ['region', 'regions', 'location', 'locations', 'geography', 'places', 'areas'],
            'faction': ['faction', 'factions', 'group', 'groups', 'organization', 'organizations', 'people', 'inhabitants'],
            'history': ['history', 'timeline', 'lore', 'past', 'events', 'background'],
            'magic': ['magic', 'rules', 'system', 'mechanics', 'abilities', 'powers', 'technology'],
            'tone': ['tone', 'atmosphere', 'mood', 'theme', 'themes', 'feel'],
        }

        # Find section headers like **Factions:** or **Geography:**
        current_section = None
        for line in text.split('\n'):
            # Detect section header: **Word:** or **Word:**
            header_m = re.match(r'^\*\*(\w+):\*\*\s*$', line.strip())
            if header_m:
                header = header_m.group(1).lower()
                for cat, keywords in section_map.items():
                    if header in keywords:
                        current_section = cat
                        break
                else:
                    current_section = None
                continue

            # Detect named item under a section: * **Name:** description or **Name:** desc
            if current_section:
                item_m = re.match(r'^[*-]?\s*\*\*(.+?):\*\*\s*(.+)$', line.strip())
                if item_m:
                    name = item_m.group(1).strip()
                    desc = item_m.group(2).strip()
                    # Skip generic field labels
                    if name.lower() not in ['note', 'example', 'description', 'summary']:
                        world_entries.append((current_section, name, desc))

        # Deduplicate world entries
        seen_w = set()
        deduped_world = []
        for cat, name, desc in world_entries:
            key = (cat.lower(), name.lower())
            if key not in seen_w:
                seen_w.add(key)
                deduped_world.append((cat.lower(), name, desc))
        world_entries = deduped_world

        # ── Characters — bracket format ────────────────────────────────────────
        bracket_chars = re.findall(
            r'\[CHAR:\s*(.+?)\s*\|\s*([\w_]+)\s*\|\s*(.+?)\]', text)

        # ── Characters — bold format **field:** value ──────────────────────────
        char_name = None
        name_m = re.search(r'\[CHAR:\s*(.+?)\s*\|', text)
        if name_m:
            char_name = name_m.group(1).strip()
        else:
            name_m2 = re.search(r"([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)(?:\'s)? [Cc]haracter", text)
            if name_m2:
                char_name = name_m2.group(1).strip()

        bold_chars = []
        if char_name:
            bold_fields = re.findall(r'\*\*([\w_]+):\*\*\s*(.+)', text)
            bold_chars = [
                (char_name, f.lower(), v.strip())
                for f, v in bold_fields
                if f.lower() in VALID_FIELDS
            ]

        # Combine and deduplicate chars
        seen_c = set()
        char_entries = []
        for name, field, value in bracket_chars + bold_chars:
            key = (name.strip().lower(), field.strip().lower())
            if key not in seen_c:
                seen_c.add(key)
                char_entries.append((name.strip(), field.strip().lower(), value.strip()))

        # ── Clean displayed text ───────────────────────────────────────────────
        clean = re.sub(r'\*{0,2}\[?CHAR:[^\]\n]+\]?\*{0,2}\n?',  '', text)
        clean = re.sub(r'\*{0,2}\[?WORLD:[^\]\n]+\]?\*{0,2}\n?', '', clean)
        clean = re.sub(r'\*{0,2}\[?IDEA:[^\]\n]+\]?\*{0,2}\n?',  '', clean)
        clean = re.sub(r'\n{3,}', '\n\n', clean).strip()

        return clean, idea, world_entries, char_entries

    def _parse_action(self, text):
        m = re.search(r'\[SEARCH:\s*(.+?)\]', text)
        if m: return "search", m.group(1).strip()
        m = re.search(r'\[FETCH:\s*(.+?)\]', text)
        if m: return "fetch_named", m.group(1).strip()
        m = re.search(r'\[URL:\s*(https?://\S+?)\]', text)
        if m: return "fetch_url", m.group(1).strip()
        return None, None

    def _refresh_scroll(self, canvas, inner):
        inner.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))

    def _flash_status(self, text, color=CYAN):
        self.status_text.config(text=text, fg=color)
        self.root.after(4000, lambda: self.status_text.config(text="● ONLINE", fg=GREEN))

    def _start_pulse(self):
        self._pulse_active = True
        self._pulse_dot()

    def _stop_pulse(self):
        self._pulse_active = False
        self.status_text.config(text="● ONLINE", fg=GREEN)

    def _pulse_dot(self):
        if not self._pulse_active: return
        c = [YELLOW, ORANGE, PINK][int(time.time() * 2) % 3]
        self.status_text.config(text="◈ THINKING", fg=c)
        self.root.after(400, self._pulse_dot)

    # ── UI Build ───────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── TOP BAR ──
        topbar = tk.Frame(self.frame, bg=BG_PANEL, height=52)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        tk.Frame(topbar, bg=CYAN, height=1).pack(fill="x", side="bottom")

        # Left: back + logo + project name
        left_bar = tk.Frame(topbar, bg=BG_PANEL)
        left_bar.pack(side="left", padx=12)

        tk.Button(left_bar, text="◀ Home", font=(SF, 9),
                  fg=TEXT_DIM, bg=BG_PANEL, relief="flat",
                  cursor="hand2", command=self.on_home).pack(side="left", padx=(0,16))

        tk.Label(left_bar, text="◈", font=(SF, 16, "bold"),
                 fg=CYAN, bg=BG_PANEL).pack(side="left", padx=(0, 6))
        tk.Label(left_bar, text="DAVINCI", font=(SF, 13, "bold"),
                 fg=TEXT, bg=BG_PANEL).pack(side="left")

        # Project name + genre
        pname = self.data["name"]
        pgenre = self.data.get("genre","")
        tk.Label(left_bar, text=f"  /  {pname}", font=(SF, 12),
                 fg=CYAN, bg=BG_PANEL).pack(side="left", padx=(8,0))
        if pgenre:
            tk.Label(left_bar, text=f"  [{pgenre}]", font=(SF, 9),
                     fg=PURPLE, bg=BG_PANEL).pack(side="left")

        # Right: status + buttons
        right_bar = tk.Frame(topbar, bg=BG_PANEL)
        right_bar.pack(side="right", padx=16)
        self.status_text = tk.Label(right_bar, text="● ONLINE",
                                     font=(SF, 9), fg=GREEN, bg=BG_PANEL)
        self.status_text.pack(side="right", padx=(10,0))
        for label, color, cmd in [
            ("📄 GDD",     PINK,   self._export_gdd),
            ("🎨 Visuals", PURPLE, self._show_visuals_menu),
        ]:
            tk.Button(right_bar, text=label, font=(SF, 9),
                      fg=TEXT, bg=BG_CARD, relief="flat",
                      cursor="hand2", padx=10, pady=4,
                      command=cmd).pack(side="right", padx=3)

        # ── PROJECT BANNER ──
        banner = tk.Frame(self.frame, bg=BG_CARD, pady=10)
        banner.pack(fill="x")
        tk.Frame(banner, bg=CYAN_DIM, height=1).pack(fill="x", side="bottom")

        banner_inner = tk.Frame(banner, bg=BG_CARD)
        banner_inner.pack(padx=20)

        tk.Label(banner_inner, text=self.data["name"],
                 font=(SF, 18, "bold"), fg=TEXT, bg=BG_CARD).pack(side="left")

        if self.data.get("genre"):
            tk.Label(banner_inner, text=f"  ·  {self.data['genre']}",
                     font=(SF, 12), fg=PURPLE, bg=BG_CARD).pack(side="left")

        if self.data.get("description"):
            tk.Label(banner_inner, text=f"  —  {self.data['description']}",
                     font=(SF, 11), fg=TEXT_MED, bg=BG_CARD).pack(side="left")

        # Stats
        stats_frame = tk.Frame(banner, bg=BG_CARD)
        stats_frame.pack(anchor="w", padx=20, pady=(4,0))
        self.stat_labels = {}
        for key, label, color in [
            ("ideas",      "◆ Ideas",      GREEN),
            ("characters", "◈ Characters", ORANGE),
            ("world",      "✦ World",      PURPLE),
        ]:
            lbl = tk.Label(stats_frame, text=f"{label}: 0",
                           font=(SF, 9), fg=color, bg=BG_CARD)
            lbl.pack(side="left", padx=(0, 20))
            self.stat_labels[key] = lbl

        # ── MAIN BODY ──
        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=0)
        body.rowconfigure(0, weight=1)

        # ── RIGHT PANEL (pack first so it reserves space) ──
        right_placeholder = tk.Frame(body, bg=BG_PANEL, width=290)
        right_placeholder.pack(side="right", fill="y")
        right_placeholder.pack_propagate(False)

        # ── CHAT ──
        chat_outer = tk.Frame(body, bg=BG)
        chat_outer.pack(side="left", fill="both", expand=True)

        # Input bar first (bottom), then chat fills remaining space
        input_bar = tk.Frame(chat_outer, bg=BG_PANEL)
        input_bar.pack(side="bottom", fill="x")
        tk.Frame(input_bar, bg=CYAN, height=1).pack(fill="x")
        input_inner = tk.Frame(input_bar, bg=BG_PANEL, pady=10)
        input_inner.pack(fill="x", padx=16)
        self.input_box = tk.Text(input_inner, font=(SF, 12),
                                  bg=BG_INPUT, fg=TEXT,
                                  insertbackground=CYAN, relief="flat",
                                  height=3, wrap="word", padx=14, pady=10)
        self.input_box.pack(side="left", fill="x", expand=True, padx=(0,10))
        self.input_box.bind("<Return>", self._on_enter)
        self.input_box.bind("<Shift-Return>", lambda e: None)
        self.input_box.focus()
        self.send_btn = tk.Button(input_inner, text="  SEND  ▶  ",
                                   font=(SF, 11, "bold"), fg=BG,
                                   bg=CYAN, activebackground="#00ccdd",
                                   relief="flat", cursor="hand2",
                                   padx=16, pady=12,
                                   command=self._send_message)
        self.send_btn.pack(side="right")
        tk.Label(input_bar,
                 text="Enter to send  ·  Shift+Enter for new line  ·  'clear' to reset",
                 font=(SF, 9), fg=TEXT_DIM, bg=BG_PANEL).pack(pady=(0,6))

        chat_vsb = tk.Scrollbar(chat_outer, orient="vertical")
        chat_vsb.pack(side="right", fill="y")
        self.chat_box = tk.Text(
            chat_outer, font=(SF, 12), bg=BG, fg=TEXT,
            insertbackground=CYAN, relief="flat", wrap="word",
            state="disabled",
            selectbackground=CYAN_DIM, selectforeground=TEXT,
            padx=24, pady=16, spacing1=4, spacing3=8,
            yscrollcommand=chat_vsb.set)
        chat_vsb.config(command=self.chat_box.yview)
        self.chat_box.pack(side="left", fill="both", expand=True)
        # Allow copy while keeping disabled (read-only)
        self.chat_box.bind("<1>", lambda e: self.chat_box.focus_set())

        self.chat_box.tag_config("user_name", foreground=PINK,   font=(SF, 9, "bold"))
        self.chat_box.tag_config("user_text", foreground=TEXT,   font=(SF, 12))
        self.chat_box.tag_config("ai_name",   foreground=CYAN,   font=(SF, 9, "bold"))
        self.chat_box.tag_config("ai_text",   foreground=TEXT,   font=(SF, 12))
        self.chat_box.tag_config("code_lbl",  foreground=CYAN,   font=(SF, 9, "bold"))
        self.chat_box.tag_config("code_txt",  foreground=YELLOW, font=("Courier New", 11),
                                  background=BG_CODE)
        self.chat_box.tag_config("status",    foreground=GREEN,  font=(SF, 9, "italic"))
        self.chat_box.tag_config("thinking",  foreground=CYAN,   font=(SF, 11, "italic"))
        self.chat_box.tag_config("divider",   foreground=TEXT_DIM)



        # ── RIGHT PANEL (using placeholder) ──
        right = right_placeholder
        tk.Frame(right, bg=CYAN_DIM, width=1).pack(side="left", fill="y")

        right_inner = tk.Frame(right, bg=BG_PANEL)
        right_inner.pack(side="right", fill="both", expand=True)

        tab_bar = tk.Frame(right_inner, bg=BG_PANEL, pady=8)
        tab_bar.pack(fill="x", padx=10)
        self.tab_btns = {}
        for key, icon, label in [("ideas","💡","Ideas"),("world","🌍","World"),("chars","👤","Chars")]:
            btn = tk.Button(tab_bar, text=f"{icon} {label}",
                            font=(SF, 9, "bold"), fg=TEXT_DIM, bg=BG,
                            relief="flat", cursor="hand2", pady=6,
                            command=lambda k=key: self._switch_tab(k))
            btn.pack(side="left", fill="x", expand=True, padx=2)
            self.tab_btns[key] = btn
        tk.Frame(right_inner, bg=CYAN_DIM, height=1).pack(fill="x", padx=10, pady=(0,8))

        # Ideas panel
        self.ideas_panel = tk.Frame(right_inner, bg=BG_PANEL)
        self.ideas_panel.pack(fill="both", expand=True)
        ih = tk.Frame(self.ideas_panel, bg=BG_PANEL)
        ih.pack(fill="x", padx=10, pady=(0,6))
        tk.Label(ih, text="IDEA BOARD", font=(SF, 11, "bold"),
                 fg=GREEN, bg=BG_PANEL).pack(side="left")
        tk.Button(ih, text="clear", font=(SF, 9), fg=TEXT_DIM,
                  bg=BG_PANEL, relief="flat", cursor="hand2",
                  command=self._clear_ideas).pack(side="right")
        self.ideas_canvas = tk.Canvas(self.ideas_panel, bg=BG_PANEL, highlightthickness=0)
        isb = tk.Scrollbar(self.ideas_panel, orient="vertical", command=self.ideas_canvas.yview)
        self.ideas_canvas.configure(yscrollcommand=isb.set)
        isb.pack(side="right", fill="y")
        self.ideas_canvas.pack(side="left", fill="both", expand=True, padx=(10,0))
        self.ideas_inner = tk.Frame(self.ideas_canvas, bg=BG_PANEL)
        self.ideas_canvas.create_window((0,0), window=self.ideas_inner, anchor="nw")
        self.ideas_inner.bind("<Configure>",
            lambda e: self.ideas_canvas.configure(scrollregion=self.ideas_canvas.bbox("all")))
        self.empty_label = tk.Label(self.ideas_inner, text="No ideas yet.",
            font=(SF, 9), fg=TEXT_DIM, bg=BG_PANEL, justify="center")
        self.empty_label.pack(pady=24)

        # World panel
        self.world_panel = tk.Frame(right_inner, bg=BG_PANEL)
        wh = tk.Frame(self.world_panel, bg=BG_PANEL)
        wh.pack(fill="x", padx=10, pady=(0,6))
        tk.Label(wh, text="WORLD BUILDER", font=(SF, 11, "bold"),
                 fg=PURPLE, bg=BG_PANEL).pack(side="left")
        tk.Button(wh, text="clear", font=(SF, 9), fg=TEXT_DIM,
                  bg=BG_PANEL, relief="flat", cursor="hand2",
                  command=self._clear_world).pack(side="right")
        wc = tk.Canvas(self.world_panel, bg=BG_PANEL, highlightthickness=0)
        wsb = tk.Scrollbar(self.world_panel, orient="vertical", command=wc.yview)
        wc.configure(yscrollcommand=wsb.set)
        wsb.pack(side="right", fill="y")
        wc.pack(side="left", fill="both", expand=True, padx=(10,0))
        wi = tk.Frame(wc, bg=BG_PANEL)
        wc.create_window((0,0), window=wi, anchor="nw")
        wi.bind("<Configure>", lambda e: wc.configure(scrollregion=wc.bbox("all")))
        for cat_key, (emoji, label) in WORLD_CATEGORIES.items():
            sec = tk.Frame(wi, bg=BG_PANEL)
            sec.pack(fill="x", pady=(0,10))
            tk.Label(sec, text=f"{emoji}  {label}", font=(SF, 9, "bold"),
                     fg=PURPLE, bg=BG_PANEL).pack(anchor="w")
            tk.Frame(sec, bg=PURPLE_DIM, height=1).pack(fill="x", pady=(2,4))
            cc = tk.Canvas(sec, bg=BG_PANEL, highlightthickness=0, height=90)
            csb = tk.Scrollbar(sec, orient="vertical", command=cc.yview)
            cc.configure(yscrollcommand=csb.set)
            csb.pack(side="right", fill="y")
            cc.pack(side="left", fill="x", expand=True)
            ci = tk.Frame(cc, bg=BG_PANEL)
            cc.create_window((0,0), window=ci, anchor="nw")
            ci.bind("<Configure>", lambda e, c=cc: c.configure(scrollregion=c.bbox("all")))
            self.world_frames[cat_key] = {"canvas": cc, "inner": ci}
            tk.Label(ci, text="Nothing yet.", font=(SF, 9),
                     fg=TEXT_DIM, bg=BG_PANEL).pack(pady=4)

        # Chars panel
        self.chars_panel = tk.Frame(right_inner, bg=BG_PANEL)
        ch = tk.Frame(self.chars_panel, bg=BG_PANEL)
        ch.pack(fill="x", padx=10, pady=(0,6))
        tk.Label(ch, text="CHARACTERS", font=(SF, 11, "bold"),
                 fg=ORANGE, bg=BG_PANEL).pack(side="left")
        tk.Button(ch, text="+ New", font=(SF, 9), fg=BG,
                  bg=ORANGE, relief="flat", cursor="hand2",
                  command=self._new_character).pack(side="right")
        tk.Frame(self.chars_panel, bg=ORANGE_DIM, height=1).pack(fill="x", padx=10, pady=(0,6))
        self.char_list_frame = tk.Frame(self.chars_panel, bg=BG_PANEL)
        self.char_list_frame.pack(fill="x", padx=10, pady=(0,6))
        tk.Frame(self.chars_panel, bg=ORANGE_DIM, height=1).pack(fill="x", padx=10, pady=(0,6))
        self.char_name_label = tk.Label(self.chars_panel,
            text="No character selected", font=(SF, 11, "bold"),
            fg=ORANGE, bg=BG_PANEL)
        self.char_name_label.pack(anchor="w", padx=10, pady=(0,6))
        csc = tk.Canvas(self.chars_panel, bg=BG_PANEL, highlightthickness=0)
        cvsb = tk.Scrollbar(self.chars_panel, orient="vertical", command=csc.yview)
        csc.configure(yscrollcommand=cvsb.set)
        cvsb.pack(side="right", fill="y")
        csc.pack(side="left", fill="both", expand=True, padx=(10,0))
        cin = tk.Frame(csc, bg=BG_PANEL)
        csc.create_window((0,0), window=cin, anchor="nw")
        cin.bind("<Configure>", lambda e: csc.configure(scrollregion=csc.bbox("all")))
        for fk, fl in CHAR_FIELDS:
            tk.Label(cin, text=fl, font=(SF, 9), fg=ORANGE,
                     bg=BG_PANEL).pack(anchor="w", pady=(6,0))
            var = tk.StringVar()
            self.char_field_vars[fk] = var
            tk.Entry(cin, textvariable=var, font=(SF, 10),
                     bg=BG_INPUT, fg=TEXT, insertbackground=ORANGE,
                     relief="flat").pack(fill="x", pady=(0,2))
        tk.Button(self.chars_panel, text="◈ Save Changes",
                  font=(SF, 10), fg=BG, bg=ORANGE, relief="flat",
                  cursor="hand2", command=self._save_char_edits
                  ).pack(fill="x", padx=10, pady=10)

        self._switch_tab("ideas")
        self._append_ai("Davinci",
            f"Project loaded: {self.data['name']} ◈\n\n"
            "I'm ready to help you design, build worlds, create characters, and develop your game.\n"
            "What are we working on today?")

    # ── Tab Switch ──────────────────────────────────────────────────────────────
    def _switch_tab(self, tab):
        self.ideas_panel.pack_forget()
        self.world_panel.pack_forget()
        self.chars_panel.pack_forget()
        for k, b in self.tab_btns.items():
            b.config(bg=BG, fg=TEXT_DIM)
        if tab == "ideas":
            self.ideas_panel.pack(fill="both", expand=True)
            self.tab_btns["ideas"].config(bg=BG_CARD, fg=GREEN)
        elif tab == "world":
            self.world_panel.pack(fill="both", expand=True)
            self.tab_btns["world"].config(bg=BG_CARD, fg=PURPLE)
        elif tab == "chars":
            self.chars_panel.pack(fill="both", expand=True)
            self.tab_btns["chars"].config(bg=BG_CARD, fg=ORANGE)

    # ── Chat ───────────────────────────────────────────────────────────────────
    def _append_user(self, name, text):
        self.chat_box.config(state="normal")
        self.chat_box.insert("end", f"\n{name}\n", "user_name")
        self.chat_box.insert("end", f"{text}\n", "user_text")
        self.chat_box.insert("end", "─"*60+"\n", "divider")
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")

    def _append_ai(self, name, text, save_btn=True):
        self.chat_box.config(state="normal")
        self.chat_box.insert("end", f"\n{name}\n", "ai_name")
        segments = re.split(r"(```[\s\S]*?```)", text)
        for seg in segments:
            if seg.startswith("```") and seg.endswith("```"):
                code = seg.strip("`").strip()
                self.chat_box.insert("end", "{ code }\n", "code_lbl")
                self.chat_box.insert("end", code+"\n", "code_txt")
            elif seg.strip():
                parts = re.split(r"(https?://\S+)", seg)
                for part in parts:
                    if re.match(r"https?://\S+", part):
                        utag = f"url_{id(part)}"
                        self.chat_box.tag_config(utag, foreground=BLUE,
                            font=(SF, 11, "underline"))
                        self.chat_box.tag_bind(utag, "<Button-1>",
                            lambda e, u=part: self._open_url(u))
                        self.chat_box.tag_bind(utag, "<Enter>",
                            lambda e: self.chat_box.config(cursor="hand2"))
                        self.chat_box.tag_bind(utag, "<Leave>",
                            lambda e: self.chat_box.config(cursor="arrow"))
                        self.chat_box.insert("end", part, utag)
                    elif part:
                        self.chat_box.insert("end", part, "ai_text")
        self.chat_box.insert("end", "\n", "ai_text")
        if save_btn:
            stag = f"save_{id(text)}"
            self.chat_box.tag_config(stag, foreground=GREEN, font=(SF, 9, "bold"))
            self.chat_box.tag_bind(stag, "<Button-1>",
                lambda e, t=text: self._manual_save_idea(t))
            self.chat_box.tag_bind(stag, "<Enter>",
                lambda e: self.chat_box.config(cursor="hand2"))
            self.chat_box.tag_bind(stag, "<Leave>",
                lambda e: self.chat_box.config(cursor="arrow"))
            self.chat_box.insert("end", "◆ Save Idea\n", stag)
        self.chat_box.insert("end", "─"*60+"\n", "divider")
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")

    def _open_url(self, url):
        import webbrowser
        webbrowser.open(url)

    def _manual_save_idea(self, text):
        title   = text.split(".")[0].strip()[:50]
        summary = text[:120].strip() + ("..." if len(text) > 120 else "")
        self._add_idea(title, summary)
        self._flash_status("◆ Idea saved!", GREEN)

    def _update_stats(self):
        self.stat_labels["ideas"].config(
            text=f"◆ Ideas: {len(self.ideas)}")
        self.stat_labels["characters"].config(
            text=f"◈ Characters: {len(self.characters)}")
        total_world = sum(len(v) for v in self.world.values())
        self.stat_labels["world"].config(
            text=f"✦ World: {total_world}")

    # ── GDD + Visuals ───────────────────────────────────────────────────────────
    def _export_gdd(self):
        try:
            build_gdd(self.WORLD_FILE, self.CHARACTERS_FILE,
                      self.IDEAS_FILE, self.HISTORY_FILE,
                      self.data["name"])
            self._append_status(f"✦ GDD exported!", GREEN)
        except Exception as e:
            self._append_status(f"✕ Export failed: {e}", PINK)

    def _show_visuals_menu(self):
        win = tk.Toplevel(self.root)
        win.title("Generate Visual")
        win.configure(bg=BG)
        win.geometry("300x340")
        win.resizable(False, False)
        tk.Label(win, text="◈  GENERATE VISUAL", font=(SF, 13, "bold"),
                 fg=CYAN, bg=BG).pack(pady=(20, 8))
        tk.Frame(win, bg=CYAN, height=1).pack(fill="x", padx=20, pady=(0,14))
        for key, (label, _) in VISUALS.items():
            tk.Button(win, text=label, font=(SF, 10),
                      fg=TEXT, bg=BG_CARD, relief="flat",
                      cursor="hand2", anchor="w", padx=14, pady=6,
                      command=lambda k=key: [win.destroy(),
                          launch_visual(k, self.WORLD_FILE, self.CHARACTERS_FILE)]
                      ).pack(fill="x", padx=20, pady=2)
        tk.Button(win, text="Cancel", font=(SF, 9),
                  fg=TEXT_DIM, bg=BG, relief="flat",
                  cursor="hand2", command=win.destroy).pack(pady=(12,0))

    def _append_status(self, text, color=CYAN):
        self.chat_box.config(state="normal")
        tag = f"st_{id(text)}"
        self.chat_box.tag_config(tag, foreground=color, font=(SF, 9, "italic"))
        self.chat_box.insert("end", f"\n{text}\n", tag)
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")

    # ── Chat Logic ──────────────────────────────────────────────────────────────
    def _on_enter(self, event):
        self._send_message()
        return "break"

    def _send_message(self):
        if self.is_thinking: return
        user_text = self.input_box.get("1.0", "end").strip()
        if not user_text: return
        self.input_box.delete("1.0", "end")

        if user_text.lower() == "clear":
            self.conversation = [{"role": "system", "content": SYSTEM_PROMPT}]
            if os.path.exists(self.HISTORY_FILE): os.remove(self.HISTORY_FILE)
            self.chat_box.config(state="normal")
            self.chat_box.delete("1.0", "end")
            self.chat_box.config(state="disabled")
            self._append_ai("Davinci", "Chat cleared. Fresh start — what are we creating today?")
            return

        url_match = re.match(r'https?://\S+', user_text)
        self._append_user("Yussef", user_text)
        if url_match:
            self.conversation.append({"role": "user",
                "content": f"Please read and summarize this page: {user_text}"})
        else:
            self.conversation.append({"role": "user", "content": user_text})

        self.is_thinking = True
        self._start_pulse()
        self.chat_box.config(state="normal")
        self.chat_box.insert("end", "\n◈ Davinci is thinking...\n", "thinking")
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")
        self.send_btn.config(state="disabled", bg=TEXT_DIM)
        threading.Thread(target=self._get_ai_response, daemon=True).start()

    def _get_ai_response(self):
        try:
            response = ollama.chat(model="llama3.2", messages=self.conversation)
            ai_text  = response["message"]["content"]
            action, value = self._parse_action(ai_text)
            if action == "search":
                result = self._web_search(value)
                self._inject_and_retry(result, value); return
            elif action == "fetch_named":
                url    = TRUSTED_SITES.get(value)
                result = self._fetch_url(url, value) if url else f"Site '{value}' not found."
                self._inject_and_retry(result, value); return
            elif action == "fetch_url":
                result = self._fetch_url(value)
                self._inject_and_retry(result, value); return
            self.conversation.append({"role": "assistant", "content": ai_text})
            self.root.after(0, lambda: self._finish_response(ai_text))
        except Exception as e:
            self.root.after(0, lambda: self._finish_response(f"Error: {e}"))

    def _inject_and_retry(self, context, label):
        try:
            self.conversation.append({"role": "user",
                "content": f"[Retrieved: '{label}']:\n{context}\n\nNow respond to my original question using this."})
            response = ollama.chat(model="llama3.2", messages=self.conversation)
            ai_text  = response["message"]["content"]
            self.conversation.pop()
            self.conversation.append({"role": "assistant", "content": ai_text})
            self.root.after(0, lambda: self._finish_response(ai_text))
        except Exception as e:
            self.root.after(0, lambda: self._finish_response(f"Error: {e}"))

    def _finish_response(self, ai_text):
        # Remove thinking indicator
        self.chat_box.config(state="normal")
        content = self.chat_box.get("1.0", "end")
        idx = content.rfind("\n◈ Davinci is thinking...\n")
        if idx != -1:
            s = f"1.0 + {idx} chars"
            e = f"1.0 + {idx + len(chr(10)+'◈ Davinci is thinking...'+chr(10))} chars"
            self.chat_box.delete(s, e)
        self.chat_box.config(state="disabled")

        clean, idea, world_entries, char_entries = self._parse_all_tags(ai_text)

        self._append_ai("Davinci", clean)
        self._save_history()

        if idea: self._add_idea(idea[0], idea[1])
        for cat, name, desc in world_entries:
            if cat.lower() in WORLD_CATEGORIES:
                self._add_world_entry(cat.lower(), name, desc)
        for cname, field, value in char_entries:
            if field.lower() in [f[0] for f in CHAR_FIELDS]:
                self._upsert_character(cname.strip(), field.lower(), value.strip())

        self._update_stats()
        self.is_thinking = False
        self._stop_pulse()
        self.send_btn.config(state="normal", bg=CYAN)
        self.input_box.focus()

    def destroy(self):
        self.frame.destroy()


# ── Learning Hub ───────────────────────────────────────────────────────────────
class LearningHub:
    def __init__(self, root, on_home):
        self.root           = root
        self.on_home        = on_home
        self.frame          = tk.Frame(root, bg=BG)
        self.frame.pack(fill="both", expand=True)
        self.conversation   = [{"role": "system", "content": LEARNING_PROMPT}]
        self.is_thinking    = False
        self._pulse_active  = False
        self.selected_model = tk.StringVar(value="llama3.2")
        self._build_ui()
        self._load_history()

    # ── Web ────────────────────────────────────────────────────────────────────
    def _fetch_url(self, url, label=""):
        try:
            self._append_status(f"◈ Fetching {label or url[:40]}...", CYAN)
            headers = {"User-Agent": "Mozilla/5.0"}
            resp    = requests.get(url, headers=headers, timeout=10)
            soup    = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script","style","nav","footer","header"]): tag.decompose()
            lines = [l.strip() for l in soup.get_text("\n").splitlines() if l.strip()]
            return f"Content from {label or url}:\n\n" + "\n".join(lines[:150])
        except Exception as e:
            return f"Could not fetch {url}: {e}"

    def _web_search(self, query):
        try:
            self._append_status(f"◈ Searching: {query[:40]}...", CYAN)
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=3))
            if not results: return "No results found."
            out = f"Search results for \'{query}\':\n\n"
            for i, r in enumerate(results, 1):
                out += f"{i}. {r.get('title','')}\n   {r.get('body','')}\n   {r.get('href','')}\n\n"
            return out
        except Exception as e:
            return f"Search failed: {e}"

    def _parse_action(self, text):
        m = re.search(r'\[SEARCH:\s*(.+?)\]', text)
        if m: return "search", m.group(1).strip()
        m = re.search(r'\[FETCH:\s*(.+?)\]', text)
        if m: return "fetch_named", m.group(1).strip()
        m = re.search(r'\[URL:\s*(https?://\S+?)\]', text)
        if m: return "fetch_url", m.group(1).strip()
        return None, None

    def _inject_and_retry(self, context, label):
        try:
            self.conversation.append({"role": "user",
                "content": f"[Retrieved: '{label}']:\n{context}\n\nNow respond to my original question using this."})
            response = ollama.chat(model=self.selected_model.get(),
                                   messages=self.conversation)
            ai_text  = response["message"]["content"]
            self.conversation.pop()
            self.conversation.append({"role": "assistant", "content": ai_text})
            self.root.after(0, lambda: self._finish(ai_text))
        except Exception as e:
            self.root.after(0, lambda: self._finish(f"Error: {e}"))

    # ── UI ─────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Top bar
        topbar = tk.Frame(self.frame, bg=BG_PANEL, height=52)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        tk.Frame(topbar, bg=GREEN, height=1).pack(fill="x", side="bottom")

        left = tk.Frame(topbar, bg=BG_PANEL)
        left.pack(side="left", padx=12)
        tk.Button(left, text="◀ Home", font=(SF, 9),
                  fg=TEXT_DIM, bg=BG_PANEL, relief="flat",
                  cursor="hand2", command=self.on_home).pack(side="left", padx=(0,16))
        tk.Label(left, text="◈", font=(SF, 16, "bold"),
                 fg=CYAN, bg=BG_PANEL).pack(side="left", padx=(0,6))
        tk.Label(left, text="DAVINCI", font=(SF, 13, "bold"),
                 fg=TEXT, bg=BG_PANEL).pack(side="left")
        tk.Label(left, text="  /  Learning Hub", font=(SF, 12),
                 fg=GREEN, bg=BG_PANEL).pack(side="left", padx=(8,0))

        right = tk.Frame(topbar, bg=BG_PANEL)
        right.pack(side="right", padx=16)
        self.status_text = tk.Label(right, text="● ONLINE",
                                     font=(SF, 9), fg=GREEN, bg=BG_PANEL)
        self.status_text.pack(side="right", padx=(10,0))
        tk.Label(right, text="Model:", font=(SF, 9),
                 fg=TEXT_DIM, bg=BG_PANEL).pack(side="right", padx=(0,4))
        models = ["llama3.2", "qwen2.5-coder:3b"]
        model_menu = tk.OptionMenu(right, self.selected_model, *models,
                                    command=self._on_model_change)
        model_menu.config(font=(SF, 9), bg=BG_CARD, fg=CYAN,
                          activebackground=BG_INPUT, activeforeground=CYAN,
                          relief="flat", highlightthickness=0, bd=0)
        model_menu["menu"].config(font=(SF, 9), bg=BG_CARD, fg=CYAN,
                                   activebackground=CYAN, activeforeground=BG)
        model_menu.pack(side="right")

        # Banner
        banner = tk.Frame(self.frame, bg=BG_CARD, pady=12)
        banner.pack(fill="x")
        tk.Frame(banner, bg=GREEN_DIM, height=1).pack(fill="x", side="bottom")
        bi = tk.Frame(banner, bg=BG_CARD)
        bi.pack(padx=24)
        tk.Label(bi, text="Learning Hub", font=(SF, 18, "bold"),
                 fg=GREEN, bg=BG_CARD).pack(side="left")
        tk.Label(bi, text="  —  Ask anything. Learn everything.",
                 font=(SF, 11), fg=TEXT_MED, bg=BG_CARD).pack(side="left")

        topics = tk.Frame(banner, bg=BG_CARD)
        topics.pack(anchor="w", padx=24, pady=(6,0))
        for label, color in [
            ("🐍 Python", GREEN), ("🎮 Unity / C#", CYAN),
            ("🎨 Game Design", PURPLE), ("🇪🇸 Spanish", ORANGE),
            ("💼 Career", PINK), ("🔍 Web Search", BLUE),
        ]:
            tk.Label(topics, text=label, font=(SF, 9),
                     fg=color, bg=BG_CARD).pack(side="left", padx=(0,16))

        # Body
        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill="both", expand=True)

        # Right panel (pack first)
        right_panel = tk.Frame(body, bg=BG_PANEL, width=260)
        right_panel.pack(side="right", fill="y")
        right_panel.pack_propagate(False)
        tk.Frame(right_panel, bg=GREEN_DIM, width=1).pack(side="left", fill="y")

        rp = tk.Frame(right_panel, bg=BG_PANEL)
        rp.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        tk.Label(rp, text="TRUSTED SITES", font=(SF, 11, "bold"),
                 fg=GREEN, bg=BG_PANEL).pack(anchor="w", pady=(0,6))
        tk.Frame(rp, bg=GREEN_DIM, height=1).pack(fill="x", pady=(0,8))

        site_canvas = tk.Canvas(rp, bg=BG_PANEL, highlightthickness=0)
        site_sb     = tk.Scrollbar(rp, orient="vertical", command=site_canvas.yview)
        site_canvas.configure(yscrollcommand=site_sb.set)
        site_sb.pack(side="right", fill="y")
        site_canvas.pack(side="left", fill="both", expand=True)
        site_inner = tk.Frame(site_canvas, bg=BG_PANEL)
        site_canvas.create_window((0,0), window=site_inner, anchor="nw")
        site_inner.bind("<Configure>",
            lambda e: site_canvas.configure(scrollregion=site_canvas.bbox("all")))

        for site_name, url in TRUSTED_SITES.items():
            btn = tk.Button(site_inner, text=f"◈ {site_name}",
                            font=(SF, 9), fg=BLUE, bg=BG_PANEL,
                            relief="flat", cursor="hand2", anchor="w",
                            command=lambda n=site_name: self._fetch_site(n))
            btn.pack(fill="x", pady=1)

        # Chat area
        chat_outer = tk.Frame(body, bg=BG)
        chat_outer.pack(side="left", fill="both", expand=True)

        # Input first (bottom)
        input_bar = tk.Frame(chat_outer, bg=BG_PANEL)
        input_bar.pack(side="bottom", fill="x")
        tk.Frame(input_bar, bg=GREEN, height=1).pack(fill="x")
        input_inner = tk.Frame(input_bar, bg=BG_PANEL, pady=10)
        input_inner.pack(fill="x", padx=16)
        self.input_box = tk.Text(input_inner, font=(SF, 12),
                                  bg=BG_INPUT, fg=TEXT,
                                  insertbackground=GREEN, relief="flat",
                                  height=3, wrap="word", padx=14, pady=10)
        self.input_box.pack(side="left", fill="x", expand=True, padx=(0,10))
        self.input_box.bind("<Return>", self._on_enter)
        self.input_box.bind("<Shift-Return>", lambda e: None)
        self.input_box.focus()
        self.send_btn = tk.Button(input_inner, text="  ASK  ▶  ",
                                   font=(SF, 11, "bold"), fg=BG,
                                   bg=GREEN, activebackground="#00aa55",
                                   relief="flat", cursor="hand2",
                                   padx=16, pady=12,
                                   command=self._send_message)
        self.send_btn.pack(side="right")
        tk.Label(input_bar,
                 text="Enter to send  ·  Shift+Enter for new line  ·  paste URL to fetch  ·  \'clear\'",
                 font=(SF, 9), fg=TEXT_DIM, bg=BG_PANEL).pack(pady=(0,6))

        # Chat box
        chat_vsb = tk.Scrollbar(chat_outer, orient="vertical")
        chat_vsb.pack(side="right", fill="y")
        self.chat_box = tk.Text(
            chat_outer, font=(SF, 12), bg=BG, fg=TEXT,
            insertbackground=GREEN, relief="flat", wrap="word",
            state="disabled",
            selectbackground=GREEN_DIM, selectforeground=TEXT,
            padx=24, pady=16, spacing1=4, spacing3=8,
            yscrollcommand=chat_vsb.set)
        chat_vsb.config(command=self.chat_box.yview)
        self.chat_box.pack(side="left", fill="both", expand=True)
        self.chat_box.bind("<1>", lambda e: self.chat_box.focus_set())

        self.chat_box.tag_config("user_name", foreground=PINK,   font=(SF, 9,  "bold"))
        self.chat_box.tag_config("user_text", foreground=TEXT,   font=(SF, 12))
        self.chat_box.tag_config("ai_name",   foreground=GREEN,  font=(SF, 9,  "bold"))
        self.chat_box.tag_config("ai_text",   foreground=TEXT,   font=(SF, 12))
        self.chat_box.tag_config("code_lbl",  foreground=CYAN,   font=(SF, 9,  "bold"))
        self.chat_box.tag_config("code_txt",  foreground=YELLOW, font=("Courier New", 11),
                                  background=BG_CODE)
        self.chat_box.tag_config("thinking",  foreground=GREEN,  font=(SF, 11, "italic"))
        self.chat_box.tag_config("divider",   foreground=TEXT_DIM)

        self._append_ai("Davinci",
            "Learning Hub is open! ◈\n\n"
            "I can search the web, fetch documentation, and help you learn anything.\n"
            "Click any site on the right panel to fetch it, or just ask me anything.\n\n"
            "What do you want to learn today?")

    # ── Site fetch shortcut ────────────────────────────────────────────────────
    def _fetch_site(self, name):
        url = TRUSTED_SITES.get(name)
        if not url: return
        self._append_user("Yussef", f"[Fetching: {name}]")
        self.conversation.append({"role": "user",
            "content": f"Please fetch and summarize the key information from: {name}"})
        self.is_thinking = True
        self._start_pulse()
        self.chat_box.config(state="normal")
        self.chat_box.insert("end", "\n◈ Fetching...\n", "thinking")
        self.chat_box.config(state="disabled")
        self.send_btn.config(state="disabled", bg=TEXT_DIM)
        threading.Thread(target=lambda: self._do_fetch(url, name), daemon=True).start()

    def _do_fetch(self, url, name):
        result = self._fetch_url(url, name)
        self._inject_and_retry(result, name)

    # ── Chat helpers ───────────────────────────────────────────────────────────
    def _append_user(self, name, text):
        self.chat_box.config(state="normal")
        self.chat_box.insert("end", f"\n{name}\n", "user_name")
        self.chat_box.insert("end", f"{text}\n", "user_text")
        self.chat_box.insert("end", "─"*60+"\n", "divider")
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")

    def _append_ai(self, name, text):
        self.chat_box.config(state="normal")
        self.chat_box.insert("end", f"\n{name}\n", "ai_name")
        segments = re.split(r"(```[\s\S]*?```)", text)
        for seg in segments:
            if seg.startswith("```") and seg.endswith("```"):
                code = seg.strip("`").strip()
                self.chat_box.insert("end", "{ code }\n", "code_lbl")
                self.chat_box.insert("end", code+"\n", "code_txt")
            elif seg.strip():
                parts = re.split(r"(https?://\S+)", seg)
                for part in parts:
                    if re.match(r"https?://\S+", part):
                        utag = f"url_{id(part)}"
                        self.chat_box.tag_config(utag, foreground=BLUE,
                            font=(SF, 11, "underline"))
                        self.chat_box.tag_bind(utag, "<Button-1>",
                            lambda e, u=part: __import__("webbrowser").open(u))
                        self.chat_box.tag_bind(utag, "<Enter>",
                            lambda e: self.chat_box.config(cursor="hand2"))
                        self.chat_box.tag_bind(utag, "<Leave>",
                            lambda e: self.chat_box.config(cursor="arrow"))
                        self.chat_box.insert("end", part, utag)
                    elif part:
                        self.chat_box.insert("end", part, "ai_text")
        self.chat_box.insert("end", "\n", "ai_text")
        self.chat_box.insert("end", "─"*60+"\n", "divider")
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")

    def _append_status(self, text, color=CYAN):
        self.chat_box.config(state="normal")
        tag = f"st_{id(text)}"
        self.chat_box.tag_config(tag, foreground=color, font=(SF, 9, "italic"))
        self.chat_box.insert("end", f"\n{text}\n", tag)
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")

    def _on_model_change(self, model):
        labels = {
            "llama3.2":         "general — great for theory, Spanish, career",
            "qwen2.5-coder:3b": "coding specialist — Python, Unity, C#",
        }
        self._append_status(f"◈ Switched to {model}  —  {labels.get(model,'')}", CYAN)

    def _start_pulse(self):
        self._pulse_active = True
        self._pulse_dot()

    def _stop_pulse(self):
        self._pulse_active = False
        self.status_text.config(text="● ONLINE", fg=GREEN)

    def _pulse_dot(self):
        if not self._pulse_active: return
        c = [YELLOW, GREEN, CYAN][int(time.time() * 2) % 3]
        self.status_text.config(text="◈ THINKING", fg=c)
        self.root.after(400, self._pulse_dot)

    def _on_enter(self, event):
        self._send_message()
        return "break"

    def _send_message(self):
        if self.is_thinking: return
        user_text = self.input_box.get("1.0", "end").strip()
        if not user_text: return
        self.input_box.delete("1.0", "end")

        if user_text.lower() == "clear":
            self.conversation = [{"role": "system", "content": LEARNING_PROMPT}]
            if os.path.exists(LEARNING_HISTORY_FILE):
                os.remove(LEARNING_HISTORY_FILE)
            self.chat_box.config(state="normal")
            self.chat_box.delete("1.0", "end")
            self.chat_box.config(state="disabled")
            self._append_ai("Davinci", "Cleared! Fresh start — what do you want to learn today?")
            return

        url_match = re.match(r'https?://\S+', user_text)
        self._append_user("Yussef", user_text)
        if url_match:
            self.conversation.append({"role": "user",
                "content": f"Please read and summarize this page: {user_text}"})
        else:
            self.conversation.append({"role": "user", "content": user_text})

        self.is_thinking = True
        self._start_pulse()
        self.chat_box.config(state="normal")
        self.chat_box.insert("end", "\n◈ Thinking...\n", "thinking")
        self.chat_box.config(state="disabled")
        self.chat_box.see("end")
        self.send_btn.config(state="disabled", bg=TEXT_DIM)
        threading.Thread(target=self._get_response, daemon=True).start()

    def _get_response(self):
        try:
            response = ollama.chat(model=self.selected_model.get(),
                                   messages=self.conversation)
            ai_text  = response["message"]["content"]
            action, value = self._parse_action(ai_text)
            if action == "search":
                result = self._web_search(value)
                self._inject_and_retry(result, value); return
            elif action == "fetch_named":
                url    = TRUSTED_SITES.get(value)
                result = self._fetch_url(url, value) if url else f"Site not found."
                self._inject_and_retry(result, value); return
            elif action == "fetch_url":
                result = self._fetch_url(value)
                self._inject_and_retry(result, value); return
            self.conversation.append({"role": "assistant", "content": ai_text})
            self.root.after(0, lambda: self._finish(ai_text))
        except Exception as e:
            self.root.after(0, lambda: self._finish(f"Error: {e}"))

    def _finish(self, ai_text):
        self.chat_box.config(state="normal")
        content = self.chat_box.get("1.0", "end")
        idx = content.rfind("\n◈ Thinking...\n")
        if idx != -1:
            s = f"1.0 + {idx} chars"
            e = f"1.0 + {idx + len(chr(10) + '◈ Thinking...' + chr(10))} chars"
            self.chat_box.delete(s, e)
        self.chat_box.config(state="disabled")
        self._append_ai("Davinci", ai_text)
        self._save_history()
        self.is_thinking = False
        self._stop_pulse()
        self.send_btn.config(state="normal", bg=GREEN)
        self.input_box.focus()

    def destroy(self):
        self.frame.destroy()

# ── App Controller ─────────────────────────────────────────────────────────────
class App:
    def __init__(self, root):
        self.root      = root
        self.root.title("DAVINCI // Game Design AI")
        self.root.geometry("1440x860")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        self.pm        = ProjectManager()
        self.current   = None
        self._show_home()

    def _show_home(self):
        # Destroy whatever is currently on screen
        if hasattr(self, "current") and self.current:
            self.current.destroy()
            self.current = None
        if hasattr(self, "home") and self.home:
            try: self.home.destroy()
            except: pass
            self.home = None
        self.home = HomeScreen(self.root, self.pm,
                               self._open_project,
                               self._open_learning)

    def _open_learning(self):
        if hasattr(self, "home") and self.home:
            self.home.destroy()
            self.home = None
        self.current = LearningHub(self.root, self._show_home)

    def _open_project(self, slug):
        self.pm.open_project(slug)
        if hasattr(self, "home") and self.home:
            self.home.destroy()
            self.home = None
        self.current = Workspace(self.root, self.pm, slug, self._show_home)

# ── Run ─────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app  = App(root)
    root.mainloop()
