import pygame
import sys
import os
import random

# -----------------------------
# BASIC SETTINGS
# -----------------------------
WIDTH, HEIGHT = 432, 768
FPS = 60

# Game physics
GRAVITY = 0.22          # slower falling
FLAP_STRENGTH = -8.5    # stronger flap jump
GATE_GAP = 260          # bigger gap
GATE_DISTANCE = 340     # more distance between gates
     # horizontal distance between gates
GROUND_HEIGHT = 140

# Colors (for UI text, overlays)
WHITE = (255, 255, 255)
NEON_PINK = (255, 70, 170)
NEON_CYAN = (50, 255, 255)
NEON_VIOLET = (160, 80, 255)
BLACK = (0, 0, 0)


# -----------------------------
# UTILS: HIGH SCORE
# -----------------------------
def load_highscore(filename="highscore.dat"):
    if not os.path.exists(filename):
        return 0
    try:
        with open(filename, "r") as f:
            return int(f.read().strip() or 0)
    except Exception:
        return 0


def save_highscore(score, filename="highscore.dat"):
    try:
        with open(filename, "w") as f:
            f.write(str(score))
    except Exception:
        pass


# -----------------------------
# SPRITES
# -----------------------------
class Bird(pygame.sprite.Sprite):
    def __init__(self, x, y, frames):
        super().__init__()
        self.frames = frames
        self.frame_index = 0
        self.animation_speed = 0.15

        self.image = self.frames[int(self.frame_index)]
        self.rect = self.image.get_rect(center=(x, y))

        self.vel_y = 0
        self.rotation = 0

    def update(self):
        # Animate
        self.frame_index += self.animation_speed
        if self.frame_index >= len(self.frames):
            self.frame_index = 0
        frame = self.frames[int(self.frame_index)]

        # Apply gravity
        self.vel_y += GRAVITY
        self.rect.y += self.vel_y

        # Rotate based on velocity
        self.rotation = max(-35, min(60, -self.vel_y * 4))
        self.image = pygame.transform.rotozoom(frame, self.rotation, 1.0)


