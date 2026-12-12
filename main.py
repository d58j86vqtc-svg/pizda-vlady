import pygame
import random
import math
import os
import sys

pygame.init()

# Python-for-Android іноді повертає sys.platform="linux"; перевіряємо Android env.
IS_ANDROID = (sys.platform == "android" or "ANDROID_ARGUMENT" in os.environ)

# ==================================================
# НАЛАШТУВАННЯ
# ==================================================

W, H = 800, 600
FPS = 60  # стабільний ліміт кадрів для мобільних пристроїв

if IS_ANDROID:
    display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
else:
    display = pygame.display.set_mode((960, 720), pygame.RESIZABLE)

pygame.display.set_caption("pizda vlady")
if IS_ANDROID:
    pygame.mouse.set_visible(False)

screen = pygame.Surface((W, H))
clock = pygame.time.Clock()
_scaled_surface = None
_scaled_size = None

BASE = os.path.dirname(os.path.abspath(__file__))

# Музика фаз: файли evry.mp3 та koch.mp3 лежать поруч із грою.
_current_music_phase = None
def play_phase_music(phase_number):
    global _current_music_phase
    if _current_music_phase == phase_number:
        return
    track = "evry.mp3" if phase_number == 1 else "koch.mp3"
    path = os.path.join(BASE, track)
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(0.70)
        pygame.mixer.music.play(-1)
        _current_music_phase = phase_number
        print("Музика фази:", track)
    except (pygame.error, OSError) as exc:
        print(f"Не вдалося запустити {track}: {exc}")

BLACK = (8, 8, 12)
WHITE = (245, 245, 245)
RED = (245, 40, 55)
BLUE = (65, 155, 255)
YELLOW = (255, 220, 50)
ORANGE = (255, 120, 35)
PURPLE = (190, 70, 255)
GREEN = (65, 220, 120)
GRAY = (130, 130, 140)

font = pygame.font.SysFont("consolas", 23)
small = pygame.font.SysFont("consolas", 17)
big = pygame.font.SysFont("consolas", 36, bold=True)

# ==================================================
# ЗОБРАЖЕННЯ
# ==================================================

def load_image(names, size):
    files = os.listdir(BASE)

    for name in names:
        for filename in files:
            if filename.lower() in [
                name.lower() + ".png",
                name.lower() + ".webp",
                name.lower() + ".jpg",
                name.lower() + ".jpeg"
            ]:
                try:
                    img = pygame.image.load(
                        os.path.join(BASE, filename)
                    ).convert_alpha()

                    print("Завантажено:", filename)

                    return pygame.transform.smoothscale(img, size)

                except Exception as e:
                    print("Помилка зображення:", filename, e)

    return None


portrait1 = load_image(
    ["vodichka", "vodichka1", "boss", "phase1"],
    (250, 290)
)

portrait2 = load_image(
    [
        "v2", "phase2", "phase_2",
        "vodichka2", "vodichka_2",
        "boss2", "boss_2", "second_phase"
    ],
    (250, 290)
)

dayn_img = load_image(
    ["dayn", "dayn_sprite"],
    (42, 52)
)

# Екран перемоги: зображення та короткий звук після перемоги над босом.
victory_img = load_image(["masik"], (270, 370))

if portrait2 is None:
    print("УВАГА: Картинку другої фази не знайдено!")
    print("Назви її v2.png або vodichka2.png")

# ==================================================
# HP І СТАНИ
# ==================================================

BOSS_MAX_HP = 666

enemy_hp = BOSS_MAX_HP

MAX_PLAYER_HP = 20
player_hp = MAX_PLAYER_HP

# Чіт безсмертя: перемикається клавішею Alt лише на ПК.
god_mode = False

phase = 1

state = "menu"
next_state = "menu"

menus = ["FIGHT", "ACT", "ITEM", "MERCY"]
menu_choice = 0

message = ""
message_timer = 0

attack_started = 0
attack_timer = 0
attack_duration = 7500

# Мінігра удару: індикатор рухається по шкалі, гравець має
# натиснути Z/Enter/Space або торкнутися екрана ближче до центру.
fight_started = 0
FIGHT_BAR_LEFT = 220
FIGHT_BAR_RIGHT = 580
FIGHT_MARKER_SPEED = 430  # пікселів за секунду

last_attack = ""

last_damage = 0
DAMAGE_COOLDOWN = 650

act_used = False
item_index = 0

dialogues = [
    "Водичка: Ну що, готовий?",
    "Водичка: Лови мої краплі!",
    "Водичка: Ти не пройдеш!",
    "Водичка: А тепер серйозно!",
    "Водичка: ХА-ХА-ХА!"
]

dialogue_index = 0

# ==================================================
# АРЕНА І ГРАВЕЦЬ
# ==================================================

