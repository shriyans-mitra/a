from builtins import int, float

import pygame
import random
import sys
import math
import time
from enum import Enum
from collections import deque
from typing import List, Tuple

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Constants
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
GRID_SIZE = 30
MAZE_COLS = 30
MAZE_ROWS = 20
FPS = 60

# Platformer Constants from first game
TILE_SIZE = 40
GRAVITY = 0.8
JUMP_STRENGTH = -15
PLAYER_SPEED = 5

# Second Platformer Constants
TILE_SIZE_2 = 35
GRAVITY_2 = 0.7
JUMP_STRENGTH_2 = -16
PLAYER_SPEED_2 = 6

# Cyber Colors
CYBER_BLACK = (5, 5, 15)
CYBER_WALL = (35, 35, 255)
CYBER_PATH = (10, 25, 40)
CYBER_BLUE = (255, 255, 255)
CYBER_NEON_BLUE = (0, 150, 255)
CYBER_GREEN = (0, 255, 100)
CYBER_NEON_GREEN = (50, 255, 50)
CYBER_RED = (255, 50, 50)
CYBER_DARK_RED = (100, 20, 20)
CYBER_YELLOW = (255, 255, 0)
CYBER_PURPLE = (150, 0, 255)
CYBER_PINK = (255, 0, 150)
CYBER_ORANGE = (255, 100, 0)

# Colors
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
BRIGHT_GREEN = (100, 255, 100)
DARK_GREEN = (0, 150, 0)
RED = (255, 0, 0)
BLUE = (0, 100, 255)
YELLOW = (255, 255, 0)
PURPLE = (255, 0, 255)
ORANGE = (255, 165, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
LIGHT_BLUE = (173, 216, 230)


class GamePhase(Enum):
    TERMINAL_INTRO = "terminal_intro"
    FIRST_PLATFORMER = "first_platformer"
    FIRST_SHOOTER = "first_shooter"
    SECOND_TERMINAL = "second_terminal"
    SECOND_PLATFORMER = "second_platformer"
    MAZE = "maze"
    COMPLETION = "completion"


class GameState(Enum):
    TERMINAL_INTRO = "terminal_intro"
    GAME_PLAYING = "game_playing"
    GAME_OVER = "game_over"


class VirusType(Enum):
    TROJAN = "trojan"
    WORM = "worm"
    MALWARE = "malware"
    RANSOMWARE = "ransomware"
    SPYWARE = "spyware"


class CellType(Enum):
    WALL = 0
    PATH = 1
    CORRUPTED = 2
    QUARANTINE = 3
    SYSTEM_FILE = 4
    ANTIVIRUS = 5
    SPEED_BOOST = 6
    AMMO_CRATE = 7


# Music Manager
class MusicManager:
    def __init__(self):
        self.music_loaded = False
        self.last_music_end = 0
        self.gap_duration = 10000  # 10 seconds in milliseconds
        self.load_music()

    def load_music(self):
        try:
            pygame.mixer.music.load("prism.wav")
            self.music_loaded = True
            print("Music loaded successfully")
        except pygame.error:
            print("Could not load prism.wav - continuing without music")
            self.music_loaded = False

    def start_music(self):
        if self.music_loaded:
            try:
                pygame.mixer.music.play()
                print("Music started")
            except pygame.error:
                print("Could not play music")

    def update(self):
        if not self.music_loaded:
            return

        # Check if music has stopped and enough time has passed for the gap
        if not pygame.mixer.music.get_busy():
            current_time = pygame.time.get_ticks()
            if self.last_music_end == 0:
                self.last_music_end = current_time
            elif current_time - self.last_music_end >= self.gap_duration:
                # Restart music after gap
                try:
                    pygame.mixer.music.play()
                    self.last_music_end = 0
                except pygame.error:
                    pass


# Platformer Classes from first game
class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vel_y = 0
        self.width = 30
        self.height = 30
        self.on_ground = False
        self.rect = pygame.Rect(x, y, self.width, self.height)

    def update(self, platforms, spikes, enemies):
        # Handle input
        keys = pygame.key.get_pressed()
        dx = 0

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -PLAYER_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = PLAYER_SPEED
        # Continuous jumping if jump key held, only UP or W, not SPACE
        if (keys[pygame.K_UP] or keys[pygame.K_w]) and self.on_ground:
            self.vel_y = JUMP_STRENGTH
            self.on_ground = False

        # Apply gravity
        self.vel_y += GRAVITY

        # Move horizontally
        self.x += dx
        self.rect.x = self.x

        # Check horizontal collisions
        for platform in platforms:
            if self.rect.colliderect(platform):
                if dx > 0:  # Moving right
                    self.rect.right = platform.left
                elif dx < 0:  # Moving left
                    self.rect.left = platform.right
                self.x = self.rect.x

        # Move vertically
        self.y += self.vel_y
        self.rect.y = self.y

        # Check vertical collisions
        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform):
                if self.vel_y > 0:  # Falling
                    self.rect.bottom = platform.top
                    self.on_ground = True
                    self.vel_y = 0
                elif self.vel_y < 0:  # Jumping
                    self.rect.top = platform.bottom
                    self.vel_y = 0
                self.y = self.rect.y

        # Check spike collisions
        for spike in spikes:
            if self.rect.colliderect(spike):
                return "dead"

        # Check enemy collisions
        for enemy in enemies:
            if self.rect.colliderect(enemy.rect):
                return "dead"

        return "alive"

    def draw(self, screen, camera_x):
        pygame.draw.rect(screen, BLUE, (self.x - camera_x, self.y, self.width, self.height))
        pygame.draw.rect(screen, WHITE, (self.x - camera_x, self.y, self.width, self.height), 2)


