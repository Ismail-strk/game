import sys, random
from dataclasses import dataclass
import pygame

# ===================== Native (Flash SWF) =====================
NATIVE_W, NATIVE_H = 550, 650
FPS = 24

# ===================== Window (letterboxed) =====================
WIN_W, WIN_H = 825, 600
RESIZABLE = False

# ===================== HUD =====================
HUD_H = 56
HUD_Y = NATIVE_H - HUD_H

# ===================== Bars / rules =====================
POWER_MAX = 100.0
SPECIAL_MAX = 100.0

# POWER: static (no drain). Only decreases on obstacle hits.
HIT_POWER = 22.0

# SPECIAL: drains only while active
SPECIAL_DRAIN = 42.0
SPECIAL_ACTIVE_MAX = 3.0   # 3s max per activation
SPECIAL_COOLDOWN = 0.25

# ===================== Movement feel =====================
SPEED_MIN = 160.0
SPEED_MAX = 520.0
ACCEL = 520.0
FRICTION = 420.0
LATERAL_SPEED = 360.0

# ===================== Levels =====================
LEVELS = ["ROAD", "SEA", "SNOW"]
LEVEL_DURATION = 18.0
TRANSITION_TIME = 1.25

# ROAD layout (approx from screenshots)
ROAD_X = 110
ROAD_W = 330
LANES = 3
LANE_W = ROAD_W / LANES

PLAYER_W, PLAYER_H = 48, 60

# ===================== Entities =====================
@dataclass
class Obstacle:
    x: float
    y: float
    w: int
    h: int
    speed: float
    kind: str
    color: tuple

@dataclass
class Pickup:
    x: float
    y: float
    kind: str        # "gas" or "bubble"
    value: float

# ===================== Helpers =====================
def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def rect_center(cx, cy, w, h):
    return pygame.Rect(int(cx - w/2), int(cy - h/2), int(w), int(h))

def lane_center(i):
    return ROAD_X + (i + 0.5) * LANE_W

def draw_shadow(surf, cx, cy, rx, ry, alpha=85):
    sh = pygame.Surface((rx * 2, ry * 2), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, alpha), sh.get_rect())
    surf.blit(sh, (cx - rx, cy - ry))

# ===================== Pickups =====================
def draw_gas_pickup(surf, x, y):
    draw_shadow(surf, x, y + 14, 16, 6, 75)
    r = rect_center(x, y, 26, 26)
    pygame.draw.rect(surf, (255, 255, 255), r, border_radius=3)
    pygame.draw.rect(surf, (40, 40, 40), r, 2, border_radius=3)
    pygame.draw.line(surf, (220, 60, 60), (r.right - 7, r.top + 4), (r.right + 3, r.top - 6), 3)
    font = pygame.font.SysFont("arial", 12, bold=True)
    t = font.render("GAS", True, (30, 30, 30))
    surf.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2 + 1))

def draw_bubble_pickup(surf, x, y):
    draw_shadow(surf, x, y + 14, 16, 6, 75)
    pygame.draw.circle(surf, (210, 235, 255), (int(x), int(y)), 12)
    pygame.draw.circle(surf, (120, 170, 210), (int(x), int(y)), 12, 2)
    pygame.draw.circle(surf, (255, 255, 255), (int(x - 4), int(y - 4)), 3)

