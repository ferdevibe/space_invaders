import pygame

class InputField:
    def __init__(self, x, y, width, height, label="", placeholder="", 
                 font_size=25, max_length=50, is_numeric=False):
        self.rect = pygame.Rect(x, y, width, height)
        self.label = label
        self.placeholder = placeholder
        self.font = pygame.font.SysFont('Arial', font_size)
        self.small_font = pygame.font.SysFont('Arial', 20)
        self.text = ""
        self.active = False
        self.cursor_visible = True
        self.cursor_timer = 0
        self.max_length = max_length
        self.is_numeric = is_numeric
        self.text_color = (255, 255, 255)
        self.bg_color = (50, 50, 50, 200)
        self.active_color = (80, 80, 150, 200)
        self.error = False
        self.error_message = ""
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            if self.active:
                self.error = False
            
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_RETURN:
                return self.text
            elif event.key == pygame.K_TAB:
                return "TAB"
            elif event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key == pygame.K_ESCAPE:
                self.active = False
            else:
                # Validate input
                if self.is_numeric and not event.unicode.isdigit() and event.unicode != '+':
                    self.error = True
                    self.error_message = "Hanya angka dan + yang diperbolehkan"
                elif len(self.text) < self.max_length and event.unicode.isprintable():
                    # Additional validation for WhatsApp
                    if self.label == "WhatsApp" and len(self.text) == 0 and event.unicode != '+':
                        self.text = '+' + event.unicode
                    elif self.label == "WhatsApp" and self.text.startswith('+') and len(self.text) > 1 and not event.unicode.isdigit():
                        self.error = True
                        self.error_message = "Setelah + hanya angka"
                    else:
                        self.text += event.unicode
                        self.error = False
        return None
    
    def update(self):
        self.cursor_timer += 1
        if self.cursor_timer > 30:  # Blink every 0.5 seconds at 60 FPS
            self.cursor_visible = not self.cursor_visible
            self.cursor_timer = 0
    
    def draw(self, surface):
        # Draw background
        color = self.active_color if self.active else self.bg_color
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        pygame.draw.rect(surface, (255, 255, 255), self.rect, 2, border_radius=8)
        
        # Draw label
        if self.label:
            label_surf = self.small_font.render(self.label, True, (200, 200, 255))
            surface.blit(label_surf, (self.rect.x, self.rect.y - 25))
        
        # Draw text or placeholder
        if self.text:
            text_surf = self.font.render(self.text, True, self.text_color)
            text_x = self.rect.x + 10
            text_y = self.rect.y + (self.rect.height - text_surf.get_height()) // 2
            surface.blit(text_surf, (text_x, text_y))
        elif not self.active:
            placeholder_surf = self.font.render(self.placeholder, True, (150, 150, 150))
            placeholder_x = self.rect.x + 10
            placeholder_y = self.rect.y + (self.rect.height - placeholder_surf.get_height()) // 2
            surface.blit(placeholder_surf, (placeholder_x, placeholder_y))
        
        # Draw cursor if active
        if self.active and self.cursor_visible:
            cursor_x = self.rect.x + 10 + self.font.size(self.text)[0]
            cursor_y = self.rect.y + 10
            cursor_height = self.rect.height - 20
            pygame.draw.rect(surface, self.text_color, 
                           (cursor_x, cursor_y, 2, cursor_height))
        
        # Draw error message
        if self.error and self.error_message:
            error_surf = self.small_font.render(self.error_message, True, (255, 100, 100))
            surface.blit(error_surf, (self.rect.x, self.rect.bottom + 5))
    
    def clear(self):
        self.text = ""
        self.error = False
    
    def validate(self):
        """Validate the input field"""
        if self.label == "WhatsApp" and self.text:
            if not self.text.startswith('+'):
                self.error = True
                self.error_message = "Harus dimulai dengan +62"
                return False
            if len(self.text) < 10:
                self.error = True
                self.error_message = "Nomor WhatsApp terlalu pendek"
                return False
        
        if self.label == "Nama" and not self.text.strip():
            self.error = True
            self.error_message = "Nama tidak boleh kosong"
            return False
        
        return True
    
    def get_value(self):
        return self.text.strip()

