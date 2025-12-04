import pygame
import random
import sys
import time
from arduino_controller import arduino
from online_score_manager import online_score_manager
from local_score_manager import local_score_manager
from input_form import ScoreForm

# ============================
#  INITIALIZATION
# ============================
pygame.init()

# Screen setup
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 700
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption('Space Invaders EXPO - Arduino Edition')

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
GAME_TIME = 75  # 1.25 minutes for expo
ALIEN_POINTS = 100
TIME_BONUS = 8  # Points per second remaining
PLAYER_SPEED = 8

# ============================
#  GAME OBJECTS
# ============================
class Spaceship(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        # Create spaceship with thruster effect
        self.image = pygame.Surface((60, 50), pygame.SRCALPHA)
        
        # Body
        pygame.draw.polygon(self.image, BLUE, [
            (0, 50), (30, 0), (60, 50)
        ])
        
        # Cockpit
        pygame.draw.circle(self.image, CYAN, (30, 15), 8)
        
        # Thrusters
        self.thruster_frame = 0
        self.thruster_timer = 0
        
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = PLAYER_SPEED
        self.health = 3
        self.last_shot = 0
        self.shoot_cooldown = 400
        self.invincible = 0
        self.invincible_time = 1000  # milliseconds
        
    def draw_thruster(self, surface, direction):
        """Draw animated thruster effect"""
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
        
        # Shooting
        if fire_button and current_time - self.last_shot > self.shoot_cooldown:
            self.last_shot = current_time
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
        """Draw health bars"""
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
        self.image = pygame.Surface((4, 20))
        self.image.fill(YELLOW)
        pygame.draw.rect(self.image, WHITE, (0, 0, 4, 5))  # Tip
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
        colors = [GREEN, RED, PURPLE, ORANGE]
        self.color = colors[alien_type % len(colors)]
        
        # Create alien with different shapes based on type
        self.image = pygame.Surface((40, 40), pygame.SRCALPHA)
        
        if alien_type % 3 == 0:
            # Classic alien
            pygame.draw.ellipse(self.image, self.color, (5, 5, 30, 30))
            pygame.draw.circle(self.image, WHITE, (15, 15), 6)
            pygame.draw.circle(self.image, WHITE, (25, 15), 6)
            pygame.draw.circle(self.image, BLACK, (15, 15), 3)
            pygame.draw.circle(self.image, BLACK, (25, 15), 3)
            pygame.draw.arc(self.image, BLACK, (10, 25, 20, 10), 3.14, 6.28, 2)
        elif alien_type % 3 == 1:
            # Square alien
            pygame.draw.rect(self.image, self.color, (10, 10, 20, 20))
            pygame.draw.circle(self.image, WHITE, (15, 15), 4)
            pygame.draw.circle(self.image, WHITE, (25, 15), 4)
            pygame.draw.line(self.image, BLACK, (12, 25), (28, 25), 2)
        else:
            # Diamond alien
            pygame.draw.polygon(self.image, self.color, 
                              [(20, 5), (35, 20), (20, 35), (5, 20)])
            pygame.draw.circle(self.image, WHITE, (15, 15), 4)
            pygame.draw.circle(self.image, WHITE, (25, 15), 4)
            pygame.draw.polygon(self.image, BLACK, 
                              [(15, 25), (20, 30), (25, 25)])
        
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
        self.image = pygame.Surface((6, 15))
        self.image.fill(RED)
        # Add glow effect
        pygame.draw.circle(self.image, (255, 200, 200), (3, 4), 3)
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
        
        # Create explosion animation frames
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
#  UI COMPONENTS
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
    screen.fill(BLACK)
    # Draw stars
    for _ in range(100):
        x = random.randint(0, SCREEN_WIDTH)
        y = random.randint(0, SCREEN_HEIGHT)
        size = random.randint(1, 3)
        brightness = random.randint(100, 255)
        color = (brightness, brightness, brightness)
        pygame.draw.circle(screen, color, (x, y), size)
    
    # Draw distant planets
    for i in range(3):
        x = random.randint(50, SCREEN_WIDTH - 50)
        y = random.randint(50, 200)
        size = random.randint(20, 40)
        color = random.choice([(100, 100, 200), (200, 100, 100), (100, 200, 100)])
        pygame.draw.circle(screen, color, (x, y), size)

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
                        "🚀 START GAME", 35)
    buttons.append(play_button)
    
    calibrate_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 80, 300, 60,
                             "⚙ CALIBRATE ARDUINO", 28)
    buttons.append(calibrate_button)
    
    instructions_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 160, 300, 60,
                                "📋 INSTRUCTIONS", 30)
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
        "CONTROLS:",
        "ARDUINO: Joystick Left/Right to move, Button to shoot",
        "KEYBOARD: A/D or ←/→ to move, SPACE to shoot",
        "ESC: Pause/Menu"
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
    
    draw_text(screen, "🎮 HOW TO PLAY", font_large, YELLOW, 
              SCREEN_WIDTH // 2, 100, center=True)
    
    instructions = [
        "OBJECTIVE:",
        "- Destroy all alien invaders before time runs out",
        "- Avoid alien bullets to keep your spaceship safe",
        "",
        "CONTROLS:",
        "- ARDUINO: Joystick for movement, Button for shooting",
        "- KEYBOARD: A/D or ←/→ to move, SPACE to shoot",
        "- ESC: Pause game or return to menu",
        "",
        "SCORING SYSTEM:",
        "- Each alien: 100 points (different colors = different values)",
        "- Time bonus: 8 points per second remaining",
        "- Total Score = Alien Points + Time Bonus",
        "",
        "ARDUINO SETUP:",
        "1. Connect Arduino via USB",
        "2. Upload controller sketch to Arduino",
        "3. Game will auto-detect Arduino",
        "4. If not detected, use keyboard controls",
        "",
        "LEADERBOARD:",
        "- After game, enter your details to submit score",
        "- Scores sent to online leaderboard (internet required)",
        "- Data also saved locally as backup"
    ]
    
    y = 150
    for instruction in instructions:
        if instruction.startswith("OBJECTIVE:") or instruction.startswith("CONTROLS:") or \
           instruction.startswith("SCORING SYSTEM:") or instruction.startswith("ARDUINO SETUP:") or \
           instruction.startswith("LEADERBOARD:"):
            color = CYAN
        elif instruction.startswith("- "):
            color = WHITE
        else:
            color = (200, 200, 200)
        
        draw_text(screen, instruction, font_small, color, 50, y)
        y += 25 if instruction else 15
    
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
    
    draw_text(screen, title, font_large, color, SCREEN_WIDTH // 2, 120, center=True, shadow=True)
    draw_text(screen, message, font_medium, WHITE, SCREEN_WIDTH // 2, 180, center=True)
    
    # Score breakdown
    time_bonus = int(time_left * TIME_BONUS)
    total_score = alien_score + time_bonus
    
    draw_text(screen, "MISSION REPORT", font_medium, CYAN, SCREEN_WIDTH // 2, 230, center=True)
    
    # Score details box
    box_width = 600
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
        ("", "―" * 30),
        ("TOTAL SCORE:", f"{total_score}")
    ]
    
    y = box_y + 30
    for label, value in details:
        if label:  # Skip empty rows
            draw_text(screen, label, font_medium, WHITE, box_x + 50, y)
        if value:
            if "TOTAL" in label:
                draw_text(screen, value, font_large, YELLOW, box_x + box_width - 50, y)
            else:
                draw_text(screen, value, font_medium, GREEN, box_x + box_width - 50, y)
        y += 45
    
    # Buttons
    buttons = []
    y = box_y + box_height + 30
    
    save_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "💾 SUBMIT TO LEADERBOARD", 26)
    buttons.append(save_button)
    y += 80
    
    retry_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "🔄 NEW MISSION", 35)
    buttons.append(retry_button)
    y += 80
    
    menu_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "🏠 COMMAND CENTER", 30)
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
    button_y = 300
    
    resume_button = Button(SCREEN_WIDTH // 2 - 150, button_y, 300, 60, "▶ RESUME MISSION", 30)
    buttons.append(resume_button)
    
    restart_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 80, 300, 60, "🔄 RESTART MISSION", 28)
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
    alien_types = [0, 1, 2, 1, 0]  # Different alien types per row
    for row in range(5):
        for col in range(8):
            x = 100 + col * 80
            y = 80 + row * 60
            alien = Alien(x, y, alien_types[row])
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
                        if button.text == "🚀 START GAME":
                            reset_game()
                            game_state = "playing"
                        elif button.text == "⚙ CALIBRATE ARDUINO":
                            game_state = "calibration"
                        elif button.text == "📋 INSTRUCTIONS":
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
                draw_game_hud(alien_score, game_time, player_health if player else 0)
        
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
                        if button.text == "▶ RESUME MISSION":
                            game_state = "playing"
                        elif button.text == "🔄 RESTART MISSION":
                            reset_game()
                            game_state = "playing"
                        elif button.text == "🏠 QUIT TO MENU":
                            game_state = "menu"
        
        elif game_state == "game_over":
            draw_background()
            buttons, total_score = draw_game_over_screen(alien_score, game_time, game_result, mouse_pos)
            
            if mouse_click:
                for button in buttons:
                    if button.is_clicked(mouse_pos, mouse_click):
                        if button.text == "💾 SUBMIT TO LEADERBOARD":
                            game_state = "save_form"
                            score_form = ScoreForm(SCREEN_WIDTH, SCREEN_HEIGHT)
                        elif button.text == "🔄 NEW MISSION":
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