import pygame
import sys
import random
import csv
import json
import os
import time
import math
from datetime import datetime
from battle_engine import WEAPON_NAMES, WEAPON_MAP, WEAPONS, EFFECTIVENESS, SYNERGY_CHAINS, OPPOSITE_PAIRS, ELEMENT_POOL, ELEMENT_PASSIVES, ELEMENT_POWER_CARDS, resolve_round
from ai_agent import AIAgent, BOT_PROFILES
from audio_gen import ensure_mysterious_bgm

pygame.init()
BGM_ENABLED = False
try:
    pygame.mixer.init()
    bgm_file = ensure_mysterious_bgm()
    pygame.mixer.music.load(bgm_file)
    pygame.mixer.music.set_volume(0.35)
    pygame.mixer.music.play(-1)
    BGM_ENABLED = True
except Exception as e:
    print("[AUDIO] BGM init skipped:", e)
WIDTH, HEIGHT = 1400, 768
WIN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Archery Combat Strategy — Tactical ML Arena")

# Typography
TITLE_FONT = pygame.font.SysFont("Segoe UI", 22, bold=True)
HEAD_FONT = pygame.font.SysFont("Segoe UI", 18, bold=True)
SUB_FONT = pygame.font.SysFont("Segoe UI", 14, bold=True)
FONT = pygame.font.SysFont("Segoe UI", 14)
SMALL = pygame.font.SysFont("Segoe UI", 12)
TINY = pygame.font.SysFont("Segoe UI", 11, bold=True)
BIG = pygame.font.SysFont("Segoe UI", 20, bold=True)
HUGE = pygame.font.SysFont("Segoe UI", 40, bold=True)

CLOCK = pygame.time.Clock()
FPS = 60

# Palette
BG_TOP = (10, 14, 24)
BG_BOT = (18, 22, 36)
PANEL_BG = (20, 26, 40)
PANEL_BORDER = (48, 62, 92)
ARENA_BG = (12, 16, 28)
ACCENT = (72, 158, 240)
GOLD = (255, 204, 77)
WHITE = (244, 247, 252)
MUTED = (148, 160, 184)
GREEN = (72, 207, 130)
RED = (245, 86, 98)
YELLOW = (255, 200, 65)
HIGHLIGHT = (255, 168, 52)

ELEMENT_COLORS = {
    "Fire": (245, 95, 75),
    "Ice": (130, 215, 255),
    "Water": (65, 165, 250),
    "Electric": (255, 224, 80),
    "Air": (175, 230, 245),
    "Earth": (182, 140, 88),
    "Toxin": (135, 220, 90),
    "Dark": (165, 105, 215),
    "Light": (255, 245, 165),
    "Chaos": (255, 95, 195),
    "Spirit": (125, 250, 205),
    "Metal": (185, 202, 220),
}

DIFF_COLORS = {
    "easy": GREEN,
    "medium": ACCENT,
    "hard": RED,
}


def get_element_color(elem):
    return ELEMENT_COLORS.get(elem, ACCENT)


# Layout rects
TOP_BAR = pygame.Rect(20, 12, WIDTH - 40, 48)
ARENA_RECT = pygame.Rect(20, TOP_BAR.bottom + 10, WIDTH - 40, 288)
PLAYER_PANEL = pygame.Rect(20, ARENA_RECT.bottom + 12, 670, 396)
AI_PANEL = pygame.Rect(710, ARENA_RECT.bottom + 12, 670, 396)