class ScoreForm:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        # Form fields
        form_x = screen_width // 2 - 200
        form_y = 250
        field_height = 45
        spacing = 70
        
        self.fields = [
            InputField(form_x, form_y, 400, field_height, 
                      "Nama Lengkap", "Masukkan nama lengkap", max_length=30),
            
            InputField(form_x, form_y + spacing, 400, field_height,
                      "WhatsApp", "+62...", max_length=15, is_numeric=True),
            
            InputField(form_x, form_y + spacing * 2, 400, field_height,
                      "Instagram ID", "@username atau ID", max_length=30),
            
            InputField(form_x, form_y + spacing * 3, 400, field_height,
                      "TikTok ID", "@username atau ID", max_length=30)
        ]
        
        self.current_field = 0
        self.fields[self.current_field].active = True
        
        # Buttons
        button_width = 180
        button_x = screen_width // 2 - button_width - 10
        
        self.submit_button = pygame.Rect(button_x, form_y + spacing * 4, 
                                        button_width, 55)
        self.cancel_button = pygame.Rect(button_x + button_width + 20, 
                                        form_y + spacing * 4, button_width, 55)
        
        self.submit_hover = False
        self.cancel_hover = False
        
        # Status
        self.submitting = False
        self.submit_status = ""
        self.status_color = (255, 255, 255)
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            # Check button clicks
            if self.submit_button.collidepoint(event.pos):
                return "SUBMIT"
            elif self.cancel_button.collidepoint(event.pos):
                return "CANCEL"
            
            # Check field clicks
            for i, field in enumerate(self.fields):
                if field.rect.collidepoint(event.pos):
                    self.current_field = i
                    for f in self.fields:
                        f.active = False
                    field.active = True
        
        if event.type == pygame.KEYDOWN:
            # Tab navigation between fields
            if event.key == pygame.K_TAB:
                self.fields[self.current_field].active = False
                self.current_field = (self.current_field + 1) % len(self.fields)
                self.fields[self.current_field].active = True
                return None
            
            # Enter to submit or move to next field
            elif event.key == pygame.K_RETURN:
                if self.current_field < len(self.fields) - 1:
                    self.fields[self.current_field].active = False
                    self.current_field += 1
                    self.fields[self.current_field].active = True
                else:
                    return "SUBMIT"
            
            # Up/Down arrow navigation
            elif event.key == pygame.K_UP:
                self.fields[self.current_field].active = False
                self.current_field = (self.current_field - 1) % len(self.fields)
                self.fields[self.current_field].active = True
            elif event.key == pygame.K_DOWN:
                self.fields[self.current_field].active = False
                self.current_field = (self.current_field + 1) % len(self.fields)
                self.fields[self.current_field].active = True
            
            # Handle field input
            else:
                result = self.fields[self.current_field].handle_event(event)
                if result == "TAB":
                    self.fields[self.current_field].active = False
                    self.current_field = (self.current_field + 1) % len(self.fields)
                    self.fields[self.current_field].active = True
        
        return None
    
    def update(self, mouse_pos):
        # Update all fields
        for field in self.fields:
            field.update()
        
        # Update button hover states
        self.submit_hover = self.submit_button.collidepoint(mouse_pos)
        self.cancel_hover = self.cancel_button.collidepoint(mouse_pos)
    
    def draw(self, surface):
        # Draw semi-transparent overlay
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 220))
        surface.blit(overlay, (0, 0))
        
        # Draw title
        title_font = pygame.font.SysFont('Arial', 48, bold=True)
        title = title_font.render("SAVE YOUR SCORE", True, (255, 255, 100))
        surface.blit(title, (self.screen_width // 2 - title.get_width() // 2, 150))
        
        # Draw instructions
        inst_font = pygame.font.SysFont('Arial', 20)
        instructions = [
            "Isi data diri untuk menyimpan score ke leaderboard online",
            "Gunakan TAB untuk berpindah field, ENTER untuk submit"
        ]
        
        for i, text in enumerate(instructions):
            inst_surf = inst_font.render(text, True, (200, 200, 255))
            surface.blit(inst_surf, (self.screen_width // 2 - inst_surf.get_width() // 2, 200 + i * 25))
        
        # Draw all fields
        for field in self.fields:
            field.draw(surface)
        
        # Draw buttons
        button_font = pygame.font.SysFont('Arial', 28, bold=True)
        
        # Submit button
        submit_color = (100, 200, 100) if self.submit_hover else (50, 150, 50)
        pygame.draw.rect(surface, submit_color, self.submit_button, border_radius=10)
        pygame.draw.rect(surface, (255, 255, 255), self.submit_button, 2, border_radius=10)
        submit_text = button_font.render("✅ SUBMIT", True, (255, 255, 255))
        surface.blit(submit_text, (
            self.submit_button.centerx - submit_text.get_width() // 2,
            self.submit_button.centery - submit_text.get_height() // 2
        ))
        
        # Cancel button
        cancel_color = (255, 100, 100) if self.cancel_hover else (150, 50, 50)
        pygame.draw.rect(surface, cancel_color, self.cancel_button, border_radius=10)
        pygame.draw.rect(surface, (255, 255, 255), self.cancel_button, 2, border_radius=10)
        cancel_text = button_font.render("❌ CANCEL", True, (255, 255, 255))
        surface.blit(cancel_text, (
            self.cancel_button.centerx - cancel_text.get_width() // 2,
            self.cancel_button.centery - cancel_text.get_height() // 2
        ))
        
        # Draw status message
        if self.submit_status:
            status_font = pygame.font.SysFont('Arial', 24)
            status_surf = status_font.render(self.submit_status, True, self.status_color)
            surface.blit(status_surf, (
                self.screen_width // 2 - status_surf.get_width() // 2,
                self.submit_button.bottom + 20
            ))
    
    def validate_form(self):
        """Validate all form fields"""
        all_valid = True
        for field in self.fields:
            if not field.validate():
                all_valid = False
        return all_valid
    
    def get_data(self):
        """Get all form data as dictionary"""
        return {
            "nama": self.fields[0].get_value(),
            "wa": self.fields[1].get_value(),
            "sosmed1id": self.fields[2].get_value(),
            "sosmed2id": self.fields[3].get_value()
        }
    
    def clear_form(self):
        """Clear all form fields"""
        for field in self.fields:
            field.clear()
        self.current_field = 0
        self.fields[self.current_field].active = True
        self.submit_status = ""
    
    def set_status(self, message, is_success=True):
        """Set status message"""
        self.submit_status = message
        self.status_color = (100, 255, 100) if is_success else (255, 100, 100)