
import pygame
import math
import random
import sys

pygame.init()

# ================= CONFIG =================
W, H = 960, 600
HALF_H = H // 2
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("SHADOW OPS | FPS")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 22)
BIG = pygame.font.SysFont("consolas", 65, bold=True)
SMALL = pygame.font.SysFont("consolas", 16)

FOV = math.pi / 3
RAYS = 240
STEP = W / RAYS
MAX_DEPTH = 20

# ================= MAP =================
MAP = [
    "1111111111111111",
    "1000000000000001",
    "1000110000010001",
    "1000000000010001",
    "1010000000000001",
    "1010001110000001",
    "1000000000000001",
    "1000100000100001",
    "1000100000100001",
    "1000000000000001",
    "1000011000000001",
    "1000000000000001",
    "1000000000000001",
    "1111111111111111",
]

MAP_W = len(MAP[0])
MAP_H = len(MAP)

# ================= PLAYER =================
px, py = 2.5, 2.5
angle = 0.0

PLAYER_SPEED = 3.5
ROT_SPEED = 2.2

HP = 100
SCORE = 0
GAME_OVER = False

# ================= ENEMIES =================
enemies = []

def spawn_enemy():
    while True:
        x = random.randint(1, MAP_W-2) + 0.5
        y = random.randint(1, MAP_H-2) + 0.5

        if MAP[int(y)][int(x)] == "0":
            if math.hypot(x-px, y-py) > 4:
                enemies.append({
                    "x": x,
                    "y": y,
                    "hp": 100
                })
                return

for _ in range(5):
    spawn_enemy()

# ================= HELPERS =================
def is_wall(x, y):
    if x < 0 or y < 0 or x >= MAP_W or y >= MAP_H:
        return True
    return MAP[int(y)][int(x)] == "1"

def normalize_angle(a):
    return (a + math.pi) % (2 * math.pi) - math.pi

def raycast(angle):
    sin_a = math.sin(angle)
    cos_a = math.cos(angle)

    distance = 0.01

    while distance < MAX_DEPTH:
        x = px + cos_a * distance
        y = py + sin_a * distance

        if is_wall(x, y):
            return distance

        distance += 0.025

    return MAX_DEPTH

def move_player(dx, dy):
    global px, py

    new_x = px + dx
    new_y = py + dy

    radius = 0.2

    if not is_wall(new_x + radius, py) and not is_wall(new_x-radius, py):
        px = new_x

    if not is_wall(px, new_y + radius) and not is_wall(px, new_y-radius):
        py = new_y

def draw_text(text, font, color, pos):
    img = font.render(text, True, color)
    screen.blit(img, pos)

# ================= SHOOTING =================
def shoot():
    global SCORE

    if GAME_OVER:
        return

    best_enemy = None
    best_distance = 999

    for enemy in enemies:
        dx = enemy["x"] - px
        dy = enemy["y"] - py

        distance = math.hypot(dx, dy)
        target_angle = math.atan2(dy, dx)
        diff = abs(normalize_angle(target_angle - angle))

        if diff < 0.12 and distance < best_distance:
            wall_distance = raycast(target_angle)

            if distance < wall_distance:
                best_enemy = enemy
                best_distance = distance

    if best_enemy:
        best_enemy["hp"] -= 50

        if best_enemy["hp"] <= 0:
            enemies.remove(best_enemy)
            SCORE += 100
            spawn_enemy()

# ================= ENEMY AI =================
def update_enemies(dt):
    global HP, GAME_OVER

    for enemy in enemies[:]:
        dx = px - enemy["x"]
        dy = py - enemy["y"]
        dist = math.hypot(dx, dy)

        if dist > 1.0:
            speed = 0.9

            new_x = enemy["x"] + dx/dist * speed * dt
            new_y = enemy["y"] + dy/dist * speed * dt

            if not is_wall(new_x, enemy["y"]):
                enemy["x"] = new_x

            if not is_wall(enemy["x"], new_y):
                enemy["y"] = new_y

        else:
            enemy["attack_timer"] += dt

            if enemy["attack_timer"] >= 1:
                HP -= 10
                enemy["attack_timer"] = 0

                if HP <= 0:
                    HP = 0
                    GAME_OVER = True

