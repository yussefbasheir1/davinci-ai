"""
visuals.py — Visual generators for Davinci
Generates: Character Relationships, Faction Hierarchy,
           Story Arc Timeline, Skill Trees, World Map
"""

import json
import os
import math
import tkinter as tk
from tkinter import simpledialog, messagebox
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import networkx as nx

# ── Files ──────────────────────────────────────────────────────────────────────
WORLD_FILE      = "world.json"
CHARACTERS_FILE = "characters.json"
IDEAS_FILE      = "ideas.json"

# ── Theme ──────────────────────────────────────────────────────────────────────
DARK_BG   = "#0d0d0d"
PANEL_BG  = "#141414"
ACCENT    = "#e94560"
WORLD_C   = "#aa88ff"
CHAR_C    = "#ff9944"
IDEA_C    = "#00cc66"
FACTION_C = "#4488ff"
TEXT_C    = "#f0f0f0"
DIM_C     = "#555555"

def _style_fig(fig, ax=None):
    fig.patch.set_facecolor(DARK_BG)
    if ax:
        if isinstance(ax, (list, tuple)):
            for a in ax:
                a.set_facecolor(PANEL_BG)
        else:
            ax.set_facecolor(PANEL_BG)

def _load(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# ── 1. Character Relationship Diagram ─────────────────────────────────────────
def show_character_relationships(characters_file=None):
    characters = _load(characters_file or CHARACTERS_FILE, {})
    if not characters:
        messagebox.showinfo("No Data", "No characters found. Create some characters first!")
        return

    G = nx.DiGraph()

    # Add nodes
    for name in characters:
        G.add_node(name)

    # Parse relationships field for edges
    for name, data in characters.items():
        rel_text = data.get("relationships", "")
        if not rel_text:
            continue
        # Parse "Rival: X / Ally: Y / Enemy: Z" style
        parts = rel_text.replace(",", "/").split("/")
        for part in parts:
            part = part.strip()
            if ":" in part:
                rel_type, target = part.split(":", 1)
                target = target.strip()
                if target in characters:
                    G.add_edge(name, target, label=rel_type.strip())

    fig, ax = plt.subplots(figsize=(10, 7))
    _style_fig(fig, ax)
    fig.canvas.manager.set_window_title("Character Relationships")

    pos = nx.spring_layout(G, k=2, seed=42)

    # Draw edges
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color=ACCENT,
                           arrows=True, arrowsize=20,
                           connectionstyle="arc3,rad=0.1",
                           width=1.5, alpha=0.7)

    # Edge labels
    edge_labels = nx.get_edge_attributes(G, "label")
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels,
                                  ax=ax, font_color=DIM_C, font_size=8)

    # Node circles
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=CHAR_C,
                           node_size=2000, alpha=0.9)

    # Node labels
    nx.draw_networkx_labels(G, pos, ax=ax, font_color=DARK_BG,
                             font_size=9, font_weight="bold")

    ax.set_title("Character Relationship Diagram", color=CHAR_C,
                 fontsize=14, fontweight="bold", pad=15)
    ax.axis("off")

    plt.tight_layout()
    plt.show()

# ── 2. Faction Hierarchy Chart ─────────────────────────────────────────────────
def show_faction_hierarchy(world_file=None):
    world = _load(world_file or WORLD_FILE, {})
    factions = world.get("faction", [])
    if not factions:
        messagebox.showinfo("No Data", "No factions found. Build your world first!")
        return

    fig, ax = plt.subplots(figsize=(12, 7))
    _style_fig(fig, ax)
    fig.canvas.manager.set_window_title("Faction Hierarchy")

    n = len(factions)
    cols = min(4, n)
    rows = math.ceil(n / cols)

    for i, faction in enumerate(factions):
        row = i // cols
        col = i % cols
        x = col / max(cols - 1, 1) if cols > 1 else 0.5
        y = 1 - (row / max(rows, 1)) - 0.1

        # Faction box
        box = FancyBboxPatch((x - 0.1, y - 0.07), 0.2, 0.12,
                              boxstyle="round,pad=0.01",
                              facecolor=PANEL_BG, edgecolor=FACTION_C,
                              linewidth=2, transform=ax.transAxes,
                              clip_on=False)
        ax.add_patch(box)

        # Faction name
        ax.text(x, y + 0.03, faction["name"],
                color=FACTION_C, fontsize=10, fontweight="bold",
                ha="center", va="center", transform=ax.transAxes)

        # Description snippet
        desc = faction["description"][:50] + "..." if len(faction["description"]) > 50 else faction["description"]
        ax.text(x, y - 0.02, desc,
                color=TEXT_C, fontsize=7, ha="center", va="center",
                transform=ax.transAxes, wrap=True)

    ax.set_title("Faction Hierarchy", color=FACTION_C,
                 fontsize=14, fontweight="bold")
    ax.axis("off")
    plt.tight_layout()
    plt.show()