class Gate(pygame.sprite.Sprite):
    """
    Neon gate (top or bottom). Uses one gate image and flips for top.
    """
    def __init__(self, image, x, y, is_top):
        super().__init__()
        self.original_image = image
        if is_top:
            self.image = pygame.transform.flip(self.original_image, False, True)
            self.rect = self.image.get_rect(midbottom=(x, y - GATE_GAP // 2))
        else:
            self.image = self.original_image
            self.rect = self.image.get_rect(midtop=(x, y + GATE_GAP // 2))
        self.is_top = is_top
        self.passed = False  # for scoring

    def update(self):
        self.rect.x -= 2
        if self.rect.right < -50:
            self.kill()


# -----------------------------
# MAIN GAME CLASS
# -----------------------------
class CyberFlappy:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Cyber Flappy")
        self.clock = pygame.time.Clock()

        # Load assets
        self.load_assets()

        # Groups
        self.all_sprites = pygame.sprite.Group()
        self.gates = pygame.sprite.Group()

        # Bird
        self.bird = Bird(WIDTH // 4, HEIGHT // 2, self.bird_frames)
        self.all_sprites.add(self.bird)

        # Game state
        self.ground_x = 0
        self.score = 0
        self.highscore = load_highscore()
        self.frame_count = 0

        self.state = "ready"   # "ready", "playing", "game_over"

    # -------------------------
    # LOAD IMAGES & SOUNDS
    # -------------------------
    def load_assets(self):
        # --- Graphics ---
        self.bg_img = pygame.image.load(
            os.path.join("gfx", "bg_city.png")
        ).convert()

        self.ground_img = pygame.image.load(
            os.path.join("gfx", "ground.png")
        ).convert_alpha()

        gate_img = pygame.image.load(
            os.path.join("gfx", "gate.png")
        ).convert_alpha()

        # Slight neon glow effect for gates (simple outline using pygame)
        gate_img = self.add_neon_outline(gate_img, NEON_PINK)
        self.gate_img = gate_img

        # Bird frames
        self.bird_frames = []
        for i in range(3):
         img = pygame.image.load(os.path.join("gfx", f"bird_{i}.png")).convert_alpha()
    
    # Resize bird (IMPORTANT FIX)
         img = pygame.transform.scale(img, (60, 45))
    
         self.bird_frames.append(img)
 

        # Optional logo
        self.logo_img = None
        logo_path = os.path.join("gfx", "logo.png")
        if os.path.exists(logo_path):
            self.logo_img = pygame.image.load(logo_path).convert_alpha()

        # Font
        self.font_large = pygame.font.SysFont("arial", 46, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 22, bold=True)

        # --- Sounds ---
        def load_sound(path):
            full = os.path.join("sounds", path)
            if os.path.exists(full):
                return pygame.mixer.Sound(full)
            return None

        self.snd_flap = load_sound("flap.wav")
        self.snd_score = load_sound("score.wav")
        self.snd_hit = load_sound("hit.wav")

    def add_neon_outline(self, surf, color):
        """Add a simple glow/outline around an image to make it neon."""
        mask = pygame.mask.from_surface(surf)
        outline = mask.outline()

        grow = 3
        glow_surf = pygame.Surface(
            (surf.get_width() + grow * 2, surf.get_height() + grow * 2),
            pygame.SRCALPHA
        )
        for dx, dy in outline:
            pygame.draw.circle(
                glow_surf,
                (*color, 60),
                (dx + grow, dy + grow),
                3
            )
        glow_surf.blit(surf, (grow, grow))
        return glow_surf

    # -------------------------
    # GATE SPAWNING
    # -------------------------
    def spawn_gate_pair(self, x):
        # y is the center line around which gap is made
        min_y = 200
        max_y = HEIGHT - GROUND_HEIGHT - 150
        y_center = random.randint(min_y, max_y)

        top_gate = Gate(self.gate_img, x, y_center, is_top=True)
        bottom_gate = Gate(self.gate_img, x, y_center, is_top=False)

        self.all_sprites.add(top_gate, bottom_gate)
        self.gates.add(top_gate, bottom_gate)

    # -------------------------
    # GAME LOOP
    # -------------------------
    def run(self):
        while True:
            self.clock.tick(FPS)
            self.handle_events()

            if self.state == "playing":
                self.update_game()
            self.draw()

    # -------------------------
    # EVENTS
    # -------------------------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_highscore(self.highscore)
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    save_highscore(self.highscore)
                    pygame.quit()
                    sys.exit()

                if event.key in (pygame.K_SPACE, pygame.K_UP):
                    if self.state == "ready":
                        self.start_game()
                    elif self.state == "playing":
                        self.flap()
                    elif self.state == "game_over":
                        self.reset_game()

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    if self.state == "ready":
                        self.start_game()
                    elif self.state == "playing":
                        self.flap()
                    elif self.state == "game_over":
                        self.reset_game()

    def flap(self):
        self.bird.vel_y = FLAP_STRENGTH
        if self.snd_flap:
            self.snd_flap.play()

    def start_game(self):
        self.state = "playing"
        self.score = 0
        self.frame_count = 0
        self.gates.empty()
        # place a couple of gates ahead
        start_x = WIDTH + 100
        for i in range(3):
            self.spawn_gate_pair(start_x + i * GATE_DISTANCE)

        self.bird.rect.center = (WIDTH // 4, HEIGHT // 2)
        self.bird.vel_y = 0

    def reset_game(self):
         self.state = "ready"
         self.score = 0
         self.frame_count = 0
    
    # Clear gates
         self.gates.empty()
         self.all_sprites.empty()
    
    # Re-create bird
         self.bird = Bird(WIDTH // 4, HEIGHT // 2, self.bird_frames)
         self.all_sprites.add(self.bird)

    # -------------------------
    # UPDATE GAME STATE
    # -------------------------
    def update_game(self):
        self.frame_count += 1

        self.all_sprites.update()

        # Spawn new gates
        if self.frame_count % 100 == 0:
            last_x = max([g.rect.x for g in self.gates]) if self.gates else WIDTH
            if last_x < WIDTH:
                self.spawn_gate_pair(WIDTH + 80)

        # Move ground
        self.ground_x -= 3
        if self.ground_x <= -self.ground_img.get_width():
            self.ground_x = 0

        # Collision with ground / ceiling
        if self.bird.rect.bottom >= HEIGHT - GROUND_HEIGHT or self.bird.rect.top <= 0:
            self.game_over()

        # Collision with gates
        if pygame.sprite.spritecollide(self.bird, self.gates, False):
            self.game_over()

        # Score when passing gates
        for gate in self.gates:
            # Only check one of each pair: bottom gate (is_top False)
            if not gate.is_top and not gate.passed and gate.rect.right < self.bird.rect.left:
                gate.passed = True
                self.score += 1
                if self.snd_score:
                    self.snd_score.play()
                if self.score > self.highscore:
                    self.highscore = self.score

    def game_over(self):
        if self.state != "game_over":
            if self.snd_hit:
                self.snd_hit.play()
            save_highscore(self.highscore)
        self.state = "game_over"

    # -------------------------
    # DRAWING
    # -------------------------
    def draw_neon_overlay(self):
        # Subtle animated vertical neon scanlines / vignette
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        # Scanlines
        for y in range(0, HEIGHT, 6):
            alpha = 25 if (y // 6) % 2 == 0 else 0
            if alpha:
                pygame.draw.line(overlay, (10, 255, 240, alpha), (0, y), (WIDTH, y), 1)
        # Border glow
        pygame.draw.rect(
            overlay,
            (*NEON_VIOLET, 120),
            overlay.get_rect(),
            width=6,
            border_radius=20,
        )
        self.screen.blit(overlay, (0, 0))

    def draw_ground(self):
        ground_y = HEIGHT - GROUND_HEIGHT
        self.screen.blit(self.ground_img, (self.ground_x, ground_y))
        self.screen.blit(self.ground_img, (self.ground_x + self.ground_img.get_width(), ground_y))

    def draw_scorebar(self):
        # Semi-transparent bar at top with score & highscore
        bar = pygame.Surface((WIDTH, 60), pygame.SRCALPHA)
        bar.fill((10, 10, 30, 180))
        self.screen.blit(bar, (0, 0))

        score_text = self.font_large.render(str(self.score), True, NEON_CYAN)
        hs_text = self.font_small.render(f"BEST {self.highscore}", True, NEON_PINK)

        self.screen.blit(score_text, (20, 8))
        self.screen.blit(hs_text, (WIDTH - hs_text.get_width() - 20, 20))

    def draw_center_text(self, text, font, color, y_offset=0):
        surf = font.render(text, True, color)
        rect = surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y_offset))
        self.screen.blit(surf, rect)

    def draw(self):
        # Background
        self.screen.blit(self.bg_img, (0, 0))

        # Sprites
        self.all_sprites.draw(self.screen)

        # Ground + overlay + UI
        self.draw_ground()
        self.draw_neon_overlay()
        self.draw_scorebar()

        # State-specific overlays
        if self.state == "ready":
            if self.logo_img:
                logo_rect = self.logo_img.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 80))
                self.screen.blit(self.logo_img, logo_rect)
            else:
                self.draw_center_text("CYBER FLAPPY", self.font_large, NEON_PINK, -80)

            self.draw_center_text("SPACE / CLICK TO FLY", self.font_small, WHITE, 0)
            self.draw_center_text("ESC TO QUIT", self.font_small, (180, 180, 180), 40)

        elif self.state == "game_over":
            # Darken background
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 170))
            self.screen.blit(overlay, (0, 0))

            self.draw_center_text("GAME OVER", self.font_large, NEON_PINK, -80)
            self.draw_center_text(f"SCORE: {self.score}", self.font_large, NEON_CYAN, 0)
            self.draw_center_text(f"BEST: {self.highscore}", self.font_small, WHITE, 50)
            self.draw_center_text("SPACE / CLICK TO RESTART", self.font_small, (200, 200, 200), 100)

        pygame.display.flip()


# -----------------------------
# ENTRY POINT
# -----------------------------
if __name__ == "__main__":
    game = CyberFlappy()
    game.run()