# ===================== Vehicles =====================
def draw_base_car(surf, r: pygame.Rect, body=(220, 40, 40)):
    outline = (25, 25, 25)
    pygame.draw.rect(surf, outline, r, 2)
    pygame.draw.rect(surf, body, r.inflate(-4, -4))

    inner = r.inflate(-10, -10)
    roof = pygame.Rect(inner.x + 3, inner.y + 6, inner.w - 6, inner.h // 2)
    pygame.draw.rect(surf, (220, 235, 245), roof)
    pygame.draw.rect(surf, (130, 140, 150), roof, 1)

    pygame.draw.line(
        surf, (90, 90, 95),
        (r.left + 10, r.bottom - 12),
        (r.right - 10, r.bottom - 12), 2
    )

    # wheels (small)
    pygame.draw.rect(surf, (10, 10, 10), (r.left - 4, r.top + 10, 6, 12))
    pygame.draw.rect(surf, (10, 10, 10), (r.left - 4, r.bottom - 22, 6, 12))
    pygame.draw.rect(surf, (10, 10, 10), (r.right - 2, r.top + 10, 6, 12))
    pygame.draw.rect(surf, (10, 10, 10), (r.right - 2, r.bottom - 22, 6, 12))

# ---- ROAD ----
def draw_road_normal(surf, cx, cy):
    r = rect_center(cx, cy, PLAYER_W, PLAYER_H)
    draw_shadow(surf, cx, cy + 28, 22, 8, 90)
    draw_base_car(surf, r, (220, 40, 40))

def draw_road_special(surf, cx, cy):
    # arms + "big wheels" like screenshot
    r = rect_center(cx, cy, PLAYER_W, PLAYER_H)
    draw_shadow(surf, cx, cy + 28, 28, 10, 105)
    draw_base_car(surf, r, (220, 40, 40))

    arm_col = (160, 180, 200)
    arm_out = (30, 30, 30)
    wheel = (10, 10, 10)

    pygame.draw.rect(surf, arm_out, (r.left - 18, r.top + 10, 16, 8), 1)
    pygame.draw.rect(surf, arm_col, (r.left - 17, r.top + 11, 14, 6))
    pygame.draw.rect(surf, wheel, (r.left - 26, r.top + 8, 8, 12))

    pygame.draw.rect(surf, arm_out, (r.right + 2, r.top + 10, 16, 8), 1)
    pygame.draw.rect(surf, arm_col, (r.right + 3, r.top + 11, 14, 6))
    pygame.draw.rect(surf, wheel, (r.right + 18, r.top + 8, 8, 12))

    pygame.draw.rect(surf, arm_out, (r.left - 18, r.bottom - 22, 16, 8), 1)
    pygame.draw.rect(surf, arm_col, (r.left - 17, r.bottom - 21, 14, 6))
    pygame.draw.rect(surf, wheel, (r.left - 26, r.bottom - 24, 8, 12))

    pygame.draw.rect(surf, arm_out, (r.right + 2, r.bottom - 22, 16, 8), 1)
    pygame.draw.rect(surf, arm_col, (r.right + 3, r.bottom - 21, 14, 6))
    pygame.draw.rect(surf, wheel, (r.right + 18, r.bottom - 24, 8, 12))

# ---- SEA ----
def draw_sea_normal(surf, cx, cy):
    # screenshot normal SEA: red car + 3 rear thrusters
    r = rect_center(cx, cy, PLAYER_W, PLAYER_H)
    draw_shadow(surf, cx, cy + 28, 24, 9, 85)
    draw_base_car(surf, r, (220, 40, 40))

    for dx in (-14, 0, 14):
        nozzle = pygame.Rect(r.centerx + dx - 4, r.bottom - 2, 8, 10)
        pygame.draw.rect(surf, (25, 25, 25), nozzle, 1)
        pygame.draw.rect(surf, (120, 160, 200), nozzle.inflate(-2, -2))

def draw_sea_special(surf, cx, cy):
    # screenshot SEA special: blue jet boat + spray + red top cone
    r = rect_center(cx, cy, PLAYER_W, PLAYER_H)
    draw_shadow(surf, cx, cy + 30, 28, 10, 105)

    outline = (25, 25, 25)
    body = (120, 160, 200)
    pygame.draw.rect(surf, outline, r, 2)
    pygame.draw.rect(surf, body, r.inflate(-4, -4))

    deck = pygame.Rect(r.left + 10, r.top + 10, r.w - 20, r.h - 26)
    pygame.draw.rect(surf, (170, 200, 225), deck)
    pygame.draw.rect(surf, (90, 110, 130), deck, 1)

    pygame.draw.rect(surf, (180, 40, 40), (r.centerx - 4, r.top + 6, 8, 14))
    pygame.draw.polygon(
        surf, (180, 40, 40),
        [(r.centerx - 8, r.top + 20), (r.centerx + 8, r.top + 20), (r.centerx, r.top + 32)]
    )

    for dx in (-14, 0, 14):
        jet = pygame.Rect(r.centerx + dx - 5, r.bottom - 6, 10, 10)
        pygame.draw.rect(surf, (30, 30, 30), jet)
        pygame.draw.rect(surf, (90, 120, 160), jet.inflate(-2, -2))
        pygame.draw.polygon(
            surf, (200, 235, 255),
            [(jet.centerx, jet.bottom), (jet.centerx - 6, jet.bottom + 16), (jet.centerx + 6, jet.bottom + 16)]
        )

# ---- SNOW ----
def draw_snow_normal(surf, cx, cy):
    # screenshot normal SNOW: red car + side wings + 2 flames
    r = rect_center(cx, cy, PLAYER_W, PLAYER_H)
    draw_shadow(surf, cx, cy + 28, 24, 9, 85)
    draw_base_car(surf, r, (220, 40, 40))

    wing = (140, 175, 210)
    out = (25, 25, 25)

    pygame.draw.polygon(surf, out, [(r.left + 10, r.centery + 4), (r.left - 18, r.centery + 14), (r.left + 10, r.centery + 22)], 2)
    pygame.draw.polygon(surf, wing, [(r.left + 10, r.centery + 6), (r.left - 16, r.centery + 14), (r.left + 10, r.centery + 20)])

    pygame.draw.polygon(surf, out, [(r.right - 10, r.centery + 4), (r.right + 18, r.centery + 14), (r.right - 10, r.centery + 22)], 2)
    pygame.draw.polygon(surf, wing, [(r.right - 10, r.centery + 6), (r.right + 16, r.centery + 14), (r.right - 10, r.centery + 20)])

    for dx in (-10, 10):
        nozzle = pygame.Rect(r.centerx + dx - 5, r.bottom - 4, 10, 10)
        pygame.draw.rect(surf, (30, 30, 30), nozzle)
        pygame.draw.polygon(
            surf, (255, 170, 60),
            [(nozzle.centerx - 4, nozzle.bottom + 2), (nozzle.centerx + 4, nozzle.bottom + 2), (nozzle.centerx, nozzle.bottom + 16)]
        )

def draw_snow_special(surf, cx, cy):
    # screenshot snow special: bigger wings + stronger boost
    r = rect_center(cx, cy, PLAYER_W, PLAYER_H)
    draw_shadow(surf, cx, cy + 30, 28, 10, 105)
    draw_base_car(surf, r, (220, 40, 40))

    wing = (140, 175, 210)
    out = (25, 25, 25)

    pygame.draw.polygon(surf, out, [(r.left + 8, r.centery - 2), (r.left - 34, r.centery + 10), (r.left + 8, r.centery + 26)], 2)
    pygame.draw.polygon(surf, wing, [(r.left + 8, r.centery), (r.left - 32, r.centery + 10), (r.left + 8, r.centery + 24)])

    pygame.draw.polygon(surf, out, [(r.right - 8, r.centery - 2), (r.right + 34, r.centery + 10), (r.right - 8, r.centery + 26)], 2)
    pygame.draw.polygon(surf, wing, [(r.right - 8, r.centery), (r.right + 32, r.centery + 10), (r.right - 8, r.centery + 24)])

    for dx in (-14, 0, 14):
        nozzle = pygame.Rect(r.centerx + dx - 6, r.bottom - 6, 12, 12)
        pygame.draw.rect(surf, (30, 30, 30), nozzle)
        pygame.draw.polygon(
            surf, (255, 190, 80),
            [(nozzle.centerx - 5, nozzle.bottom + 2), (nozzle.centerx + 5, nozzle.bottom + 2), (nozzle.centerx, nozzle.bottom + 22)]
        )

# ===================== Obstacles =====================
def draw_road_obstacle(surf, ob: Obstacle):
    draw_shadow(surf, ob.x, ob.y + 26, 20, 7, 80)
    if ob.kind == "truck":
        trailer = rect_center(ob.x, ob.y - 10, ob.w, ob.h + 30)
        pygame.draw.rect(surf, (25, 25, 25), trailer, 2)
        pygame.draw.rect(surf, (240, 240, 245), trailer.inflate(-4, -4))
        cab = rect_center(ob.x, ob.y + 18, ob.w, 34)
        pygame.draw.rect(surf, (25, 25, 25), cab, 2)
        pygame.draw.rect(surf, (220, 60, 40), cab.inflate(-4, -4))
        pygame.draw.circle(surf, (15, 15, 15), (cab.left + 8, cab.top + 6), 4)
    else:
        r = rect_center(ob.x, ob.y, ob.w, ob.h)
        draw_base_car(surf, r, ob.color)

def draw_sea_obstacle(surf, ob: Obstacle):
    draw_shadow(surf, ob.x, ob.y + 22, 22, 7, 80)
    r = rect_center(ob.x, ob.y, ob.w, ob.h)
    if ob.kind == "ship":
        pygame.draw.rect(surf, (25, 25, 25), r, 2)
        pygame.draw.rect(surf, (200, 150, 70), r.inflate(-4, -4))
        pygame.draw.rect(surf, (150, 40, 40), (r.left + 10, r.top + 8, r.w - 20, 16))
    elif ob.kind == "sub":
        pygame.draw.rect(surf, (25, 25, 25), r, 2)
        pygame.draw.rect(surf, (120, 160, 200), r.inflate(-4, -4))
        pygame.draw.rect(surf, (30, 30, 30), (r.centerx - 4, r.top - 10, 8, 14))
    else:
        pygame.draw.polygon(
            surf, (200, 220, 245),
            [(r.left, r.centery), (r.centerx - 12, r.top), (r.right, r.centery - 6),
             (r.centerx + 10, r.bottom), (r.centerx - 18, r.bottom - 6)]
        )
        pygame.draw.polygon(
            surf, (140, 175, 210),
            [(r.left + 3, r.centery), (r.centerx - 12, r.top + 3), (r.right - 3, r.centery - 4),
             (r.centerx + 8, r.bottom - 3), (r.centerx - 16, r.bottom - 8)], 2
        )

def draw_snow_obstacle(surf, ob: Obstacle):
    draw_shadow(surf, ob.x, ob.y + 18, 20, 7, 70)
    r = rect_center(ob.x, ob.y, ob.w, ob.h)
    if ob.kind == "building":
        pygame.draw.rect(surf, (25, 25, 25), r, 2)
        pygame.draw.rect(surf, (160, 160, 170), r.inflate(-4, -4))
        for i in range(3):
            pygame.draw.rect(surf, (90, 90, 100), (r.left + 10, r.top + 10 + i * 16, r.w - 20, 10))
    elif ob.kind == "tower":
        pygame.draw.rect(surf, (25, 25, 25), r, 2)
        pygame.draw.rect(surf, (120, 130, 140), r.inflate(-4, -4))
        pygame.draw.line(surf, (40, 40, 40), (r.centerx, r.top - 24), (r.centerx, r.top), 3)
        pygame.draw.circle(surf, (200, 40, 40), (r.centerx, r.top - 24), 3)
    else:
        pygame.draw.polygon(surf, (50, 90, 40), [(r.centerx, r.top), (r.left, r.bottom), (r.right, r.bottom)])
        pygame.draw.polygon(surf, (220, 235, 245), [(r.centerx, r.top), (r.centerx - 8, r.top + 12), (r.centerx + 8, r.top + 12)])

# ===================== Backgrounds =====================
def draw_bg_road(surf, scroll):
    surf.fill((0, 0, 0))
    pygame.draw.rect(surf, (90, 135, 60), (0, 0, ROAD_X, HUD_Y))
    pygame.draw.rect(surf, (90, 135, 60), (ROAD_X + ROAD_W, 0, NATIVE_W - (ROAD_X + ROAD_W), HUD_Y))
    pygame.draw.rect(surf, (190, 140, 90), (ROAD_X - 12, 0, 12, HUD_Y))
    pygame.draw.rect(surf, (190, 140, 90), (ROAD_X + ROAD_W, 0, 12, HUD_Y))
    pygame.draw.rect(surf, (70, 72, 80), (ROAD_X, 0, ROAD_W, HUD_Y))
    cx = ROAD_X + ROAD_W / 2
    pygame.draw.rect(surf, (230, 190, 70), (int(cx - 6), 0, 4, HUD_Y))
    pygame.draw.rect(surf, (230, 190, 70), (int(cx + 2), 0, 4, HUD_Y))

def draw_bg_sea(surf, scroll):
    surf.fill((0, 0, 0))
    pygame.draw.rect(surf, (110, 145, 185), (0, 0, NATIVE_W, HUD_Y))
    for i in range(6):
        y = (int(scroll * 0.4) + i * 120) % 240 - 40
        pygame.draw.ellipse(surf, (120, 155, 195), (40 + i * 80, y, 120, 60))

def draw_bg_snow(surf, scroll):
    surf.fill((0, 0, 0))
    pygame.draw.rect(surf, (245, 245, 247), (0, 0, NATIVE_W, HUD_Y))
    for i in range(5):
        x = 40 + i * 120
        y = 60 + (int(scroll * 0.2) + i * 70) % 220
        pygame.draw.ellipse(surf, (225, 235, 245), (x, y, 140, 40))

# ===================== HUD =====================
def draw_hud(surf, font, power, special):
    pygame.draw.rect(surf, (140, 25, 25), (0, HUD_Y, NATIVE_W, HUD_H))
    pygame.draw.rect(surf, (0, 0, 0), (NATIVE_W // 2 - 2, HUD_Y, 4, HUD_H))

    txt1 = font.render("POWER", True, (255, 255, 255))
    txt2 = font.render("SPECIAL", True, (255, 255, 255))
    surf.blit(txt1, (12, HUD_Y + 6))
    surf.blit(txt2, (NATIVE_W // 2 + 14, HUD_Y + 6))

    bar_y = HUD_Y + 26
    bar_h = 18
    left_x = 12
    right_x = NATIVE_W // 2 + 12
    bar_w = NATIVE_W // 2 - 24

    pygame.draw.rect(surf, (20, 20, 20), (left_x, bar_y, bar_w, bar_h))
    pygame.draw.rect(surf, (20, 20, 20), (right_x, bar_y, bar_w, bar_h))

    p_w = int(bar_w * (power / POWER_MAX))
    s_w = int(bar_w * (special / SPECIAL_MAX))
    pygame.draw.rect(surf, (150, 190, 235), (left_x, bar_y, p_w, bar_h))
    pygame.draw.rect(surf, (150, 190, 235), (right_x, bar_y, s_w, bar_h))

    pygame.draw.line(surf, (200, 220, 245), (left_x, bar_y), (left_x + bar_w, bar_y), 1)
    pygame.draw.line(surf, (200, 220, 245), (right_x, bar_y), (right_x + bar_w, bar_y), 1)

# ===================== Game =====================
class RoadTripGame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Road Trip (Flash-style) - Pygame")

        flags = pygame.RESIZABLE if RESIZABLE else 0
        self.window = pygame.display.set_mode((WIN_W, WIN_H), flags)
        self.clock = pygame.time.Clock()

        self.native = pygame.Surface((NATIVE_W, NATIVE_H))
        self.font = pygame.font.SysFont("consolas", 18, bold=True)
        self.big = pygame.font.SysFont("consolas", 34, bold=True)

        self.reset()

    def reset(self):
        self.level_idx = 0
        self.level = LEVELS[self.level_idx]
        self.level_time = 0.0

        self.scroll = 0.0
        self.score = 0.0

        self.power = POWER_MAX
        self.special = SPECIAL_MAX

        self.special_active = False
        self.special_timer = 0.0
        self.special_cd = 0.0

        self.player_x = lane_center(1)
        self.player_y = HUD_Y - 90
        self.speed = 240.0

        self.obstacles = []
        self.pickups = []

        self.spawn_acc_ob = 0.0
        self.spawn_acc_pk = 0.0

        self.game_over = False

        self.transitioning = False
        self.trans_t = 0.0
        self.next_level = None
        self.curr_scene_snapshot = None
        self.next_scene_snapshot = None

    # -------- Spawning --------
    def spawn_obstacle(self):
        L = self.level
        if L == "ROAD":
            lane = random.randrange(LANES)
            x = lane_center(lane)
            y = -80
            kind = random.choices(["car", "jeep", "truck"], weights=[0.55, 0.30, 0.15])[0]
            if kind == "truck":
                w, h = 52, 110
                sp = random.uniform(60, 160)
                col = (240, 240, 245)
            else:
                w, h = 46, 56
                sp = random.uniform(90, 220)
                col = random.choice([(220, 40, 40), (210, 210, 215), (160, 170, 210), (240, 150, 60)])
            self.obstacles.append(Obstacle(x, y, w, h, sp, kind, col))

        elif L == "SEA":
            x = random.uniform(80, NATIVE_W - 80)
            y = -90
            kind = random.choices(["ice", "ship", "sub"], weights=[0.45, 0.35, 0.20])[0]
            if kind == "ship":
                w, h = 220, 70
                sp = random.uniform(40, 120)
                col = (200, 150, 70)
            elif kind == "sub":
                w, h = 170, 55
                sp = random.uniform(50, 130)
                col = (120, 160, 200)
            else:
                w, h = 110, 90
                sp = random.uniform(30, 90)
                col = (200, 220, 245)
            self.obstacles.append(Obstacle(x, y, w, h, sp, kind, col))

        else:  # SNOW
            x = random.uniform(80, NATIVE_W - 80)
            y = -90
            kind = random.choices(["tree", "building", "tower"], weights=[0.45, 0.40, 0.15])[0]
            if kind == "building":
                w, h = 90, 180
                sp = random.uniform(20, 90)
                col = (160, 160, 170)
            elif kind == "tower":
                w, h = 70, 140
                sp = random.uniform(30, 100)
                col = (120, 130, 140)
            else:
                w, h = 80, 100
                sp = random.uniform(30, 110)
                col = (60, 100, 50)
            self.obstacles.append(Obstacle(x, y, w, h, sp, kind, col))

    def spawn_pickup(self):
        kind = "gas" if random.random() < 0.55 else "bubble"
        if self.level == "ROAD":
            x = lane_center(random.randrange(LANES))
        else:
            x = random.uniform(80, NATIVE_W - 80)
        y = -40
        val = 22.0 if kind == "gas" else 26.0
        self.pickups.append(Pickup(x, y, kind, val))

    # -------- Special --------
    def update_special(self, dt, keys):
        if self.special_cd > 0:
            self.special_cd -= dt

        want_special = keys[pygame.K_SPACE]

        if want_special and not self.special_active and self.special_cd <= 0 and self.special > 6 and not self.game_over:
            self.special_active = True
            self.special_timer = 0.0
            self.special_cd = SPECIAL_COOLDOWN

        if self.special_active:
            self.special_timer += dt
            self.special -= SPECIAL_DRAIN * dt

            if self.special <= 0:
                self.special = 0
                self.special_active = False
                self.game_over = True  # empty special ends ride (as in description)

            if self.special_timer >= SPECIAL_ACTIVE_MAX:
                self.special_active = False

        if not want_special:
            self.special_active = False

    # -------- Transition snapshots --------
    def start_transition(self):
        self.transitioning = True
        self.trans_t = 0.0
        self.curr_scene_snapshot = self.render_scene_snapshot(self.level)

        self.level_idx = (self.level_idx + 1) % len(LEVELS)
        self.next_level = LEVELS[self.level_idx]

        self.obstacles = []
        self.pickups = []
        self.spawn_acc_ob = 0.0
        self.spawn_acc_pk = 0.0
        self.level_time = 0.0

        self.next_scene_snapshot = self.render_scene_snapshot(self.next_level)

    def render_scene_snapshot(self, level_name):
        snap = pygame.Surface((NATIVE_W, NATIVE_H))
        self.draw_world(snap, level_name, for_snapshot=True)
        draw_hud(snap, self.font, self.power, self.special)
        return snap

    # -------- Update --------
    def update(self, dt):
        keys = pygame.key.get_pressed()

        if self.game_over:
            if keys[pygame.K_r]:
                self.reset()
            return

        if keys[pygame.K_r]:
            self.reset()
            return

        self.update_special(dt, keys)

        lr = 0
        if keys[pygame.K_LEFT]:
            lr -= 1
        if keys[pygame.K_RIGHT]:
            lr += 1
        self.player_x += lr * LATERAL_SPEED * dt

        if self.level == "ROAD":
            self.player_x = clamp(self.player_x, ROAD_X + 18, ROAD_X + ROAD_W - 18)
        else:
            self.player_x = clamp(self.player_x, 35, NATIVE_W - 35)

        if keys[pygame.K_UP]:
            self.speed += ACCEL * dt
        else:
            self.speed -= FRICTION * dt
        self.speed = clamp(self.speed, SPEED_MIN, SPEED_MAX)

        scroll = self.speed * dt
        self.scroll += scroll
        self.score += scroll * 0.05

        ramp = min(1.0, self.score / 2200.0)
        ob_rate = 0.85 + ramp * 0.60
        pk_rate = 0.35 + ramp * 0.10

        self.spawn_acc_ob += ob_rate * dt
        while self.spawn_acc_ob >= 1.0:
            self.spawn_acc_ob -= 1.0
            self.spawn_obstacle()

        self.spawn_acc_pk += pk_rate * dt
        while self.spawn_acc_pk >= 1.0:
            self.spawn_acc_pk -= 1.0
            self.spawn_pickup()

        for ob in self.obstacles:
            ob.y += scroll - ob.speed * dt
        for pk in self.pickups:
            pk.y += scroll

        self.obstacles = [o for o in self.obstacles if o.y < NATIVE_H + 220]
        self.pickups = [p for p in self.pickups if p.y < NATIVE_H + 80]

        pr = rect_center(self.player_x, self.player_y, PLAYER_W, PLAYER_H)

        # Collisions only hurt if special is NOT active (matches flash behavior)
        if not self.special_active:
            for ob in self.obstacles:
                rr = rect_center(ob.x, ob.y, ob.w, ob.h)
                if pr.colliderect(rr):
                    self.power -= HIT_POWER
                    self.player_x += -18 if self.player_x < ob.x else 18

                    if self.power <= 0:
                        self.power = 0
                        self.game_over = True
                    break

        remaining = []
        for pk in self.pickups:
            rr = rect_center(pk.x, pk.y, 26, 26)
            if pr.colliderect(rr):
                if pk.kind == "gas":
                    self.power = clamp(self.power + pk.value, 0, POWER_MAX)
                else:
                    self.special = clamp(self.special + pk.value, 0, SPECIAL_MAX)
            else:
                remaining.append(pk)
        self.pickups = remaining

        self.level_time += dt
        if not self.transitioning and self.level_time >= LEVEL_DURATION:
            self.start_transition()

        if self.transitioning:
            self.trans_t += dt
            if self.trans_t >= TRANSITION_TIME:
                self.transitioning = False
                self.level = self.next_level
                self.next_level = None
                self.curr_scene_snapshot = None
                self.next_scene_snapshot = None

    # -------- Draw world --------
    def draw_world(self, surf, level_name, for_snapshot=False):
        if level_name == "ROAD":
            draw_bg_road(surf, self.scroll)
        elif level_name == "SEA":
            draw_bg_sea(surf, self.scroll)
        else:
            draw_bg_snow(surf, self.scroll)

        # Decorative bits (optional)
        if level_name == "SEA":
            if (int(self.scroll) // 900) % 2 == 0:
                pygame.draw.rect(surf, (170, 120, 60), (60, 40, 260, 70))
                pygame.draw.rect(surf, (150, 40, 40), (80, 56, 220, 16))
            pygame.draw.polygon(surf, (200, 220, 245), [(40, 110), (120, 60), (180, 120), (160, 200), (70, 190)])
            pygame.draw.polygon(surf, (140, 175, 210), [(44, 112), (120, 64), (176, 120), (156, 196), (74, 186)], 2)

        if level_name == "SNOW":
            pygame.draw.rect(surf, (180, 180, 190), (40, 30, 90, 140))
            pygame.draw.rect(surf, (180, 180, 190), (150, 30, 90, 140))
            pygame.draw.rect(surf, (140, 150, 160), (350, 45, 120, 150))

        for ob in self.obstacles:
            if level_name == "ROAD":
                draw_road_obstacle(surf, ob)
            elif level_name == "SEA":
                draw_sea_obstacle(surf, ob)
            else:
                draw_snow_obstacle(surf, ob)

        for pk in self.pickups:
            if pk.kind == "gas":
                draw_gas_pickup(surf, pk.x, pk.y)
            else:
                draw_bubble_pickup(surf, pk.x, pk.y)

        if not for_snapshot:
            if level_name == "ROAD":
                (draw_road_special if self.special_active else draw_road_normal)(surf, self.player_x, self.player_y)
            elif level_name == "SEA":
                (draw_sea_special if self.special_active else draw_sea_normal)(surf, self.player_x, self.player_y)
            else:
                (draw_snow_special if self.special_active else draw_snow_normal)(surf, self.player_x, self.player_y)

    # -------- Draw frame --------
    def draw(self):
        if self.transitioning and self.curr_scene_snapshot and self.next_scene_snapshot:
            t = clamp(self.trans_t / TRANSITION_TIME, 0.0, 1.0)
            ease = t * t * (3 - 2 * t)  # smoothstep
            offset = int((1 - ease) * NATIVE_H)

            self.native.fill((0, 0, 0))
            self.native.blit(self.curr_scene_snapshot, (0, int(ease * 80)))
            self.native.blit(self.next_scene_snapshot, (0, -offset))

            fade = pygame.Surface((NATIVE_W, NATIVE_H), pygame.SRCALPHA)
            fade.fill((0, 0, 0, int(60 * (1 - abs(0.5 - t) * 2))))
            self.native.blit(fade, (0, 0))
        else:
            self.draw_world(self.native, self.level)
            draw_hud(self.native, self.font, self.power, self.special)

        if self.game_over:
            ov = pygame.Surface((NATIVE_W, NATIVE_H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 160))
            self.native.blit(ov, (0, 0))
            t1 = self.big.render("GAME OVER", True, (255, 255, 255))
            t2 = self.font.render("Press R to restart", True, (255, 255, 255))
            self.native.blit(t1, (NATIVE_W // 2 - t1.get_width() // 2, 280))
            self.native.blit(t2, (NATIVE_W // 2 - t2.get_width() // 2, 330))

        # ===== Letterbox render =====
        win_w, win_h = self.window.get_size()
        scale = min(win_w / NATIVE_W, win_h / NATIVE_H)
        scaled_w = int(NATIVE_W * scale)
        scaled_h = int(NATIVE_H * scale)

        frame = pygame.transform.scale(self.native, (scaled_w, scaled_h))
        self.window.fill((0, 0, 0))
        x = (win_w - scaled_w) // 2
        y = (win_h - scaled_h) // 2
        self.window.blit(frame, (x, y))
        pygame.display.flip()

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.VIDEORESIZE and RESIZABLE:
                    self.window = pygame.display.set_mode(e.size, pygame.RESIZABLE)

            self.update(dt)
            self.draw()

if __name__ == "__main__":
    RoadTripGame().run()