# Second Platformer Player Class
class Player2:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vel_y = 0
        self.width = 32
        self.height = 32
        self.on_ground = False
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.double_jump_available = True
        self.dash_cooldown = 0
        self.dash_distance = 80

    def update(self, platforms, spikes, enemies, moving_platforms):
        # Handle input
        keys = pygame.key.get_pressed()
        dx = 0

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -PLAYER_SPEED_2
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = PLAYER_SPEED_2

        # Jumping with double jump
        if (keys[pygame.K_UP] or keys[pygame.K_w]):
            if self.on_ground:
                self.vel_y = JUMP_STRENGTH_2
                self.on_ground = False
                self.double_jump_available = True
            elif self.double_jump_available and self.vel_y > -5:  # Allow double jump when not at peak
                self.vel_y = JUMP_STRENGTH_2 * 0.8  # Slightly weaker double jump
                self.double_jump_available = False

        # Dash ability (using SPACE)
        if keys[pygame.K_SPACE] and self.dash_cooldown <= 0:
            if dx != 0:  # Only dash if moving
                self.x += dx * 3  # Triple the movement for dash
                self.dash_cooldown = 30  # 0.5 second cooldown at 60fps

        # Update dash cooldown
        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1

        # Apply gravity
        self.vel_y += GRAVITY_2

        # Move horizontally
        self.x += dx
        self.rect.x = self.x

        # Check horizontal collisions with static platforms
        for platform in platforms:
            if self.rect.colliderect(platform):
                if dx > 0:  # Moving right
                    self.rect.right = platform.left
                elif dx < 0:  # Moving left
                    self.rect.left = platform.right
                self.x = self.rect.x

        # Check horizontal collisions with moving platforms
        for platform in moving_platforms:
            if self.rect.colliderect(platform.rect):
                if dx > 0:  # Moving right
                    self.rect.right = platform.rect.left
                elif dx < 0:  # Moving left
                    self.rect.left = platform.rect.right
                self.x = self.rect.x

        # Move vertically
        self.y += self.vel_y
        self.rect.y = self.y

        # Check vertical collisions with static platforms
        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform):
                if self.vel_y > 0:  # Falling
                    self.rect.bottom = platform.top
                    self.on_ground = True
                    self.vel_y = 0
                    self.double_jump_available = True
                elif self.vel_y < 0:  # Jumping
                    self.rect.top = platform.bottom
                    self.vel_y = 0
                self.y = self.rect.y

        # Check vertical collisions with moving platforms
        for platform in moving_platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_y > 0:  # Falling
                    self.rect.bottom = platform.rect.top
                    self.on_ground = True
                    self.vel_y = 0
                    self.double_jump_available = True
                    # Move with platform
                    self.x += platform.vel_x
                    self.rect.x = self.x
                elif self.vel_y < 0:  # Jumping
                    self.rect.top = platform.rect.bottom
                    self.vel_y = 0
                self.y = self.rect.y

        # Check spike collisions
        for spike in spikes:
            if self.rect.colliderect(spike.rect):
                return "dead"

        # Check enemy collisions
        for enemy in enemies:
            if self.rect.colliderect(enemy.rect):
                return "dead"

        return "alive"

    def draw(self, screen, camera_x):
        # Draw dash effect
        if self.dash_cooldown > 25:
            # Draw dash trail
            for i in range(3):
                trail_alpha = 255 - (i * 85)
                trail_surface = pygame.Surface((self.width, self.height))
                trail_surface.set_alpha(trail_alpha)
                trail_surface.fill(CYBER_NEON_BLUE)
                screen.blit(trail_surface, (self.x - camera_x - i * 10, self.y))

        # Main player body (cyber theme)
        player_color = CYBER_NEON_BLUE if self.dash_cooldown > 0 else BLUE
        pygame.draw.rect(screen, player_color, (self.x - camera_x, self.y, self.width, self.height))
        pygame.draw.rect(screen, WHITE, (self.x - camera_x, self.y, self.width, self.height), 2)

        # Draw double jump indicator
        if self.double_jump_available and not self.on_ground:
            pygame.draw.circle(screen, CYBER_YELLOW,
                               (self.x - camera_x + self.width // 2, self.y - 5), 3)


class Enemy:
    def __init__(self, x, y, patrol_distance=100):
        self.start_x = x
        self.x = x
        self.y = y
        self.width = 25
        self.height = 25
        self.speed = 2
        self.direction = 1
        self.patrol_distance = patrol_distance
        self.rect = pygame.Rect(x, y, self.width, self.height)

    def update(self, platforms):
        # Move back and forth
        self.x += self.speed * self.direction

        # Check if reached patrol limits
        if self.x >= self.start_x + self.patrol_distance or self.x <= self.start_x - self.patrol_distance:
            self.direction *= -1

        self.rect.x = self.x

        # Check platform collisions
        for platform in platforms:
            if self.rect.colliderect(platform):
                if self.direction > 0:
                    self.rect.right = platform.left
                elif self.direction < 0:
                    self.rect.left = platform.right
                self.x = self.rect.x
                self.direction *= -1

    def draw(self, screen, camera_x):
        pygame.draw.rect(screen, RED, (self.x - camera_x, self.y, self.width, self.height))
        pygame.draw.rect(screen, WHITE, (self.x - camera_x, self.y, self.width, self.height), 2)


# Second Platformer Enemy Class
class Enemy2:
    def __init__(self, x, y, enemy_type="patrol"):
        self.start_x = x
        self.x = x
        self.y = y
        self.width = 28
        self.height = 28
        self.speed = 2.5
        self.direction = 1
        self.patrol_distance = 120
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.type = enemy_type
        self.jump_timer = 0
        self.vel_y = 0
        self.on_ground = True

    def update(self, platforms, moving_platforms):
        if self.type == "patrol":
            # Standard patrol enemy
            self.x += self.speed * self.direction

            # Check if reached patrol limits
            if self.x >= self.start_x + self.patrol_distance or self.x <= self.start_x - self.patrol_distance:
                self.direction *= -1

        elif self.type == "jumper":
            # Jumping enemy
            self.jump_timer += 1
            if self.jump_timer > 60 and self.on_ground:  # Jump every second
                self.vel_y = -12
                self.on_ground = False
                self.jump_timer = 0
                # Random horizontal movement when jumping
                self.x += random.choice([-30, 30])

            # Apply gravity to jumper
            self.vel_y += GRAVITY_2
            self.y += self.vel_y

        self.rect.x = self.x
        self.rect.y = self.y

        # Check platform collisions
        all_platforms = platforms + [p.rect for p in moving_platforms]
        for platform in all_platforms:
            if self.rect.colliderect(platform):
                if self.type == "patrol":
                    if self.direction > 0:
                        self.rect.right = platform.left
                    elif self.direction < 0:
                        self.rect.left = platform.right
                    self.x = self.rect.x
                    self.direction *= -1
                elif self.type == "jumper" and self.vel_y > 0:
                    self.rect.bottom = platform.top
                    self.on_ground = True
                    self.vel_y = 0
                    self.y = self.rect.y

    def draw(self, screen, camera_x):
        enemy_color = CYBER_RED if self.type == "jumper" else RED
        pygame.draw.rect(screen, enemy_color, (self.x - camera_x, self.y, self.width, self.height))
        pygame.draw.rect(screen, WHITE, (self.x - camera_x, self.y, self.width, self.height), 2)

        # Draw type indicator
        if self.type == "jumper":
            pygame.draw.circle(screen, CYBER_YELLOW,
                               (self.x - camera_x + self.width // 2, self.y + self.height // 2), 4)


# Moving Platform Class for Second Platformer
class MovingPlatform:
    def __init__(self, x, y, width, height, move_type="horizontal", distance=150, speed=1.5):
        self.start_x = x
        self.start_y = y
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.rect = pygame.Rect(x, y, width, height)
        self.move_type = move_type
        self.distance = distance
        self.speed = speed
        self.direction = 1
        self.vel_x = 0
        self.vel_y = 0

    def update(self):
        if self.move_type == "horizontal":
            self.vel_x = self.speed * self.direction
            self.x += self.vel_x

            if self.x >= self.start_x + self.distance or self.x <= self.start_x:
                self.direction *= -1

        elif self.move_type == "vertical":
            self.vel_y = self.speed * self.direction
            self.y += self.vel_y

            if self.y >= self.start_y + self.distance or self.y <= self.start_y:
                self.direction *= -1

        self.rect.x = self.x
        self.rect.y = self.y

    def draw(self, screen, camera_x):
        # Moving platform with cyber effects
        pygame.draw.rect(screen, CYBER_PURPLE, (self.x - camera_x, self.y, self.width, self.height))
        pygame.draw.rect(screen, CYBER_PINK, (self.x - camera_x, self.y, self.width, self.height), 3)

        # Add energy lines
        for i in range(0, self.width, 10):
            pygame.draw.line(screen, CYBER_NEON_BLUE,
                             (self.x - camera_x + i, self.y + 2),
                             (self.x - camera_x + i, self.y + self.height - 2), 1)


# Spike Class for Second Platformer
class Spike2:
    def __init__(self, x, y, spike_type="up"):
        self.x = x
        self.y = y
        self.width = 30
        self.height = 20
        self.type = spike_type
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.glow = 0

    def update(self):
        self.glow += 0.1

    def draw(self, screen, camera_x):
        # Animated cyber spikes
        glow_intensity = int(50 + 25 * math.sin(self.glow))
        spike_color = (255, glow_intensity, glow_intensity)

        if self.type == "up":
            points = [
                (self.x - camera_x, self.y + self.height),
                (self.x - camera_x + self.width // 2, self.y),
                (self.x - camera_x + self.width, self.y + self.height)
            ]
        elif self.type == "down":
            points = [
                (self.x - camera_x, self.y),
                (self.x - camera_x + self.width // 2, self.y + self.height),
                (self.x - camera_x + self.width, self.y)
            ]

        pygame.draw.polygon(screen, spike_color, points)
        pygame.draw.polygon(screen, CYBER_RED, points, 2)


class Computer:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 60
        self.height = 50
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.glow = 0

    def update(self):
        self.glow += 0.1

    def draw(self, screen, camera_x):
        # Computer base
        pygame.draw.rect(screen, DARK_GRAY, (self.x - camera_x, self.y + 30, self.width, 20))
        # Monitor
        glow_intensity = int(50 + 25 * math.sin(self.glow))
        monitor_color = (glow_intensity, glow_intensity, 255)
        pygame.draw.rect(screen, monitor_color, (self.x - camera_x + 5, self.y, 50, 35))
        pygame.draw.rect(screen, WHITE, (self.x - camera_x + 5, self.y, 50, 35), 3)
        # Screen
        pygame.draw.rect(screen, BLACK, (self.x - camera_x + 10, self.y + 5, 40, 25))


class PlatformerGame:
    def __init__(self, screen, clock, font):
        self.screen = screen
        self.clock = clock
        self.font = font
        self.small_font = pygame.font.Font(None, 24)
        self.big_font = pygame.font.Font(None, 72)

        # Game state
        self.camera_x = 0
        self.level_width = 3000
        self.game_over = False
        self.victory = False
        self.show_computer_message = False
        self.computer_message_timer = 0
        self.transition_to_next = False
        self.maze_message_timer = 0

        # Create level
        self.create_level()

    def create_level(self):
        # Create player
        self.player = Player(350, 500)

        # Create platforms
        self.platforms = []
        # Ground platforms
        for i in range(0, self.level_width, TILE_SIZE):
            self.platforms.append(pygame.Rect(i, WINDOW_HEIGHT - TILE_SIZE, TILE_SIZE, TILE_SIZE))

        # Floating platforms
        platform_data = [
            (300, 550, 200), (600, 475, 150), (900, 400, 100),
            (1200, 525, 200), (1500, 450, 150), (1800, 375, 100),
            (2100, 500, 200), (2400, 425, 150), (2700, 350, 100)
        ]

        for x, y, width in platform_data:
            for i in range(0, width, TILE_SIZE):
                self.platforms.append(pygame.Rect(x + i, y, TILE_SIZE, TILE_SIZE))

        # Create spikes
        self.spikes = []
        for i in range(0, self.level_width, 30):
            self.spikes.append(pygame.Rect(i, WINDOW_HEIGHT - TILE_SIZE - 20, 30, 20))

        # Create enemies
        self.enemies = []
        enemy_data = [(400, 560), (700, 460), (1000, 360), (1300, 510), (1600, 410), (2200, 460)]
        for x, y in enemy_data:
            self.enemies.append(Enemy(x, y))

        # Create computer at the end
        self.computer = Computer(self.level_width - 150, WINDOW_HEIGHT - TILE_SIZE - 50)

    def update_camera(self):
        # Follow player with some offset
        target_x = self.player.x - WINDOW_WIDTH // 3
        self.camera_x = max(0, min(target_x, self.level_width - WINDOW_WIDTH))

    def check_computer_interaction(self):
        if self.player.rect.colliderect(self.computer.rect):
            # Immediately transition to next phase
            self.transition_to_next = True

    def draw_background(self):
        # Gradient background
        for y in range(WINDOW_HEIGHT):
            color_ratio = y / WINDOW_HEIGHT
            r = int(10 + (30 - 10) * color_ratio)
            g = int(10 + (40 - 10) * color_ratio)
            b = int(40 + (80 - 40) * color_ratio)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (WINDOW_WIDTH, y))

    def draw_level(self):
        # Draw platforms
        for platform in self.platforms:
            pygame.draw.rect(self.screen, GRAY,
                             (platform.x - self.camera_x, platform.y, platform.width, platform.height))
            pygame.draw.rect(self.screen, WHITE,
                             (platform.x - self.camera_x, platform.y, platform.width, platform.height), 2)

        # Draw spikes
        for spike in self.spikes:
            points = [
                (spike.x - self.camera_x, spike.y + spike.height),
                (spike.x - self.camera_x + spike.width // 2, spike.y),
                (spike.x - self.camera_x + spike.width, spike.y + spike.height)
            ]
            pygame.draw.polygon(self.screen, RED, points)
            pygame.draw.polygon(self.screen, WHITE, points, 2)

        # Draw enemies
        for enemy in self.enemies:
            enemy.update(self.platforms)
            enemy.draw(self.screen, self.camera_x)

        # Draw computer
        self.computer.update()
        self.computer.draw(self.screen, self.camera_x)

        # Draw player
        self.player.draw(self.screen, self.camera_x)

    def draw_ui(self):
        # Instructions
        instructions = self.small_font.render("Arrow Keys/WASD to move, reach the computer!", True, WHITE)
        self.screen.blit(instructions, (10, WINDOW_HEIGHT - 30))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                # Allow reset if game over and R is pressed
                if event.key == pygame.K_r and self.game_over:
                    self.create_level()
                    self.game_over = False

        return True


# Second Platformer Game Class
class PlatformerGame2:
    def __init__(self, screen, clock, font):
        self.screen = screen
        self.clock = clock
        self.font = font
        self.small_font = pygame.font.Font(None, 24)
        self.big_font = pygame.font.Font(None, 72)

        # Game state
        self.camera_x = 0
        self.level_width = 4000  # Longer level
        self.game_over = False
        self.victory = False
        self.transition_to_next = False

        # Create level
        self.create_level()

    def create_level(self):
        # Create player
        self.player = Player2(100, 500)

        # Create static platforms
        self.platforms = []
        # Ground platforms (with gaps)
        ground_segments = [
            (0, 400), (500, 300), (800, 400), (1200, 350),
            (1600, 400), (2000, 300), (2400, 400), (2800, 350),
            (3200, 400), (3600, 300)
        ]

        for start_x, width in ground_segments:
            for i in range(0, width, TILE_SIZE_2):
                self.platforms.append(pygame.Rect(start_x + i, WINDOW_HEIGHT - TILE_SIZE_2, TILE_SIZE_2, TILE_SIZE_2))

        # Floating platforms (more complex layout)
        platform_data = [
            (200, 600, 140), (450, 525, 100), (650, 450, 120),
            (850, 375, 100), (1050, 475, 140), (1300, 400, 100),
            (1550, 525, 120), (1750, 450, 100), (1950, 375, 140),
            (2200, 500, 120), (2450, 425, 100), (2650, 350, 140),
            (2900, 475, 120), (3150, 400, 100), (3400, 525, 140),
            (3650, 450, 100)
        ]

        for x, y, width in platform_data:
            for i in range(0, width, TILE_SIZE_2):
                self.platforms.append(pygame.Rect(x + i, y, TILE_SIZE_2, TILE_SIZE_2))

        # Create moving platforms
        self.moving_platforms = []
        moving_platform_data = [
            (600, 300, 100, TILE_SIZE_2, "vertical", 150, 2),
            (1100, 250, 80, TILE_SIZE_2, "horizontal", 200, 1.5),
            (1800, 200, 100, TILE_SIZE_2, "vertical", 180, 2.5),
            (2300, 275, 120, TILE_SIZE_2, "horizontal", 250, 1.8),
            (2900, 200, 100, TILE_SIZE_2, "vertical", 200, 2),
            (3300, 300, 90, TILE_SIZE_2, "horizontal", 180, 2.2)
        ]

        for x, y, width, height, move_type, distance, speed in moving_platform_data:
            self.moving_platforms.append(MovingPlatform(x, y, width, height, move_type, distance, speed))

        # Create spikes (more strategic placement)
        self.spikes = []
        spike_data = [
            (400, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            (750, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            (1150, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            (1500, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            (1900, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            (2350, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            (2750, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            (3100, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            (3500, WINDOW_HEIGHT - TILE_SIZE_2 - 20, "up"),
            # Ceiling spikes in some areas
            (800, 200, "down"), (1200, 150, "down"), (2000, 180, "down"),
            (2600, 160, "down"), (3200, 170, "down")
        ]

        for x, y, spike_type in spike_data:
            self.spikes.append(Spike2(x, y, spike_type))

        # Create enemies (mix of patrol and jumper types)
        self.enemies = []
        enemy_data = [
            (500, 550, "patrol"), (750, 410, "jumper"), (1000, 440, "patrol"),
            (1400, 360, "jumper"), (1700, 410, "patrol"), (2100, 340, "jumper"),
            (2500, 390, "patrol"), (2800, 440, "jumper"), (3200, 360, "patrol"),
            (3500, 410, "jumper")
        ]

        for x, y, enemy_type in enemy_data:
            self.enemies.append(Enemy2(x, y, enemy_type))

        # Create computer at the end
        self.computer = Computer(self.level_width - 150, WINDOW_HEIGHT - TILE_SIZE_2 - 50)

    def update_camera(self):
        # Follow player with some offset
        target_x = self.player.x - WINDOW_WIDTH // 3
        self.camera_x = max(0, min(target_x, self.level_width - WINDOW_WIDTH))

    def check_computer_interaction(self):
        if self.player.rect.colliderect(self.computer.rect):
            self.transition_to_next = True

    def draw_background(self):
        # Cyber-themed gradient background
        for y in range(WINDOW_HEIGHT):
            color_ratio = y / WINDOW_HEIGHT
            r = int(5 + (25 - 5) * color_ratio)
            g = int(5 + (35 - 5) * color_ratio)
            b = int(50 + (100 - 50) * color_ratio)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (WINDOW_WIDTH, y))

        # Add cyber grid overlay
        grid_alpha = 30
        grid_surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        grid_surface.set_alpha(grid_alpha)

        for x in range(0, WINDOW_WIDTH, 50):
            pygame.draw.line(grid_surface, CYBER_NEON_BLUE, (x, 0), (x, WINDOW_HEIGHT), 1)
        for y in range(0, WINDOW_HEIGHT, 50):
            pygame.draw.line(grid_surface, CYBER_NEON_BLUE, (0, y), (WINDOW_WIDTH, y), 1)

        self.screen.blit(grid_surface, (0, 0))

    def draw_level(self):
        # Draw static platforms with cyber theme
        for platform in self.platforms:
            # Main platform
            pygame.draw.rect(self.screen, CYBER_WALL,
                             (platform.x - self.camera_x, platform.y, platform.width, platform.height))
            pygame.draw.rect(self.screen, CYBER_NEON_BLUE,
                             (platform.x - self.camera_x, platform.y, platform.width, platform.height), 2)

            # Add energy lines
            center_y = platform.y + platform.height // 2
            pygame.draw.line(self.screen, CYBER_GREEN,
                             (platform.x - self.camera_x + 2, center_y),
                             (platform.x - self.camera_x + platform.width - 2, center_y), 1)

        # Draw moving platforms
        for platform in self.moving_platforms:
            platform.update()
            platform.draw(self.screen, self.camera_x)

        # Draw spikes
        for spike in self.spikes:
            spike.update()
            spike.draw(self.screen, self.camera_x)

        # Draw enemies
        for enemy in self.enemies:
            enemy.update(self.platforms, self.moving_platforms)
            enemy.draw(self.screen, self.camera_x)

        # Draw computer
        self.computer.update()
        self.computer.draw(self.screen, self.camera_x)

        # Draw player
        self.player.draw(self.screen, self.camera_x)

    def draw_ui(self):
        # Instructions with enhanced abilities
        instructions = [
            "WASD/Arrows: Move | UP/W: Jump (Double Jump) | SPACE: Dash",
            "Reach the core system terminal!"
        ]

        for i, instruction in enumerate(instructions):
            color = CYBER_NEON_GREEN if i == 0 else WHITE
            text = self.small_font.render(instruction, True, color)
            self.screen.blit(text, (10, WINDOW_HEIGHT - 50 + i * 20))

        # Show dash cooldown
        if self.player.dash_cooldown > 0:
            dash_text = self.small_font.render(f"Dash Cooldown: {self.player.dash_cooldown // 6 + 1}", True,
                                               CYBER_YELLOW)
            self.screen.blit(dash_text, (10, 10))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and self.game_over:
                    self.create_level()
                    self.game_over = False

        return True