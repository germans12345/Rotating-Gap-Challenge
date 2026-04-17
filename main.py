import pygame
import random
import math
import os

pygame.init()

# =========================
# 1. 音频初始化
# =========================
# 如果电脑音频设备有问题，不让程序直接崩掉
sound_enabled = True
try:
    pygame.mixer.init()
except:
    sound_enabled = False

# =========================
# 2. 基本参数（竖屏 + 纯黑录屏底）
# =========================
WIDTH = 720
HEIGHT = 1280
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Project 3 - Rotating Gap Challenge Stage 3")

clock = pygame.time.Clock()

# =========================
# 3. 颜色
# =========================
BG_COLOR = (0, 0, 0)

# 项目3：改成冷色科技感，与项目2区分
RING_COLOR_1 = (80, 220, 255)   # 青蓝
RING_COLOR_2 = (170, 80, 255)   # 紫色

TIMER_WHITE = (245, 245, 245)
TIMER_WARNING = (255, 120, 120)

UI_WHITE = (230, 235, 245)
GAP_MARK_COLOR = (255, 255, 255)

SUCCESS_FLASH_COLOR = (255, 245, 140)

START_TEXT_COLOR = (235, 235, 235)
SUB_TEXT_COLOR = (170, 170, 170)
RULE_TEXT_COLOR = (255, 220, 120)

FREEZE_TEXT_COLOR = (120, 220, 255)
SUCCESS_TEXT_COLOR = (255, 240, 120)

BALL_COLOR_POOL = [
    (255, 240, 60),
    (230, 255, 60),
    (180, 255, 50),
    (70, 255, 100),
    (40, 255, 180),
    (40, 255, 230),
    (70, 220, 255),
    (70, 160, 255),
    (90, 90, 255),
    (160, 70, 255),
    (210, 70, 255),
    (255, 90, 230),
    (255, 60, 180),
    (255, 50, 130),
    (255, 70, 70),
    (255, 130, 40),
    (255, 190, 40),
]

# =========================
# 4. 圆环场地参数
# =========================
CENTER_X = WIDTH // 2
CENTER_Y = HEIGHT // 2 - 30

RING_RADIUS = 185
RING_THICKNESS = 12

BALL_RADIUS = 12
BALL_SPEED = 4.2

GAP_SIZE_DEG = 36
COUNTDOWN_SECONDS = 5.0
SPAWN_SAFE_MARGIN = 4

# 阶段2核心：缺口随倒计时逐渐加速
GAP_ROTATE_SPEED_MIN_DEG = 24
GAP_ROTATE_SPEED_MAX_DEG = 108

ROUND_END_PAUSE_MS = 3000

# =========================
# 5. 游戏状态
# =========================
active_ball = None
frozen_balls = []
ball_index = 0

game_over = False
game_success = False

ball_start_time = 0
gap_center_angle = 0.0
gap_rotate_direction = 1

freeze_effects = []
success_flash_timer = 0

waiting_to_start = True
round_end_time = None

# 阶段3新增：中央提示文字系统
center_message = ""
center_message_color = UI_WHITE
center_message_timer = 0
CENTER_MESSAGE_MAX_TIMER = 36   # 约 0.6 秒

# =========================
# 6. 音效冷却时间
# =========================
last_ring_hit_time = 0
last_frozen_hit_time = 0

RING_HIT_COOLDOWN_MS = 60
FROZEN_HIT_COOLDOWN_MS = 60

# =========================
# 7. 字体
# =========================
title_font = pygame.font.Font(None, 36)
title_font.set_bold(True)

sub_font = pygame.font.Font(None, 24)

rule_font = pygame.font.Font(None, 30)
rule_font.set_bold(True)

small_font = pygame.font.Font(None, 26)

center_message_font = pygame.font.Font(None, 84)
center_message_font.set_bold(True)

success_text_font = pygame.font.Font(None, 96)
success_text_font.set_bold(True)