RESET_BTN = pygame.Rect(TOP_BAR.right - 92, TOP_BAR.y + 8, 82, 32)
BGM_BTN = pygame.Rect(TOP_BAR.right - 178, TOP_BAR.y + 8, 78, 32)
COMMIT_BTN = pygame.Rect(ARENA_RECT.centerx - 105, ARENA_RECT.bottom - 50, 210, 40)
PLAY_AGAIN_BTN = pygame.Rect(WIDTH // 2 - 105, HEIGHT // 2 + 63, 210, 44)

DIFF_ORDER = ["easy", "medium", "hard"]
DIFF_BTNS = {
    "easy": pygame.Rect(TOP_BAR.right - 625, TOP_BAR.y + 8, 134, 32),
    "medium": pygame.Rect(TOP_BAR.right - 483, TOP_BAR.y + 8, 148, 32),
    "hard": pygame.Rect(TOP_BAR.right - 327, TOP_BAR.y + 8, 140, 32),
}

TAB_ORDER = ["arena", "armory", "profile"]
TAB_BTNS = {
    "arena": pygame.Rect(TOP_BAR.x + 240, TOP_BAR.y + 8, 92, 32),
    "armory": pygame.Rect(TOP_BAR.x + 340, TOP_BAR.y + 8, 98, 32),
    "profile": pygame.Rect(TOP_BAR.x + 446, TOP_BAR.y + 8, 98, 32),
}

PROFILE_PATH = "player_profile.json"

# Card Grid (5 columns x 3 rows)
CARD_W, CARD_H = 120, 92
GAP_X, GAP_Y = 10, 12
MAX_ROUNDS = 5
ARROWS_PER_PAGE = 15


def build_backdrop():
    """Pre-render atmospheric twilight gradient + subtle tactical grid."""
    surf = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(BG_TOP[0] * (1 - t) + BG_BOT[0] * t)
        g = int(BG_TOP[1] * (1 - t) + BG_BOT[1] * t)
        b = int(BG_TOP[2] * (1 - t) + BG_BOT[2] * t)
        pygame.draw.line(surf, (r, g, b), (0, y), (WIDTH, y))
    # Subtle arena horizon lines
    for x in range(0, WIDTH, 48):
        pygame.draw.line(surf, (24, 30, 46), (x, 0), (x, HEIGHT), 1)
    for y in range(0, HEIGHT, 48):
        pygame.draw.line(surf, (24, 30, 46), (0, y), (WIDTH, y), 1)
    return surf


BACKDROP = build_backdrop()


def draw_element_icon(surface, elem, cx, cy, size=10):
    """Draw a crisp procedural emblem for each of the 12 elements."""
    col = get_element_color(elem)
    dark = (max(0, col[0] - 60), max(0, col[1] - 60), max(0, col[2] - 60))
    if elem == "Fire":
        pts = [(cx, cy - size), (cx + size * 0.7, cy + size * 0.2), (cx, cy + size), (cx - size * 0.7, cy + size * 0.2)]
        pygame.draw.polygon(surface, col, pts)
        pygame.draw.circle(surface, GOLD, (cx, cy + 2), max(2, size // 3))
    elif elem == "Ice":
        for ang in (0, 60, 120):
            rad = math.radians(ang)
            dx, dy = math.cos(rad) * size, math.sin(rad) * size
            pygame.draw.line(surface, col, (cx - dx, cy - dy), (cx + dx, cy + dy), 2)
    elif elem == "Water":
        pts = [(cx, cy - size), (cx + size * 0.75, cy + size * 0.35), (cx, cy + size), (cx - size * 0.75, cy + size * 0.35)]
        pygame.draw.polygon(surface, col, pts)
    elif elem == "Electric":
        pts = [(cx + 2, cy - size), (cx - 4, cy), (cx + 1, cy), (cx - 2, cy + size), (cx + 5, cy - 1), (cx, cy - 1)]
        pygame.draw.polygon(surface, col, pts)
    elif elem == "Air":
        pygame.draw.arc(surface, col, (cx - size, cy - size // 2, size * 2, size), 0, math.pi, 2)
        pygame.draw.arc(surface, col, (cx - size + 2, cy, size * 2 - 4, size), 0, math.pi, 2)
    elif elem == "Earth":
        pts = [(cx - size, cy + size * 0.7), (cx - size * 0.3, cy - size * 0.8), (cx + size * 0.2, cy - size * 0.3), (cx + size, cy + size * 0.7)]
        pygame.draw.polygon(surface, col, pts)
    elif elem == "Toxin":
        pygame.draw.circle(surface, col, (cx - 3, cy - 2), size // 2)
        pygame.draw.circle(surface, col, (cx + 3, cy - 2), size // 2)
        pygame.draw.circle(surface, col, (cx, cy + 4), size // 2)
    elif elem == "Dark":
        pygame.draw.circle(surface, col, (cx, cy), size - 1)
        pygame.draw.circle(surface, PANEL_BG, (cx + 4, cy - 2), size - 3)
    elif elem == "Light":
        pygame.draw.circle(surface, col, (cx, cy), size // 2)
        for ang in range(0, 360, 45):
            rad = math.radians(ang)
            pygame.draw.line(surface, col, (cx + math.cos(rad) * (size * 0.55), cy + math.sin(rad) * (size * 0.55)),
                             (cx + math.cos(rad) * size, cy + math.sin(rad) * size), 2)
    elif elem == "Chaos":
        pygame.draw.circle(surface, col, (cx, cy), size - 1, 2)
        pygame.draw.circle(surface, WHITE, (cx, cy), max(2, size // 3))
    elif elem == "Spirit":
        pts = [(cx, cy - size), (cx + size * 0.65, cy), (cx, cy + size), (cx - size * 0.65, cy)]
        pygame.draw.polygon(surface, col, pts)
        pygame.draw.polygon(surface, dark, pts, 1)
    else:  # Metal
        pts = [(cx - size * 0.6, cy - size * 0.8), (cx + size * 0.6, cy - size * 0.8), (cx + size, cy), (cx + size * 0.6, cy + size * 0.8), (cx - size * 0.6, cy + size * 0.8), (cx - size, cy)]
        pygame.draw.polygon(surface, col, pts)


def draw_archer(surface, cx, cy, facing_right=True, aura_color=ACCENT, pull=0.0, hit_flash=0.0):
    """Draw a stylized tactical archer silhouette with bow, quiver, and aura."""
    dir_sign = 1 if facing_right else -1
    # Ground shadow & aura ring
    pygame.draw.ellipse(surface, (10, 14, 22), (cx - 32, cy + 36, 64, 16))
    pygame.draw.ellipse(surface, aura_color, (cx - 30, cy + 38, 60, 12), 2)

    body_col = WHITE if hit_flash > 0 else (215, 226, 245) if facing_right else (235, 195, 200)
    cloak_col = (44, 96, 168) if facing_right else (138, 46, 62)
    if hit_flash > 0:
        cloak_col = RED

    # Cloak / torso
    cloak_pts = [
        (cx - 10 * dir_sign, cy - 12),
        (cx + 12 * dir_sign, cy - 10),
        (cx + 16 * dir_sign, cy + 36),
        (cx - 18 * dir_sign, cy + 36),
    ]
    pygame.draw.polygon(surface, cloak_col, cloak_pts)
    pygame.draw.polygon(surface, aura_color, cloak_pts, 1)

    # Head & hood
    pygame.draw.circle(surface, body_col, (cx, cy - 24), 11)
    pygame.draw.arc(surface, aura_color, (cx - 12, cy - 36, 24, 24), 0, math.pi, 2)

    # Bow arc in front
    bow_x = cx + 22 * dir_sign
    bow_rect = pygame.Rect(bow_x - 14, cy - 28, 28, 56)
    start_a = -math.pi / 2 if facing_right else math.pi / 2
    end_a = math.pi / 2 if facing_right else 3 * math.pi / 2
    pygame.draw.arc(surface, GOLD, bow_rect, start_a, end_a, 3)

    # Bowstring (pulled back during draw)
    pull_x = bow_x - int(14 * pull) * dir_sign
    pygame.draw.line(surface, (220, 230, 245), (bow_x, cy - 26), (pull_x, cy), 1)
    pygame.draw.line(surface, (220, 230, 245), (pull_x, cy), (bow_x, cy + 26), 1)
    if pull > 0.05:
        pygame.draw.line(surface, aura_color, (pull_x, cy), (bow_x + 12 * dir_sign, cy), 2)


# Animation classes
class ArrowAnimation:
    def __init__(self, start_x, start_y, end_x, end_y, color, element, delay=0.0):
        self.start_x = float(start_x)
        self.start_y = float(start_y)
        self.end_x = float(end_x)
        self.end_y = float(end_y)
        self.current_x = float(start_x)
        self.current_y = float(start_y)
        self.prev_x = float(start_x)
        self.prev_y = float(start_y)
        self.color = color
        self.element = element
        self.delay = delay
        self.elapsed = 0.0
        self.duration = 0.95
        self.progress = 0.0
        self.arc_height = random.uniform(32, 58)
        self.active = True

    def update(self, dt):
        self.elapsed += dt
        if self.elapsed < self.delay:
            return
        t = min(1.0, (self.elapsed - self.delay) / self.duration)
        self.progress = t
        ease = t * t * (3.0 - 2.0 * t)
        self.prev_x, self.prev_y = self.current_x, self.current_y
        self.current_x = self.start_x + (self.end_x - self.start_x) * ease
        arc = math.sin(t * math.pi) * self.arc_height
        self.current_y = self.start_y + (self.end_y - self.start_y) * ease - arc
        if t >= 1.0:
            self.active = False


class Shockwave:
    def __init__(self, x, y, color, max_radius=120):
        self.x = x
        self.y = y
        self.color = color
        self.radius = 6.0
        self.max_radius = max_radius
        self.life = 0.55
        self.max_life = 0.55

    def update(self, dt):
        self.life -= dt
        t = 1.0 - max(0.0, self.life / self.max_life)
        self.radius = 6.0 + (self.max_radius - 6.0) * (1 - (1 - t) ** 2)
        return self.life > 0


class HPAnimation:
    def __init__(self, target_hp, current_hp, duration=0.75):
        self.start_hp = float(current_hp)
        self.target_hp = float(target_hp)
        self.duration = duration
        self.timer = 0.0
        self.active = True

    def update(self, dt):
        self.timer += dt
        if self.timer >= self.duration:
            self.active = False
            return self.target_hp
        t = self.timer / self.duration
        t = t * t * (3.0 - 2.0 * t)
        return self.start_hp + (self.target_hp - self.start_hp) * t


class GameState:
    def __init__(self):
        self.phase = "player_pick"  # player_pick, animating, round_resolved, game_over
        self.selected_player_idxs = []
        self.animation_timer = 0.0
        self.animation_duration = 2.1
        self.clash_triggered = False
        self.hover_idx = -1
        self.particles = []
        self.shockwaves = []
        self.float_texts = []
        self.arrow_animations = []
        self.hp_animations = {"player": None, "ai": None}
        self.display_player_hp = 200.0
        self.display_ai_hp = 200.0
        self.player_flash = 0.0
        self.ai_flash = 0.0
        self.shake_timer = 0.0
        self.status_line = "Select 3 arrows from your quiver to begin Round 1."
        self.current_round_data = {}
        self.active_tab = "arena"  # arena, armory, profile
        self.profile_recorded = False
        self.armory_filter = "ALL"
        self.armory_selected = WEAPON_NAMES[0]
        self.armory_anim_t = 0.0
        self.armory_sparks = []


def load_profile():
    default = {
        "player_name": "Challenger",
        "wins": 0,
        "losses": 0,
        "draws": 0,
        "best_round_power": 0.0,
        "element_usage": {},
        "bot_records": {
            "easy": {"w": 0, "l": 0, "d": 0},
            "medium": {"w": 0, "l": 0, "d": 0},
            "hard": {"w": 0, "l": 0, "d": 0},
        },
        "history": [],
    }
    if os.path.exists(PROFILE_PATH):
        try:
            with open(PROFILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            default.update(data)
        except Exception:
            pass
    return default


def save_profile(prof):
    try:
        with open(PROFILE_PATH, "w", encoding="utf-8") as f:
            json.dump(prof, f, indent=2)
    except Exception:
        pass


player_profile = load_profile()


game_state = GameState()
agent = AIAgent(difficulty="medium")
round_no = 1


def reset_match():
    all_arrows = WEAPON_NAMES.copy()
    random.shuffle(all_arrows)
    match_pool = all_arrows[:30]
    p_deck = all_arrows[:15]
    random.shuffle(all_arrows)
    a_deck = all_arrows[:15]
    return 200, 200, p_deck, a_deck, match_pool


player_hp, ai_hp, player_deck, ai_deck, match_pool = reset_match()
match_id = int(time.time())


def do_reset():
    global player_hp, ai_hp, player_deck, ai_deck, match_pool, round_no, match_id
    player_hp, ai_hp, player_deck, ai_deck, match_pool = reset_match()
    round_no = 1
    match_id = int(time.time())
    game_state.selected_player_idxs.clear()
    game_state.particles.clear()
    game_state.shockwaves.clear()
    game_state.float_texts.clear()
    game_state.arrow_animations.clear()
    game_state.hp_animations = {"player": None, "ai": None}
    game_state.display_player_hp = 200.0
    game_state.display_ai_hp = 200.0
    game_state.player_flash = 0.0
    game_state.ai_flash = 0.0
    game_state.shake_timer = 0.0
    game_state.clash_triggered = False
    game_state.current_round_data = {}
    game_state.hover_idx = -1
    game_state.profile_recorded = False
    game_state.status_line = f"New match vs {agent.bot_name} ({agent.difficulty.upper()}) — pick 3 arrows."
    game_state.phase = "player_pick"


def save_human_log(m_id, r_no, remaining, picks, ai_picks, p_hp, a_hp, filename="human_game_log.csv"):
    file_exists = os.path.isfile(filename)
    with open(filename, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Match_ID", "Round", "Remaining_Pool", "Player_Picks", "AI_Picks", "Player_HP", "AI_HP"])
        writer.writerow([m_id, r_no, "|".join(remaining), "|".join(picks), "|".join(ai_picks), p_hp, a_hp])


def spawn_particles(cx, cy, color, count=24, speed=3.5):
    for _ in range(count):
        ang = random.uniform(0, 2 * math.pi)
        mag = random.uniform(0.4, 1.0) * speed
        game_state.particles.append({
            "x": float(cx),
            "y": float(cy),
            "vx": mag * math.cos(ang),
            "vy": mag * math.sin(ang),
            "life": random.uniform(0.35, 0.85),
            "max_life": 0.85,
            "size": random.randint(2, 5),
            "color": color,
        })


def add_float_text(x, y, text, color):
    game_state.float_texts.append({"x": float(x), "y": float(y), "text": text, "color": color, "vy": -0.9, "life": 1.3})


def update_fx(dt):
    game_state.player_flash = max(0.0, game_state.player_flash - dt)
    game_state.ai_flash = max(0.0, game_state.ai_flash - dt)
    game_state.shake_timer = max(0.0, game_state.shake_timer - dt)

    i = 0
    while i < len(game_state.particles):
        p = game_state.particles[i]
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vy"] += 0.05
        p["life"] -= dt
        if p["life"] <= 0:
            game_state.particles.pop(i)
        else:
            i += 1

    game_state.shockwaves = [sw for sw in game_state.shockwaves if sw.update(dt)]

    j = 0
    while j < len(game_state.float_texts):
        t = game_state.float_texts[j]
        t["y"] += t["vy"]
        t["life"] -= dt
        if t["life"] <= 0:
            game_state.float_texts.pop(j)
        else:
            j += 1

    k = 0
    while k < len(game_state.arrow_animations):
        arrow = game_state.arrow_animations[k]
        arrow.update(dt)
        if arrow.elapsed >= arrow.delay and arrow.active and random.random() < 0.7:
            spawn_particles(arrow.current_x, arrow.current_y, arrow.color, count=2, speed=1.1)
        if not arrow.active:
            spawn_particles(arrow.end_x, arrow.end_y, arrow.color, count=14, speed=3.0)
            game_state.arrow_animations.pop(k)
        else:
            k += 1


def draw_panel(rect, title, subtitle="", accent=ACCENT):
    # Drop shadow
    shadow = pygame.Rect(rect.x + 2, rect.y + 4, rect.width, rect.height)
    pygame.draw.rect(WIN, (6, 8, 14), shadow, border_radius=14)
    # Main body & border
    pygame.draw.rect(WIN, PANEL_BG, rect, border_radius=14)
    pygame.draw.rect(WIN, PANEL_BORDER, rect, 2, border_radius=14)
    # Header strip
    header = pygame.Rect(rect.x, rect.y, rect.width, 40)
    pygame.draw.rect(WIN, (28, 36, 56), header, border_top_left_radius=14, border_top_right_radius=14)
    pygame.draw.line(WIN, accent, (rect.x + 12, rect.y + 40), (rect.right - 12, rect.y + 40), 2)

    t_surf = HEAD_FONT.render(title, True, WHITE)
    WIN.blit(t_surf, (rect.x + 16, rect.y + 9))
    if subtitle:
        s_surf = SMALL.render(subtitle, True, MUTED)
        WIN.blit(s_surf, (rect.right - s_surf.get_width() - 16, rect.y + 13))


def draw_hp_bar(x, y, hp, width=230, height=22, label="HP", fill_col=GREEN):
    pygame.draw.rect(WIN, (12, 16, 26), (x, y, width, height), border_radius=11)
    frac = max(0.0, min(1.0, hp / 200.0))
    fill_w = int(width * frac)
    bar_col = fill_col if frac > 0.35 else (YELLOW if frac > 0.15 else RED)
    if fill_w > 0:
        pygame.draw.rect(WIN, bar_col, (x, y, fill_w, height), border_radius=11)
        # Top highlight sheen
        pygame.draw.rect(WIN, (255, 255, 255), (x + 4, y + 3, max(0, fill_w - 8), 3), border_radius=2)
    # Segments
    for seg in range(1, 4):
        sx = x + (width * seg) // 4
        pygame.draw.line(WIN, (20, 26, 40), (sx, y + 2), (sx, y + height - 2), 1)
    pygame.draw.rect(WIN, (75, 92, 125), (x, y, width, height), 2, border_radius=11)
    txt = TINY.render(f"{label}: {int(round(hp))}/200", True, WHITE)
    WIN.blit(txt, (x + width // 2 - txt.get_width() // 2, y + height // 2 - txt.get_height() // 2))


def draw_button(rect, label, hover=False, enabled=True, active=False, accent=ACCENT):
    if not enabled:
        bg = (36, 42, 56)
        border = (54, 62, 80)
        txt_col = (105, 115, 135)
    elif active:
        bg = accent
        border = WHITE
        txt_col = WHITE
    else:
        bg = (58, 125, 200) if hover else (40, 86, 145)
        border = (130, 195, 255) if hover else accent
        txt_col = WHITE
    pygame.draw.rect(WIN, bg, rect, border_radius=10)
    pygame.draw.rect(WIN, border, rect, 2, border_radius=10)
    txt = SUB_FONT.render(label, True, txt_col)
    WIN.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))


def draw_arrow_card(x, y, idx, name, selected=False, hovered=False, opponent=False, played=False):
    lift = -4 if (hovered and not opponent) else 0
    r = pygame.Rect(x, y + lift, CARD_W, CARD_H)
    elem = WEAPON_MAP[name]["Element"]
    dmg = WEAPON_MAP[name]["Damage"]
    ecol = get_element_color(elem)

    if played:
        bg = (74, 34, 46)
        border = RED
        bw = 3
    elif selected:
        bg = (40, 58, 86)
        border = GOLD
        bw = 3
    elif hovered and not opponent:
        bg = (44, 54, 76)
        border = ACCENT
        bw = 2
    elif opponent:
        bg = (28, 34, 48)
        border = (52, 62, 84)
        bw = 1
    else:
        bg = (34, 42, 60)
        border = (62, 76, 106)
        bw = 1

    # Card shadow & body
    pygame.draw.rect(WIN, (8, 10, 18), (r.x + 2, r.y + 3, r.width, r.height), border_radius=10)
    pygame.draw.rect(WIN, bg, r, border_radius=10)
    # Elemental top stripe
    pygame.draw.rect(WIN, ecol, (r.x, r.y, r.width, 6), border_top_left_radius=10, border_top_right_radius=10)
    pygame.draw.rect(WIN, border, r, bw, border_radius=10)

    # Index & element icon
    num_surf = TINY.render(f"#{idx + 1}", True, MUTED)
    WIN.blit(num_surf, (r.x + 8, r.y + 11))
    draw_element_icon(WIN, elem, r.right - 18, r.y + 20, size=8)

    # Arrow name (cleanly wrapped or trimmed)
    short_name = name.replace(" Arrow", "")
    name_surf = SUB_FONT.render(short_name, True, WHITE if not opponent or played else (205, 212, 226))
    WIN.blit(name_surf, (r.x + 8, r.y + 28))

    # Damage & Element Pill
    dmg_surf = TINY.render(f"DMG {dmg}", True, GOLD if selected or played else (210, 218, 232))
    WIN.blit(dmg_surf, (r.x + 8, r.bottom - 22))

    badge = pygame.Rect(r.right - 56, r.bottom - 24, 48, 17)
    pygame.draw.rect(WIN, ecol, badge, border_radius=8)
    esurf = TINY.render(elem[:6], True, (18, 20, 26))
    WIN.blit(esurf, (badge.centerx - esurf.get_width() // 2, badge.centery - esurf.get_height() // 2))


def render_player_deck():
    start_x = PLAYER_PANEL.x + 15
    start_y = PLAYER_PANEL.y + 54
    for idx, name in enumerate(player_deck[:15]):
        col = idx % 5
        row = idx // 5
        x = start_x + col * (CARD_W + GAP_X)
        y = start_y + row * (CARD_H + GAP_Y)
        draw_arrow_card(
            x, y, idx, name,
            selected=(idx in game_state.selected_player_idxs),
            hovered=(idx == game_state.hover_idx and game_state.phase == "player_pick"),
        )


def render_ai_deck():
    start_x = AI_PANEL.x + 15
    start_y = AI_PANEL.y + 54
    played = set(game_state.current_round_data.get("ai_combo", [])) if game_state.phase == "round_resolved" else set()
    for idx, name in enumerate(ai_deck[:15]):
        col = idx % 5
        row = idx // 5
        x = start_x + col * (CARD_W + GAP_X)
        y = start_y + row * (CARD_H + GAP_Y)
        draw_arrow_card(x, y, idx, name, opponent=True, played=(name in played))


def draw_battle_arena(shake_dx, shake_dy):
    rect = ARENA_RECT.move(shake_dx, shake_dy)
    pygame.draw.rect(WIN, (8, 10, 18), (rect.x + 2, rect.y + 4, rect.width, rect.height), border_radius=16)
    pygame.draw.rect(WIN, ARENA_BG, rect, border_radius=16)
    pygame.draw.rect(WIN, PANEL_BORDER, rect, 2, border_radius=16)

    # Center clash ring
    cx, cy = rect.centerx, rect.centery - 8
    pygame.draw.circle(WIN, (22, 30, 50), (cx, cy), 68, 2)
    pygame.draw.circle(WIN, (32, 46, 76), (cx, cy), 44, 1)

    # Champions & HP bars
    p_x, p_y = rect.x + 115, rect.centery - 6
    a_x, a_y = rect.right - 115, rect.centery - 6
    pull = min(1.0, game_state.animation_timer / 0.5) if game_state.phase == "animating" else (
        0.35 * len(game_state.selected_player_idxs) / 3.0 if game_state.phase == "player_pick" else 0.0
    )
    draw_archer(WIN, p_x, p_y, facing_right=True, aura_color=ACCENT, pull=pull, hit_flash=game_state.player_flash)
    draw_archer(WIN, a_x, a_y, facing_right=False, aura_color=DIFF_COLORS[agent.difficulty], pull=pull, hit_flash=game_state.ai_flash)

    # Labels & HP bars above champions
    p_lbl = HEAD_FONT.render("YOU", True, WHITE)
    WIN.blit(p_lbl, (p_x - p_lbl.get_width() // 2, rect.y + 16))
    draw_hp_bar(p_x - 95, rect.y + 44, game_state.display_player_hp, width=190, height=22, label="HP", fill_col=GREEN)

    ai_lbl = HEAD_FONT.render(agent.bot_name.upper(), True, DIFF_COLORS[agent.difficulty])
    WIN.blit(ai_lbl, (a_x - ai_lbl.get_width() // 2, rect.y + 16))
    draw_hp_bar(a_x - 95, rect.y + 44, game_state.display_ai_hp, width=190, height=22, label="HP", fill_col=ACCENT)

    # Center content by phase
    if game_state.phase == "player_pick":
        title = HEAD_FONT.render(f"ROUND {round_no} OF {MAX_ROUNDS} — LOCK IN 3 ARROWS", True, GOLD)
        WIN.blit(title, (cx - title.get_width() // 2, rect.y + 22))
        # 3 Quiver Slots (NO synergy/strategy hints!)
        slot_w, slot_h = 156, 74
        total_w = slot_w * 3 + 28
        sx0 = cx - total_w // 2
        sy0 = rect.y + 82
        for i in range(3):
            sr = pygame.Rect(sx0 + i * (slot_w + 14), sy0, slot_w, slot_h)
            if i < len(game_state.selected_player_idxs):
                aname = player_deck[game_state.selected_player_idxs[i]]
                elem = WEAPON_MAP[aname]["Element"]
                dmg = WEAPON_MAP[aname]["Damage"]
                ecol = get_element_color(elem)
                pygame.draw.rect(WIN, (34, 46, 70), sr, border_radius=12)
                pygame.draw.rect(WIN, ecol, sr, 2, border_radius=12)
                draw_element_icon(WIN, elem, sr.x + 22, sr.centery, size=11)
                n_s = SUB_FONT.render(aname.replace(" Arrow", ""), True, WHITE)
                d_s = TINY.render(f"{elem} • {dmg} DMG", True, GOLD)
                WIN.blit(n_s, (sr.x + 42, sr.y + 18))
                WIN.blit(d_s, (sr.x + 42, sr.y + 40))
            else:
                pygame.draw.rect(WIN, (18, 24, 38), sr, border_radius=12)
                pygame.draw.rect(WIN, (48, 60, 88), sr, 2, border_radius=12)
                empty_s = SMALL.render(f"Slot {i + 1}", True, MUTED)
                WIN.blit(empty_s, (sr.centerx - empty_s.get_width() // 2, sr.centery - empty_s.get_height() // 2))

        st = SMALL.render(game_state.status_line, True, MUTED)
        WIN.blit(st, (cx - st.get_width() // 2, sy0 + slot_h + 18))

    elif game_state.phase == "animating":
        pct = min(100, int((game_state.animation_timer / game_state.animation_duration) * 100))
        lbl = BIG.render(f"VOLLEY IN FLIGHT... {pct}%", True, GOLD)
        WIN.blit(lbl, (cx - lbl.get_width() // 2, rect.y + 24))

    elif game_state.phase == "round_resolved" and game_state.current_round_data:
        d = game_state.current_round_data
        if d["winner"] == "Player":
            banner, bcol = f"VICTORY!  AI TAKES {int(d['damage_to_ai'])} DMG", GREEN
        elif d["winner"] == "AI":
            banner, bcol = f"{agent.bot_name.upper()} WINS!  YOU TAKE {int(d['damage_to_player'])} DMG", RED
        else:
            banner, bcol = "CLASH TIED — NO DAMAGE", YELLOW

        b_surf = TITLE_FONT.render(banner, True, bcol)
        WIN.blit(b_surf, (cx - b_surf.get_width() // 2, rect.y + 22))

        # Side-by-side breakdown cards (shown AFTER round resolves)
        card_w, card_h = 310, 128
        p_card = pygame.Rect(cx - card_w - 20, rect.y + 68, card_w, card_h)
        a_card = pygame.Rect(cx + 20, rect.y + 68, card_w, card_h)

        for box, title_t, col, combo, base, syn, eff, pwr in [
            (p_card, "YOUR COMBO", GREEN, d["player_combo"], d["player_base"], d["player_syn"], d["player_elem_eff"], d["player_power"]),
            (a_card, f"{agent.bot_name.upper()} COMBO", RED, d["ai_combo"], d["ai_base"], d["ai_syn"], d["ai_elem_eff"], d["ai_power"]),
        ]:
            pygame.draw.rect(WIN, (22, 30, 48), box, border_radius=12)
            pygame.draw.rect(WIN, col, box, 2, border_radius=12)
            WIN.blit(SUB_FONT.render(title_t, True, col), (box.x + 12, box.y + 10))
            short_c = ", ".join(c.replace(" Arrow", "") for c in combo)
            WIN.blit(SMALL.render(short_c, True, WHITE), (box.x + 12, box.y + 34))
            WIN.blit(SMALL.render(f"Base: {base:.0f}  |  Synergy: {syn:.1f}x  |  Elem: {eff:.2f}x", True, MUTED), (box.x + 12, box.y + 62))
            WIN.blit(BIG.render(f"Power: {pwr:.1f}", True, GOLD), (box.x + 12, box.y + 90))


def record_match_to_profile(winner_hp, bot_hp):
    if game_state.profile_recorded:
        return
    game_state.profile_recorded = True
    diff = agent.difficulty
    rec = player_profile["bot_records"].setdefault(diff, {"w": 0, "l": 0, "d": 0})
    if winner_hp > bot_hp:
        player_profile["wins"] += 1
        rec["w"] += 1
        res = "WIN"
    elif bot_hp > winner_hp:
        player_profile["losses"] += 1
        rec["l"] += 1
        res = "LOSS"
    else:
        player_profile["draws"] += 1
        rec["d"] += 1
        res = "DRAW"
    player_profile["history"].insert(0, {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "bot": agent.bot_name,
        "difficulty": diff.upper(),
        "result": res,
        "score": f"{winner_hp} - {bot_hp}",
    })
    player_profile["history"] = player_profile["history"][:10]
    save_profile(player_profile)


def get_armory_filtered():
    if game_state.armory_filter == "ALL":
        return WEAPON_NAMES
    return [w["name"] for w in WEAPONS if w["Element"] == game_state.armory_filter]


def get_armory_filter_rects():
    filters = ["ALL"] + ELEMENT_POOL
    rects = {}
    x0, y0 = 36, 118
    for i, f_name in enumerate(filters):
        col = i % 7
        row = i // 7
        rects[f_name] = pygame.Rect(x0 + col * 106, y0 + row * 32, 98, 26)
    return rects


def draw_armory_tab(dt):
    game_state.armory_anim_t += dt
    left_panel = pygame.Rect(20, TOP_BAR.bottom + 12, 770, HEIGHT - TOP_BAR.bottom - 28)
    right_panel = pygame.Rect(806, TOP_BAR.bottom + 12, 574, HEIGHT - TOP_BAR.bottom - 28)

    draw_panel(left_panel, f"RULES & POWERS ({len(WEAPONS)} ARROWS)", "Click any arrow to inspect stats & passives", accent=GOLD)
    draw_panel(right_panel, "WEAPON SHOWCASE", "Classic Tactical Profile", accent=get_element_color(WEAPON_MAP[game_state.armory_selected]["Element"]))

    mx, my = pygame.mouse.get_pos()
    for f_name, f_rect in get_armory_filter_rects().items():
        col = GOLD if f_name == "ALL" else get_element_color(f_name)
        draw_button(
            f_rect,
            f_name,
            hover=f_rect.collidepoint((mx, my)),
            active=(game_state.armory_filter == f_name),
            accent=col,
        )

    filtered = get_armory_filtered()
    gx0, gy0 = 36, 190
    cw, ch, gx, gy = 114, 76, 10, 8
    for idx, name in enumerate(filtered[:36]):
        col_i, row_i = idx % 6, idx // 6
        x = gx0 + col_i * (cw + gx)
        y = gy0 + row_i * (ch + gy)
        r = pygame.Rect(x, y, cw, ch)
        elem = WEAPON_MAP[name]["Element"]
        dmg = WEAPON_MAP[name]["Damage"]
        ecol = get_element_color(elem)
        is_sel = (name == game_state.armory_selected)
        is_hov = r.collidepoint((mx, my))
        lift = -3 if is_hov else 0
        cr = pygame.Rect(x, y + lift, cw, ch)

        pygame.draw.rect(WIN, (38, 52, 78) if is_sel else ((34, 42, 62) if is_hov else (26, 32, 48)), cr, border_radius=10)
        pygame.draw.rect(WIN, ecol, (cr.x, cr.y, cr.width, 5), border_top_left_radius=10, border_top_right_radius=10)
        pygame.draw.rect(WIN, GOLD if is_sel else (ecol if is_hov else PANEL_BORDER), cr, 2 if (is_sel or is_hov) else 1, border_radius=10)

        draw_element_icon(WIN, elem, cr.right - 16, cr.y + 18, size=7)
        WIN.blit(SUB_FONT.render(name.replace(" Arrow", ""), True, WHITE), (cr.x + 8, cr.y + 16))
        WIN.blit(TINY.render(f"DMG {dmg}", True, GOLD), (cr.x + 8, cr.bottom - 22))
        badge = pygame.Rect(cr.right - 50, cr.bottom - 23, 42, 16)
        pygame.draw.rect(WIN, ecol, badge, border_radius=7)
        es = TINY.render(elem[:5], True, (18, 20, 26))
        WIN.blit(es, (badge.centerx - es.get_width() // 2, badge.centery - es.get_height() // 2))

    # Animated Showcase on Right
    sel = game_state.armory_selected
    info = WEAPON_MAP[sel]
    elem = info["Element"]
    dmg = info["Damage"]
    ecol = get_element_color(elem)

    scx, scy = right_panel.centerx, right_panel.y + 148
    pulse = 46 + math.sin(game_state.armory_anim_t * 3.2) * 6
    pygame.draw.circle(WIN, (28, 36, 56), (scx, scy), int(pulse + 16), 2)
    pygame.draw.circle(WIN, ecol, (scx, scy), int(pulse), 2)
    # Orbiting sparks
    for orb_i in range(4):
        ang = game_state.armory_anim_t * 2.2 + orb_i * (math.pi / 2)
        ox = scx + math.cos(ang) * (pulse + 10)
        oy = scy + math.sin(ang) * (pulse + 10)
        pygame.draw.circle(WIN, ecol, (int(ox), int(oy)), 4)
    draw_element_icon(WIN, elem, scx, scy, size=24)

    # Animated glowing arrow shaft below emblem
    shaft_y = scy + 72
    glow_w = int(170 + math.sin(game_state.armory_anim_t * 4.0) * 18)
    pygame.draw.line(WIN, ecol, (scx - glow_w // 2, shaft_y), (scx + glow_w // 2, shaft_y), 5)
    pygame.draw.polygon(WIN, WHITE, [(scx + glow_w // 2 + 12, shaft_y), (scx + glow_w // 2 - 4, shaft_y - 7), (scx + glow_w // 2 - 4, shaft_y + 7)])

    t_s = TITLE_FONT.render(sel.upper(), True, WHITE)
    WIN.blit(t_s, (scx - t_s.get_width() // 2, shaft_y + 22))
    tier = "APEX" if dmg >= 34 else ("HEAVY" if dmg >= 30 else ("BALANCED" if dmg >= 26 else "LIGHT"))
    sub_s = SUB_FONT.render(f"Element: {elem}   •   Base Power: {dmg}   •   Tier: {tier}", True, ecol)
    WIN.blit(sub_s, (scx - sub_s.get_width() // 2, shaft_y + 54))

    # Big Clear Mysterious Power & Hidden Effect Cards
    p_card = ELEMENT_POWER_CARDS.get(elem, {"power": elem.upper(), "mystery": "", "hidden": ""})
    strong_all = [d for (a, d), m in EFFECTIVENESS.items() if a == elem and m >= 1.5]
    weak_all = [d for (a, d), m in EFFECTIVENESS.items() if a == elem and m < 1.0]

    power_box = pygame.Rect(right_panel.x + 24, shaft_y + 84, right_panel.width - 48, 76)
    pygame.draw.rect(WIN, (26, 35, 54), power_box, border_radius=10)
    pygame.draw.rect(WIN, GOLD, power_box, 1, border_radius=10)
    WIN.blit(HEAD_FONT.render(f"MYSTIC POWER: {p_card['power']}", True, GOLD), (power_box.x + 14, power_box.y + 10))
    WIN.blit(FONT.render(p_card["mystery"][:66], True, WHITE), (power_box.x + 14, power_box.y + 40))

    hidden_box = pygame.Rect(right_panel.x + 24, shaft_y + 170, right_panel.width - 48, 72)
    pygame.draw.rect(WIN, (22, 30, 46), hidden_box, border_radius=10)
    pygame.draw.rect(WIN, ACCENT, hidden_box, 1, border_radius=10)
    WIN.blit(SUB_FONT.render("HIDDEN EFFECT & COMBO", True, ACCENT), (hidden_box.x + 14, hidden_box.y + 10))
    WIN.blit(FONT.render(p_card["hidden"][:68], True, (220, 228, 242)), (hidden_box.x + 14, hidden_box.y + 38))

    match_box = pygame.Rect(right_panel.x + 24, shaft_y + 252, right_panel.width - 48, 56)
    pygame.draw.rect(WIN, (20, 26, 42), match_box, border_radius=10)
    WIN.blit(SUB_FONT.render(f"STRONG VS: {', '.join(strong_all) or 'None'}", True, GREEN), (match_box.x + 14, match_box.y + 8))
    WIN.blit(SUB_FONT.render(f"WEAK VS: {', '.join(weak_all) or 'None'}", True, RED), (match_box.x + 14, match_box.y + 30))


def draw_profile_tab():
    main_rect = pygame.Rect(20, TOP_BAR.bottom + 12, WIDTH - 40, HEIGHT - TOP_BAR.bottom - 28)
    draw_panel(main_rect, f"PLAYER PROFILE — {player_profile['player_name'].upper()}", "Saved automatically to player_profile.json", accent=ACCENT)

    w, l, d = player_profile["wins"], player_profile["losses"], player_profile["draws"]
    total = w + l + d
    wr = (w / total * 100.0) if total > 0 else 0.0
    elem_usage = player_profile.get("element_usage", {})
    fav_elem = max(elem_usage.items(), key=lambda kv: kv[1])[0] if elem_usage else "None yet"

    stat_cards = [
        ("TOTAL MATCHES", str(total), ACCENT),
        ("RECORD (W-L-D)", f"{w} - {l} - {d}", GREEN if w >= l else RED),
        ("WIN RATE", f"{wr:.1f}%", GOLD),
        ("BEST ROUND POWER", f"{player_profile.get('best_round_power', 0.0):.1f}", HIGHLIGHT),
        ("FAVORITE ELEMENT", fav_elem, get_element_color(fav_elem) if fav_elem in ELEMENT_COLORS else WHITE),
    ]
    cw = 248
    for i, (lbl, val, col) in enumerate(stat_cards):
        sr = pygame.Rect(main_rect.x + 22 + i * (cw + 18), main_rect.y + 62, cw, 92)
        pygame.draw.rect(WIN, (26, 34, 52), sr, border_radius=12)
        pygame.draw.rect(WIN, col, sr, 2, border_radius=12)
        WIN.blit(SMALL.render(lbl, True, MUTED), (sr.x + 16, sr.y + 16))
        WIN.blit(TITLE_FONT.render(val, True, col), (sr.x + 16, sr.y + 44))

    # Bot Breakdown
    WIN.blit(HEAD_FONT.render("OPPONENT RECORDS", True, WHITE), (main_rect.x + 22, main_rect.y + 178))
    for i, d_key in enumerate(DIFF_ORDER):
        br = pygame.Rect(main_rect.x + 22 + i * 440, main_rect.y + 212, 420, 82)
        rec = player_profile["bot_records"].get(d_key, {"w": 0, "l": 0, "d": 0})
        bcol = DIFF_COLORS[d_key]
        pygame.draw.rect(WIN, (26, 34, 52), br, border_radius=12)
        pygame.draw.rect(WIN, bcol, br, 2, border_radius=12)
        WIN.blit(HEAD_FONT.render(f"{BOT_PROFILES[d_key]['name']} ({d_key.upper()})", True, bcol), (br.x + 16, br.y + 14))
        WIN.blit(FONT.render(f"Wins: {rec['w']}   |   Losses: {rec['l']}   |   Draws: {rec['d']}", True, WHITE), (br.x + 16, br.y + 46))

    # Recent Match History
    WIN.blit(HEAD_FONT.render("RECENT MATCH HISTORY", True, WHITE), (main_rect.x + 22, main_rect.y + 316))
    hist = player_profile.get("history", [])
    if not hist:
        WIN.blit(FONT.render("No completed matches yet. Finish a match in the ARENA tab to record stats!", True, MUTED), (main_rect.x + 22, main_rect.y + 356))
    else:
        for idx, row in enumerate(hist[:8]):
            hr = pygame.Rect(main_rect.x + 22, main_rect.y + 350 + idx * 38, main_rect.width - 44, 32)
            pygame.draw.rect(WIN, (24, 30, 46), hr, border_radius=8)
            rcol = GREEN if row["result"] == "WIN" else (RED if row["result"] == "LOSS" else YELLOW)
            WIN.blit(SMALL.render(row["time"], True, MUTED), (hr.x + 14, hr.y + 8))
            WIN.blit(SUB_FONT.render(f"vs {row['bot']} ({row['difficulty']})", True, WHITE), (hr.x + 170, hr.y + 7))
            WIN.blit(SUB_FONT.render(row["result"], True, rcol), (hr.x + 560, hr.y + 7))
            WIN.blit(FONT.render(f"Final HP: {row['score']}", True, GOLD), (hr.x + 700, hr.y + 7))


def draw_fx(shake_dx, shake_dy):
    for sw in game_state.shockwaves:
        alpha = max(0, min(255, int(200 * (sw.life / sw.max_life))))
        s = pygame.Surface((int(sw.radius * 2 + 6), int(sw.radius * 2 + 6)), pygame.SRCALPHA)
        pygame.draw.circle(s, (*sw.color, alpha), (int(sw.radius + 3), int(sw.radius + 3)), int(sw.radius), 3)
        WIN.blit(s, (sw.x - sw.radius - 3 + shake_dx, sw.y - sw.radius - 3 + shake_dy))

    for p in game_state.particles:
        pygame.draw.circle(WIN, p["color"], (int(p["x"] + shake_dx), int(p["y"] + shake_dy)), p["size"])

    for arrow in game_state.arrow_animations:
        if arrow.elapsed < arrow.delay or not arrow.active:
            continue
        ax = arrow.current_x + shake_dx
        ay = arrow.current_y + shake_dy
        dx = arrow.current_x - arrow.prev_x
        dy = arrow.current_y - arrow.prev_y
        ang = math.atan2(dy, dx) if (abs(dx) + abs(dy) > 0.01) else 0.0
        tail_x = ax - math.cos(ang) * 26
        tail_y = ay - math.sin(ang) * 26
        pygame.draw.line(WIN, arrow.color, (tail_x, tail_y), (ax, ay), 4)
        # Arrowhead
        tip = (ax + math.cos(ang) * 6, ay + math.sin(ang) * 6)
        left = (ax - math.cos(ang - 0.5) * 8, ay - math.sin(ang - 0.5) * 8)
        right = (ax - math.cos(ang + 0.5) * 8, ay - math.sin(ang + 0.5) * 8)
        pygame.draw.polygon(WIN, WHITE, [tip, left, right])

    for t in game_state.float_texts:
        alpha = max(0, min(255, int(255 * (t["life"] / 1.3))))
        surf = BIG.render(t["text"], True, t["color"])
        surf.set_alpha(alpha)
        WIN.blit(surf, (int(t["x"] + shake_dx) - surf.get_width() // 2, int(t["y"] + shake_dy)))


running = True
while running:
    dt = CLOCK.tick(FPS) / 1000.0

    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            running = False
            break

        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                running = False
                break
            elif ev.key == pygame.K_r:
                do_reset()

        if ev.type == pygame.MOUSEMOTION and game_state.phase == "player_pick":
            mx, my = ev.pos
            game_state.hover_idx = -1
            start_x, start_y = PLAYER_PANEL.x + 15, PLAYER_PANEL.y + 54
            for idx in range(min(15, len(player_deck))):
                col, row = idx % 5, idx // 5
                r = pygame.Rect(start_x + col * (CARD_W + GAP_X), start_y + row * (CARD_H + GAP_Y), CARD_W, CARD_H)
                if r.collidepoint((mx, my)):
                    game_state.hover_idx = idx
                    break

        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            mx, my = ev.pos

            # Tab navigation clicks
            tab_clicked = False
            for t_key, t_rect in TAB_BTNS.items():
                if t_rect.collidepoint((mx, my)):
                    game_state.active_tab = t_key
                    tab_clicked = True
                    break
            if tab_clicked:
                continue

            # Difficulty selector
            switched = False
            for d_key, d_rect in DIFF_BTNS.items():
                if d_rect.collidepoint((mx, my)):
                    agent.set_difficulty(d_key)
                    do_reset()
                    game_state.active_tab = "arena"
                    switched = True
                    break
            if switched:
                continue

            if BGM_BTN.collidepoint((mx, my)):
                if pygame.mixer.get_init():
                    if BGM_ENABLED:
                        pygame.mixer.music.pause()
                        BGM_ENABLED = False
                    else:
                        pygame.mixer.music.unpause()
                        BGM_ENABLED = True
                continue

            if RESET_BTN.collidepoint((mx, my)):
                do_reset()
                continue

            if game_state.active_tab == "armory":
                for f_name, f_rect in get_armory_filter_rects().items():
                    if f_rect.collidepoint((mx, my)):
                        game_state.armory_filter = f_name
                        filtered = get_armory_filtered()
                        if filtered and game_state.armory_selected not in filtered:
                            game_state.armory_selected = filtered[0]
                        break
                filtered = get_armory_filtered()
                gx0, gy0, cw, ch, gx, gy = 36, 190, 114, 76, 10, 8
                for idx, name in enumerate(filtered[:36]):
                    r = pygame.Rect(gx0 + (idx % 6) * (cw + gx), gy0 + (idx // 6) * (ch + gy), cw, ch)
                    if r.collidepoint((mx, my)):
                        game_state.armory_selected = name
                        break
                continue

            if game_state.active_tab != "arena":
                continue

            if game_state.phase == "player_pick":
                start_x, start_y = PLAYER_PANEL.x + 15, PLAYER_PANEL.y + 54
                for idx in range(min(15, len(player_deck))):
                    col, row = idx % 5, idx // 5
                    r = pygame.Rect(start_x + col * (CARD_W + GAP_X), start_y + row * (CARD_H + GAP_Y), CARD_W, CARD_H)
                    if r.collidepoint((mx, my)):
                        if idx in game_state.selected_player_idxs:
                            game_state.selected_player_idxs.remove(idx)
                            game_state.status_line = f"Removed {player_deck[idx]}."
                        elif len(game_state.selected_player_idxs) < 3:
                            game_state.selected_player_idxs.append(idx)
                            game_state.status_line = f"Locked {player_deck[idx]} ({len(game_state.selected_player_idxs)}/3)."
                        else:
                            game_state.status_line = "3 arrows already locked — click COMMIT VOLLEY or deselect one."
                        break

                if COMMIT_BTN.collidepoint((mx, my)) and len(game_state.selected_player_idxs) == 3:
                    player_choice = [player_deck[i] for i in game_state.selected_player_idxs]
                    predicted_proba = agent.predict_player_probs(player_deck)
                    ai_choice = agent.pick_ai_combo(ai_deck, player_deck, player_probs=predicted_proba)

                    details = resolve_round(player_choice, ai_choice, debug=True)
                    game_state.current_round_data = details
                    game_state.phase = "animating"
                    game_state.animation_timer = 0.0
                    game_state.clash_triggered = False

                    cx, cy = ARENA_RECT.centerx, ARENA_RECT.centery - 8
                    p_start_x, p_start_y = ARENA_RECT.x + 135, ARENA_RECT.centery - 6
                    a_start_x, a_start_y = ARENA_RECT.right - 135, ARENA_RECT.centery - 6

                    for i, arrow_name in enumerate(player_choice):
                        elem = WEAPON_MAP[arrow_name]["Element"]
                        game_state.arrow_animations.append(
                            ArrowAnimation(p_start_x, p_start_y + (i - 1) * 12, cx, cy + (i - 1) * 10, get_element_color(elem), elem, delay=0.25 + i * 0.14)
                        )
                    for i, arrow_name in enumerate(ai_choice):
                        elem = WEAPON_MAP[arrow_name]["Element"]
                        game_state.arrow_animations.append(
                            ArrowAnimation(a_start_x, a_start_y + (i - 1) * 12, cx, cy + (i - 1) * 10, get_element_color(elem), elem, delay=0.25 + i * 0.14)
                        )

            elif game_state.phase == "round_resolved":
                if COMMIT_BTN.collidepoint((mx, my)):
                    if player_hp <= 0 or ai_hp <= 0 or len(player_deck) < 3 or round_no >= MAX_ROUNDS:
                        record_match_to_profile(player_hp, ai_hp)
                        game_state.phase = "game_over"
                    else:
                        round_no += 1
                        game_state.selected_player_idxs.clear()
                        game_state.current_round_data = {}
                        game_state.status_line = f"Round {round_no} — pick 3 arrows from your remaining {len(player_deck)}."
                        game_state.phase = "player_pick"

            elif game_state.phase == "game_over":
                if PLAY_AGAIN_BTN.collidepoint((mx, my)):
                    do_reset()

    # Update animation & round resolution
    if game_state.phase == "animating":
        game_state.animation_timer += dt
        if game_state.animation_timer >= 1.35 and not game_state.clash_triggered:
            game_state.clash_triggered = True
            game_state.shake_timer = 0.28
            cx, cy = ARENA_RECT.centerx, ARENA_RECT.centery - 8
            game_state.shockwaves.append(Shockwave(cx, cy, GOLD, max_radius=130))
            spawn_particles(cx, cy, GOLD, count=36, speed=4.8)

        if game_state.animation_timer >= game_state.animation_duration:
            details = game_state.current_round_data
            if details["winner"] == "Player":
                dmg = int(details["damage_to_ai"])
                prev_ai = ai_hp
                ai_hp = max(0, ai_hp - dmg)
                game_state.hp_animations["ai"] = HPAnimation(ai_hp, prev_ai, duration=0.75)
                game_state.ai_flash = 0.35
                game_state.shockwaves.append(Shockwave(ARENA_RECT.right - 115, ARENA_RECT.centery - 6, GREEN, max_radius=90))
                add_float_text(ARENA_RECT.right - 115, ARENA_RECT.centery - 50, f"-{dmg}", RED)
            elif details["winner"] == "AI":
                dmg = int(details["damage_to_player"])
                prev_pl = player_hp
                player_hp = max(0, player_hp - dmg)
                game_state.hp_animations["player"] = HPAnimation(player_hp, prev_pl, duration=0.75)
                game_state.player_flash = 0.35
                game_state.shockwaves.append(Shockwave(ARENA_RECT.x + 115, ARENA_RECT.centery - 6, RED, max_radius=90))
                add_float_text(ARENA_RECT.x + 115, ARENA_RECT.centery - 50, f"-{dmg}", RED)
            else:
                add_float_text(ARENA_RECT.centerx, ARENA_RECT.centery - 40, "TIE!", YELLOW)

            if details.get("player_heal", 0) > 0:
                player_hp = min(200, player_hp + int(details["player_heal"]))
                add_float_text(ARENA_RECT.x + 115, ARENA_RECT.centery - 78, f"+{int(details['player_heal'])} HP", GREEN)
            if details.get("ai_heal", 0) > 0:
                ai_hp = min(200, ai_hp + int(details["ai_heal"]))
                add_float_text(ARENA_RECT.right - 115, ARENA_RECT.centery - 78, f"+{int(details['ai_heal'])} HP", GREEN)

            remaining_before_pick = player_deck.copy()
            # Track profile stats for player's chosen combo
            if details["player_power"] > player_profile.get("best_round_power", 0.0):
                player_profile["best_round_power"] = round(float(details["player_power"]), 1)
            for w in details["player_combo"]:
                el = WEAPON_MAP[w]["Element"]
                player_profile["element_usage"][el] = player_profile["element_usage"].get(el, 0) + 1
            save_profile(player_profile)

            for w in details["player_combo"]:
                if w in player_deck:
                    player_deck.remove(w)
            for w in details["ai_combo"]:
                if w in ai_deck:
                    ai_deck.remove(w)

            save_human_log(match_id, round_no, remaining_before_pick, details["player_combo"], details["ai_combo"], player_hp, ai_hp)
            game_state.phase = "round_resolved"

    # Smooth HP interpolation
    if game_state.hp_animations.get("player") and game_state.hp_animations["player"].active:
        game_state.display_player_hp = game_state.hp_animations["player"].update(dt)
    else:
        game_state.display_player_hp = float(player_hp)

    if game_state.hp_animations.get("ai") and game_state.hp_animations["ai"].active:
        game_state.display_ai_hp = game_state.hp_animations["ai"].update(dt)
    else:
        game_state.display_ai_hp = float(ai_hp)

    update_fx(dt)

    shake_dx = random.randint(-5, 5) if game_state.shake_timer > 0 else 0
    shake_dy = random.randint(-5, 5) if game_state.shake_timer > 0 else 0

    # RENDER
    WIN.blit(BACKDROP, (0, 0))

    # Top Bar
    pygame.draw.rect(WIN, PANEL_BG, TOP_BAR, border_radius=12)
    pygame.draw.rect(WIN, PANEL_BORDER, TOP_BAR, 2, border_radius=12)
    WIN.blit(TITLE_FONT.render("ARCHERY ARENA", True, WHITE), (TOP_BAR.x + 16, TOP_BAR.y + 9))

    mx, my = pygame.mouse.get_pos()
    for t_key in TAB_ORDER:
        t_rect = TAB_BTNS[t_key]
        draw_button(
            t_rect,
            "POWERS" if t_key == "armory" else t_key.upper(),
            hover=t_rect.collidepoint((mx, my)),
            active=(game_state.active_tab == t_key),
            accent=GOLD if t_key == "armory" else ACCENT,
        )

    round_pill = SUB_FONT.render(f"R{round_no}/{MAX_ROUNDS}", True, GOLD)
    WIN.blit(round_pill, (TOP_BAR.x + 562, TOP_BAR.y + 14))

    for d_key in DIFF_ORDER:
        d_rect = DIFF_BTNS[d_key]
        draw_button(
            d_rect,
            f"{d_key.title()}: {BOT_PROFILES[d_key]['name'].split()[-1]}",
            hover=d_rect.collidepoint((mx, my)),
            active=(agent.difficulty == d_key),
            accent=DIFF_COLORS[d_key],
        )
    draw_button(BGM_BTN, "BGM: ON" if BGM_ENABLED else "BGM: OFF", hover=BGM_BTN.collidepoint((mx, my)), active=BGM_ENABLED, accent=GOLD)
    draw_button(RESET_BTN, "RESET", hover=RESET_BTN.collidepoint((mx, my)), accent=RED)

    if game_state.active_tab == "armory":
        draw_armory_tab(dt)
        pygame.display.flip()
        continue
    elif game_state.active_tab == "profile":
        draw_profile_tab()
        pygame.display.flip()
        continue

    # Arena + Decks
    draw_battle_arena(shake_dx, shake_dy)

    draw_panel(PLAYER_PANEL, "YOUR QUIVER", f"{len(player_deck)} arrows left  •  {len(game_state.selected_player_idxs)}/3 locked", accent=ACCENT)
    render_player_deck()

    draw_panel(AI_PANEL, f"{agent.bot_name.upper()}'S QUIVER", f"{len(ai_deck)} arrows left  •  {agent.difficulty.upper()} AI", accent=DIFF_COLORS[agent.difficulty])
    render_ai_deck()

    # Main Action Button
    if game_state.phase == "player_pick":
        draw_button(COMMIT_BTN, "COMMIT VOLLEY", hover=COMMIT_BTN.collidepoint((mx, my)), enabled=(len(game_state.selected_player_idxs) == 3), active=(len(game_state.selected_player_idxs) == 3), accent=GREEN)
    elif game_state.phase == "round_resolved":
        draw_button(COMMIT_BTN, "NEXT ROUND", hover=COMMIT_BTN.collidepoint((mx, my)), enabled=True, active=True, accent=ACCENT)
    elif game_state.phase == "animating":
        draw_button(COMMIT_BTN, "CLASHING...", enabled=False)

    draw_fx(shake_dx, shake_dy)

    # Game Over Modal
    if game_state.phase == "game_over":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 10, 18, 205))
        WIN.blit(overlay, (0, 0))

        modal = pygame.Rect(WIDTH // 2 - 260, HEIGHT // 2 - 135, 520, 270)
        pygame.draw.rect(WIN, PANEL_BG, modal, border_radius=18)
        res_col = GREEN if player_hp > ai_hp else (RED if ai_hp > player_hp else YELLOW)
        pygame.draw.rect(WIN, res_col, modal, 3, border_radius=18)

        res_txt = "VICTORY!" if player_hp > ai_hp else ("DEFEAT!" if ai_hp > player_hp else "DRAW!")
        r_surf = HUGE.render(res_txt, True, res_col)
        WIN.blit(r_surf, (modal.centerx - r_surf.get_width() // 2, modal.y + 34))

        score_s = BIG.render(f"You: {player_hp} HP   vs   {agent.bot_name}: {ai_hp} HP", True, WHITE)
        WIN.blit(score_s, (modal.centerx - score_s.get_width() // 2, modal.y + 108))

        draw_button(PLAY_AGAIN_BTN, "PLAY AGAIN", hover=PLAY_AGAIN_BTN.collidepoint((mx, my)), active=True, accent=GREEN)

    pygame.display.flip()

pygame.quit()
sys.exit()