# Initialize attack timers
for e in enemies:
    e["attack_timer"] = 0

# ================= WORLD RENDER =================
def draw_world():
    # Sky
    screen.fill((10, 15, 30))

    pygame.draw.rect(screen, (35, 35, 42),
                     (0, HALF_H, W, HALF_H))

    pygame.draw.rect(screen, (18, 24, 40),
                     (0, 0, W, HALF_H))

    depth_buffer = []

    for ray in range(RAYS):
        ray_angle = angle - FOV/2 + FOV * ray/RAYS

        distance = raycast(ray_angle)

        # Fish-eye correction
        distance *= math.cos(ray_angle-angle)
        distance = max(distance, 0.1)

        depth_buffer.append(distance)

        wall_height = int(H / distance)

        top = HALF_H - wall_height//2
        bottom = HALF_H + wall_height//2

        brightness = max(25, 220 - int(distance*14))

        wall_color = (
            brightness,
            int(brightness*0.75),
            int(brightness*0.55)
        )

        pygame.draw.rect(
            screen,
            wall_color,
            (
                int(ray*STEP),
                top,
                int(STEP)+1,
                wall_height
            )
        )

    return depth_buffer

# ================= ENEMY RENDER =================
def draw_enemies(depth_buffer):
    visible_enemies = []

    for enemy in enemies:
        dx = enemy["x"] - px
        dy = enemy["y"] - py

        distance = math.hypot(dx, dy)
        target_angle = math.atan2(dy, dx)
        relative = normalize_angle(target_angle-angle)

        if abs(relative) > FOV/2 + 0.4:
            continue

        screen_x = int(
            W/2 + relative/FOV * W
        )

        size = int(H / max(distance, 0.1) * 0.8)

        visible_enemies.append(
            (distance, screen_x, size, enemy)
        )

    # Draw far enemies first
    visible_enemies.sort(reverse=True, key=lambda x: x[0])

    for distance, screen_x, size, enemy in visible_enemies:
        if size <= 0:
            continue

        ray_index = int(screen_x / STEP)

        if ray_index < 0 or ray_index >= RAYS:
            continue

        if distance >= depth_buffer[ray_index]:
            continue

        body_height = size
        body_width = max(8, size//2)

        top = HALF_H - body_height//2

        # Body
        pygame.draw.rect(
            screen,
            (180, 35, 45),
            (
                screen_x-body_width//2,
                top,
                body_width,
                body_height
            )
        )

        # Head
        head_size = max(6, size//4)

        pygame.draw.rect(
            screen,
            (230, 120, 100),
            (
                screen_x-head_size//2,
                top-head_size//2,
                head_size,
                head_size
            )
        )

        # Armor
        pygame.draw.rect(
            screen,
            (50, 55, 65),
            (
                screen_x-body_width//3,
                top+body_height//3,
                body_width//1,
                body_height//3
            )
        )

# ================= WEAPON =================
def draw_weapon():
    # Weapon polygon
    points = [
        (W//2-100, H),
        (W//2-65, H-140),
        (W//2+40, H-140),
        (W//2+100, H),
    ]

    pygame.draw.polygon(screen, (25, 30, 40), points)
    pygame.draw.polygon(screen, (110, 120, 140), points, 3)

    pygame.draw.rect(
        screen,
        (70, 75, 85),
        (W//2-35, H-200, 70, 100)
    )

    pygame.draw.rect(
        screen,
        (20, 25, 30),
        (W//2-20, H-250, 40, 100)
    )

    pygame.draw.rect(
        screen,
        (100, 110, 120),
        (W//2-8, H-260, 16, 40)
    )

# ================= HUD =================
def draw_hud():
    # Crosshair
    pygame.draw.line(
        screen, (0, 255, 220),
        (W//2-12, HALF_H),
        (W//2+12, HALF_H), 2
    )

    pygame.draw.line(
        screen, (0, 255, 220),
        (W//2, HALF_H-12),
        (W//2, HALF_H+12), 2
    )

    draw_text("SHADOW OPS", FONT, (0, 255, 220), (25, 20))
    draw_text(f"SCORE: {SCORE}", FONT, (255, 255, 255), (25, 55))

    draw_text("HP", FONT, (255, 255, 255), (25, 100))

    pygame.draw.rect(screen, (50, 50, 50), (80, 105, 200, 20))

    if HP > 0:
        pygame.draw.rect(
            screen,
            (30, 220, 100),
            (80, 105, int(200*HP/100), 20)
        )

    pygame.draw.rect(screen, (255, 255, 255), (80, 105, 200, 20), 2)

    draw_text(
        "WASD: MOVE | MOUSE: AIM | CLICK: SHOOT | ESC: EXIT",
        SMALL,
        (200, 200, 200),
        (25, H-30)
    )

# ================= MINIMAP =================
def draw_minimap():
    scale = 8
    offset_x = W-150
    offset_y = 20

    for y in range(MAP_H):
        for x in range(MAP_W):
            if MAP[y][x] == "1":
                pygame.draw.rect(
                    screen,
                    (120, 120, 140),
                    (
                        offset_x+x*scale,
                        offset_y+y*scale,
                        scale,
                        scale
                    )
                )

    for enemy in enemies:
        pygame.draw.circle(
            screen,
            (255, 60, 60),
            (
                offset_x+int(enemy["x"]*scale),
                offset_y+int(enemy["y"]*scale)
            ),
            3
        )

    pygame.draw.circle(
        screen,
        (0, 255, 220),
        (
            offset_x+int(px*scale),
            offset_y+int(py*scale)
        ),
        4
    )

# ================= GAME OVER =================
def draw_game_over():
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))

    title = BIG.render("GAME OVER", True, (255, 50, 70))
    screen.blit(title, title.get_rect(center=(W//2, H//2-80)))

    result = FONT.render(f"SCORE: {SCORE}", True, (255, 255, 255))
    screen.blit(result, result.get_rect(center=(W//2, H//2)))

    restart_text = FONT.render("PRESS R TO RESTART", True, (0, 255, 220))
    screen.blit(restart_text, restart_text.get_rect(center=(W//2, H//2+70)))

# ================= RESTART =================
def restart():
    global px, py, angle, HP, SCORE, GAME_OVER, enemies

    px, py = 2.5, 2.5
    angle = 0
    HP = 100
    SCORE = 0
    GAME_OVER = False

    enemies = []

    for _ in range(5):
        spawn_enemy()

    for enemy in enemies:
        enemy["attack_timer"] = 0

# ================= LOOP =================
running = True

pygame.mouse.set_visible(False)
pygame.event.set_grab(True)

while running:
    dt = min(clock.tick(60)/1000, 0.05)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_r and GAME_OVER:
                restart()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                shoot()

    if not GAME_OVER:
        keys = pygame.key.get_pressed()

        # Movement
        forward = 0
        sideways = 0

        if keys[pygame.K_w]:
            forward += 1
        if keys[pygame.K_s]:
            forward -= 1
        if keys[pygame.K_d]:
            sideways += 1
        if keys[pygame.K_a]:
            sideways -= 1

        dx = (
            math.cos(angle)*forward -
            math.sin(angle)*sideways
        ) * PLAYER_SPEED * dt

        dy = (
            math.sin(angle)*forward +
            math.cos(angle)*sideways
        ) * PLAYER_SPEED * dt

        move_player(dx, dy)

        # Rotation
        if keys[pygame.K_LEFT]:
            angle -= ROT_SPEED*dt

        if keys[pygame.K_RIGHT]:
            angle += ROT_SPEED*dt

        # Mouse look
        mouse_dx, _ = pygame.mouse.get_rel()
        angle += mouse_dx * 0.003

        update_enemies(dt)

    # Rendering
    depth_buffer = draw_world()
    draw_enemies(depth_buffer)
    draw_weapon()
    draw_hud()
    draw_minimap()

    if GAME_OVER:
        draw_game_over()

    pygame.display.flip()

pygame.quit()
sys.exit()