# =========================
# 8. 加载音效
# =========================
ring_hit_sound = None
frozen_hit_sound = None
freeze_sound = None
success_sound = None

def load_sound(filename, volume=0.4):
    if not sound_enabled:
        return None

    if not os.path.exists(filename):
        return None

    try:
        sound = pygame.mixer.Sound(filename)
        sound.set_volume(volume)
        return sound
    except:
        return None

ring_hit_sound = load_sound("ring_hit.wav", 0.35)
frozen_hit_sound = load_sound("frozen_hit.wav", 0.25)
freeze_sound = load_sound("freeze.wav", 0.40)
success_sound = load_sound("success.wav", 0.50)

def play_sound(sound_obj):
    if sound_obj is not None:
        sound_obj.play()

def play_ring_hit_sound():
    global last_ring_hit_time
    now = pygame.time.get_ticks()
    if now - last_ring_hit_time >= RING_HIT_COOLDOWN_MS:
        play_sound(ring_hit_sound)
        last_ring_hit_time = now

def play_frozen_hit_sound():
    global last_frozen_hit_time
    now = pygame.time.get_ticks()
    if now - last_frozen_hit_time >= FROZEN_HIT_COOLDOWN_MS:
        play_sound(frozen_hit_sound)
        last_frozen_hit_time = now

# =========================
# 9. 七段数码管（整数倒计时）
# =========================
DIGIT_MAP = {
    "0": [1, 1, 1, 1, 1, 1, 0],
    "1": [0, 1, 1, 0, 0, 0, 0],
    "2": [1, 1, 0, 1, 1, 0, 1],
    "3": [1, 1, 1, 1, 0, 0, 1],
    "4": [0, 1, 1, 0, 0, 1, 1],
    "5": [1, 0, 1, 1, 0, 1, 1],
    "6": [1, 0, 1, 1, 1, 1, 1],
    "7": [1, 1, 1, 0, 0, 0, 0],
    "8": [1, 1, 1, 1, 1, 1, 1],
    "9": [1, 1, 1, 1, 0, 1, 1],
}