arena = pygame.Rect(220, 315, 360, 180)

soul = pygame.Rect(0, 0, 16, 16)
soul.center = arena.center

dayn_rect = pygame.Rect(0, 0, 36, 46)
dayn_rect.center = (arena.left + 35, arena.top + 35)

PLAYER_SPEED = 5

projectiles = []

# ==================================================
# АТАКИ
# ==================================================

OLD_ATTACKS = [
    "rain",
    "side_sweep",
    "bubble_burst",
    "crossfire",
    "aimed_drop",
    "spiral",
    "wall_gap",
    "orbit_burst",
    "zigzag_wave",
    "lane_barrage",
    "laser",
    "dayn_chase"
]

NEW_ATTACKS = [
    "double_laser",
    "laser_grid",
    "laser_cross",
    "laser_wall",
    "triple_barrage",
    "homing",
    "explosion_ring",
    "bubble_wave",
    "dayn_rush"
]

# ==================================================
# ЛАЗЕРИ
# ==================================================

lasers = []
laser_phase = "none"

laser_warning = 1000
laser_fire = 650
laser_pause = 500

laser_cycle_start = 0


def make_laser(x1, y1, x2, y2, width=15):
    return {
        "x1": x1,
        "y1": y1,
        "x2": x2,
        "y2": y2,
        "width": width
    }


def generate_lasers():
    global lasers, laser_warning, laser_fire, laser_pause

    lasers = []

    laser_warning = random.randint(
        850 if phase == 1 else 430,
        1150 if phase == 1 else 650
    )

    laser_fire = random.randint(
        520 if phase == 1 else 760,
        760 if phase == 1 else 1050
    )

    laser_pause = random.randint(220, 500) if phase == 1 else random.randint(100, 260)

    if last_attack == "laser":
        if random.choice([True, False]):
            y = random.randint(arena.top + 15, arena.bottom - 15)
            lasers.append(
                make_laser(arena.left, y, arena.right, y, 17 if phase == 1 else 23)
            )
        else:
            x = random.randint(arena.left + 15, arena.right - 15)
            lasers.append(
                make_laser(x, arena.top, x, arena.bottom, 17 if phase == 1 else 23)
            )

    elif last_attack == "double_laser":
        if random.choice([True, False]):
            for _ in range(2):
                y = random.randint(arena.top + 15, arena.bottom - 15)
                lasers.append(
                    make_laser(arena.left, y, arena.right, y, 17 if phase == 1 else 23)
                )
        else:
            for _ in range(2):
                x = random.randint(arena.left + 15, arena.right - 15)
                lasers.append(
                    make_laser(x, arena.top, x, arena.bottom, 17 if phase == 1 else 23)
                )

    elif last_attack == "laser_grid":
        for _ in range(random.randint(3, 5) if phase == 1 else random.randint(4, 6)):
            y = random.randint(arena.top + 10, arena.bottom - 10)
            lasers.append(
                make_laser(arena.left, y, arena.right, y, 17 if phase == 1 else 23)
            )

    elif last_attack == "laser_cross":
        x = random.randint(arena.left + 30, arena.right - 30)
        y = random.randint(arena.top + 25, arena.bottom - 25)

        lasers.append(
            make_laser(arena.left, y, arena.right, y, 17 if phase == 1 else 23)
        )
        lasers.append(
            make_laser(x, arena.top, x, arena.bottom, 17 if phase == 1 else 23)
        )

    elif last_attack == "laser_wall":
        gap = random.randint(arena.top + 25, arena.bottom - 25)

        for y in range(arena.top + 8, arena.bottom, 22):
            if abs(y - gap) > (25 if phase == 1 else 17):
                lasers.append(
                    make_laser(arena.left, y, arena.right, y, 17 if phase == 1 else 23)
                )


def update_lasers(now):
    global laser_phase, laser_cycle_start

    cycle = laser_warning + laser_fire + laser_pause
    elapsed = now - laser_cycle_start

    current_cycle = elapsed // cycle
    t = elapsed % cycle

    if t < laser_warning:
        laser_phase = "warning"

    elif t < laser_warning + laser_fire:
        laser_phase = "fire"

    else:
        laser_phase = "none"

    # Нове випадкове розташування для кожного циклу
    if current_cycle != update_lasers.last_cycle:
        update_lasers.last_cycle = current_cycle
        generate_lasers()


update_lasers.last_cycle = -1


def point_line_distance(px, py, x1, y1, x2, y2):
    dx = x2 - x1
    dy = y2 - y1

    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)

    t = (
        (px - x1) * dx + (py - y1) * dy
    ) / (dx * dx + dy * dy)

    t = max(0, min(1, t))

    cx = x1 + t * dx
    cy = y1 + t * dy

    return math.hypot(px - cx, py - cy)