# ── 3. Story Arc Timeline ──────────────────────────────────────────────────────
def show_story_arc_timeline(world_file=None):
    world = _load(world_file or WORLD_FILE, {})
    history = world.get("history", [])
    if not history:
        messagebox.showinfo("No Data", "No history events found. Build your world first!")
        return

    fig, ax = plt.subplots(figsize=(14, 5))
    _style_fig(fig, ax)
    fig.canvas.manager.set_window_title("Story Arc Timeline")

    n = len(history)
    positions = [i / max(n - 1, 1) for i in range(n)]

    # Main timeline line
    ax.axhline(y=0.5, xmin=0.02, xmax=0.98, color=ACCENT, linewidth=2, alpha=0.6)

    for i, (event, x) in enumerate(zip(history, positions)):
        # Alternate above/below
        y_text = 0.75 if i % 2 == 0 else 0.25
        y_dot  = 0.5

        # Dot on timeline
        ax.plot(x, y_dot, "o", color=WORLD_C, markersize=12, zorder=5)
        ax.plot(x, y_dot, "o", color=DARK_BG, markersize=6, zorder=6)

        # Connector line
        ax.plot([x, x], [y_dot, y_text + (0.05 if i % 2 == 0 else -0.05)],
                color=DIM_C, linewidth=1, linestyle="--", alpha=0.6)

        # Event title
        ax.text(x, y_text + (0.07 if i % 2 == 0 else -0.07),
                event["name"], color=WORLD_C, fontsize=9,
                fontweight="bold", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.3", facecolor=PANEL_BG,
                          edgecolor=WORLD_C, linewidth=1))

        # Description snippet
        desc = event["description"][:40] + "..." if len(event["description"]) > 40 else event["description"]
        ax.text(x, y_text + (0.14 if i % 2 == 0 else -0.14),
                desc, color=TEXT_C, fontsize=7, ha="center", va="center", alpha=0.8)

    ax.set_title("Story Arc Timeline", color=WORLD_C,
                 fontsize=14, fontweight="bold")
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(0, 1)
    ax.axis("off")
    plt.tight_layout()
    plt.show()

# ── 4. Skill / Ability Tree ────────────────────────────────────────────────────
def show_skill_tree(char_name=None, characters_file=None):
    characters = _load(characters_file or CHARACTERS_FILE, {})
    if not characters:
        messagebox.showinfo("No Data", "No characters found!")
        return

    if not char_name:
        names = list(characters.keys())
        if len(names) == 1:
            char_name = names[0]
        else:
            char_name = simpledialog.askstring(
                "Skill Tree", f"Which character? ({', '.join(names)})")
        if not char_name or char_name not in characters:
            return

    data       = characters[char_name]
    abilities  = data.get("abilities", "")
    if not abilities:
        messagebox.showinfo("No Data", f"No abilities defined for {char_name}!")
        return

    # Parse abilities into list
    skills = [s.strip() for s in abilities.replace(",", "/").split("/") if s.strip()]

    G = nx.DiGraph()
    G.add_node(char_name)
    for skill in skills:
        G.add_node(skill)
        G.add_edge(char_name, skill)

    fig, ax = plt.subplots(figsize=(10, 7))
    _style_fig(fig, ax)
    fig.canvas.manager.set_window_title(f"Skill Tree — {char_name}")

    pos = nx.spring_layout(G, k=2.5, seed=10)

    # Root node (character)
    nx.draw_networkx_nodes(G, pos, nodelist=[char_name],
                           ax=ax, node_color=CHAR_C, node_size=3000, alpha=0.95)
    nx.draw_networkx_labels(G, pos, labels={char_name: char_name},
                             ax=ax, font_color=DARK_BG, font_size=10,
                             font_weight="bold")

    # Skill nodes
    skill_nodes = [n for n in G.nodes if n != char_name]
    nx.draw_networkx_nodes(G, pos, nodelist=skill_nodes,
                           ax=ax, node_color=IDEA_C, node_size=1800, alpha=0.85)
    nx.draw_networkx_labels(G, pos, labels={n: n for n in skill_nodes},
                             ax=ax, font_color=DARK_BG, font_size=8,
                             font_weight="bold")

    nx.draw_networkx_edges(G, pos, ax=ax, edge_color=ACCENT,
                           arrows=True, arrowsize=15, width=2, alpha=0.7)

    ax.set_title(f"Skill Tree — {char_name}", color=CHAR_C,
                 fontsize=14, fontweight="bold", pad=15)
    ax.axis("off")
    plt.tight_layout()
    plt.show()