def draw_segment_digit(surface, x, y, scale, char, color):
    if char not in DIGIT_MAP:
        return 0

    w = int(44 * scale)
    h = int(78 * scale)
    t = max(2, int(7 * scale))

    rects = [
        pygame.Rect(x + t,     y,          w - 2 * t, t),
        pygame.Rect(x + w - t, y + t,      t, h // 2 - t),
        pygame.Rect(x + w - t, y + h // 2, t, h // 2 - t),
        pygame.Rect(x + t,     y + h - t,  w - 2 * t, t),
        pygame.Rect(x,         y + h // 2, t, h // 2 - t),
        pygame.Rect(x,         y + t,      t, h // 2 - t),
        pygame.Rect(x + t,     y + h // 2 - t // 2, w - 2 * t, t),
    ]

    for on, rect in zip(DIGIT_MAP[char], rects):
        if on:
            pygame.draw.rect(surface, color, rect, border_radius=max(1, t // 2))

    return w

def draw_number_string(surface, text, center_x, center_y, scale, color, spacing=10):
    total_width = 0

    for ch in text:
        if ch.isdigit():
            total_width += int(44 * scale)
        else:
            total_width += int(20 * scale)

    total_width += spacing * (len(text) - 1)
    start_x = center_x - total_width // 2

    x = start_x
    for i, ch in enumerate(text):
        if ch.isdigit():
            w = draw_segment_digit(surface, x, center_y - int(39 * scale), scale, ch, color)
            x += w
        else:
            x += int(20 * scale)

        if i != len(text) - 1:
            x += spacing

# =========================
# 10. 工具函数
# =========================
def normalize_angle(angle):
    while angle < 0:
        angle += 2 * math.pi
    while angle >= 2 * math.pi:
        angle -= 2 * math.pi
    return angle

def angle_diff(a, b):
    d = abs(a - b)
    return min(d, 2 * math.pi - d)

def point_distance(x1, y1, x2, y2):
    return math.hypot(x1 - x2, y1 - y2)

def get_remaining_time():
    current_time = pygame.time.get_ticks()
    elapsed = (current_time - ball_start_time) / 1000.0
    return COUNTDOWN_SECONDS - elapsed

def get_display_countdown_number():
    remaining = max(0.0, get_remaining_time())
    if remaining <= 0:
        return "0"
    return str(math.ceil(remaining))

def get_random_ball_color(exclude_colors=None):
    if exclude_colors is None:
        exclude_colors = []

    candidates = [c for c in BALL_COLOR_POOL if c not in exclude_colors]

    if not candidates:
        candidates = BALL_COLOR_POOL[:]

    return random.choice(candidates)

def draw_center_text(text, font, color, center_x, center_y):
    surf = font.render(text, True, color)
    rect = surf.get_rect(center=(center_x, center_y))
    screen.blit(surf, rect)

def set_center_message(text, color, duration):
    global center_message, center_message_color, center_message_timer
    center_message = text
    center_message_color = color
    center_message_timer = duration

# =========================
# 11. 缺口管理
# =========================
def reset_round_gap():
    global gap_center_angle
    gap_center_angle = random.uniform(0, 2 * math.pi)

def reset_gap_rotation_direction():
    global gap_rotate_direction
    gap_rotate_direction = random.choice([-1, 1])

def get_gap_rotate_speed_deg():
    """
    倒计时越少，缺口转得越快。
    前慢后快，后半段更明显。
    """
    remaining = max(0.0, get_remaining_time())
    progress = 1.0 - (remaining / COUNTDOWN_SECONDS)
    eased_progress = progress * progress

    speed_deg = (
        GAP_ROTATE_SPEED_MIN_DEG +
        (GAP_ROTATE_SPEED_MAX_DEG - GAP_ROTATE_SPEED_MIN_DEG) * eased_progress
    )
    return speed_deg

def update_gap_rotation():
    global gap_center_angle

    current_speed_deg = get_gap_rotate_speed_deg()
    rotate_speed_rad = math.radians(current_speed_deg)

    gap_center_angle += rotate_speed_rad * gap_rotate_direction / 60.0
    gap_center_angle = normalize_angle(gap_center_angle)

# =========================
# 12. 找安全出生点
# =========================
def find_safe_spawn_position(max_attempts=120):
    for _ in range(max_attempts):
        spawn_r = random.randint(0, 40)
        spawn_angle = random.uniform(0, 2 * math.pi)

        x = CENTER_X + math.cos(spawn_angle) * spawn_r
        y = CENTER_Y + math.sin(spawn_angle) * spawn_r

        ok = True
        for frozen in frozen_balls:
            need_dist = BALL_RADIUS + frozen["radius"] + SPAWN_SAFE_MARGIN
            if point_distance(x, y, frozen["x"], frozen["y"]) < need_dist:
                ok = False
                break

        if ok:
            return x, y

    return CENTER_X, CENTER_Y

# =========================
# 13. 创建新球
# =========================
def create_new_ball():
    global ball_index, ball_start_time

    ball_index += 1
    ball_start_time = pygame.time.get_ticks()

    x, y = find_safe_spawn_position()

    move_angle = random.uniform(0, 2 * math.pi)
    vx = math.cos(move_angle) * BALL_SPEED
    vy = math.sin(move_angle) * BALL_SPEED

    init_color = get_random_ball_color()

    return {
        "x": x,
        "y": y,
        "vx": vx,
        "vy": vy,
        "radius": BALL_RADIUS,
        "color": init_color,
        "recent_colors": [init_color]
    }

# =========================
# 14. 开始新一轮
# =========================
def start_new_round():
    global active_ball, frozen_balls, ball_index
    global game_over, game_success
    global freeze_effects, success_flash_timer
    global round_end_time, last_ring_hit_time, last_frozen_hit_time
    global center_message, center_message_timer

    frozen_balls = []
    ball_index = 0

    game_over = False
    game_success = False

    freeze_effects = []
    success_flash_timer = 0
    round_end_time = None

    center_message = ""
    center_message_timer = 0

    last_ring_hit_time = 0
    last_frozen_hit_time = 0

    reset_round_gap()
    reset_gap_rotation_direction()
    active_ball = create_new_ball()

# =========================
# 15. 成功判定
# =========================
def check_ball_escape(ball):
    dx = ball["x"] - CENTER_X
    dy = ball["y"] - CENTER_Y
    dist = math.hypot(dx, dy)

    angle = normalize_angle(math.atan2(dy, dx))
    gap_half = math.radians(GAP_SIZE_DEG / 2)

    passed_outside = dist > (RING_RADIUS + RING_THICKNESS / 2 + ball["radius"] + 8)
    in_gap = angle_diff(angle, gap_center_angle) <= gap_half

    return passed_outside and in_gap

# =========================
# 16. 活动球移动 + 圆环碰撞
# =========================
def move_active_ball(ball):
    ball["x"] += ball["vx"]
    ball["y"] += ball["vy"]

    dx = ball["x"] - CENTER_X
    dy = ball["y"] - CENTER_Y
    dist = math.hypot(dx, dy)

    if dist == 0:
        dist = 0.0001

    angle = normalize_angle(math.atan2(dy, dx))
    gap_half = math.radians(GAP_SIZE_DEG / 2)
    in_gap = angle_diff(angle, gap_center_angle) <= gap_half

    boundary_radius = RING_RADIUS - RING_THICKNESS / 2

    if dist + ball["radius"] >= boundary_radius:
        if in_gap:
            return
        else:
            nx = dx / dist
            ny = dy / dist

            target_dist = boundary_radius - ball["radius"] - 1
            ball["x"] = CENTER_X + nx * target_dist
            ball["y"] = CENTER_Y + ny * target_dist

            vx = ball["vx"]
            vy = ball["vy"]
            dot = vx * nx + vy * ny

            ball["vx"] = vx - 2 * dot * nx
            ball["vy"] = vy - 2 * dot * ny

            exclude_colors = [ball["color"]] + ball["recent_colors"][-2:]
            new_color = get_random_ball_color(exclude_colors)
            ball["color"] = new_color
            ball["recent_colors"].append(new_color)

            if len(ball["recent_colors"]) > 3:
                ball["recent_colors"].pop(0)

            play_ring_hit_sound()

# =========================
# 17. 与冻结球碰撞
# =========================
def handle_collision_with_frozen_balls(ball):
    collided = False

    for frozen in frozen_balls:
        dx = ball["x"] - frozen["x"]
        dy = ball["y"] - frozen["y"]
        dist = math.hypot(dx, dy)

        min_dist = ball["radius"] + frozen["radius"]

        if dist == 0:
            angle = random.uniform(0, 2 * math.pi)
            dx = math.cos(angle)
            dy = math.sin(angle)
            dist = 0.0001

        if dist < min_dist:
            collided = True

            nx = dx / dist
            ny = dy / dist

            push_dist = min_dist - dist + 1.0
            ball["x"] += nx * push_dist
            ball["y"] += ny * push_dist

            vx = ball["vx"]
            vy = ball["vy"]
            dot = vx * nx + vy * ny

            if dot < 0:
                ball["vx"] = vx - 2 * dot * nx
                ball["vy"] = vy - 2 * dot * ny
            else:
                ball["vx"] += nx * 0.2
                ball["vy"] += ny * 0.2

    if collided:
        play_frozen_hit_sound()

# =========================
# 18. 冻结与特效
# =========================
def add_freeze_effect(x, y, color):
    freeze_effects.append({
        "x": x,
        "y": y,
        "color": color,
        "timer": 0,
        "max_timer": 22
    })

def update_freeze_effects():
    alive = []
    for effect in freeze_effects:
        effect["timer"] += 1
        if effect["timer"] <= effect["max_timer"]:
            alive.append(effect)
    freeze_effects[:] = alive

def update_center_message():
    global center_message_timer, center_message
    if center_message_timer > 0:
        center_message_timer -= 1
        if center_message_timer <= 0:
            center_message = ""

def freeze_current_ball():
    global active_ball

    frozen_balls.append({
        "x": active_ball["x"],
        "y": active_ball["y"],
        "radius": active_ball["radius"],
        "color": active_ball["color"]
    })

    add_freeze_effect(active_ball["x"], active_ball["y"], active_ball["color"])
    play_sound(freeze_sound)

    # 阶段3：失败时中央提示
    set_center_message("FROZEN", FREEZE_TEXT_COLOR, CENTER_MESSAGE_MAX_TIMER)

    active_ball = create_new_ball()

# =========================
# 19. 圆环与缺口
# =========================
def draw_ring_with_gap():
    gap_half = math.radians(GAP_SIZE_DEG / 2)

    angle = 0
    step = math.radians(2)

    while angle < 2 * math.pi:
        next_angle = angle + step
        mid = normalize_angle((angle + next_angle) / 2)

        if angle_diff(mid, gap_center_angle) > gap_half:
            t = (math.cos(mid) + 1) / 2
            r = int(RING_COLOR_1[0] * (1 - t) + RING_COLOR_2[0] * t)
            g = int(RING_COLOR_1[1] * (1 - t) + RING_COLOR_2[1] * t)
            b = int(RING_COLOR_1[2] * (1 - t) + RING_COLOR_2[2] * t)
            color = (r, g, b)

            p1 = (
                int(CENTER_X + math.cos(angle) * RING_RADIUS),
                int(CENTER_Y + math.sin(angle) * RING_RADIUS)
            )
            p2 = (
                int(CENTER_X + math.cos(next_angle) * RING_RADIUS),
                int(CENTER_Y + math.sin(next_angle) * RING_RADIUS)
            )

            pygame.draw.line(screen, color, p1, p2, RING_THICKNESS)

        angle = next_angle

def draw_gap_markers():
    gap_half = math.radians(GAP_SIZE_DEG / 2)
    a1 = gap_center_angle - gap_half
    a2 = gap_center_angle + gap_half

    for a in [a1, a2]:
        x = int(CENTER_X + math.cos(a) * RING_RADIUS)
        y = int(CENTER_Y + math.sin(a) * RING_RADIUS)
        pygame.draw.circle(screen, GAP_MARK_COLOR, (x, y), 4)

# =========================
# 20. UI
# =========================
def draw_frozen_ball_icons():
    start_x = 35
    y = 40
    gap = 18

    max_show = 20
    count = min(len(frozen_balls), max_show)

    for i in range(count):
        pygame.draw.circle(screen, UI_WHITE, (start_x + i * gap, y), 6, 1)

    if len(frozen_balls) > max_show:
        extra_x = start_x + max_show * gap
        pygame.draw.circle(screen, UI_WHITE, (extra_x, y), 2)
        pygame.draw.circle(screen, UI_WHITE, (extra_x + 8, y), 2)
        pygame.draw.circle(screen, UI_WHITE, (extra_x + 16, y), 2)

def draw_ball_index():
    text = str(ball_index)
    draw_number_string(screen, text, WIDTH - 70, 46, 0.55, UI_WHITE, spacing=6)

def draw_countdown():
    text = get_display_countdown_number()
    remaining = max(0.0, get_remaining_time())

    if remaining <= 2.0:
        main_color = TIMER_WARNING
        shadow_color = (255, 120, 120, 40)
    else:
        main_color = TIMER_WHITE
        shadow_color = (255, 255, 255, 35)

    temp = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    draw_number_string(temp, text, CENTER_X, CENTER_Y, 2.95, shadow_color, spacing=14)
    screen.blit(temp, (0, 0))

    draw_number_string(screen, text, CENTER_X, CENTER_Y, 2.7, main_color, spacing=14)

def draw_project_rule_text():
    direction_text = "CCW" if gap_rotate_direction == 1 else "CW"
    text = f"PROJECT 3  |  MOVING GAP  |  {direction_text}"
    surf = rule_font.render(text, True, RULE_TEXT_COLOR)
    rect = surf.get_rect(center=(CENTER_X, 92))
    screen.blit(surf, rect)

def draw_status_text():
    if game_over:
        return

    remaining = max(0.0, get_remaining_time())
    current_speed = int(get_gap_rotate_speed_deg())

    if remaining > 3.0:
        text = f"Gap speed {current_speed}"
        color = SUB_TEXT_COLOR
    elif remaining > 2.0:
        text = f"Gap accelerating {current_speed}"
        color = RULE_TEXT_COLOR
    else:
        text = f"Final chase {current_speed}"
        color = TIMER_WARNING

    surf = small_font.render(text, True, color)
    rect = surf.get_rect(center=(CENTER_X, CENTER_Y + 110))
    screen.blit(surf, rect)

def draw_center_message():
    if center_message_timer <= 0 or center_message == "":
        return

    alpha = int(255 * (center_message_timer / max(1, CENTER_MESSAGE_MAX_TIMER)))
    temp = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    # 阴影层
    shadow_surf = center_message_font.render(center_message, True, (0, 0, 0))
    shadow_surf.set_alpha(max(0, alpha // 2))
    shadow_rect = shadow_surf.get_rect(center=(CENTER_X + 3, CENTER_Y + 4))
    temp.blit(shadow_surf, shadow_rect)

    # 主文字
    main_surf = center_message_font.render(center_message, True, center_message_color)
    main_surf.set_alpha(alpha)
    main_rect = main_surf.get_rect(center=(CENTER_X, CENTER_Y))
    temp.blit(main_surf, main_rect)

    screen.blit(temp, (0, 0))

# =========================
# 21. 特效绘制
# =========================
def draw_freeze_effects():
    for effect in freeze_effects:
        t = effect["timer"]
        max_t = effect["max_timer"]

        radius = 14 + t * 2
        alpha = max(0, 180 - int(180 * (t / max_t)))

        temp = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(
            temp,
            (effect["color"][0], effect["color"][1], effect["color"][2], alpha),
            (int(effect["x"]), int(effect["y"])),
            radius,
            3
        )
        screen.blit(temp, (0, 0))

def draw_success_effect():
    radius = 50 + success_flash_timer * 9
    alpha_strength = max(0, 220 - success_flash_timer * 10)

    if alpha_strength > 0:
        temp = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

        pygame.draw.circle(
            temp,
            (SUCCESS_FLASH_COLOR[0], SUCCESS_FLASH_COLOR[1], SUCCESS_FLASH_COLOR[2], alpha_strength),
            (CENTER_X, CENTER_Y),
            radius,
            8
        )

        pygame.draw.circle(
            temp,
            (255, 255, 255, max(0, alpha_strength // 2)),
            (CENTER_X, CENTER_Y),
            max(10, radius // 2),
            2
        )

        # 阶段3：成功时加大文字反馈
        text_alpha = max(0, alpha_strength)
        success_text = "ESCAPED"

        shadow = success_text_font.render(success_text, True, (0, 0, 0))
        shadow.set_alpha(max(0, text_alpha // 2))
        shadow_rect = shadow.get_rect(center=(CENTER_X + 4, CENTER_Y + 6))
        temp.blit(shadow, shadow_rect)

        text_surf = success_text_font.render(success_text, True, SUCCESS_TEXT_COLOR)
        text_surf.set_alpha(text_alpha)
        text_rect = text_surf.get_rect(center=(CENTER_X, CENTER_Y))
        temp.blit(text_surf, text_rect)

        screen.blit(temp, (0, 0))

# =========================
# 22. 开始页/过场提示
# =========================
def draw_start_overlay():
    draw_center_text("PRESS SPACE TO START", title_font, START_TEXT_COLOR, CENTER_X, CENTER_Y - 18)
    draw_center_text("Project 3 : Rotating Gap Challenge", sub_font, SUB_TEXT_COLOR, CENTER_X, CENTER_Y + 24)
    draw_center_text("The gap gets faster over time", sub_font, RULE_TEXT_COLOR, CENTER_X, CENTER_Y + 58)

def draw_next_round_overlay():
    if round_end_time is None:
        return

    now = pygame.time.get_ticks()
    left_ms = max(0, ROUND_END_PAUSE_MS - (now - round_end_time))
    left_sec = math.ceil(left_ms / 1000.0)

    draw_center_text("ROUND COMPLETE", title_font, START_TEXT_COLOR, CENTER_X, CENTER_Y - 10)
    draw_center_text(f"Next round in {left_sec}", sub_font, SUB_TEXT_COLOR, CENTER_X, CENTER_Y + 38)

# =========================
# 23. 绘制场景
# =========================
def draw_scene():
    screen.fill(BG_COLOR)

    # 1. 先画圆环和缺口
    draw_ring_with_gap()
    draw_gap_markers()

    # 2. 先画倒计时（放在底层）
    # 这样球会压在倒计时上面，更清楚
    if not waiting_to_start and not game_over:
        draw_countdown()

    # 3. 再画冻结球和活动球（前景层）
    for ball in frozen_balls:
        pygame.draw.circle(
            screen,
            ball["color"],
            (int(ball["x"]), int(ball["y"])),
            ball["radius"]
        )

    if active_ball is not None and not game_over:
        pygame.draw.circle(
            screen,
            active_ball["color"],
            (int(active_ball["x"]), int(active_ball["y"])),
            active_ball["radius"]
        )

    # 4. 特效层
    draw_freeze_effects()

    # 5. 中央提示层（冻结提示等）
    if not game_success:
        draw_center_message()

    # 6. UI层
    if not waiting_to_start:
        draw_frozen_ball_icons()
        draw_ball_index()
        draw_project_rule_text()

        if not game_over:
            draw_status_text()

    # 7. 成功特效放最上层
    if game_over and game_success:
        draw_success_effect()

    # 8. 开始页提示
    if waiting_to_start:
        draw_start_overlay()

    # 9. 每轮结束暂停提示
    if game_over and round_end_time is not None:
        draw_next_round_overlay()

    pygame.display.flip()

# =========================
# 24. 初始化
# =========================
reset_round_gap()
reset_gap_rotation_direction()
active_ball = None

# =========================
# 25. 主循环
# =========================
running = True
while running:
    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if waiting_to_start and event.key == pygame.K_SPACE:
                waiting_to_start = False
                start_new_round()

    if not waiting_to_start:
        if not game_over and active_ball is not None:
            update_gap_rotation()

            move_active_ball(active_ball)

            # 保留你项目2原本的双次碰撞处理
            handle_collision_with_frozen_balls(active_ball)
            handle_collision_with_frozen_balls(active_ball)

            if check_ball_escape(active_ball):
                play_sound(success_sound)
                game_over = True
                game_success = True
                success_flash_timer = 0
                active_ball = None
                round_end_time = pygame.time.get_ticks()

                # 阶段3：成功时设置成功提示
                set_center_message("ESCAPED", SUCCESS_TEXT_COLOR, CENTER_MESSAGE_MAX_TIMER * 2)

            else:
                if get_remaining_time() <= 0:
                    freeze_current_ball()

        if game_over and game_success:
            success_flash_timer += 1

            if round_end_time is not None:
                now = pygame.time.get_ticks()
                if now - round_end_time >= ROUND_END_PAUSE_MS:
                    start_new_round()

    update_freeze_effects()
    update_center_message()
    draw_scene()

pygame.quit()