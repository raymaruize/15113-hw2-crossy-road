import math
import os
import random
import sys

import pygame


SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
LANE_HEIGHT = 60
SCROLL_TRIGGER_Y = 200
MAX_SPEED_MULTIPLIER = 2.5
MIN_SPAWN_MULTIPLIER = 0.4
ASSET_DIR = "assets"
START_LINE_WORLD = SCREEN_HEIGHT - 40
PLAYER_START_Y = SCREEN_HEIGHT - 44


class Player:
    def __init__(
        self,
        x: int,
        y: int,
        frames: list[pygame.Surface],
        speed: int = 4,
        jump_sound: pygame.mixer.Sound | None = None,
    ) -> None:
        size = frames[0].get_width()
        self.frames = frames
        self.rect = pygame.Rect(x, y, size, size)
        self.speed = speed
        self.hop_duration = 0.18
        self.hop_timer = 0.0
        self.jump_sound = jump_sound
        self.jump_cooldown = 0.0

    def handle_input(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        dx = 0
        dy = 0
        if keys[pygame.K_LEFT]:
            dx -= self.speed
        if keys[pygame.K_RIGHT]:
            dx += self.speed
        if keys[pygame.K_UP]:
            dy -= self.speed
        if keys[pygame.K_DOWN]:
            dy += self.speed

        moved = dx != 0 or dy != 0
        if moved:
            self.rect.x += dx
            self.rect.y += dy
            self.rect.clamp_ip(pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
            self.hop_timer = self.hop_duration
            if self.jump_cooldown <= 0 and self.jump_sound:
                self.jump_sound.play()
                self.jump_cooldown = 0.12

        if self.jump_cooldown > 0:
            self.jump_cooldown = max(0.0, self.jump_cooldown - dt)

    def update(self, dt: float) -> None:
        if self.hop_timer > 0:
            self.hop_timer = max(0.0, self.hop_timer - dt)

    def draw(self, surface: pygame.Surface) -> None:
        if self.hop_timer > 0:
            progress = 1.0 - (self.hop_timer / self.hop_duration)
            frame_index = 1 if progress < 0.5 else 2
            y_offset = -int(6 * math.sin(progress * math.pi))
        else:
            frame_index = 0
            y_offset = 0
        frame = self.frames[frame_index]
        scale = perspective_scale(self.rect.y)
        draw_shadow(surface, self.rect, scale)
        scaled = pygame.transform.smoothscale(
            frame, (int(self.rect.width * scale), int(self.rect.height * scale))
        )
        surface.blit(
            scaled,
            (self.rect.centerx - scaled.get_width() // 2, self.rect.y + y_offset),
        )

    def hitbox(self) -> pygame.Rect:
        return self.rect.inflate(-8, -8)


class Obstacle:
    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        speed: int,
        direction: int,
        frames: list[pygame.Surface],
        lane_id: int,
        animate: bool = False,
    ) -> None:
        self.rect = pygame.Rect(x, y, width, height)
        self.speed = speed
        self.direction = direction
        self.frames = frames
        self.base_frame = random.choice(frames)
        self.anim_offset = random.randint(0, 1000)
        self.animate = animate
        self.lane_id = lane_id

    def update(self, speed_multiplier: float = 1.0) -> None:
        self.rect.x += self.speed * self.direction * speed_multiplier
        if self.direction > 0 and self.rect.left > SCREEN_WIDTH:
            self.rect.right = 0
        elif self.direction < 0 and self.rect.right < 0:
            self.rect.left = SCREEN_WIDTH

    def draw(self, surface: pygame.Surface) -> None:
        ticks = pygame.time.get_ticks()
        if self.animate and len(self.frames) > 1:
            frame = self.frames[((ticks + self.anim_offset) // 200) % len(self.frames)]
        else:
            frame = self.base_frame
        scale = perspective_scale(self.rect.y)
        draw_shadow(surface, self.rect, scale)
        scaled = pygame.transform.smoothscale(
            frame, (int(self.rect.width * scale), int(self.rect.height * scale))
        )
        surface.blit(
            scaled,
            (self.rect.centerx - scaled.get_width() // 2, self.rect.y),
        )

    def hitbox(self) -> pygame.Rect:
        return self.rect.inflate(-10, -8)


class Train:
    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        speed: int,
        direction: int,
        frames: list[pygame.Surface],
        lane_id: int,
    ) -> None:
        self.rect = pygame.Rect(x, y, width, height)
        self.speed = speed
        self.direction = direction
        self.frames = frames
        self.anim_offset = random.randint(0, 1000)
        self.lane_id = lane_id

    def update(self, speed_multiplier: float = 1.0) -> None:
        self.rect.x += self.speed * self.direction * speed_multiplier
        if self.direction > 0 and self.rect.left > SCREEN_WIDTH:
            self.rect.right = 0
        elif self.direction < 0 and self.rect.right < 0:
            self.rect.left = SCREEN_WIDTH

    def draw(self, surface: pygame.Surface) -> None:
        ticks = pygame.time.get_ticks()
        frame = self.frames[((ticks + self.anim_offset) // 180) % len(self.frames)]
        scale = perspective_scale(self.rect.y)
        draw_shadow(surface, self.rect, scale)
        scaled = pygame.transform.smoothscale(
            frame, (int(self.rect.width * scale), int(self.rect.height * scale))
        )
        surface.blit(
            scaled,
            (self.rect.centerx - scaled.get_width() // 2, self.rect.y),
        )

    def hitbox(self) -> pygame.Rect:
        return self.rect.inflate(-16, -10)


class Log:
    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        speed: int,
        direction: int,
        frames: list[pygame.Surface],
    ) -> None:
        self.rect = pygame.Rect(x, y, width, height)
        self.speed = speed
        self.direction = direction
        self.frames = [pygame.transform.scale(frame, (width, height)) for frame in frames]
        self.anim_offset = random.randint(0, 1000)

    def update(self, speed_multiplier: float = 1.0) -> None:
        self.rect.x += self.speed * self.direction * speed_multiplier
        if self.direction > 0 and self.rect.left > SCREEN_WIDTH:
            self.rect.right = 0
        elif self.direction < 0 and self.rect.right < 0:
            self.rect.left = SCREEN_WIDTH

    def draw(self, surface: pygame.Surface) -> None:
        ticks = pygame.time.get_ticks()
        frame = self.frames[((ticks + self.anim_offset) // 220) % len(self.frames)]
        surface.blit(frame, self.rect.topleft)


class LaneSpawner:
    def __init__(
        self,
        y: int,
        speed: int,
        direction: int,
        height: int = 36,
        spawn_range: tuple[float, float] = (0.6, 1.8),
        width_range: tuple[int, int] = (50, 90),
        kind: str = "car",
        frames: list[pygame.Surface] | None = None,
    ) -> None:
        self.y = y
        self.base_speed = speed
        self.direction = direction
        self.height = height
        self.base_spawn_range = spawn_range
        self.width_range = width_range
        self.kind = kind
        self.frames = frames or []
        self.min_gap = 90
        self.max_active = 6
        self.lane_id = 0
        self.time_to_next = 0.0
        self.reset_timer()

    def reset_timer(self, spawn_multiplier: float = 1.0) -> None:
        min_wait = self.base_spawn_range[0] * spawn_multiplier
        max_wait = self.base_spawn_range[1] * spawn_multiplier
        self.time_to_next = random.uniform(min_wait, max_wait)

    def reset(self) -> None:
        self.reset_timer()

    def apply_template(self, template: dict) -> None:
        self.kind = template["kind"]
        self.base_speed = template.get("speed", 0)
        self.direction = template.get("direction", 1)
        self.height = template.get("height", self.height)
        self.width_range = template.get("width_range", self.width_range)
        self.base_spawn_range = template.get("spawn_range", self.base_spawn_range)
        self.frames = template.get("frames", [])
        self.min_gap = template.get("min_gap", self.min_gap)
        self.max_active = template.get("max_active", self.max_active)
        if "lane_id" in template:
            self.lane_id = template["lane_id"]
        self.reset_timer()

    def update(
        self,
        dt: float,
        obstacles: list[Obstacle],
        trains: list[Train],
        logs: list[Log],
        speed_multiplier: float,
        spawn_multiplier: float,
    ) -> None:
        if self.kind == "grass":
            return
        self.time_to_next -= dt
        if self.time_to_next <= 0:
            width = random.randint(*self.width_range)
            x = -width if self.direction > 0 else SCREEN_WIDTH + width
            if self.kind == "car":
                lane_items = [o for o in obstacles if o.lane_id == self.lane_id]
            else:
                lane_items = [t for t in trains if t.lane_id == self.lane_id]

            if len(lane_items) >= self.max_active:
                self.time_to_next = 0.6
                return

            if lane_items:
                if self.direction > 0:
                    rightmost = max(item.rect.right for item in lane_items)
                    if rightmost > x - self.min_gap:
                        self.time_to_next = 0.6
                        return
                else:
                    leftmost = min(item.rect.left for item in lane_items)
                    if leftmost < x + self.min_gap:
                        self.time_to_next = 0.6
                        return
            if self.kind == "car":
                obstacles.append(
                    Obstacle(
                        x,
                        self.y,
                        width,
                        self.height,
                        self.base_speed,
                        self.direction,
                        self.frames,
                        self.lane_id,
                        animate=False,
                    )
                )
            elif self.kind == "train":
                trains.append(
                    Train(
                        x,
                        self.y,
                        width,
                        self.height,
                        self.base_speed,
                        self.direction,
                        self.frames,
                        self.lane_id,
                    )
                )
            elif self.kind == "log":
                logs.append(Log(x, self.y, width, self.height, self.base_speed, self.direction, self.frames))
            self.reset_timer(spawn_multiplier)


def lane_contains_player(player_world_y: float, lane_world_y: float) -> bool:
    return lane_world_y <= player_world_y < lane_world_y + LANE_HEIGHT


def load_frames(names: list[str]) -> list[pygame.Surface]:
    frames: list[pygame.Surface] = []
    for name in names:
        path = os.path.join(ASSET_DIR, name)
        frames.append(pygame.image.load(path).convert_alpha())
    return frames


def load_sound(path: str) -> pygame.mixer.Sound | None:
    try:
        return pygame.mixer.Sound(path)
    except pygame.error:
        return None


_shadow_cache: dict[tuple[int, int], pygame.Surface] = {}


def draw_shadow(surface: pygame.Surface, rect: pygame.Rect, scale: float) -> None:
    width = max(6, int(rect.width * scale * 0.9))
    height = max(3, int(rect.height * scale * 0.25))
    key = (width, height)
    shadow = _shadow_cache.get(key)
    if shadow is None:
        shadow = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())
        _shadow_cache[key] = shadow
    surface.blit(shadow, (rect.centerx - width // 2, rect.bottom - height // 2 + 6))


def perspective_scale(y: float) -> float:
    return 0.92 + (y / SCREEN_HEIGHT) * 0.16


def draw_background(
    surface: pygame.Surface,
    lanes: list[LaneSpawner],
    world_offset: float,
    font: pygame.font.Font,
) -> None:
    surface.fill((40, 170, 70))
    for lane in lanes:
        if lane.kind == "car":
            color = (90, 90, 90)
        elif lane.kind == "train":
            color = (70, 70, 70)
        elif lane.kind == "grass":
            color = (60, 180, 75)
        else:
            color = (40, 170, 70)
        pygame.draw.rect(surface, color, pygame.Rect(0, lane.y, SCREEN_WIDTH, LANE_HEIGHT))
        pygame.draw.line(surface, (140, 140, 140), (0, lane.y), (SCREEN_WIDTH, lane.y), 2)
        pygame.draw.line(
            surface,
            (140, 140, 140),
            (0, lane.y + LANE_HEIGHT),
            (SCREEN_WIDTH, lane.y + LANE_HEIGHT),
            2,
        )
        if lane.kind == "grass":
            for x in range(10, SCREEN_WIDTH, 90):
                pygame.draw.rect(surface, (55, 170, 70), pygame.Rect(x, lane.y + 12, 22, 10))
                pygame.draw.rect(surface, (50, 160, 65), pygame.Rect(x + 40, lane.y + 32, 18, 8))
        if lane.kind == "car":
            mid_y = lane.y + LANE_HEIGHT // 2
            for x in range(0, SCREEN_WIDTH, 70):
                pygame.draw.rect(surface, (210, 210, 210), pygame.Rect(x + 12, mid_y - 2, 30, 4))
        if lane.kind == "train":
            rail_y1 = lane.y + 12
            rail_y2 = lane.y + LANE_HEIGHT - 12
            pygame.draw.line(surface, (110, 110, 110), (0, rail_y1), (SCREEN_WIDTH, rail_y1), 3)
            pygame.draw.line(surface, (110, 110, 110), (0, rail_y2), (SCREEN_WIDTH, rail_y2), 3)
            for x in range(0, SCREEN_WIDTH, 45):
                pygame.draw.rect(surface, (95, 95, 95), pygame.Rect(x + 6, lane.y + 22, 18, 6))

    car_lanes = [lane for lane in lanes if lane.kind == "car"]
    if car_lanes:
        road_y = min(lane.y for lane in car_lanes)
        road_label = font.render("ROAD", True, (20, 20, 20))
        surface.blit(road_label, (SCREEN_WIDTH - road_label.get_width() - 12, road_y + 6))

    start_line_screen_y = START_LINE_WORLD + world_offset
    if -10 <= start_line_screen_y <= SCREEN_HEIGHT + 10:
        pygame.draw.line(
            surface, (250, 230, 80), (0, start_line_screen_y), (SCREEN_WIDTH, start_line_screen_y), 4
        )
        label = font.render("START", True, (20, 20, 20))
        surface.blit(label, (10, start_line_screen_y - 28))


def main() -> None:
    pygame.init()
    try:
        pygame.mixer.init()
    except pygame.error:
        pass

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Crossy Road - Basic Window")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 36)
    title_font = pygame.font.Font(None, 64)

    player_frames = load_frames(["player_0.bmp", "player_1.bmp", "player_2.bmp"])
    car_frames = load_frames(["car_0.bmp", "car_1.bmp"])
    bus_frames: list[pygame.Surface] = []
    train_frames = load_frames(["train_0.bmp", "train_1.bmp"])

    jump_sound = load_sound(os.path.join(ASSET_DIR, "jump.wav"))
    hit_sound = load_sound(os.path.join(ASSET_DIR, "hit.wav"))

    vehicle_frames = car_frames + bus_frames
    lane_templates = [
        {"kind": "grass"},
        {"kind": "grass"},
        {
            "kind": "car",
            "speed": 3,
            "direction": -1,
            "frames": vehicle_frames,
            "width_range": (80, 140),
            "height": 34,
            "spawn_range": (1.8, 3.4),
            "min_gap": 140,
            "max_active": 4,
        },
        {
            "kind": "car",
            "speed": 4,
            "direction": -1,
            "frames": vehicle_frames,
            "width_range": (80, 140),
            "height": 34,
            "spawn_range": (1.8, 3.4),
            "min_gap": 140,
            "max_active": 4,
        },
        {
            "kind": "car",
            "speed": 3,
            "direction": 1,
            "frames": vehicle_frames,
            "width_range": (80, 140),
            "height": 34,
            "spawn_range": (1.8, 3.4),
            "min_gap": 140,
            "max_active": 4,
        },
        {
            "kind": "car",
            "speed": 4,
            "direction": 1,
            "frames": vehicle_frames,
            "width_range": (80, 140),
            "height": 34,
            "spawn_range": (1.8, 3.4),
            "min_gap": 140,
            "max_active": 4,
        },
        {"kind": "grass"},
        {
            "kind": "train",
            "speed": 9,
            "direction": -1,
            "width_range": (220, 320),
            "spawn_range": (4.0, 6.0),
            "height": 40,
            "frames": train_frames,
            "min_gap": 260,
            "max_active": 2,
        },
        {"kind": "grass"},
        {"kind": "grass"},
        {
            "kind": "car",
            "speed": 5,
            "direction": -1,
            "frames": vehicle_frames,
            "width_range": (80, 140),
            "height": 34,
            "spawn_range": (1.6, 3.2),
            "min_gap": 140,
            "max_active": 4,
        },
        {
            "kind": "car",
            "speed": 4,
            "direction": -1,
            "frames": vehicle_frames,
            "width_range": (80, 140),
            "height": 34,
            "spawn_range": (1.6, 3.2),
            "min_gap": 140,
            "max_active": 4,
        },
        {
            "kind": "car",
            "speed": 5,
            "direction": 1,
            "frames": vehicle_frames,
            "width_range": (80, 140),
            "height": 34,
            "spawn_range": (1.6, 3.2),
            "min_gap": 140,
            "max_active": 4,
        },
        {
            "kind": "car",
            "speed": 4,
            "direction": 1,
            "frames": vehicle_frames,
            "width_range": (80, 140),
            "height": 34,
            "spawn_range": (1.6, 3.2),
            "min_gap": 140,
            "max_active": 4,
        },
        {"kind": "grass"},
        {
            "kind": "train",
            "speed": 8,
            "direction": 1,
            "width_range": (220, 320),
            "spawn_range": (4.0, 6.0),
            "height": 40,
            "frames": train_frames,
            "min_gap": 260,
            "max_active": 2,
        },
        {"kind": "grass"},
    ]
    lane_template_index = 0

    def build_lanes() -> list[LaneSpawner]:
        nonlocal lane_template_index
        spacing = LANE_HEIGHT
        lanes: list[LaneSpawner] = []
        start_y = -spacing * 8
        end_y = SCREEN_HEIGHT + spacing * 8
        y = start_y
        while y <= end_y:
            lane = LaneSpawner(y, speed=0, direction=1, kind="grass")
            template = dict(lane_templates[lane_template_index % len(lane_templates)])
            template["lane_id"] = lane_template_index
            lane.apply_template(template)
            lanes.append(lane)
            lane_template_index += 1
            y += spacing
        for lane in lanes:
            if lane.y >= SCREEN_HEIGHT - LANE_HEIGHT * 2:
                lane.apply_template({"kind": "grass"})
        return lanes

    player = Player(SCREEN_WIDTH // 2 - 16, PLAYER_START_Y, player_frames, jump_sound=jump_sound)
    obstacles: list[Obstacle] = []
    trains: list[Train] = []
    lanes = build_lanes()
    score = 0
    world_offset = 0.0
    best_lane = int((player.rect.centery - world_offset) // LANE_HEIGHT)
    game_state = "menu"

    def reset_game() -> None:
        nonlocal player, obstacles, trains, lanes, score, best_lane, world_offset, lane_template_index
        player = Player(SCREEN_WIDTH // 2 - 16, PLAYER_START_Y, player_frames, jump_sound=jump_sound)
        obstacles = []
        trains = []
        lane_template_index = 0
        lanes = build_lanes()
        score = 0
        world_offset = 0.0
        best_lane = int((player.rect.centery - world_offset) // LANE_HEIGHT)

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and game_state == "menu":
                    reset_game()
                    game_state = "running"
                elif event.key == pygame.K_SPACE and game_state == "game_over":
                    reset_game()
                    game_state = "running"
                elif event.key == pygame.K_p and game_state in {"running", "paused"}:
                    game_state = "paused" if game_state == "running" else "running"

        if game_state == "running":
            player.handle_input(dt)
            player.update(dt)

            scroll_amount = 0
            if player.rect.top < SCROLL_TRIGGER_Y:
                scroll_amount = SCROLL_TRIGGER_Y - player.rect.top
                player.rect.top = SCROLL_TRIGGER_Y
                world_offset += scroll_amount
                for lane in lanes:
                    lane.y += scroll_amount
                    if lane.y > SCREEN_HEIGHT + LANE_HEIGHT:
                        top_y = min(other.y for other in lanes)
                        lane.y = top_y - LANE_HEIGHT
                        template = dict(lane_templates[lane_template_index % len(lane_templates)])
                        template["lane_id"] = lane_template_index
                        lane.apply_template(template)
                        lane_template_index += 1
                    if lane.y >= SCREEN_HEIGHT - LANE_HEIGHT * 2 and lane.kind != "grass":
                        lane.apply_template({"kind": "grass", "lane_id": lane.lane_id})
            if scroll_amount:
                for obstacle in obstacles:
                    obstacle.rect.y += scroll_amount
                for train in trains:
                    train.rect.y += scroll_amount

            speed_multiplier = min(1.0 + score * 0.03, MAX_SPEED_MULTIPLIER)
            spawn_multiplier = max(1.0 - score * 0.01, MIN_SPAWN_MULTIPLIER)
            for lane in lanes:
                lane.update(dt, obstacles, trains, [], speed_multiplier, spawn_multiplier)
            for obstacle in obstacles:
                obstacle.update(speed_multiplier)
            for train in trains:
                train.update(speed_multiplier)
            obstacles = [o for o in obstacles if -120 <= o.rect.right <= SCREEN_WIDTH + 120]
            trains = [t for t in trains if -300 <= t.rect.right <= SCREEN_WIDTH + 300]
            player_hitbox = player.hitbox()
            if player_hitbox.collidelist([o.hitbox() for o in obstacles]) != -1:
                if hit_sound:
                    hit_sound.play()
                game_state = "game_over"
            if player_hitbox.collidelist([t.hitbox() for t in trains]) != -1:
                if hit_sound:
                    hit_sound.play()
                game_state = "game_over"
            player_world_y = player.rect.centery - world_offset
            current_lane = int(player_world_y // LANE_HEIGHT)
            if current_lane < best_lane:
                score += 1
                best_lane = current_lane

        draw_background(screen, lanes, world_offset, font)
        if game_state == "menu":
            title = title_font.render("Crossy Road", True, (20, 20, 20))
            prompt = font.render("Press Enter to Start", True, (20, 20, 20))
            controls = font.render("Arrows: Move  P: Pause", True, (20, 20, 20))
            screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 180))
            screen.blit(prompt, (SCREEN_WIDTH // 2 - prompt.get_width() // 2, 260))
            screen.blit(controls, (SCREEN_WIDTH // 2 - controls.get_width() // 2, 300))
        else:
            for obstacle in obstacles:
                obstacle.draw(screen)
            for train in trains:
                train.draw(screen)
            player.draw(screen)
            score_surf = font.render(f"Score: {score}", True, (20, 20, 20))
            screen.blit(score_surf, (12, 10))
            if game_state == "paused":
                paused_surf = font.render("Paused", True, (20, 20, 20))
                resume_surf = font.render("Press P to Resume", True, (20, 20, 20))
                screen.blit(paused_surf, (SCREEN_WIDTH // 2 - paused_surf.get_width() // 2, 230))
                screen.blit(resume_surf, (SCREEN_WIDTH // 2 - resume_surf.get_width() // 2, 270))
            if game_state == "game_over":
                over_surf = font.render("Game Over", True, (20, 20, 20))
                final_surf = font.render(f"Final Score: {score}", True, (20, 20, 20))
                retry_surf = font.render("Press Space to Restart", True, (20, 20, 20))
                screen.blit(over_surf, (SCREEN_WIDTH // 2 - over_surf.get_width() // 2, 220))
                screen.blit(final_surf, (SCREEN_WIDTH // 2 - final_surf.get_width() // 2, 260))
                screen.blit(retry_surf, (SCREEN_WIDTH // 2 - retry_surf.get_width() // 2, 300))
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
