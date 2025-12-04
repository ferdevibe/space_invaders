import pygame
import random
import sys
import time
from input_form import ScoreForm
from online_score_manager import online_score_manager
from local_score_manager import local_score_manager

# ============================
#  INITIALIZATION
# ============================
pygame.init()

# Screen setup
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 700
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption('Space Invaders EXPO - Online Leaderboard')

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
BLUE = (50, 100, 255)
YELLOW = (255, 255, 50)
ORANGE = (255, 150, 50)
PURPLE = (180, 70, 255)

# Fonts
font_small = pygame.font.SysFont('Arial', 22)
font_medium = pygame.font.SysFont('Arial', 28)
font_large = pygame.font.SysFont('Arial', 42, bold=True)
font_title = pygame.font.SysFont('Arial', 56, bold=True)

# Clock
clock = pygame.time.Clock()
FPS = 60

# Game variables
GAME_TIME = 60  # 1 minute for expo
ALIEN_POINTS = 100
TIME_BONUS = 5  # Points per second remaining

# ============================
#  GAME OBJECTS
# ============================
class Spaceship(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((50, 40))
        self.image.fill(BLUE)
        pygame.draw.polygon(self.image, GREEN, [(0, 40), (25, 0), (50, 40)])
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = 8
        self.health = 3
        self.last_shot = 0
        self.shoot_cooldown = 400

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((4, 20))
        self.image.fill(YELLOW)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = 10

    def update(self):
        self.rect.y -= self.speed
        if self.rect.bottom < 0:
            self.kill()

class Alien(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((40, 40))
        color = random.choice([GREEN, RED, PURPLE])
        self.image.fill(color)
        pygame.draw.circle(self.image, WHITE, (10, 15), 6)
        pygame.draw.circle(self.image, WHITE, (30, 15), 6)
        pygame.draw.circle(self.image, BLACK, (10, 15), 3)
        pygame.draw.circle(self.image, BLACK, (30, 15), 3)
        self.rect = self.image.get_rect(center=(x, y))
        self.direction = 1
        self.counter = 0

    def update(self):
        self.rect.x += self.direction
        self.counter += 1
        if self.counter >= 75:
            self.direction *= -1
            self.counter = 0
            self.rect.y += 20

class AlienBullet(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((6, 15))
        self.image.fill(RED)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = 4

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > SCREEN_HEIGHT:
            self.kill()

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

def draw_text(surface, text, font, color, x, y, center=False):
    img = font.render(text, True, color)
    if center:
        rect = img.get_rect(center=(x, y))
        surface.blit(img, rect)
    else:
        surface.blit(img, (x, y))

def draw_background():
    screen.fill(BLACK)
    # Draw stars
    for _ in range(50):
        x = random.randint(0, SCREEN_WIDTH)
        y = random.randint(0, SCREEN_HEIGHT)
        size = random.randint(1, 3)
        brightness = random.randint(150, 255)
        color = (brightness, brightness, brightness)
        pygame.draw.circle(screen, color, (x, y), size)

def draw_menu(mouse_pos):
    draw_background()
    
    # Title
    draw_text(screen, "SPACE INVADERS", font_title, YELLOW, SCREEN_WIDTH // 2, 120, center=True)
    draw_text(screen, "EXPO EDITION", font_large, GREEN, SCREEN_WIDTH // 2, 180, center=True)
    draw_text(screen, "ONLINE LEADERBOARD", font_medium, BLUE, SCREEN_WIDTH // 2, 230, center=True)
    
    # Buttons
    buttons = []
    button_y = 320
    
    play_button = Button(SCREEN_WIDTH // 2 - 150, button_y, 300, 60, "🚀 PLAY GAME", 35)
    buttons.append(play_button)
    
    instructions_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 80, 300, 60, "📋 INSTRUCTIONS", 30)
    buttons.append(instructions_button)
    
    exit_button = Button(SCREEN_WIDTH // 2 - 150, button_y + 160, 300, 60, "❌ EXIT", 35)
    exit_button.color = RED
    exit_button.hover_color = (255, 100, 100)
    buttons.append(exit_button)
    
    # Draw and check hover
    for button in buttons:
        button.check_hover(mouse_pos)
        button.draw(screen)
    
    # Connection status
    status_color = GREEN
    status_text = "✓ ONLINE READY"
    
    draw_text(screen, f"Status: {status_text}", font_small, status_color, 
              SCREEN_WIDTH - 200, SCREEN_HEIGHT - 30)
    
    return buttons

def draw_instructions():
    draw_background()
    
    draw_text(screen, "🎮 HOW TO PLAY", font_large, YELLOW, SCREEN_WIDTH // 2, 100, center=True)
    
    instructions = [
        "1. Gunakan tombol A/D atau ←/→ untuk bergerak",
        "2. Tekan SPACE untuk menembak",
        "3. Hancurkan semua alien sebelum waktu habis",
        "4. Hindari tembakan alien",
        "5. Setiap alien: 100 poin",
        "6. Bonus waktu: 5 poin/detik tersisa",
        "",
        "📊 SCORING SYSTEM:",
        "- Nama dan WA wajib diisi untuk upload score",
        "- Score akan dikirim ke leaderboard online",
        "- Data juga disimpan lokal sebagai backup",
        "",
        "⚠️ PASTIKAN KONEKSI INTERNET UNTUK UPLOAD"
    ]
    
    y = 180
    for instruction in instructions:
        color = WHITE if not instruction.startswith("⚠️") else RED
        draw_text(screen, instruction, font_small, color, 50, y)
        y += 35
    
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
    time_color = GREEN if time_left > 20 else YELLOW if time_left > 10 else RED
    draw_text(screen, f"TIME: {minutes:02d}:{seconds:02d}", font_medium, time_color, 
              SCREEN_WIDTH - 200, 20)
    
    # Health
    draw_text(screen, f"HEALTH: {health}", font_medium, RED, SCREEN_WIDTH - 200, 60)
    
    # Controls reminder
    draw_text(screen, "SPACE: Shoot | A/D: Move | ESC: Menu", font_small, (200, 200, 200),
              SCREEN_WIDTH // 2, SCREEN_HEIGHT - 30, center=True)

def draw_game_over_screen(alien_score, time_left, result, mouse_pos):
    # Overlay
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))
    
    # Result
    if result == "win":
        title = "🎉 VICTORY! 🎉"
        color = YELLOW
    elif result == "timeout":
        title = "⏰ TIME'S UP!"
        color = ORANGE
    else:
        title = "💥 GAME OVER"
        color = RED
    
    draw_text(screen, title, font_large, color, SCREEN_WIDTH // 2, 120, center=True)
    
    # Score breakdown
    time_bonus = int(time_left * TIME_BONUS)
    total_score = alien_score + time_bonus
    
    draw_text(screen, "SCORE BREAKDOWN", font_medium, BLUE, SCREEN_WIDTH // 2, 190, center=True)
    
    # Score details
    details = [
        ("Aliens Destroyed:", f"{alien_score // ALIEN_POINTS} × {ALIEN_POINTS} = {alien_score}"),
        ("Time Bonus:", f"{int(time_left)}s × {TIME_BONUS} = {time_bonus}"),
        ("", ""),
        ("TOTAL SCORE:", f"{total_score}")
    ]
    
    y = 240
    for label, value in details:
        if label:  # Skip empty rows
            draw_text(screen, label, font_medium, WHITE, SCREEN_WIDTH // 2 - 200, y)
        if value:
            draw_text(screen, value, font_medium, YELLOW, SCREEN_WIDTH // 2 + 50, y)
        y += 50
    
    # Buttons
    buttons = []
    y = 400
    
    save_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "💾 SAVE SCORE ONLINE", 28)
    buttons.append(save_button)
    y += 80
    
    retry_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "🔄 PLAY AGAIN", 35)
    buttons.append(retry_button)
    y += 80
    
    menu_button = Button(SCREEN_WIDTH // 2 - 150, y, 300, 60, "🏠 MAIN MENU", 35)
    buttons.append(menu_button)
    
    # Draw and check hover
    for button in buttons:
        button.check_hover(mouse_pos)
        button.draw(screen)
    
    return buttons, total_score

def reset_game():
    """Reset all game variables"""
    global spaceship, bullets, aliens, alien_bullets
    global alien_score, game_time, countdown, game_started
    global player_health, last_alien_shot, last_count
    
    # Sprite groups
    spaceship = pygame.sprite.GroupSingle()
    bullets = pygame.sprite.Group()
    aliens = pygame.sprite.Group()
    alien_bullets = pygame.sprite.Group()
    
    # Create player
    player = Spaceship(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
    spaceship.add(player)
    
    # Create aliens
    for row in range(5):
        for col in range(6):
            alien = Alien(100 + col * 120, 100 + row * 70)
            aliens.add(alien)
    
    # Reset variables
    alien_score = 0
    game_time = GAME_TIME
    countdown = 3
    game_started = False
    player_health = 3
    last_alien_shot = pygame.time.get_ticks()
    last_count = pygame.time.get_ticks()

# ============================
#  MAIN GAME LOOP
# ============================
def main():
    global alien_score, game_time, countdown, game_started
    global player_health, last_alien_shot, last_count
    
    # Game state
    game_state = "menu"  # menu, playing, game_over, save_form, instructions
    game_result = ""
    total_score = 0
    score_form = None
    
    # Initialize game
    reset_game()
    
    running = True
    while running:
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
                        game_state = "menu"
                    elif game_state == "instructions":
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
                        score_form.set_status("Mengirim score ke server...", True)
                        pygame.display.flip()
                        
                        # Try to send online
                        online_success = online_score_manager.send_score(score_data)
                        
                        # Save backup locally regardless
                        local_success = local_score_manager.save_backup(score_data, online_success)
                        
                        # Show result
                        if online_success:
                            score_form.set_status("✅ Score berhasil dikirim ke leaderboard online!", True)
                        else:
                            if local_success:
                                score_form.set_status("⚠️ Hanya tersimpan lokal (tidak ada internet)", False)
                            else:
                                score_form.set_status("❌ Gagal menyimpan score", False)
                        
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
                        if button.text == "🚀 PLAY GAME":
                            reset_game()
                            game_state = "playing"
                        elif button.text == "📋 INSTRUCTIONS":
                            game_state = "instructions"
                        elif button.text == "❌ EXIT":
                            running = False
        
        elif game_state == "instructions":
            back_button = draw_instructions()
            back_button.check_hover(mouse_pos)
            back_button.draw(screen)
            
            if mouse_click and back_button.is_clicked(mouse_pos, mouse_click):
                game_state = "menu"
        
        elif game_state == "playing":
            # Countdown
            if countdown > 0:
                draw_background()
                draw_text(screen, "GET READY!", font_large, YELLOW, 
                         SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 100, center=True)
                draw_text(screen, str(countdown), font_title, ORANGE, 
                         SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, center=True)
                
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
                
                # Player controls
                keys = pygame.key.get_pressed()
                player = spaceship.sprite
                
                if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                    player.rect.x -= player.speed
                if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                    player.rect.x += player.speed
                if keys[pygame.K_SPACE]:
                    current_time = pygame.time.get_ticks()
                    if current_time - player.last_shot > player.shoot_cooldown:
                        bullet = Bullet(player.rect.centerx, player.rect.top)
                        bullets.add(bullet)
                        player.last_shot = current_time
                
                # Keep player on screen
                if player.rect.left < 0:
                    player.rect.left = 0
                if player.rect.right > SCREEN_WIDTH:
                    player.rect.right = SCREEN_WIDTH
                
                # Alien shooting
                current_time = pygame.time.get_ticks()
                if current_time - last_alien_shot > 1000 and len(alien_bullets) < 3 and len(aliens) > 0:
                    shooting_alien = random.choice(list(aliens))
                    alien_bullet = AlienBullet(shooting_alien.rect.centerx, shooting_alien.rect.bottom)
                    alien_bullets.add(alien_bullet)
                    last_alien_shot = current_time
                
                # Update
                bullets.update()
                aliens.update()
                alien_bullets.update()
                
                # Collisions: bullet with alien
                for bullet in bullets:
                    aliens_hit = pygame.sprite.spritecollide(bullet, aliens, True)
                    if aliens_hit:
                        bullet.kill()
                        alien_score += len(aliens_hit) * ALIEN_POINTS
                        
                        # Check win condition
                        if len(aliens) == 0:
                            game_state = "game_over"
                            game_result = "win"
                
                # Collisions: alien bullet with player
                for alien_bullet in alien_bullets:
                    if pygame.sprite.spritecollide(alien_bullet, spaceship, False):
                        alien_bullet.kill()
                        player_health -= 1
                        
                        if player_health <= 0:
                            game_state = "game_over"
                            game_result = "lose"
                
                # Draw everything
                spaceship.draw(screen)
                bullets.draw(screen)
                aliens.draw(screen)
                alien_bullets.draw(screen)
                
                # Draw HUD
                draw_game_hud(alien_score, game_time, player_health)
        
        elif game_state == "game_over":
            draw_background()
            buttons, total_score = draw_game_over_screen(alien_score, game_time, game_result, mouse_pos)
            
            if mouse_click:
                for button in buttons:
                    if button.is_clicked(mouse_pos, mouse_click):
                        if button.text == "💾 SAVE SCORE ONLINE":
                            game_state = "save_form"
                            score_form = ScoreForm(SCREEN_WIDTH, SCREEN_HEIGHT)
                        elif button.text == "🔄 PLAY AGAIN":
                            reset_game()
                            game_state = "playing"
                        elif button.text == "🏠 MAIN MENU":
                            game_state = "menu"
        
        elif game_state == "save_form":
            draw_background()
            if score_form:
                score_form.update(mouse_pos)
                score_form.draw(screen)
        
        # Update display
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()