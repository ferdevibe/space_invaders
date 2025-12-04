import pygame
import random
import sys
from arduino_controller import arduino
from online_score_manager import online_score_manager
from local_score_manager import local_score_manager
from input_form import ScoreForm

# ============================
#  INITIALIZATION
# ============================
pygame.init()

# Screen setup
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 730
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption('Space Invaders - Arduino Edition')

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
BLUE = (50, 100, 255)
YELLOW = (255, 255, 50)
ORANGE = (255, 150, 50)
PURPLE = (180, 70, 255)
CYAN = (0, 255, 255)

# Fonts
font_small = pygame.font.SysFont('Arial', 22)
font_medium = pygame.font.SysFont('Arial', 28)
font_large = pygame.font.SysFont('Arial', 42, bold=True)
font_title = pygame.font.SysFont('Arial', 56, bold=True)

# Clock
clock = pygame.time.Clock()
FPS = 60

# Game variables
GAME_TIME = 55  #75 = 1.25 minutes for expo
ALIEN_POINTS = 100
TIME_BONUS = 8  # Points per second remaining
PLAYER_SPEED = 8

# ============================
#  ASSET LOADING
# ============================
def load_assets():
    """Load all game assets with fallback to default graphics"""
    assets = {}
    
    # Load background
    try:
        assets['bg'] = pygame.image.load("img/bg.png").convert()
        # Scale background to fit screen if needed
        if assets['bg'].get_size() != (SCREEN_WIDTH, SCREEN_HEIGHT):
            assets['bg'] = pygame.transform.scale(assets['bg'], (SCREEN_WIDTH, SCREEN_HEIGHT))
    except:
        print("[ASSET] Background not found, using default")
        assets['bg'] = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        assets['bg'].fill(BLACK)
        # Add some stars for visual effect
        for _ in range(100):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            size = random.randint(1, 3)
            brightness = random.randint(100, 255)
            color = (brightness, brightness, brightness)
            pygame.draw.circle(assets['bg'], color, (x, y), size)
    
    # Load spaceship
    try:
        assets['spaceship'] = pygame.image.load("img/spaceship.png").convert_alpha()
        # Scale if needed (adjust to reasonable size)
        if assets['spaceship'].get_width() > 100 or assets['spaceship'].get_height() > 80:
            original_size = assets['spaceship'].get_size()
            new_width = min(60, original_size[0])
            scale_factor = new_width / original_size[0]
            new_height = int(original_size[1] * scale_factor)
            assets['spaceship'] = pygame.transform.scale(assets['spaceship'], (new_width, new_height))
    except:
        print("[ASSET] Spaceship not found, using default")
        assets['spaceship'] = pygame.Surface((60, 50), pygame.SRCALPHA)
        pygame.draw.polygon(assets['spaceship'], BLUE, [(0, 50), (30, 0), (60, 50)])
        pygame.draw.circle(assets['spaceship'], CYAN, (30, 15), 8)
    
    # Load alien images
    assets['aliens'] = []
    for i in range(1, 6):
        try:
            alien_img = pygame.image.load(f"img/alien{i}.png").convert_alpha()
            # Scale aliens to consistent size
            if alien_img.get_width() > 60 or alien_img.get_height() > 60:
                alien_img = pygame.transform.scale(alien_img, (40, 40))
            assets['aliens'].append(alien_img)
        except:
            print(f"[ASSET] Alien{i} not found")
            # Create default alien if image not found
            alien_surface = pygame.Surface((40, 40), pygame.SRCALPHA)
            color = [GREEN, RED, PURPLE, ORANGE, CYAN][i-1]
            alien_surface.fill(color)
            # Draw simple alien face
            pygame.draw.circle(alien_surface, WHITE, (10, 15), 6)
            pygame.draw.circle(alien_surface, WHITE, (30, 15), 6)
            pygame.draw.circle(alien_surface, BLACK, (10, 15), 3)
            pygame.draw.circle(alien_surface, BLACK, (30, 15), 3)
            pygame.draw.arc(alien_surface, BLACK, (10, 25, 20, 10), 3.14, 6.28, 2)
            assets['aliens'].append(alien_surface)
    
    # Load bullet images
    try:
        assets['bullet'] = pygame.image.load("img/bullet.png").convert_alpha()
        if assets['bullet'].get_width() > 10 or assets['bullet'].get_height() > 30:
            assets['bullet'] = pygame.transform.scale(assets['bullet'], (4, 20))
    except:
        print("[ASSET] Bullet not found, using default")
        assets['bullet'] = pygame.Surface((4, 20), pygame.SRCALPHA)
        assets['bullet'].fill(YELLOW)
        pygame.draw.rect(assets['bullet'], WHITE, (0, 0, 4, 5))
    
    try:
        assets['alien_bullet'] = pygame.image.load("img/alien_bullet.png").convert_alpha()
        if assets['alien_bullet'].get_width() > 15 or assets['alien_bullet'].get_height() > 25:
            assets['alien_bullet'] = pygame.transform.scale(assets['alien_bullet'], (6, 15))
    except:
        print("[ASSET] Alien bullet not found, using default")
        assets['alien_bullet'] = pygame.Surface((6, 15), pygame.SRCALPHA)
        assets['alien_bullet'].fill(RED)
        pygame.draw.circle(assets['alien_bullet'], (255, 200, 200), (3, 4), 3)
    
    # Load explosion frames
    assets['explosion_frames'] = []
    for i in range(1, 6):
        try:
            exp_img = pygame.image.load(f"img/exp{i}.png").convert_alpha()
            assets['explosion_frames'].append(exp_img)
        except:
            print(f"[ASSET] Explosion frame {i} not found")
            # Create default explosion frame
            size = i * 8
            exp_surface = pygame.Surface((size, size), pygame.SRCALPHA)
            color = [(255, 200, 0), (255, 150, 0), (255, 100, 0), (255, 50, 0), (255, 0, 0)][i-1]
            pygame.draw.circle(exp_surface, color, (size//2, size//2), size//2)
            assets['explosion_frames'].append(exp_surface)
    
    # Load sounds
    try:
        assets['laser_sound'] = pygame.mixer.Sound("img/laser.wav")
        assets['laser_sound'].set_volume(0.25)
    except:
        print("[ASSET] Laser sound not found")
        assets['laser_sound'] = None
    
    try:
        assets['explosion_sound'] = pygame.mixer.Sound("img/explosion.wav")
        assets['explosion_sound'].set_volume(0.25)
    except:
        print("[ASSET] Explosion sound not found")
        assets['explosion_sound'] = None
    
    try:
        assets['explosion2_sound'] = pygame.mixer.Sound("img/explosion2.wav")
        assets['explosion2_sound'].set_volume(0.25)
    except:
        print("[ASSET] Explosion2 sound not found")
        assets['explosion2_sound'] = None
    
    return assets

# Load all assets
assets = load_assets()

# ============================
#  GAME OBJECTS (MODIFIED FOR ASSETS)
# ============================
class Spaceship(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        # Use loaded spaceship image
        self.image = assets['spaceship']
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = PLAYER_SPEED
        self.health = 8
        self.last_shot = 0
        self.shoot_cooldown = 300
        self.invincible = 0
        self.invincible_time = 1200  # milliseconds
        
        # Thruster effect (visual only)
        self.thruster_frame = 0
        self.thruster_timer = 0
        
    def draw_thruster(self, surface, direction):
        """Draw animated thruster effect when moving"""
        if direction != 0:
            thruster_size = 15 + 5 * (self.thruster_frame % 3)
            thruster_color = [
                (255, 100, 0),
                (255, 150, 0),
                (255, 200, 0)
            ][self.thruster_frame % 3]
            
            if direction > 0:  # Moving right
                pygame.draw.polygon(surface, thruster_color, [
                    (self.rect.left - thruster_size, self.rect.centery - 10),
                    (self.rect.left, self.rect.centery - 5),
                    (self.rect.left, self.rect.centery + 5),
                    (self.rect.left - thruster_size, self.rect.centery + 10)
                ])
            else:  # Moving left
                pygame.draw.polygon(surface, thruster_color, [
                    (self.rect.right + thruster_size, self.rect.centery - 10),
                    (self.rect.right, self.rect.centery - 5),
                    (self.rect.right, self.rect.centery + 5),
                    (self.rect.right + thruster_size, self.rect.centery + 10)
                ])
            
            self.thruster_timer += 1
            if self.thruster_timer > 5:
                self.thruster_frame += 1
                self.thruster_timer = 0
    
    def update(self, move_direction=0, fire_button=0):
        # Update invincibility timer
        current_time = pygame.time.get_ticks()
        if self.invincible > 0:
            self.invincible = max(0, self.invincible_time - (current_time - self.invincible))
        
        # Movement
        if move_direction != 0:
            self.rect.x += move_direction * self.speed
            
            # Animate thruster
            self.thruster_timer += 1
            if self.thruster_timer > 5:
                self.thruster_frame = (self.thruster_frame + 1) % 3
                self.thruster_timer = 0
        
        # Keep within screen bounds
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > SCREEN_WIDTH:
            self.rect.right = SCREEN_WIDTH
        
        # Shooting with sound
        if fire_button and current_time - self.last_shot > self.shoot_cooldown:
            self.last_shot = current_time
            # Play laser sound if available
            if assets['laser_sound']:
                assets['laser_sound'].play()
            return True  # Signal to create bullet
        
        return False
    
    def take_damage(self):
        """Take damage if not invincible"""
        current_time = pygame.time.get_ticks()
        if self.invincible <= 0:
            self.health -= 1
            self.invincible = current_time
            return True
        return False
    
    def draw_health(self, surface):
        """Draw health bars above the spaceship"""
        for i in range(self.health):
            pygame.draw.rect(surface, GREEN, 
                           (self.rect.x + i * 15, self.rect.y - 20, 12, 8))
    
    def draw(self, surface):
        # Draw thruster if moving
        if hasattr(self, 'last_move_direction'):
            self.draw_thruster(surface, self.last_move_direction)
        
        # Draw with invincibility blink
        if self.invincible <= 0 or (pygame.time.get_ticks() // 100) % 2 == 0:
            surface.blit(self.image, self.rect)
        
        # Draw health
        self.draw_health(surface)

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = assets['bullet']
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = 12

    def update(self):
        self.rect.y -= self.speed
        if self.rect.bottom < 0:
            self.kill()
            return False
        return True

class Alien(pygame.sprite.Sprite):
    def __init__(self, x, y, alien_type=0):
        super().__init__()
        self.type = alien_type
        
        # Use loaded alien images or fallback to colored aliens
        if assets['aliens'] and len(assets['aliens']) > alien_type:
            self.image = assets['aliens'][alien_type % len(assets['aliens'])]
        else:
            # Fallback: create colored alien
            self.image = pygame.Surface((40, 40), pygame.SRCALPHA)
            colors = [GREEN, RED, PURPLE, ORANGE]
            color = colors[alien_type % len(colors)]
            self.image.fill(color)
            pygame.draw.circle(self.image, WHITE, (10, 15), 6)
            pygame.draw.circle(self.image, WHITE, (30, 15), 6)
            pygame.draw.circle(self.image, BLACK, (10, 15), 3)
            pygame.draw.circle(self.image, BLACK, (30, 15), 3)
            pygame.draw.arc(self.image, BLACK, (10, 25, 20, 10), 3.14, 6.28, 2)
        
        self.rect = self.image.get_rect(center=(x, y))
        self.direction = 1
        self.counter = 0
        self.move_speed = 1
        self.value = ALIEN_POINTS * (alien_type + 1)  # Different aliens worth different points
        self.shoot_chance = 0.002  # Chance to shoot each frame

    def update(self):
        self.rect.x += self.direction * self.move_speed
        self.counter += 1
        
        # Change direction and move down
        if self.counter >= 60:
            self.direction *= -1
            self.counter = 0
            self.rect.y += 20
        
        # Random shooting
        if random.random() < self.shoot_chance:
            return True  # Signal to create alien bullet
        return False

class AlienBullet(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = assets['alien_bullet']
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = 5

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > SCREEN_HEIGHT:
            self.kill()
            return False
        return True

class Explosion(pygame.sprite.Sprite):
    def __init__(self, x, y, size=1):
        super().__init__()
        self.size = size
        self.frames = []
        self.current_frame = 0
        self.frame_timer = 0
        self.frame_delay = 3
        
        # Use loaded explosion frames or create default ones
        if assets['explosion_frames']:
            for frame in assets['explosion_frames']:
                if size == 1:  # Small explosion
                    scaled = pygame.transform.scale(frame, (20, 20))
                elif size == 2:  # Medium explosion
                    scaled = pygame.transform.scale(frame, (40, 40))
                elif size == 3:  # Large explosion
                    scaled = pygame.transform.scale(frame, (160, 160))
                else:
                    scaled = pygame.transform.scale(frame, (size * 20, size * 20))
                self.frames.append(scaled)
        else:
            # Create default explosion frames
            sizes = [10, 20, 30, 40, 30, 20, 10]
            colors = [(255, 200, 0), (255, 100, 0), (255, 50, 0)]
            
            for i in range(7):
                frame = pygame.Surface((sizes[i] * size, sizes[i] * size), pygame.SRCALPHA)
                color = colors[min(i // 2, len(colors)-1)]
                pygame.draw.circle(frame, color, 
                                 (sizes[i] * size // 2, sizes[i] * size // 2),
                                 sizes[i] * size // 2)
                self.frames.append(frame)
        
        self.image = self.frames[0]
        self.rect = self.image.get_rect(center=(x, y))
        
        # Play explosion sound
        if size == 1 and assets['explosion2_sound']:
            assets['explosion2_sound'].play()
        elif (size == 2 or size == 3) and assets['explosion_sound']:
            assets['explosion_sound'].play()
    
    def update(self):
        self.frame_timer += 1
        if self.frame_timer >= self.frame_delay:
            self.frame_timer = 0
            self.current_frame += 1
            
            if self.current_frame >= len(self.frames):
                self.kill()
            else:
                self.image = self.frames[self.current_frame]
                # Keep centered
                old_center = self.rect.center
                self.rect = self.image.get_rect(center=old_center)

# ============================
#  UI COMPONENTS (UNCHANGED)
# ============================
class Button:
    def __init__(self, x, y, width, height, text, font_size=30):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = pygame.font.SysFont('Arial', font_size)
        self.color = BLUE
        self.hover_color = (100, 150, 255)
        self.is_hovered = False
        
    def draw(self, surface):
        color = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        pygame.draw.rect(surface, WHITE, self.rect, 2, border_radius=10)
        
        text_surf = self.font.render(self.text, True, WHITE)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)
        
    def check_hover(self, pos):
        self.is_hovered = self.rect.collidepoint(pos)
        
    def is_clicked(self, pos, click):
        return self.rect.collidepoint(pos) and click

def draw_text(surface, text, font, color, x, y, center=False, shadow=False):
    if shadow:
        shadow_surf = font.render(text, True, (0, 0, 0))
        shadow_rect = shadow_surf.get_rect()
        if center:
            shadow_rect.center = (x + 2, y + 2)
        else:
            shadow_rect.topleft = (x + 2, y + 2)
        surface.blit(shadow_surf, shadow_rect)
    
    text_surf = font.render(text, True, color)
    text_rect = text_surf.get_rect()
    
    if center:
        text_rect.center = (x, y)
    else:
        text_rect.topleft = (x, y)
    
    surface.blit(text_surf, text_rect)
    return text_rect

def draw_background():
    """Draw background using loaded image"""
    screen.blit(assets['bg'], (0, 0))

def draw_menu(mouse_pos):
    draw_background()
    
    # Title
    draw_text(screen, "SPACE INVADERS", font_title, YELLOW, 
              SCREEN_WIDTH // 2, 120, center=True, shadow=True)
    draw_text(screen, "ARDUINO EDITION", font_large, GREEN, 
              SCREEN_WIDTH // 2, 180, center=True)
    draw_text(screen, "ONLINE LEADERBOARD", font_medium, CYAN, 
              SCREEN_WIDTH // 2, 230, center=True)
    
    # Arduino connection status
    if arduino.is_connected():
        status_text = "✓ ARDUINO CONNECTED"
        status_color = GREEN
    else:
        status_text = "⚠ ARDUINO NOT DETECTED (Using Keyboard)"
        status_color = ORANGE
    
    draw_text(screen, status_text, font_small, status_color,
              SCREEN_WIDTH // 2, 280, center=True)
    
    # Buttons
    buttons = []
    button_y = 350
    
    play_button = Button(SCREEN_WIDTH // 2 - 150, button_y, 300, 60, 
                        "🚀 MULAI GAME", 35)
    buttons.append(play_button)
    
    calibrate_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 80, 300, 60,
                             "⚙ KALIBRASI ARDUINO", 28)
    buttons.append(calibrate_button)
    
    instructions_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 160, 300, 60,
                                "📋 INSTRUKSI", 30)
    buttons.append(instructions_button)
    
    exit_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 240, 300, 60,
                        "❌ EXIT", 35)
    exit_button.color = RED
    exit_button.hover_color = (255, 100, 100)
    buttons.append(exit_button)
    
    # Draw and check hover
    for button in buttons:
        button.check_hover(mouse_pos)
        button.draw(screen)
    
    # Control instructions
    y_offset = SCREEN_HEIGHT - 150
    controls = [
        "KONTROL:",
        "ARDUINO: Joystick Kiri/Kanan untuk bergerak, Tombol untuk menembak",
        "KEYBOARD: A/D atau ←/→ untuk bergerak, SPASI untuk menembak",
        "ESC: Jeda/Menu"
    ]
    
    for i, control in enumerate(controls):
        color = YELLOW if i == 0 else WHITE
        draw_text(screen, control, font_small, color, 20, y_offset + i * 25)
    
    return buttons

def draw_calibration_screen(mouse_pos):
    draw_background()
    
    draw_text(screen, "ARDUINO CALIBRATION", font_large, CYAN,
              SCREEN_WIDTH // 2, 100, center=True)
    
    if arduino.is_connected():
        # Show current values
        joystick_val = arduino.get_joystick_value()
        button_state = arduino.get_button_state()
        fire_button = arduino.get_fire_button()
        
        draw_text(screen, f"Joystick Value: {joystick_val:.2f}", font_medium, WHITE,
                  SCREEN_WIDTH // 2, 200, center=True)
        
        draw_text(screen, f"Button State: {button_state}", font_medium, WHITE,
                  SCREEN_WIDTH // 2, 250, center=True)
        
        draw_text(screen, f"Fire Button: {'PRESSED' if fire_button else 'RELEASED'}", 
                  font_medium, GREEN if fire_button else RED,
                  SCREEN_WIDTH // 2, 300, center=True)
        
        # Visual joystick indicator
        center_x = SCREEN_WIDTH // 2
        center_y = 400
        radius = 100
        
        # Draw circle
        pygame.draw.circle(screen, BLUE, (center_x, center_y), radius, 2)
        pygame.draw.circle(screen, BLUE, (center_x, center_y), 5)
        
        # Draw indicator
        indicator_x = center_x + joystick_val * radius
        indicator_y = center_y
        pygame.draw.circle(screen, YELLOW, (int(indicator_x), indicator_y), 15)
        
        # Instructions
        draw_text(screen, "Move joystick left/right to test", font_small, WHITE,
                  SCREEN_WIDTH // 2, 520, center=True)
        draw_text(screen, "Press button on Arduino to test shooting", font_small, WHITE,
                  SCREEN_WIDTH // 2, 550, center=True)
    else:
        draw_text(screen, "Arduino not detected!", font_large, RED,
                  SCREEN_WIDTH // 2, 300, center=True)
        draw_text(screen, "Please connect Arduino and restart game", font_medium, WHITE,
                  SCREEN_WIDTH // 2, 350, center=True)
    
    # Back button
    back_button = Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 100, 200, 50, "🔙 BACK")
    back_button.check_hover(mouse_pos)
    back_button.draw(screen)
    
    return back_button

def draw_instructions():
    draw_background()
    
    draw_text(screen, "🎮 CARA BERMAIN", font_large, YELLOW, 
              SCREEN_WIDTH // 2, 100, center=True)
    
    instructions = [
        "TUJUAN:",
        "- Hancurkan semua alien penyerbu sebelum waktu habis",
        "- Hindari peluru alien untuk menjaga pesawat luar angkasa Anda tetap aman",
        "",
        "KONTROL:",
        "- ARDUINO: Joystick untuk bergerak, Tombol untuk menembak",
        "- KEYBOARD: A/D atau ←/→ untuk bergerak, SPACE untuk menembak",
        "- ESC: Jeda permainan atau kembali ke menu",
        "",
        "SISTEM SKOR:",
        "- Setiap alien: 100 poin (warna berbeda = nilai berbeda)",
        "- Bonus waktu: tersisa 8 poin per detik",
        "- Total Skor = Poin Alien + Bonus Waktu",
        "",
        "PENYIAPAN ARDUINO:",
        "1. Hubungkan Arduino melalui USB",
        "2. Unggah sketsa pengontrol ke Arduino",
        "3. Permainan akan otomatis mendeteksi Arduino",
        "4. Jika tidak terdeteksi, gunakan kontrol keyboard",
        "",
        "PAPAN PERINGKAT:",
        "- Setelah permainan, masukkan detail Anda untuk mengirimkan skor",
        "- Skor dikirim ke papan peringkat online (diperlukan internet)",
        "- Data juga disimpan secara lokal sebagai cadangan"
            ]
    
    y = 150
    for instruction in enumerate(instructions):
        idx, text = instruction
        if text.startswith("OBJECTIVE:") or text.startswith("CONTROLS:") or \
           text.startswith("SCORING SYSTEM:") or text.startswith("ARDUINO SETUP:") or \
           text.startswith("LEADERBOARD:"):
            color = CYAN
        elif text.startswith("- "):
            color = WHITE
        else:
            color = (200, 200, 200)
        
        draw_text(screen, text, font_small, color, 50, y)
        y += 25 if text else 15
    
    # Back button
    back_button = Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 100, 200, 50, "🔙 BACK")
    return back_button

def draw_game_hud(alien_score, time_left, health, total_score=None):
    # Score
    if total_score is None:
        total_score = alien_score + int(time_left * TIME_BONUS)
    
    draw_text(screen, f"SCORE: {total_score}", font_medium, YELLOW, 20, 20)
    
    # Time
    minutes = int(time_left) // 60
    seconds = int(time_left) % 60
    time_color = GREEN if time_left > 30 else YELLOW if time_left > 10 else RED
    time_text = f"TIME: {minutes:02d}:{seconds:02d}"
    
    # Draw time bar
    bar_width = 200
    bar_height = 20
    bar_x = SCREEN_WIDTH - bar_width - 20
    bar_y = 20
    
    # Background
    pygame.draw.rect(screen, (50, 50, 50), (bar_x, bar_y, bar_width, bar_height), border_radius=5)
    
    # Fill based on time remaining
    fill_width = int(bar_width * (time_left / GAME_TIME))
    pygame.draw.rect(screen, time_color, (bar_x, bar_y, fill_width, bar_height), border_radius=5)
    
    # Border
    pygame.draw.rect(screen, WHITE, (bar_x, bar_y, bar_width, bar_height), 2, border_radius=5)
    
    # Time text on bar
    draw_text(screen, time_text, font_small, WHITE, bar_x + bar_width // 2, bar_y + bar_height // 2, center=True)
    
    # Health
    draw_text(screen, f"HEALTH: {health}", font_medium, RED, SCREEN_WIDTH - 200, 60)
    
    # Alien count
    draw_text(screen, f"ALIENS: {alien_score // ALIEN_POINTS}", font_small, GREEN, 20, 60)
    
    # Control method
    control_method = "ARDUINO" if arduino.is_connected() else "KEYBOARD"
    color = GREEN if control_method == "ARDUINO" else ORANGE
    draw_text(screen, f"CONTROL: {control_method}", font_small, color, 20, 90)

def draw_game_over_screen(alien_score, time_left, result, mouse_pos):
    # Overlay
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))
    
    # Result
    if result == "win":
        title = "🎉 MISSION ACCOMPLISHED! 🎉"
        color = YELLOW
        message = "All alien threats eliminated!"
    elif result == "timeout":
        title = "⏰ TIME'S UP!"
        color = ORANGE
        message = "The clock has run out!"
    else:
        title = "💥 SPACESHIP DESTROYED"
        color = RED
        message = "Your ship has been lost in battle!"
    
    draw_text(screen, title, font_medium, color, SCREEN_WIDTH // 2, 120, center=True, shadow=True)
    draw_text(screen, message, font_small, WHITE, SCREEN_WIDTH // 2, 180, center=True)
    
    # Score breakdown
    time_bonus = int(time_left * TIME_BONUS)
    total_score = alien_score + time_bonus
    
    draw_text(screen, "MISSION REPORT", font_medium, CYAN, SCREEN_WIDTH // 2, 230, center=True)
    
    # Score details box
    box_width = 700
    box_height = 200
    box_x = SCREEN_WIDTH // 2 - box_width // 2
    box_y = 270
    
    # Box background
    pygame.draw.rect(screen, (30, 30, 50, 200), (box_x, box_y, box_width, box_height), border_radius=10)
    pygame.draw.rect(screen, BLUE, (box_x, box_y, box_width, box_height), 2, border_radius=10)
    
    # Details
    details = [
        ("Aliens Eliminated:", f"{alien_score // ALIEN_POINTS} × {ALIEN_POINTS} = {alien_score}"),
        ("Time Bonus:", f"{int(time_left)}s × {TIME_BONUS} = {time_bonus}"),
        ("", "-" * 10),
        ("TOTAL SCORE:", f"{total_score}")
    ]
    
    y = box_y + 20
    for label, value in details:
        if label:  # Skip empty rows
            draw_text(screen, label, font_small, WHITE, box_x + 50, y)
        if value:
            if "TOTAL" in label:
                draw_text(screen, value, font_small, YELLOW, box_x + box_width - 50, y)
            else:
                draw_text(screen, value, font_small, GREEN, box_x + box_width - 50, y)
        y += 35
    
    # Buttons
    buttons = []
    y = box_y + box_height + 20
    
    save_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "💾 KIRIM KE LEADERBOARD", 20)
    buttons.append(save_button)
    y += 80
    
    retry_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "🔄 MISI BARU", 20)
    buttons.append(retry_button)
    y += 80
    
    menu_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "🏠 COMMAND CENTER", 20)
    buttons.append(menu_button)
    
    # Draw and check hover
    for button in buttons:
        button.check_hover(mouse_pos)
        button.draw(screen)
    
    return buttons, total_score

def draw_pause_screen(mouse_pos):
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))
    
    draw_text(screen, "⏸ MISSION PAUSED", font_large, YELLOW, 
              SCREEN_WIDTH // 2, 200, center=True)
    
    buttons = []

    button_y = 200
    
    resume_button = Button(SCREEN_WIDTH // 2 - 150, button_y, 300, 60, "▶ LANJUTKAN MISI", 30)
    buttons.append(resume_button)
    
    restart_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 80, 300, 60, "🔄 RESTART MISI", 28)
    buttons.append(restart_button)
    
    menu_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 160, 300, 60, "🏠 QUIT TO MENU", 30)
    buttons.append(menu_button)
    
    for button in buttons:
        button.check_hover(mouse_pos)
        button.draw(screen)
    
    return buttons

def reset_game():
    """Reset all game variables and create new game"""
    global spaceship, bullets, aliens, alien_bullets, explosions
    global alien_score, game_time, countdown, game_started
    global player_health, last_alien_shot, last_count, start_time
    
    # Sprite groups
    spaceship = pygame.sprite.GroupSingle()
    bullets = pygame.sprite.Group()
    aliens = pygame.sprite.Group()
    alien_bullets = pygame.sprite.Group()
    explosions = pygame.sprite.Group()
    
    # Create player
    player = Spaceship(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
    spaceship.add(player)
    
    # Create aliens in formation
    alien_types = [0, 1, 2, 1, 0, 2, 3, 4]  # Use different alien types
    for row in range(5):
        for col in range(8):
            x = 100 + col * 80
            y = 80 + row * 60
            alien_type_idx = (row * 8 + col) % len(alien_types)
            alien = Alien(x, y, alien_types[alien_type_idx])
            aliens.add(alien)
    
    # Reset variables
    alien_score = 0
    game_time = GAME_TIME
    countdown = 3
    game_started = False
    player_health = 3
    last_alien_shot = pygame.time.get_ticks()
    last_count = pygame.time.get_ticks()
    start_time = 0

# ============================
#  MAIN GAME LOOP
# ============================
def main():
    global alien_score, game_time, countdown, game_started
    global player_health, last_alien_shot, last_count, start_time
    
    # Try to connect to Arduino
    arduino.connect()
    
    # Game state
    game_state = "menu"  # menu, playing, game_over, save_form, instructions, calibration, paused
    game_result = ""
    total_score = 0
    score_form = None
    
    # Initialize game
    reset_game()
    
    running = True
    while running:
        # Update Arduino
        arduino.update()
        
        mouse_pos = pygame.mouse.get_pos()
        mouse_click = False
        
        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_click = True
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if game_state == "playing":
                        game_state = "paused"
                    elif game_state == "paused":
                        game_state = "playing"
                    elif game_state in ["instructions", "calibration"]:
                        game_state = "menu"
            
            # Handle score form
            if game_state == "save_form" and score_form:
                result = score_form.handle_event(event)
                if result == "SUBMIT":
                    if score_form.validate_form():
                        # Get form data
                        form_data = score_form.get_data()
                        
                        # Prepare score data for online submission
                        score_data = {
                            "nama": form_data["nama"],
                            "wa": form_data["wa"],
                            "skor": str(total_score),
                            "sosmed1id": form_data["sosmed1id"],
                            "sosmed2id": form_data["sosmed2id"],
                            "status": game_result.upper()
                        }
                        
                        # Show sending message
                        score_form.set_status("Transmitting data to HQ...", True)
                        pygame.display.flip()
                        
                        # Try to send online
                        online_success = online_score_manager.send_score(score_data)
                        
                        # Save backup locally regardless
                        local_success = local_score_manager.save_backup(score_data, online_success)
                        
                        # Show result
                        if online_success:
                            score_form.set_status("✅ Mission report transmitted successfully!", True)
                        else:
                            if local_success:
                                score_form.set_status("⚠️ Data stored locally (awaiting transmission)", False)
                            else:
                                score_form.set_status("❌ Transmission failed", False)
                        
                        # Wait a moment to show message
                        pygame.time.wait(2000)
                        game_state = "menu"
                        
                elif result == "CANCEL":
                    game_state = "game_over"
        
        # Draw based on game state
        if game_state == "menu":
            buttons = draw_menu(mouse_pos)
            
            if mouse_click:
                for button in buttons:
                    if button.is_clicked(mouse_pos, mouse_click):
                        if button.text == "🚀 MULAI GAME":
                            reset_game()
                            game_state = "playing"
                        elif button.text == "⚙ KALIBRASI ARDUINO":
                            game_state = "calibration"
                        elif button.text == "📋 INSTRUKSI":
                            game_state = "instructions"
                        elif button.text == "❌ EXIT":
                            running = False
        
        elif game_state == "calibration":
            back_button = draw_calibration_screen(mouse_pos)
            
            if mouse_click and back_button.is_clicked(mouse_pos, mouse_click):
                game_state = "menu"
        
        elif game_state == "instructions":
            back_button = draw_instructions()
            back_button.check_hover(mouse_pos)
            back_button.draw(screen)
            
            if mouse_click and back_button.is_clicked(mouse_pos, mouse_click):
                game_state = "menu"
        
        elif game_state == "playing":
            # Countdown phase
            if countdown > 0:
                draw_background()
                draw_text(screen, "MISSION START IN", font_large, YELLOW, 
                         SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 100, center=True)
                draw_text(screen, str(countdown), font_title, ORANGE, 
                         SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, center=True, shadow=True)
                
                if pygame.time.get_ticks() - last_count > 1000:
                    countdown -= 1
                    last_count = pygame.time.get_ticks()
                    
                if countdown == 0:
                    game_started = True
                    start_time = pygame.time.get_ticks()
            
            else:
                # Main gameplay
                if game_started:
                    # Update time
                    elapsed = (pygame.time.get_ticks() - start_time) / 1000
                    game_time = max(0, GAME_TIME - elapsed)
                    
                    if game_time <= 0:
                        game_state = "game_over"
                        game_result = "timeout"
                
                draw_background()
                
                # Get input from Arduino or keyboard
                move_direction = 0
                fire_button = 0
                
                if arduino.is_connected():
                    # Arduino control
                    move_direction = arduino.get_joystick_value()
                    fire_button = arduino.get_fire_button()
                else:
                    # Keyboard control (fallback)
                    keys = pygame.key.get_pressed()
                    if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                        move_direction = -1.0
                    if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                        move_direction = 1.0
                    if keys[pygame.K_SPACE]:
                        fire_button = 1
                
                # Update player
                player = spaceship.sprite
                if player:
                    if hasattr(player, 'last_move_direction'):
                        player.last_move_direction = move_direction
                    
                    should_shoot = player.update(move_direction, fire_button)
                    
                    if should_shoot:
                        bullet = Bullet(player.rect.centerx, player.rect.top)
                        bullets.add(bullet)
                
                # Update bullets
                for bullet in list(bullets):
                    if not bullet.update():
                        bullets.remove(bullet)
                
                # Update aliens and handle shooting
                for alien in list(aliens):
                    if alien.update():  # Returns True if alien wants to shoot
                        alien_bullet = AlienBullet(alien.rect.centerx, alien.rect.bottom)
                        alien_bullets.add(alien_bullet)
                
                # Update alien bullets
                for alien_bullet in list(alien_bullets):
                    if not alien_bullet.update():
                        alien_bullets.remove(alien_bullet)
                
                # Update explosions
                explosions.update()
                
                # Check collisions: bullet with alien
                for bullet in list(bullets):
                    aliens_hit = pygame.sprite.spritecollide(bullet, aliens, True)
                    if aliens_hit:
                        bullets.remove(bullet)
                        for alien in aliens_hit:
                            alien_score += alien.value
                            explosion = Explosion(alien.rect.centerx, alien.rect.centery, 2)
                            explosions.add(explosion)
                        
                        # Check win condition
                        if len(aliens) == 0:
                            game_state = "game_over"
                            game_result = "win"
                
                # Check collisions: alien bullet with player
                player = spaceship.sprite
                if player:
                    for alien_bullet in list(alien_bullets):
                        if player.rect.colliderect(alien_bullet.rect):
                            alien_bullets.remove(alien_bullet)
                            if player.take_damage():
                                explosion = Explosion(player.rect.centerx, player.rect.centery, 1)
                                explosions.add(explosion)
                            
                            if player.health <= 0:
                                game_state = "game_over"
                                game_result = "lose"
                
                # Draw everything
                spaceship.draw(screen)
                bullets.draw(screen)
                aliens.draw(screen)
                alien_bullets.draw(screen)
                explosions.draw(screen)
                
                # Draw HUD
                draw_game_hud(alien_score, game_time, player.health if player else 0)
        
        elif game_state == "paused":
            # Draw the game in background
            draw_background()
            spaceship.draw(screen)
            bullets.draw(screen)
            aliens.draw(screen)
            alien_bullets.draw(screen)
            explosions.draw(screen)
            draw_game_hud(alien_score, game_time, player_health if spaceship.sprite else 0)
            
            # Draw pause overlay
            buttons = draw_pause_screen(mouse_pos)
            
            if mouse_click:
                for button in buttons:
                    if button.is_clicked(mouse_pos, mouse_click):
                        if button.text == "▶ LANJUTKAN MISI":
                            game_state = "playing"
                        elif button.text == "🔄 RESTART MISI":
                            reset_game()
                            game_state = "playing"
                        elif button.text == "🏠 KEMBALI KE BERANDA":
                            game_state = "menu"
        
        elif game_state == "game_over":
            draw_background()
            buttons, total_score = draw_game_over_screen(alien_score, game_time, game_result, mouse_pos)
            
            if mouse_click:
                for button in buttons:
                    if button.is_clicked(mouse_pos, mouse_click):
                        if button.text == "💾 KIRIM KE PAPAN PERINGKAT":
                            game_state = "save_form"
                            score_form = ScoreForm(SCREEN_WIDTH, SCREEN_HEIGHT)
                        elif button.text == "🔄 MISI BARU":
                            reset_game()
                            game_state = "playing"
                        elif button.text == "🏠 COMMAND CENTER":
                            game_state = "menu"
        
        elif game_state == "save_form":
            draw_background()
            if score_form:
                score_form.update(mouse_pos)
                score_form.draw(screen)
        
        # Update display
        pygame.display.flip()
        clock.tick(FPS)
    
    # Cleanup
    arduino.disconnect()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()