def draw_lasers():
    if laser_phase == "none":
        return

    for laser in lasers:
        if laser_phase == "warning":
            color = YELLOW
            width = 3
        else:
            color = RED
            width = laser["width"]

        pygame.draw.line(
            screen,
            color,
            (laser["x1"], laser["y1"]),
            (laser["x2"], laser["y2"]),
            width
        )

    if laser_phase == "warning":
        draw_text("LASER CHARGING!", 300, 105, YELLOW, small)
    else:
        draw_text("DANGER!", 350, 105, RED, small)


# ==================================================
# СНАРЯДИ
# ==================================================

def add_projectile(x, y, vx, vy, radius=7, color=BLUE):
    projectiles.append({
        "rect": pygame.Rect(
            int(x), int(y),
            radius * 2, radius * 2
        ),
        "vx": vx,
        "vy": vy,
        "color": color
    })


def aimed_projectile(speed=5, color=PURPLE):
    dx = soul.centerx - arena.centerx
    dy = soul.centery - arena.centery

    distance = max(1, math.hypot(dx, dy))

    add_projectile(
        arena.centerx,
        arena.centery,
        dx / distance * speed,
        dy / distance * speed,
        8,
        color
    )


# ==================================================
# СТАРІ АТАКИ
# ==================================================

def spawn_old_attack():
    """Створює одну контрольовану хвилю старих атак."""
    difficulty = 1.18 if phase == 1 else 1.78

    if last_attack == "rain":
        # Дощ падає групами, залишаючи проміжки для ухилення.
        count = 4 if phase == 1 else 6
        lane = random.randint(0, 2)
        for i in range(count):
            x = arena.left + 22 + i * max(1, (arena.width - 50) // max(1, count - 1))
            if lane == 1:
                x += random.randint(-10, 10)
            add_projectile(x, arena.top - 18, 0, random.uniform(3.8, 5.2) * difficulty, 7, BLUE)

    elif last_attack == "side_sweep":
        # Чергуємо напрямок, щоб гравець не міг стояти в одному куті.
        side = getattr(spawn_old_attack, "side", 1)
        spawn_old_attack.side = -side
        for y in range(arena.top + 18, arena.bottom - 5, 34):
            x = arena.right + 12 if side > 0 else arena.left - 24
            vx = -5.0 * difficulty if side > 0 else 5.0 * difficulty
            add_projectile(x, y, vx, 0, 8, BLUE)

    elif last_attack == "bubble_burst":
        # Бульбашки підіймаються віялом.
        for i in range(7):
            vx = (i - 3) * 0.8
            add_projectile(arena.centerx + random.randint(-18, 18),
                           arena.bottom + 10, vx,
                           -random.uniform(3.5, 5.2) * difficulty, 8, BLUE)

    elif last_attack == "crossfire":
        # Перехресні хвилі приходять не одночасно.
        for _ in range(3 if phase == 1 else 4):
            y = random.randint(arena.top + 12, arena.bottom - 12)
            x = random.randint(arena.left + 12, arena.right - 12)
            add_projectile(arena.right + 12, y, -4.8 * difficulty, 0, 7, BLUE)
            add_projectile(x, arena.top - 16, 0, 4.8 * difficulty, 7, ORANGE)

    elif last_attack == "aimed_drop":
        # Цілиться трохи попереду душі, але не в саму точку.
        lead = random.randint(-34, 34)
        x = max(arena.left + 8, min(arena.right - 16, soul.centerx + lead))
        add_projectile(x, arena.top - 20, 0, 5.5 * difficulty, 9, ORANGE)

    elif last_attack in ("spiral", "orbit_burst"):
        step = 45 if last_attack == "spiral" else 60
        angle = getattr(spawn_old_attack, "angle", 0)
        spawn_old_attack.angle = (angle + 17) % 360
        for offset in range(0, 360, step):
            rad = math.radians(angle + offset)
            speed = (3.2 if last_attack == "spiral" else 3.8) * difficulty
            add_projectile(arena.centerx, arena.centery,
                           math.cos(rad) * speed, math.sin(rad) * speed, 7, PURPLE)

    elif last_attack == "wall_gap":
        gap = random.randint(arena.top + 35, arena.bottom - 35)
        for y in range(arena.top + 10, arena.bottom - 5, 24):
            if abs(y - gap) > 30:
                add_projectile(arena.right + 12, y, -4.5 * difficulty, 0, 8, BLUE)

    elif last_attack == "zigzag_wave":
        for i in range(6 if phase == 1 else 8):
            x = arena.left + 18 + i * (arena.width - 36) // max(1, (6 if phase == 1 else 8) - 1)
            direction = -1 if i % 2 else 1
            add_projectile(x, arena.top - 18, direction * 2.2 * difficulty,
                           4.5 * difficulty, 7, ORANGE)

    elif last_attack == "lane_barrage":
        lane = random.choice([arena.top + 32, arena.centery, arena.bottom - 32])
        # Три снаряди з невеликим вертикальним розносом.
        for offset in (-26, 0, 26):
            add_projectile(arena.right + 12, lane + offset,
                           -6.0 * difficulty, 0, 8, PURPLE)

def spawn_new_attack():
    """Атаки другої фази: складніші, але з читабельними траєкторіями."""
    speed = 1.18 if phase == 1 else 1.72

    if last_attack == "triple_barrage":
        # Черга з трьох смуг з безпечним проміжком.
        lane = random.choice([arena.top + 30, arena.centery, arena.bottom - 30])
        for offset in (-22, 0, 22):
            add_projectile(arena.right + 12, lane + offset,
                           -5.8 * speed, 0, 8, PURPLE)

    elif last_attack == "homing":
        # Самонавідних снарядів небагато, вони не надто швидкі.
        for _ in range(2):
            aimed_projectile(random.uniform(3.4, 4.2) * speed, PURPLE)

    elif last_attack == "explosion_ring":
        # Кільце з розривом, щоб можна було прослизнути.
        gap_angle = random.randrange(0, 360, 45)
        for angle in range(0, 360, 30):
            if abs((angle - gap_angle + 180) % 360 - 180) < 18:
                continue
            rad = math.radians(angle)
            add_projectile(arena.centerx, arena.centery,
                           math.cos(rad) * 3.8 * speed,
                           math.sin(rad) * 3.8 * speed, 7, ORANGE)

    elif last_attack == "bubble_wave":
        # Хвиля знизу рухається вгору, але лишає кілька проходів.
        safe_lane = random.randrange(1, 8)
        for i in range(9):
            if i == safe_lane:
                continue
            x = arena.left + 12 + i * (arena.width - 24) // 8
            add_projectile(x, arena.bottom + 10,
                           random.uniform(-0.7, 0.7),
                           -random.uniform(3.8, 5.0) * speed, 8, PURPLE)

    elif last_attack == "dayn_rush":
        # Дейн тисне на гравця, а снаряди змушують змінювати напрямок.
        aimed_projectile(4.8 * speed, ORANGE)

def update_dayn(dt):
    dx = soul.centerx - dayn_rect.centerx
    dy = soul.centery - dayn_rect.centery

    distance = max(1, math.hypot(dx, dy))

    speed = 2.15 if phase == 1 else 4.25
    factor = speed * dt / 16.67

    dayn_rect.x += round(dx / distance * factor)
    dayn_rect.y += round(dy / distance * factor)

    dayn_rect.clamp_ip(arena)


# ==================================================
# ПОШКОДЖЕННЯ
# ==================================================

def check_collisions(now):
    global player_hp, last_damage

    # На Android чіт недоступний; на ПК у режимі бога шкода не проходить.
    if god_mode and not IS_ANDROID:
        return

    if now - last_damage < DAMAGE_COOLDOWN:
        return

    for p in projectiles[:]:
        if p["rect"].colliderect(soul):
            player_hp -= 3 if phase == 1 else 5
            last_damage = now
            projectiles.remove(p)
            return

    if laser_phase == "fire":
        for laser in lasers:
            d = point_line_distance(
                soul.centerx,
                soul.centery,
                laser["x1"],
                laser["y1"],
                laser["x2"],
                laser["y2"]
            )

            if d < 14:
                player_hp -= 3 if phase == 1 else 5
                last_damage = now
                return

    if last_attack in ("dayn_chase", "dayn_rush"):
        if soul.colliderect(dayn_rect):
            player_hp -= 2 if phase == 1 else 4
            last_damage = now


# ==================================================
# ПОВІДОМЛЕННЯ І АТАКИ
# ==================================================

def start_message(txt, after="menu", duration=2000):
    global state, message, message_timer, next_state

    state = "message"
    message = txt
    next_state = after
    message_timer = pygame.time.get_ticks() + duration



def trigger_victory(txt="VODICHKA DEFEATED!"):
    """Миттєво показує фінальний екран і програє da.mp3 один раз."""
    global state, message, projectiles, _current_music_phase

    state = "win"
    message = txt
    projectiles.clear()

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.stop()
        victory_track = os.path.join(BASE, "da.mp3")
        pygame.mixer.music.load(victory_track)
        pygame.mixer.music.set_volume(1.0)
        pygame.mixer.music.play()
        _current_music_phase = None
    except (pygame.error, OSError) as exc:
        print(f"Не вдалося запустити da.mp3: {exc}")


def begin_dodge():
    global state, last_attack, attack_started
    global attack_timer, attack_duration
    global laser_cycle_start, laser_phase

    state = "dodge"

    projectiles.clear()

    attack_started = pygame.time.get_ticks()
    attack_timer = 0

    if phase == 1:
        last_attack = random.choice(OLD_ATTACKS)
        attack_duration = 7500
    else:
        last_attack = random.choice(OLD_ATTACKS + NEW_ATTACKS)
        attack_duration = 10500

    soul.center = arena.center
    dayn_rect.center = (arena.left + 35, arena.top + 35)

    laser_cycle_start = pygame.time.get_ticks()
    laser_phase = "none"

    update_lasers.last_cycle = 0

    if "laser" in last_attack:
        generate_lasers()
        update_lasers.last_cycle = 0


# ==================================================
# ДРУГА ФАЗА
# ==================================================

def check_phase():
    global phase

    if phase == 1 and enemy_hp <= 333:
        phase = 2
        play_phase_music(2)

        projectiles.clear()

        start_message(
            "ВОДИЧКА: ДОСИТЬ!\n"
            "ТЕПЕР Я СЕРЙОЗНО!\n"
            "ПОЧИНАЄТЬСЯ ДРУГА ФАЗА!",
            after="menu",
            duration=4000
        )


# ==================================================
# FIGHT
# ==================================================

def get_fight_marker_x(now=None):
    """Повертає поточну позицію індикатора на шкалі удару."""
    if now is None:
        now = pygame.time.get_ticks()

    width = FIGHT_BAR_RIGHT - FIGHT_BAR_LEFT
    travel = max(0, now - fight_started) * FIGHT_MARKER_SPEED / 1000
    cycle = travel % (2 * width)
    offset = cycle if cycle <= width else 2 * width - cycle
    return int(FIGHT_BAR_LEFT + offset)


def perform_fight():
    global enemy_hp, state, message

    marker_x = get_fight_marker_x()
    distance = abs(marker_x - 400)

    if distance <= 7:
        damage = random.randint(75, 90)
        result = "ІДЕАЛЬНИЙ УДАР!"
    elif distance <= 20:
        damage = random.randint(55, 70)
        result = "ЧУДОВИЙ УДАР!"
    elif distance <= 45:
        damage = random.randint(35, 50)
        result = "ХОРОШИЙ УДАР!"
    elif distance <= 85:
        damage = random.randint(18, 30)
        result = "СЛАБКИЙ УДАР!"
    else:
        damage = random.randint(3, 10)
        result = "НЕВДАЛИЙ УДАР!"

    old_phase = phase
    enemy_hp = max(0, enemy_hp - damage)

    if enemy_hp <= 0:
        trigger_victory("VODICHKA DEFEATED!")
        return

    check_phase()

    if phase != old_phase:
        return

    start_message(
        f"{result}  -{damage} HP",
        after="dodge",
        duration=1200
    )


def menu_action():
    global state, enemy_hp, act_used
    global player_hp, item_index

    choice = menus[menu_choice]

    if choice == "FIGHT":
        global fight_started
        state = "fight"
        fight_started = pygame.time.get_ticks()

    elif choice == "ACT":
        if not act_used:
            act_used = True

            old_phase = phase
            enemy_hp = max(0, enemy_hp - 12)

            check_phase()

            if phase == old_phase:
                start_message(
                    "ТИ ПОХВАЛИВ ВОДИЧКУ! -12 HP",
                    after="dodge"
                )

        else:
            start_message("ТИ ВЖЕ ПОХВАЛИВ ВОДИЧКУ!")

    elif choice == "ITEM":
        items = [
            ("СУХАРИК", 6),
            ("ЕНЕРГЕТИК", 4),
            ("ПИРІЖОК", 12),
            ("КОМПОТ", 7),
            ("МЕГА-БУТЕРБРОД", 15)
        ]

        if item_index < len(items):
            name, heal = items[item_index]

            before = player_hp
            player_hp = min(MAX_PLAYER_HP, player_hp + heal)

            item_index += 1

            start_message(
                f"{name}: +{player_hp - before} HP",
                after="dodge"
            )
        else:
            start_message("ІНВЕНТАР ПОРОЖНІЙ!")

    elif choice == "MERCY":
        if enemy_hp <= 30:
            trigger_victory("YOU SPARED VODICHKA!")
        else:
            start_message(
                "ВОДИЧКА ЩЕ НЕ ЗДАЄТЬСЯ!",
                after="dodge"
            )


# ==================================================
# МАЛЮВАННЯ
# ==================================================

def draw_text(txt, x, y, color=WHITE, f=font):
    screen.blit(
        f.render(str(txt), True, color),
        (x, y)
    )


def draw_heart(cx, cy):
    points = []

    for i in range(30):
        t = i * math.pi * 2 / 30

        x = 16 * math.sin(t) ** 3

        y = (
            13 * math.cos(t)
            - 5 * math.cos(2 * t)
            - 2 * math.cos(3 * t)
            - math.cos(4 * t)
        )

        points.append((
            cx + x * 0.5,
            cy - y * 0.5
        ))

    pygame.draw.polygon(screen, RED, points)


def draw_hp_bar():
    pygame.draw.rect(
        screen,
        RED,
        (230, 390, 300, 20)
    )

    fraction = max(0, enemy_hp / BOSS_MAX_HP)

    pygame.draw.rect(
        screen,
        GREEN if phase == 1 else PURPLE,
        (230, 390, int(300 * fraction), 20)
    )

    draw_text(
        f"VODICHKA HP: {enemy_hp}/{BOSS_MAX_HP}",
        260, 415, WHITE, small
    )


def draw_menu():
    color = YELLOW if phase == 1 else PURPLE

    draw_text("VODICHKA", 300, 25, color, big)

    portrait = portrait1 if phase == 1 else portrait2

    if portrait is not None:
        screen.blit(portrait, (275, 55))
    else:
        draw_text(
            "PHASE 2 IMAGE NOT FOUND",
            260, 180, RED, small
        )

    draw_hp_bar()

    draw_text(f"PHASE {phase}", 350, 450, color, small)

    draw_text(
        "* " + dialogues[dialogue_index % len(dialogues)],
        45, 475, WHITE, small
    )

    for i, name in enumerate(menus):
        rect = pygame.Rect(
            15 + i * 195,
            515,
            180,
            65
        )

        selected = i == menu_choice
        c = YELLOW if selected else WHITE

        pygame.draw.rect(
            screen,
            (28, 28, 38),
            rect,
            border_radius=10
        )

        pygame.draw.rect(
            screen,
            c,
            rect,
            2,
            border_radius=10
        )

        label = font.render(name, True, c)

        screen.blit(
            label,
            label.get_rect(center=rect.center)
        )


# ==================================================
# ТЕЛЕФОННЕ КЕРУВАННЯ
# ==================================================

touch_point = None


def screen_to_game(pos):
    dw, dh = display.get_size()

    scale = min(dw / W, dh / H)

    vw = int(W * scale)
    vh = int(H * scale)

    ox = (dw - vw) // 2
    oy = (dh - vh) // 2

    gx = int((pos[0] - ox) / scale)
    gy = int((pos[1] - oy) / scale)
    return (max(0, min(W - 1, gx)), max(0, min(H - 1, gy)))


def touch_action(pos):
    global menu_choice, message_timer

    x, y = pos

    if state == "menu":
        if 510 <= y <= 590:
            menu_choice = max(0, min(3, x // 200))
            menu_action()

    elif state == "fight":
        perform_fight()

    elif state == "message":
        message_timer = pygame.time.get_ticks()


def draw_joystick():
    cx, cy = 100, 525

    pygame.draw.circle(
        screen,
        (35, 35, 48),
        (cx, cy),
        62
    )

    pygame.draw.circle(
        screen,
        (170, 170, 185),
        (cx, cy),
        62,
        3
    )

    draw_text("▲", cx - 8, cy - 48, WHITE, small)
    draw_text("▼", cx - 8, cy + 28, WHITE, small)
    draw_text("◀", cx - 45, cy - 8, WHITE, small)
    draw_text("▶", cx + 28, cy - 8, WHITE, small)


# ==================================================
# СКИДАННЯ
# ==================================================

def reset_game():
    global player_hp, enemy_hp, phase, state
    global projectiles, menu_choice, act_used
    global item_index, dialogue_index, touch_point

    player_hp = MAX_PLAYER_HP
    enemy_hp = BOSS_MAX_HP

    phase = 1
    state = "menu"
    play_phase_music(1)

    projectiles.clear()

    soul.center = arena.center

    menu_choice = 0
    act_used = False
    item_index = 0
    dialogue_index = 0
    touch_point = None


# ==================================================
# ГОЛОВНИЙ ЦИКЛ
# ==================================================

running = True
play_phase_music(1)

while running:

    dt = min(clock.tick(FPS), 33)
    now = pygame.time.get_ticks()

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            # Alt вмикає/вимикає безсмертя тільки на комп’ютері.
            if not IS_ANDROID and event.key in (pygame.K_LALT, pygame.K_RALT):
                god_mode = not god_mode
                print("GOD MODE:", "ON" if god_mode else "OFF")
                continue

            # Tab миттєво вмикає другу фазу лише на ПК.
            if not IS_ANDROID and event.key == pygame.K_TAB:
                if phase == 1 and state not in ("win", "lose"):
                    phase = 2
                    play_phase_music(2)
                    projectiles.clear()
                    lasers.clear()
                    start_message(
                        "ВОДИЧКА: ДОСИТЬ!\\n"
                        "ТЕПЕР Я СЕРЙОЗНО!\\n"
                        "ПОЧИНАЄТЬСЯ ДРУГА ФАЗА!",
                        after="menu",
                        duration=1800
                    )
                continue

            if state == "menu":

                if event.key in (pygame.K_LEFT, pygame.K_a):
                    menu_choice = (menu_choice - 1) % 4

                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    menu_choice = (menu_choice + 1) % 4

                elif event.key in (
                    pygame.K_z,
                    pygame.K_RETURN,
                    pygame.K_SPACE
                ):
                    menu_action()

            elif state == "fight":

                if event.key in (
                    pygame.K_z,
                    pygame.K_RETURN,
                    pygame.K_SPACE
                ):
                    perform_fight()

            elif state in ("win", "lose"):

                if event.key in (
                    pygame.K_z,
                    pygame.K_RETURN,
                    pygame.K_SPACE
                ):
                    reset_game()

        if event.type == pygame.MOUSEBUTTONDOWN:

            touch_point = screen_to_game(event.pos)

            if state != "dodge":
                touch_action(touch_point)

        elif event.type == pygame.MOUSEMOTION:
            if pygame.mouse.get_pressed()[0]:
                touch_point = screen_to_game(event.pos)

        elif event.type == pygame.MOUSEBUTTONUP:
            touch_point = None

        if hasattr(pygame, "FINGERDOWN") and event.type == pygame.FINGERDOWN:
            dw, dh = display.get_size()

            touch_point = screen_to_game((
                int(event.x * dw),
                int(event.y * dh)
            ))

            if state != "dodge":
                touch_action(touch_point)

        elif hasattr(pygame, "FINGERMOTION") and event.type == pygame.FINGERMOTION:
            dw, dh = display.get_size()

            touch_point = screen_to_game((
                int(event.x * dw),
                int(event.y * dh)
            ))

        elif hasattr(pygame, "FINGERUP") and event.type == pygame.FINGERUP:
            touch_point = None

    # ==================================================
    # ПОВІДОМЛЕННЯ
    # ==================================================

    if state == "message" and now >= message_timer:

        if next_state == "dodge":
            begin_dodge()
        else:
            state = next_state

    # ==================================================
    # УХИЛЯННЯ
    # ==================================================

    if state == "dodge":

        keys = pygame.key.get_pressed()

        speed = PLAYER_SPEED * dt / 16.67

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            soul.x -= round(speed)

        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            soul.x += round(speed)

        if keys[pygame.K_UP] or keys[pygame.K_w]:
            soul.y -= round(speed)

        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            soul.y += round(speed)

        # Сенсорний джойстик
        if touch_point:

            tx, ty = touch_point

            cx, cy = 100, 525

            dx = tx - cx
            dy = ty - cy

            distance = math.hypot(dx, dy)

            if 8 < distance <= 78:

                power = min(1.0, distance / 78)

                soul.x += round(dx / distance * speed * power)
                soul.y += round(dy / distance * speed * power)

        soul.clamp_ip(arena)

        attack_timer += dt

        # Лазери
        if "laser" in last_attack:
            update_lasers(now)

        # Dayn
        if last_attack in ("dayn_chase", "dayn_rush"):
            update_dayn(dt)

        # Створення снарядів
        # Повільніші хвилі дають час побачити траєкторію та ухилитися.
        interval_by_attack = {
            "rain": 650, "side_sweep": 720, "bubble_burst": 760,
            "crossfire": 820, "aimed_drop": 520, "spiral": 900,
            "wall_gap": 1050, "orbit_burst": 950, "zigzag_wave": 780,
            "lane_barrage": 850, "laser": 1000, "double_laser": 1100,
            "laser_grid": 1200, "laser_cross": 1150, "laser_wall": 1250,
            "triple_barrage": 900, "homing": 1050,
            "explosion_ring": 1200, "bubble_wave": 950,
            "dayn_chase": 700, "dayn_rush": 850
        }
        interval = interval_by_attack.get(last_attack, 800)
        if phase == 1:
            interval = int(interval * 0.90)
        else:
            interval = int(interval * 0.52)

        if attack_timer >= interval:

            attack_timer = 0

            if last_attack in OLD_ATTACKS:

                if last_attack not in (
                    "laser",
                    "dayn_chase"
                ):
                    spawn_old_attack()

            elif last_attack in NEW_ATTACKS:

                if "laser" not in last_attack and last_attack != "dayn_rush":
                    spawn_new_attack()

                elif last_attack == "dayn_rush":
                    spawn_new_attack()

        # Рух снарядів
        for p in projectiles[:]:

            p["rect"].x += round(p["vx"] * dt / 16.67)
            p["rect"].y += round(p["vy"] * dt / 16.67)

            if not arena.inflate(100, 100).colliderect(p["rect"]):
                projectiles.remove(p)

        check_collisions(now)

        if player_hp <= 0:

            state = "lose"
            message = "YOU DIED!"

        elif now - attack_started >= attack_duration:

            state = "menu"
            projectiles.clear()

            dialogue_index = (
                dialogue_index + 1
            ) % len(dialogues)

    # ==================================================
    # МАЛЮВАННЯ
    # ==================================================

    screen.fill(BLACK)

    if state == "menu":
        draw_menu()

    elif state == "fight":

        draw_text("FIGHT!", 330, 90, YELLOW, big)

        # Шкала сили удару: зелена зона — ідеальне влучання.
        pygame.draw.rect(
            screen,
            (35, 35, 45),
            (FIGHT_BAR_LEFT, 260,
             FIGHT_BAR_RIGHT - FIGHT_BAR_LEFT, 24)
        )
        pygame.draw.rect(
            screen,
            (55, 190, 95),
            (393, 260, 14, 24)
        )
        pygame.draw.rect(
            screen,
            WHITE,
            (FIGHT_BAR_LEFT, 260,
             FIGHT_BAR_RIGHT - FIGHT_BAR_LEFT, 24),
            2
        )

        marker_x = get_fight_marker_x(now)
        pygame.draw.line(
            screen,
            YELLOW,
            (marker_x, 250),
            (marker_x, 294),
            4
        )
        pygame.draw.line(
            screen,
            RED,
            (400, 252),
            (400, 292),
            2
        )

        draw_text(
            f"VODICHKA HP: {enemy_hp}/{BOSS_MAX_HP}",
            260, 330, WHITE, small
        )

        draw_text(
            "PRESS Z / TAP WHEN THE MARKER IS IN THE CENTER!",
            135, 410, GRAY, small
        )

    elif state == "dodge":

        draw_text(
            f"PHASE {phase}",
            350, 75,
            YELLOW if phase == 1 else PURPLE,
            big
        )

        pygame.draw.rect(
            screen,
            WHITE,
            arena,
            3
        )

        if "laser" in last_attack:
            draw_lasers()

        if last_attack in ("dayn_chase", "dayn_rush"):

            if dayn_img:
                screen.blit(dayn_img, dayn_rect)
            else:
                pygame.draw.rect(
                    screen,
                    BLUE,
                    dayn_rect
                )

        for p in projectiles:
            pygame.draw.ellipse(
                screen,
                p["color"],
                p["rect"]
            )

        draw_heart(
            soul.centerx,
            soul.centery
        )

        draw_text(
            f"HP: {player_hp}/{MAX_PLAYER_HP}",
            330, 510
        )

        draw_joystick()

    elif state == "message":

        draw_text(
            "VODICHKA",
            320, 65,
            YELLOW if phase == 1 else PURPLE,
            big
        )

        portrait = portrait1 if phase == 1 else portrait2

        if portrait:
            screen.blit(portrait, (275, 95))

        for i, line in enumerate(message.split("\n")):
            draw_text(
                "* " + line,
                55,
                405 + i * 30,
                WHITE,
                small
            )

        draw_text(
            "TAP TO CONTINUE",
            60, 520, GRAY, small
        )

    elif state in ("win", "lose"):

        if state == "win":
            draw_text("VICTORY!", 300, 18, GREEN, big)
            if victory_img is not None:
                screen.blit(victory_img, victory_img.get_rect(center=(400, 275)))
            draw_text(message, 170, 475, YELLOW, font)
            draw_text("TAP SCREEN TO PLAY AGAIN", 205, 535, WHITE, small)
        else:
            draw_text(message, 100, 230, RED, big)
            draw_text("TAP SCREEN TO PLAY AGAIN", 220, 330)

    # ==================================================
    # МАСШТАБУВАННЯ
    # ==================================================

    display.fill(BLACK)

    dw, dh = display.get_size()

    scale = min(dw / W, dh / H)

    vw = max(1, int(W * scale))
    vh = max(1, int(H * scale))

    if _scaled_size != (vw, vh):
        _scaled_surface = pygame.Surface((vw, vh)).convert()
        _scaled_size = (vw, vh)

    pygame.transform.scale(screen, (vw, vh), _scaled_surface)

    ox = (dw - vw) // 2
    oy = (dh - vh) // 2

    display.blit(_scaled_surface, (ox, oy))

    pygame.display.flip()


pygame.quit()