# ── 5. World Map Layout ────────────────────────────────────────────────────────
def show_world_map(world_file=None):
    world   = _load(world_file or WORLD_FILE, {})
    regions = world.get("region", [])
    if not regions:
        messagebox.showinfo("No Data", "No regions found. Build your world first!")
        return

    fig, ax = plt.subplots(figsize=(12, 8))
    _style_fig(fig, ax)
    fig.canvas.manager.set_window_title("World Map")

    # Place regions as styled land masses using random but seeded positions
    import random
    rng = random.Random(42)

    colors_list = [WORLD_C, FACTION_C, IDEA_C, ACCENT, "#44ccff", "#ff44cc"]

    for i, region in enumerate(regions):
        x = rng.uniform(0.1, 0.9)
        y = rng.uniform(0.1, 0.9)
        w = rng.uniform(0.12, 0.22)
        h = rng.uniform(0.08, 0.16)
        c = colors_list[i % len(colors_list)]

        # Region shape
        shape = FancyBboxPatch((x - w/2, y - h/2), w, h,
                                boxstyle="round,pad=0.02",
                                facecolor=c + "33",
                                edgecolor=c, linewidth=2,
                                transform=ax.transAxes)
        ax.add_patch(shape)

        # Region name
        ax.text(x, y + 0.01, region["name"],
                color=c, fontsize=9, fontweight="bold",
                ha="center", va="center", transform=ax.transAxes)

        # Description snippet
        desc = region["description"][:35] + "..." if len(region["description"]) > 35 else region["description"]
        ax.text(x, y - 0.03, desc,
                color=TEXT_C, fontsize=7, ha="center", va="center",
                transform=ax.transAxes, alpha=0.8)

    ax.set_title("World Map", color=WORLD_C, fontsize=16,
                 fontweight="bold", pad=15)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Grid overlay for map feel
    for x in [i/10 for i in range(11)]:
        ax.axvline(x=x, color=DIM_C, linewidth=0.3, alpha=0.3, transform=ax.transAxes)
    for y in [i/10 for i in range(11)]:
        ax.axhline(y=y, color=DIM_C, linewidth=0.3, alpha=0.3, transform=ax.transAxes)

    plt.tight_layout()
    plt.show()

# ── Launcher ───────────────────────────────────────────────────────────────────
VISUALS = {
    "character_relationships": ("👥 Character Relationships", show_character_relationships),
    "faction_hierarchy":       ("⚔️ Faction Hierarchy",      show_faction_hierarchy),
    "story_timeline":          ("📜 Story Arc Timeline",      show_story_arc_timeline),
    "skill_tree":              ("✨ Skill/Ability Tree",       show_skill_tree),
    "world_map":               ("🗺️ World Map",               show_world_map),
}

def launch_visual(key, world_file=None, characters_file=None):
    funcs = {
        "character_relationships": lambda: show_character_relationships(characters_file),
        "faction_hierarchy":       lambda: show_faction_hierarchy(world_file),
        "story_timeline":          lambda: show_story_arc_timeline(world_file),
        "skill_tree":              lambda: show_skill_tree(characters_file=characters_file),
        "world_map":               lambda: show_world_map(world_file),
    }
    f = funcs.get(key)
    if f: f()

if __name__ == "__main__":
    show_character_relationships()
