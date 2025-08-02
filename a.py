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


class CyberPlatformerV2:
    def __init__(self, screen, clock, font):
        self.screen = screen
        self.clock = clock
        self.font = font
        self.small_font = pygame.font.Font(None, 24)
        self.big_font = pygame.font.Font(None, 72)

        # Game state
        self.camera_x = 0
        self.camera_y = 0
        self.level_width = 4000
        self.level_height = 1200
        self.game_over = False
        self.victory = False
        self.transition_to_next = False

        # Cyber theme effects
        self.glitch_timer = 0
        self.data_packets = []
        self.security_nodes = []
        self.neural_connections = []

        # Create the new level
        self.create_neural_level()

    def create_neural_level(self):
        # Create player with enhanced cyber abilities
        self.player = CyberPlayer(200, 800)

        # Create multi-layered neural network platforms
        self.platforms = []
        self.data_streams = []
        self.security_barriers = []
        self.neural_nodes = []

        # Ground level - corrupted data floor
        for i in range(0, self.level_width, TILE_SIZE):
            self.platforms.append(pygame.Rect(i, self.level_height - TILE_SIZE, TILE_SIZE, TILE_SIZE))

        # Neural network layers - ascending pattern
        network_layers = [
            # Layer 1 - Input layer
            {"y": 950, "nodes": [(300, 150), (600, 200), (900, 150), (1200, 200)]},
            # Layer 2 - Hidden layer 1
            {"y": 750, "nodes": [(450, 300), (750, 250), (1050, 300), (1350, 250)]},
            # Layer 3 - Hidden layer 2
            {"y": 550, "nodes": [(600, 400), (900, 350), (1200, 400), (1500, 350)]},
            # Layer 4 - Output layer
            {"y": 350, "nodes": [(800, 500), (1100, 450), (1400, 500)]},
            # Final core access
            {"y": 150, "nodes": [(1000, 600)]}
        ]

        # Build neural network platforms
        for layer in network_layers:
            for x, width in layer["nodes"]:
                # Create platform cluster
                for i in range(0, width, TILE_SIZE):
                    self.platforms.append(pygame.Rect(x + i, layer["y"], TILE_SIZE, TILE_SIZE))

                # Add neural node at center
                node_x = x + width // 2
                self.neural_nodes.append(NeuralNode(node_x, layer["y"] - 30))

        # Vertical connection shafts
        shaft_positions = [500, 1000, 1500, 2000, 2500, 3000, 3500]
        for x in shaft_positions:
            for y in range(200, self.level_height - 100, 80):
                if random.random() < 0.7:  # Some gaps for challenge
                    self.platforms.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))

        # Create cyber hazards
        self.data_viruses = []
        self.laser_barriers = []
        self.moving_platforms = []

        # Data viruses - more aggressive than basic enemies
        virus_spawns = [(800, 930), (1300, 730), (1700, 530), (2200, 330), (2800, 730)]
        for x, y in virus_spawns:
            self.data_viruses.append(DataVirus(x, y, patrol_distance=200))

        # Laser barriers - timed cyber obstacles
        laser_positions = [(1000, 600, 800), (1800, 400, 600), (2500, 500, 700)]
        for x, y_start, y_end in laser_positions:
            self.laser_barriers.append(LaserBarrier(x, y_start, y_end))

        # Moving platforms - data transfer nodes
        moving_platform_configs = [
            (400, 650, 600, 650, 2.0),  # x1, y1, x2, y2, speed
            (1100, 450, 1100, 650, 1.5),
            (1600, 250, 1900, 250, 1.0),
            (2200, 150, 2200, 400, 1.8)
        ]
        for x1, y1, x2, y2, speed in moving_platform_configs:
            self.moving_platforms.append(MovingPlatform(x1, y1, x2, y2, speed))

        # Create the neural core terminal at the end
        self.neural_core = NeuralCore(self.level_width - 200, 100)

        # Data packets for visual effect
        for _ in range(50):
            self.data_packets.append(DataPacket())

    def update_camera(self):
        # Advanced camera following with vertical tracking
        target_x = self.player.x - WINDOW_WIDTH // 3
        target_y = self.player.y - WINDOW_HEIGHT // 2

        # Smooth camera movement
        self.camera_x += (target_x - self.camera_x) * 0.1
        self.camera_y += (target_y - self.camera_y) * 0.1

        # Keep camera in bounds
        self.camera_x = max(0, min(self.camera_x, self.level_width - WINDOW_WIDTH))
        self.camera_y = max(0, min(self.camera_y, self.level_height - WINDOW_HEIGHT))

    def check_neural_core_interaction(self):
        if self.player.rect.colliderect(self.neural_core.rect):
            self.transition_to_next = True

    def draw_cyber_background(self):
        # Animated neural network background
        # Gradient with data stream effect
        for y in range(WINDOW_HEIGHT):
            color_ratio = y / WINDOW_HEIGHT
            r = int(5 + (15 - 5) * color_ratio)
            g = int(5 + (25 - 5) * color_ratio)
            b = int(30 + (60 - 30) * color_ratio)

            # Add glitch effect
            if self.glitch_timer > 0:
                r += random.randint(-20, 20)
                g += random.randint(-10, 10)
                b += random.randint(-10, 10)
                r = max(0, min(255, r))
                g = max(0, min(255, g))
                b = max(0, min(255, b))

            pygame.draw.line(self.screen, (r, g, b), (0, y), (WINDOW_WIDTH, y))

        # Draw data packets
        for packet in self.data_packets:
            packet.update()
            packet.draw(self.screen, self.camera_x, self.camera_y)

        # Draw neural connections
        self.draw_neural_connections()

        # Update glitch timer
        if self.glitch_timer > 0:
            self.glitch_timer -= 1
        elif random.random() < 0.002:  # Occasional glitch
            self.glitch_timer = random.randint(5, 15)

    def draw_neural_connections(self):
        # Draw connections between neural nodes
        for i, node1 in enumerate(self.neural_nodes):
            for j, node2 in enumerate(self.neural_nodes[i + 1:], i + 1):
                if abs(node1.x - node2.x) < 400 and abs(node1.y - node2.y) < 250:
                    # Animated connection line
                    alpha = int(50 + 30 * math.sin(pygame.time.get_ticks() * 0.01 + i + j))
                    color = (0, alpha, 255)

                    start_x = node1.x - self.camera_x
                    start_y = node1.y - self.camera_y
                    end_x = node2.x - self.camera_x
                    end_y = node2.y - self.camera_y

                    if (-50 < start_x < WINDOW_WIDTH + 50 and -50 < start_y < WINDOW_HEIGHT + 50 and
                            -50 < end_x < WINDOW_WIDTH + 50 and -50 < end_y < WINDOW_HEIGHT + 50):
                        pygame.draw.line(self.screen, color, (start_x, start_y), (end_x, end_y), 2)

    def draw_level(self):
        # Draw platforms with cyber styling
        for platform in self.platforms:
            screen_x = platform.x - self.camera_x
            screen_y = platform.y - self.camera_y

            if -TILE_SIZE < screen_x < WINDOW_WIDTH + TILE_SIZE and -TILE_SIZE < screen_y < WINDOW_HEIGHT + TILE_SIZE:
                # Cyber platform with glow
                pygame.draw.rect(self.screen, CYBER_WALL, (screen_x, screen_y, platform.width, platform.height))
                pygame.draw.rect(self.screen, CYBER_NEON_BLUE, (screen_x, screen_y, platform.width, platform.height), 2)

                # Add data flow lines
                for i in range(0, platform.width, 8):
                    line_alpha = int(100 + 50 * math.sin(pygame.time.get_ticks() * 0.005 + i))
                    line_color = (0, line_alpha, 255)
                    pygame.draw.line(self.screen, line_color,
                                     (screen_x + i, screen_y),
                                     (screen_x + i, screen_y + platform.height), 1)

        # Draw moving platforms
        for platform in self.moving_platforms:
            platform.update()
            platform.draw(self.screen, self.camera_x, self.camera_y)

        # Draw laser barriers
        for barrier in self.laser_barriers:
            barrier.update()
            barrier.draw(self.screen, self.camera_x, self.camera_y)

        # Draw neural nodes
        for node in self.neural_nodes:
            node.update()
            node.draw(self.screen, self.camera_x, self.camera_y)

        # Draw data viruses
        for virus in self.data_viruses:
            virus.update(self.platforms + [p.rect for p in self.moving_platforms])
            virus.draw(self.screen, self.camera_x, self.camera_y)

        # Draw neural core
        self.neural_core.update()
        self.neural_core.draw(self.screen, self.camera_x, self.camera_y)

        # Draw player
        self.player.draw(self.screen, self.camera_x, self.camera_y)

    def draw_ui(self):
        # Cyber-themed UI
        ui_surface = pygame.Surface((WINDOW_WIDTH, 60))
        ui_surface.set_alpha(150)
        ui_surface.fill(CYBER_BLACK)
        self.screen.blit(ui_surface, (0, 0))

        # Neural pathway indicator
        progress = min(1.0, self.player.x / (self.level_width - 300))
        bar_width = 300
        bar_height = 8
        bar_x = 20
        bar_y = 40

        pygame.draw.rect(self.screen, CYBER_DARK_RED, (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(self.screen, CYBER_NEON_GREEN, (bar_x, bar_y, bar_width * progress, bar_height))
        pygame.draw.rect(self.screen, CYBER_NEON_BLUE, (bar_x, bar_y, bar_width, bar_height), 2)

        # Status text
        status_text = "NEURAL PATHWAY BREACH IN PROGRESS"
        if progress > 0.8:
            status_text = "APPROACHING NEURAL CORE"
        elif progress > 0.5:
            status_text = "PENETRATING DEEP NETWORKS"
        elif progress > 0.2:
            status_text = "BYPASSING SECURITY LAYERS"

        text_surface = self.small_font.render(status_text, True, CYBER_NEON_GREEN)
        self.screen.blit(text_surface, (20, 15))

        # Instructions
        instructions = self.small_font.render("WASD/Arrows to move, reach the Neural Core!", True, CYBER_NEON_BLUE)
        self.screen.blit(instructions, (10, WINDOW_HEIGHT - 30))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and self.game_over:
                    self.create_neural_level()
                    self.game_over = False
        return True


class CyberPlayer:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vel_y = 0
        self.width = 25
        self.height = 25
        self.on_ground = False
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.dash_cooldown = 0
        self.dash_timer = 0
        self.glow_timer = 0

    def update(self, platforms, hazards, moving_platforms):
        # Handle input with cyber enhancements
        keys = pygame.key.get_pressed()
        dx = 0
        base_speed = PLAYER_SPEED

        # Dash ability
        if self.dash_timer > 0:
            base_speed *= 2.5
            self.dash_timer -= 1

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -base_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = base_speed

        # Enhanced jumping
        if (keys[pygame.K_UP] or keys[pygame.K_w]) and self.on_ground:
            self.vel_y = JUMP_STRENGTH * 1.1  # Slightly higher jump
            self.on_ground = False

        # Dash ability (Space key)
        if keys[pygame.K_SPACE] and self.dash_cooldown <= 0:
            if dx != 0:  # Only dash if moving
                self.dash_timer = 15
                self.dash_cooldown = 120  # 2 second cooldown at 60fps
                self.glow_timer = 30

        # Update cooldowns
        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1

        # Apply gravity
        self.vel_y += GRAVITY

        # Move horizontally
        self.x += dx
        self.rect.x = self.x

        # Check horizontal collisions with static platforms
        all_platforms = platforms + [p.rect for p in moving_platforms]
        for platform in all_platforms:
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
        for platform in all_platforms:
            if self.rect.colliderect(platform):
                if self.vel_y > 0:  # Falling
                    self.rect.bottom = platform.top
                    self.on_ground = True
                    self.vel_y = 0
                elif self.vel_y < 0:  # Jumping
                    self.rect.top = platform.bottom
                    self.vel_y = 0
                self.y = self.rect.y

        # Check hazard collisions
        for hazard in hazards:
            if hasattr(hazard, 'rect') and self.rect.colliderect(hazard.rect):
                if hasattr(hazard, 'is_deadly') and hazard.is_deadly():
                    return "dead"
            elif hasattr(hazard, 'check_collision') and hazard.check_collision(self.rect):
                return "dead"

        return "alive"

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y

        # Enhanced cyber appearance
        glow_size = self.width + 6
        if self.dash_timer > 0 or self.glow_timer > 0:
            glow_size += 4

        # Glow effect
        glow_rect = pygame.Rect(screen_x - (glow_size - self.width) // 2,
                                screen_y - (glow_size - self.height) // 2,
                                glow_size, glow_size)
        pygame.draw.rect(screen, CYBER_NEON_BLUE, glow_rect, 2)

        # Main body
        main_color = CYBER_PINK if self.dash_timer > 0 else CYBER_BLUE
        pygame.draw.rect(screen, main_color, (screen_x, screen_y, self.width, self.height))
        pygame.draw.rect(screen, CYBER_NEON_BLUE, (screen_x, screen_y, self.width, self.height), 2)

        # Core indicator
        core_size = 6
        core_x = screen_x + self.width // 2 - core_size // 2
        core_y = screen_y + self.height // 2 - core_size // 2
        pygame.draw.rect(screen, CYBER_YELLOW, (core_x, core_y, core_size, core_size))

        # Dash indicator
        if self.dash_cooldown > 0:
            cooldown_bar_width = self.width
            cooldown_progress = 1.0 - (self.dash_cooldown / 120.0)
            bar_width = int(cooldown_bar_width * cooldown_progress)
            pygame.draw.rect(screen, CYBER_GREEN, (screen_x, screen_y - 8, bar_width, 3))

        if self.glow_timer > 0:
            self.glow_timer -= 1


class DataVirus:
    def __init__(self, x, y, patrol_distance=150):
        self.start_x = x
        self.x = x
        self.y = y
        self.width = 20
        self.height = 20
        self.speed = 1.5
        self.direction = 1
        self.patrol_distance = patrol_distance
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.corruption_timer = 0
        self.attack_range = 100

    def update(self, platforms):
        # Enhanced AI movement
        self.x += self.speed * self.direction
        self.corruption_timer += 0.1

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

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y

        # Corrupted data appearance
        corruption_intensity = int(50 + 100 * math.sin(self.corruption_timer))
        virus_color = (255, corruption_intensity, corruption_intensity)

        # Spiky virus shape
        center_x = screen_x + self.width // 2
        center_y = screen_y + self.height // 2

        # Main body
        pygame.draw.circle(screen, virus_color, (center_x, center_y), self.width // 2)

        # Spikes
        num_spikes = 6
        for i in range(num_spikes):
            angle = (i / num_spikes) * 2 * math.pi + self.corruption_timer
            spike_length = self.width // 2 + 8
            end_x = center_x + math.cos(angle) * spike_length
            end_y = center_y + math.sin(angle) * spike_length
            pygame.draw.line(screen, virus_color, (center_x, center_y), (end_x, end_y), 3)

        # Core
        pygame.draw.circle(screen, CYBER_RED, (center_x, center_y), 4)

    def is_deadly(self):
        return True


class LaserBarrier:
    def __init__(self, x, y_start, y_end):
        self.x = x
        self.y_start = y_start
        self.y_end = y_end
        self.active_timer = 0
        self.cycle_length = 180  # 3 seconds at 60fps
        self.active_duration = 120  # 2 seconds on, 1 second off
        self.width = 8

    def update(self):
        self.active_timer = (self.active_timer + 1) % self.cycle_length

    def is_active(self):
        return self.active_timer < self.active_duration

    def check_collision(self, player_rect):
        if self.is_active():
            laser_rect = pygame.Rect(self.x, self.y_start, self.width, self.y_end - self.y_start)
            return player_rect.colliderect(laser_rect)
        return False

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x

        if self.is_active():
            # Active laser
            for y in range(int(self.y_start - camera_y), int(self.y_end - camera_y), 4):
                alpha = random.randint(150, 255)
                color = (255, alpha // 2, alpha // 2)
                pygame.draw.rect(screen, color, (screen_x, y, self.width, 3))
        else:
            # Warning indicators
            warning_alpha = int(100 + 100 * math.sin(pygame.time.get_ticks() * 0.02))
            warning_color = (warning_alpha, warning_alpha, 0)
            pygame.draw.rect(screen, warning_color, (screen_x, self.y_start - camera_y, self.width, 20))
            pygame.draw.rect(screen, warning_color, (screen_x, self.y_end - camera_y - 20, self.width, 20))


class MovingPlatform:
    def __init__(self, x1, y1, x2, y2, speed):
        self.x1, self.y1 = x1, y1
        self.x2, self.y2 = x2, y2
        self.current_x = x1
        self.current_y = y1
        self.speed = speed
        self.progress = 0
        self.direction = 1
        self.width = TILE_SIZE * 3
        self.height = TILE_SIZE
        self.rect = pygame.Rect(self.current_x, self.current_y, self.width, self.height)

    def update(self):
        self.progress += self.speed * self.direction * 0.01

        if self.progress >= 1.0:
            self.progress = 1.0
            self.direction = -1
        elif self.progress <= 0.0:
            self.progress = 0.0
            self.direction = 1

        # Interpolate position
        self.current_x = self.x1 + (self.x2 - self.x1) * self.progress
        self.current_y = self.y1 + (self.y2 - self.y1) * self.progress
        self.rect.x = self.current_x
        self.rect.y = self.current_y

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.current_x - camera_x
        screen_y = self.current_y - camera_y

        # Data transfer platform
        pygame.draw.rect(screen, CYBER_PURPLE, (screen_x, screen_y, self.width, self.height))
        pygame.draw.rect(screen, CYBER_PINK, (screen_x, screen_y, self.width, self.height), 3)

        # Moving data packets on platform
        for i in range(0, self.width, 12):
            packet_alpha = int(100 + 100 * math.sin(pygame.time.get_ticks() * 0.01 + i))
            packet_color = (0, packet_alpha, 255)
            pygame.draw.rect(screen, packet_color, (screen_x + i, screen_y + 2, 8, self.height - 4))


class NeuralNode:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.pulse_timer = random.random() * math.pi * 2
        self.size = 25

    def update(self):
        self.pulse_timer += 0.05

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y

        pulse_size = self.size + int(8 * math.sin(self.pulse_timer))
        pulse_alpha = int(100 + 100 * math.sin(self.pulse_timer))

        # Outer glow
        pygame.draw.circle(screen, (0, pulse_alpha // 2, 255), (screen_x, screen_y), pulse_size)
        # Inner core
        pygame.draw.circle(screen, CYBER_NEON_BLUE, (screen_x, screen_y), self.size // 2)
        pygame.draw.circle(screen, CYBER_YELLOW, (screen_x, screen_y), self.size // 4)


class NeuralCore:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 80
        self.height = 120
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.energy_timer = 0
        self.core_layers = 5

    def update(self):
        self.energy_timer += 0.08

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y

        # Multi-layered core
        for layer in range(self.core_layers):
            layer_size = (self.core_layers - layer) * 15
            layer_alpha = int(50 + 150 * math.sin(self.energy_timer + layer * 0.5))
            layer_color = (layer_alpha, 0, 255 - layer * 30)

            core_x = screen_x + self.width // 2
            core_y = screen_y + self.height // 2

            pygame.draw.circle(screen, layer_color, (core_x, core_y), layer_size)

        # Central processor
        pygame.draw.rect(screen, CYBER_YELLOW, (screen_x + 20, screen_y + 30, 40, 60))
        pygame.draw.rect(screen, CYBER_NEON_GREEN, (screen_x + 20, screen_y + 30, 40, 60), 3)

        # Energy streams
        for i in range(4):
            stream_x = screen_x + self.width // 2 + math.cos(self.energy_timer + i * math.pi / 2) * 50
            stream_y = screen_y + self.height // 2 + math.sin(self.energy_timer + i * math.pi / 2) * 50
            pygame.draw.line(screen, CYBER_NEON_GREEN,
                             (screen_x + self.width // 2, screen_y + self.height // 2),
                             (stream_x, stream_y), 4)


class DataPacket:
    def __init__(self):
        self.reset()
        self.y = random.randint(0, 1200)  # Start at random y instead of top

    def reset(self):
        self.x = random.randint(-100, 4100)
        self.y = -20
        self.speed = random.uniform(0.5, 2.0)
        self.size = random.randint(3, 8)
        self.color_phase = random.random() * math.pi * 2

    def update(self):
        self.y += self.speed
        self.color_phase += 0.1
        if self.y > 1220:
            self.reset()

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y

        if -20 < screen_x < WINDOW_WIDTH + 20 and -20 < screen_y < WINDOW_HEIGHT + 20:
            alpha = int(100 + 100 * math.sin(self.color_phase))
            color = (0, alpha, 255)
            pygame.draw.circle(screen, color, (int(screen_x), int(screen_y)), self.size)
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


# Shooter Classes
class Virus:
    def __init__(self, virus_type: VirusType):
        self.type = virus_type
        self.x = random.randint(100, SCREEN_WIDTH - 100)
        self.y = random.randint(-200, -50)
        self.speed = self._get_speed()
        self.health = self._get_health()
        self.max_health = self.health
        self.size = self._get_size()
        self.color = self._get_color()
        self.angle = 0
        self.dx = random.uniform(-1, 1)
        self.dy = self.speed

    def _get_speed(self) -> float:
        speeds = {
            VirusType.TROJAN: 1.0,
            VirusType.WORM: 2.0,
            VirusType.MALWARE: 0.75,
            VirusType.RANSOMWARE: 0.5,
            VirusType.SPYWARE: 1.5
        }
        return speeds[self.type]

    def _get_health(self) -> int:
        healths = {
            VirusType.TROJAN: 3,
            VirusType.WORM: 1,
            VirusType.MALWARE: 2,
            VirusType.RANSOMWARE: 5,
            VirusType.SPYWARE: 2
        }
        return healths[self.type]

    def _get_size(self) -> int:
        sizes = {
            VirusType.TROJAN: 25,
            VirusType.WORM: 15,
            VirusType.MALWARE: 20,
            VirusType.RANSOMWARE: 35,
            VirusType.SPYWARE: 18
        }
        return sizes[self.type]

    def _get_color(self) -> Tuple[int, int, int]:
        colors = {
            VirusType.TROJAN: RED,
            VirusType.WORM: ORANGE,
            VirusType.MALWARE: PURPLE,
            VirusType.RANSOMWARE: (150, 0, 0),
            VirusType.SPYWARE: YELLOW
        }
        return colors[self.type]

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.angle += 0.1

        # Bounce off side walls
        if self.x <= self.size or self.x >= SCREEN_WIDTH - self.size:
            self.dx *= -1

    def draw(self, screen):
        # Draw virus with spikes
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.size)

        # Draw spikes
        num_spikes = 8
        for i in range(num_spikes):
            angle = self.angle + (i / num_spikes) * 2 * math.pi
            spike_length = self.size + 10
            end_x = self.x + math.cos(angle) * spike_length
            end_y = self.y + math.sin(angle) * spike_length
            pygame.draw.line(screen, self.color, (int(self.x), int(self.y)),
                             (int(end_x), int(end_y)), 3)

        # Draw health bar if damaged
        if self.health < self.max_health:
            bar_width = self.size * 2
            bar_height = 5
            bar_x = self.x - bar_width // 2
            bar_y = self.y - self.size - 15

            # Background
            pygame.draw.rect(screen, RED, (bar_x, bar_y, bar_width, bar_height))
            # Health
            health_ratio = self.health / self.max_health
            pygame.draw.rect(screen, GREEN, (bar_x, bar_y, bar_width * health_ratio, bar_height))


class Bullet:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.speed = 8
        self.dx = 0
        self.dy = -self.speed  # Always shoot straight up
        self.size = 3

    def update(self):
        self.x += self.dx
        self.y += self.dy

    def draw(self, screen):
        pygame.draw.circle(screen, BRIGHT_GREEN, (int(self.x), int(self.y)), self.size)
        # Trail effect
        pygame.draw.circle(screen, GREEN, (int(self.x - self.dx), int(self.y - self.dy)), 2)


class TunnelLine:
    def __init__(self):
        self.reset()

    def reset(self):
        self.start_angle = random.uniform(0, 2 * math.pi)
        self.end_angle = self.start_angle + random.uniform(0.1, 0.3)
        self.radius = random.randint(50, 400)
        self.z = random.uniform(0.1, 1.0)
        self.speed = random.uniform(0.01, 0.05)

    def update(self):
        self.z += self.speed
        if self.z >= 1.0:
            self.reset()

    def draw(self, screen):
        if self.z >= 1.0:
            return

        center_x = SCREEN_WIDTH // 2
        center_y = SCREEN_HEIGHT // 2

        # Calculate perspective
        scale = 1.0 / (1.0 - self.z + 0.1)
        alpha = int(255 * (1.0 - self.z))

        if alpha > 0:
            # Draw arc
            start_x = center_x + math.cos(self.start_angle) * self.radius * scale
            start_y = center_y + math.sin(self.start_angle) * self.radius * scale
            end_x = center_x + math.cos(self.end_angle) * self.radius * scale
            end_y = center_y + math.sin(self.end_angle) * self.radius * scale

            color = (0, min(255, int(255 * (1.0 - self.z))), 0)
            pygame.draw.line(screen, color, (int(start_x), int(start_y)),
                             (int(end_x), int(end_y)), max(1, int(3 * scale)))


# Advanced Maze Bullet Class (from second code)
class MazeBullet:
    def __init__(self, start_x, start_y, target_x, target_y):
        self.x = start_x
        self.y = start_y
        self.start_x = start_x
        self.start_y = start_y

        # Calculate direction
        dx = target_x - start_x
        dy = target_y - start_y
        distance = math.sqrt(dx * dx + dy * dy)

        if distance > 0:
            self.vel_x = (dx / distance) * 8  # Bullet speed
            self.vel_y = (dy / distance) * 8
        else:
            self.vel_x = 0
            self.vel_y = 0

        self.active = True
        self.max_distance = 200

    def update(self):
        if not self.active:
            return

        self.x += self.vel_x
        self.y += self.vel_y

        # Check if bullet traveled too far
        distance = math.sqrt((self.x - self.start_x) ** 2 + (self.y - self.start_y) ** 2)
        if distance > self.max_distance:
            self.active = False

    def draw(self, screen):
        if self.active:
            pygame.draw.circle(screen, CYBER_YELLOW, (int(self.x), int(self.y)), 3)
            pygame.draw.circle(screen, CYBER_ORANGE, (int(self.x), int(self.y)), 2)


# Advanced Maze Game Classes (from second code)
class MazeGame:
    def __init__(self, screen, clock, font):
        self.screen = screen
        self.clock = clock
        self.font = font
        self.small_font = pygame.font.Font(None, 24)

        # Game state
        self.maze = [[CellType.WALL for _ in range(MAZE_COLS)] for _ in range(MAZE_ROWS)]
        self.player_x = 1.5 * GRID_SIZE  # Smooth position
        self.player_y = 1.5 * GRID_SIZE
        self.player_speed = 3
        self.quarantine_zones = []
        self.system_files = []
        self.corruption_timer = 0
        self.corruption_delay = 180  # frames before corruption starts
        self.visited_cells = set()
        self.files_collected = 0
        self.total_files = 0
        self.level = 1
        self.game_over = False
        self.victory = False
        self.completed = False

        # Gun mechanic
        self.bullets = []
        self.ammo = 10
        self.corrupted_cells_shots = {}  # Track shots per corrupted cell

        # Boost mechanics
        self.speed_boost_timer = 0
        self.base_speed = 3
        self.boosted_speed = 6
        self.crates = []

        self.generate_maze()

    def generate_maze(self):
        """Generate a maze using recursive backtracking"""
        # Reset maze
        self.maze = [[CellType.WALL for _ in range(MAZE_COLS)] for _ in range(MAZE_ROWS)]

        # Stack for maze generation
        stack = []
        current = (1, 1)
        self.maze[current[1]][current[0]] = CellType.PATH
        visited = {current}

        while True:
            neighbors = []
            x, y = current

            # Check all four directions
            for dx, dy in [(0, -2), (2, 0), (0, 2), (-2, 0)]:
                nx, ny = x + dx, y + dy
                if (0 < nx < MAZE_COLS - 1 and 0 < ny < MAZE_ROWS - 1 and
                        (nx, ny) not in visited):
                    neighbors.append((nx, ny))

            if neighbors:
                next_cell = random.choice(neighbors)
                nx, ny = next_cell

                # Carve path to next cell
                wall_x = x + (nx - x) // 2
                wall_y = y + (ny - y) // 2

                self.maze[ny][nx] = CellType.PATH
                self.maze[wall_y][wall_x] = CellType.PATH

                visited.add(next_cell)
                stack.append(current)
                current = next_cell
            elif stack:
                current = stack.pop()
            else:
                break

        # Place quarantine zones (safe zones)
        self.quarantine_zones = []
        for _ in range(4 + self.level):
            attempts = 0
            while attempts < 50:
                x = random.randrange(1, MAZE_COLS - 1, 2)
                y = random.randrange(1, MAZE_ROWS - 1, 2)
                if self.maze[y][x] == CellType.PATH and (x, y) != (1, 1):
                    self.maze[y][x] = CellType.QUARANTINE
                    self.quarantine_zones.append((x, y))
                    break
                attempts += 1

        # Place system files to collect
        self.system_files = []
        file_count = 6 + self.level * 2
        for _ in range(file_count):
            attempts = 0
            while attempts < 50:
                x = random.randrange(1, MAZE_COLS - 1, 2)
                y = random.randrange(1, MAZE_ROWS - 1, 2)
                if self.maze[y][x] == CellType.PATH and (x, y) != (1, 1):
                    self.maze[y][x] = CellType.SYSTEM_FILE
                    self.system_files.append((x, y))
                    break
                attempts += 1

        # Place boost crates
        self.crates = []
        # Speed boost crates
        for _ in range(2 + self.level):
            attempts = 0
            while attempts < 30:
                x = random.randrange(1, MAZE_COLS - 1, 2)
                y = random.randrange(1, MAZE_ROWS - 1, 2)
                if self.maze[y][x] == CellType.PATH and (x, y) != (1, 1):
                    self.maze[y][x] = CellType.SPEED_BOOST
                    self.crates.append((x, y, 'speed'))
                    break
                attempts += 1

        # Ammo crates
        for _ in range(3 + self.level):
            attempts = 0
            while attempts < 30:
                x = random.randrange(1, MAZE_COLS - 1, 2)
                y = random.randrange(1, MAZE_ROWS - 1, 2)
                if self.maze[y][x] == CellType.PATH and (x, y) != (1, 1):
                    self.maze[y][x] = CellType.AMMO_CRATE
                    self.crates.append((x, y, 'ammo'))
                    break
                attempts += 1

        self.total_files = len(self.system_files)

        # Reset player position and game state
        self.player_x = 1.5 * GRID_SIZE
        self.player_y = 1.5 * GRID_SIZE
        self.visited_cells = {(1, 1)}
        self.files_collected = 0
        self.corruption_timer = 0
        self.game_over = False
        self.victory = False
        self.completed = False
        self.bullets = []
        self.corrupted_cells_shots = {}
        self.speed_boost_timer = 0
        self.player_speed = self.base_speed

    def get_grid_pos(self, x, y):
        """Convert pixel position to grid coordinates"""
        return int(x // GRID_SIZE), int(y // GRID_SIZE)

    def can_move_to(self, x, y):
        """Check if position is valid for movement"""
        grid_x, grid_y = self.get_grid_pos(x, y)

        if (0 <= grid_x < MAZE_COLS and 0 <= grid_y < MAZE_ROWS):
            cell_type = self.maze[grid_y][grid_x]
            return cell_type != CellType.WALL and cell_type != CellType.CORRUPTED
        return False

    def move_player(self, dx, dy):
        """Move player smoothly"""
        if self.game_over or self.victory:
            return

        # Update speed boost
        if self.speed_boost_timer > 0:
            self.speed_boost_timer -= 1
            self.player_speed = self.boosted_speed
        else:
            self.player_speed = self.base_speed

        new_x = self.player_x + dx * self.player_speed
        new_y = self.player_y + dy * self.player_speed

        # Check bounds and collision for new position
        if self.can_move_to(new_x, new_y):
            self.player_x = new_x
            self.player_y = new_y

            # Keep player centered in the cell
            grid_x, grid_y = self.get_grid_pos(self.player_x, self.player_y)
            center_x = grid_x * GRID_SIZE + GRID_SIZE // 2
            center_y = grid_y * GRID_SIZE + GRID_SIZE // 2

            # Smoothly move towards center when close enough
            dx_to_center = center_x - self.player_x
            dy_to_center = center_y - self.player_y
            if abs(dx_to_center) < 3 and abs(dy_to_center) < 3:
                self.player_x += dx_to_center * 0.1
                self.player_y += dy_to_center * 0.1

            # Track visited cells
            self.visited_cells.add((grid_x, grid_y))

            # Check for system file collection
            if self.maze[grid_y][grid_x] == CellType.SYSTEM_FILE:
                self.files_collected += 1
                self.ammo += 10  # Get 10 bullets per file
                self.maze[grid_y][grid_x] = CellType.PATH
                if (grid_x, grid_y) in self.system_files:
                    self.system_files.remove((grid_x, grid_y))

            # Check for boost crate collection
            elif self.maze[grid_y][grid_x] == CellType.SPEED_BOOST:
                self.speed_boost_timer = 300  # 5 seconds at 60fps
                self.maze[grid_y][grid_x] = CellType.PATH
                # Remove from crates list
                self.crates = [(x, y, t) for x, y, t in self.crates if (x, y) != (grid_x, grid_y)]

            elif self.maze[grid_y][grid_x] == CellType.AMMO_CRATE:
                self.ammo += 20  # Big ammo boost
                self.maze[grid_y][grid_x] = CellType.PATH
                # Remove from crates list
                self.crates = [(x, y, t) for x, y, t in self.crates if (x, y) != (grid_x, grid_y)]

            # Check victory condition
            if self.files_collected >= self.total_files:
                self.victory = True
                self.completed = True

    def shoot(self, target_x, target_y):
        """Shoot a bullet towards target position"""
        if self.ammo > 0 and not self.game_over and not self.victory:
            bullet = MazeBullet(self.player_x, self.player_y, target_x, target_y)
            self.bullets.append(bullet)
            self.ammo -= 1

    def update_bullets(self):
        """Update bullet positions and check collisions"""
        for bullet in self.bullets[:]:
            bullet.update()

            if not bullet.active:
                self.bullets.remove(bullet)
                continue

            # Check collision with corrupted cells
            grid_x, grid_y = self.get_grid_pos(bullet.x, bullet.y)

            if (0 <= grid_x < MAZE_COLS and 0 <= grid_y < MAZE_ROWS and
                    self.maze[grid_y][grid_x] == CellType.CORRUPTED):

                # Hit a corrupted cell
                cell_key = (grid_x, grid_y)
                self.corrupted_cells_shots[cell_key] = self.corrupted_cells_shots.get(cell_key, 0) + 1

                # Remove bullet
                self.bullets.remove(bullet)

                # Check if cell is uncorrupted (3 shots needed)
                if self.corrupted_cells_shots[cell_key] >= 3:
                    self.maze[grid_y][grid_x] = CellType.PATH
                    del self.corrupted_cells_shots[cell_key]

    def spread_corruption(self):
        """Spread corruption from visited cells that aren't in quarantine zones"""
        if self.game_over or self.victory:
            return

        self.corruption_timer += 1

        if self.corruption_timer < self.corruption_delay:
            return

        # Reset corruption timer for next spread
        if self.corruption_timer % max(30, 90 - self.level * 10) == 0:  # Corruption spreads faster each level
            corruption_candidates = []

            for x, y in self.visited_cells:
                # Don't corrupt quarantine zones or player position
                if (self.maze[y][x] != CellType.QUARANTINE and
                        (x, y) != self.get_grid_pos(self.player_x, self.player_y)):
                    corruption_candidates.append((x, y))

            # Corrupt a random visited cell
            if corruption_candidates:
                corrupt_x, corrupt_y = random.choice(corruption_candidates)
                if self.maze[corrupt_y][corrupt_x] == CellType.PATH:
                    self.maze[corrupt_y][corrupt_x] = CellType.CORRUPTED

                    # Check if player is trapped and can't escape
                    if not self.can_reach_files_or_escape():
                        self.game_over = True

    def can_reach_files_or_escape(self):
        """Check if player can still reach remaining system files or has enough bullets to escape"""
        if not self.system_files and self.files_collected >= self.total_files:
            return True

        # Count corrupted cells that could be blocking escape routes
        player_grid_x, player_grid_y = self.get_grid_pos(self.player_x, self.player_y)

        # Use BFS to find reachable areas
        queue = deque([(player_grid_x, player_grid_y)])
        visited = {(player_grid_x, player_grid_y)}
        reachable_files = 0
        nearby_corrupted = []

        while queue:
            x, y = queue.popleft()

            # Check if we can reach any system file
            if (x, y) in self.system_files:
                reachable_files += 1

            # Explore neighbors
            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nx, ny = x + dx, y + dy
                if (0 <= nx < MAZE_COLS and 0 <= ny < MAZE_ROWS and
                        (nx, ny) not in visited):

                    cell_type = self.maze[ny][nx]
                    if cell_type != CellType.WALL:
                        if cell_type == CellType.CORRUPTED:
                            # Track nearby corrupted cells
                            nearby_corrupted.append((nx, ny))
                        else:
                            visited.add((nx, ny))
                            queue.append((nx, ny))

        # If we can reach all remaining files, we're good
        if reachable_files >= len(self.system_files):
            return True

        # Calculate bullets needed to clear blocking corrupted cells
        bullets_needed = 0
        for corrupted_pos in nearby_corrupted:
            shots_already = self.corrupted_cells_shots.get(corrupted_pos, 0)
            bullets_needed += max(0, 3 - shots_already)

        # If we have enough bullets to clear a path, we can continue
        return self.ammo >= bullets_needed

    def draw_cell(self, x, y, cell_type):
        """Draw a single cell with cyber effects"""
        rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)

        if cell_type == CellType.WALL:
            # Fill walls completely
            pygame.draw.rect(self.screen, CYBER_WALL, rect)
        elif cell_type == CellType.PATH:
            pygame.draw.rect(self.screen, CYBER_PATH, rect)
        elif cell_type == CellType.CORRUPTED:
            # Animated corruption effect
            corruption_intensity = (pygame.time.get_ticks() // 100) % 50
            color_intensity = min(255, 100 + corruption_intensity * 2)
            corrupted_color = (color_intensity, 20, 20)
            pygame.draw.rect(self.screen, corrupted_color, rect)

            # Show shots taken
            cell_key = (x, y)
            if cell_key in self.corrupted_cells_shots:
                shots = self.corrupted_cells_shots[cell_key]
                for i in range(shots):
                    dot_x = rect.centerx - 4 + i * 4
                    dot_y = rect.centery
                    pygame.draw.circle(self.screen, CYBER_YELLOW, (dot_x, dot_y), 2)

        elif cell_type == CellType.QUARANTINE:
            pygame.draw.rect(self.screen, CYBER_PATH, rect)
            pygame.draw.rect(self.screen, CYBER_NEON_BLUE, rect, 2)
            # Add safe zone glow effect
            glow_intensity = (pygame.time.get_ticks() // 50) % 100
            glow_color = (0, 100 + glow_intensity, 255)
            pygame.draw.rect(self.screen, glow_color, rect, 1)
        elif cell_type == CellType.SYSTEM_FILE:
            pygame.draw.rect(self.screen, CYBER_PATH, rect)
            # Pulsing file effect
            pulse = (pygame.time.get_ticks() // 100) % 50
            file_size = GRID_SIZE - 8 + pulse // 5
            file_rect = pygame.Rect(
                rect.centerx - file_size // 2,
                rect.centery - file_size // 2,
                file_size, file_size
            )
            pygame.draw.rect(self.screen, CYBER_NEON_GREEN, file_rect)
            pygame.draw.rect(self.screen, CYBER_GREEN, file_rect, 2)
        elif cell_type == CellType.SPEED_BOOST:
            pygame.draw.rect(self.screen, CYBER_PATH, rect)
            # Speed boost crate - lightning symbol
            crate_rect = pygame.Rect(rect.x + 3, rect.y + 3, GRID_SIZE - 6, GRID_SIZE - 6)
            pygame.draw.rect(self.screen, CYBER_PURPLE, crate_rect)
            pygame.draw.rect(self.screen, CYBER_PINK, crate_rect, 2)

            # Draw lightning bolt
            points = [
                (rect.centerx - 4, rect.centery - 8),
                (rect.centerx + 2, rect.centery - 2),
                (rect.centerx - 2, rect.centery - 2),
                (rect.centerx + 4, rect.centery + 8),
                (rect.centerx - 2, rect.centery + 2),
                (rect.centerx + 2, rect.centery + 2)
            ]
            pygame.draw.polygon(self.screen, CYBER_YELLOW, points)

        elif cell_type == CellType.AMMO_CRATE:
            pygame.draw.rect(self.screen, CYBER_PATH, rect)
            # Ammo crate - bullet symbols
            crate_rect = pygame.Rect(rect.x + 3, rect.y + 3, GRID_SIZE - 6, GRID_SIZE - 6)
            pygame.draw.rect(self.screen, CYBER_ORANGE, crate_rect)
            pygame.draw.rect(self.screen, CYBER_YELLOW, crate_rect, 2)

            # Draw bullet symbols
            for i in range(3):
                bullet_y = rect.centery - 6 + i * 6
                pygame.draw.circle(self.screen, CYBER_YELLOW, (rect.centerx, bullet_y), 2)

        # Draw visited path overlay
        if (x, y) in self.visited_cells and cell_type == CellType.PATH:
            pygame.draw.rect(self.screen, CYBER_GREEN, rect, 1)

    def update(self):
        """Update maze game logic"""
        # Update game state
        self.spread_corruption()
        self.update_bullets()

    def handle_input(self):
        """Handle player input for maze movement"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and self.game_over:
                    self.generate_maze()
                elif event.key == pygame.K_q:
                    return False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click to shoot
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    self.shoot(mouse_x, mouse_y)

        # Handle continuous input for smooth movement
        if not self.game_over and not self.victory:
            keys = pygame.key.get_pressed()

            dx, dy = 0, 0
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                dy = -1
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                dy = 1
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                dx = -1
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                dx = 1

            if dx != 0 or dy != 0:
                # Normalize diagonal movement
                if dx != 0 and dy != 0:
                    dx *= 0.707
                    dy *= 0.707
                self.move_player(dx, dy)

        return True

    def draw(self):
        """Draw the maze"""
        self.screen.fill(CYBER_BLACK)

        # Draw maze grid
        for y in range(MAZE_ROWS):
            for x in range(MAZE_COLS):
                self.draw_cell(x, y, self.maze[y][x])

        # Draw bullets
        for bullet in self.bullets:
            bullet.draw(self.screen)

        # Draw player (antivirus) with glow effect
        player_size = GRID_SIZE - 8
        player_rect = pygame.Rect(
            self.player_x - player_size // 2,
            self.player_y - player_size // 2,
            player_size,
            player_size
        )

        # Glow effect (stronger if speed boost is active)
        glow_size = player_size + (8 if self.speed_boost_timer > 0 else 4)
        glow_color = CYBER_PINK if self.speed_boost_timer > 0 else CYBER_NEON_BLUE
        glow_rect = pygame.Rect(
            self.player_x - glow_size // 2,
            self.player_y - glow_size // 2,
            glow_size,
            glow_size
        )
        pygame.draw.rect(self.screen, glow_color, glow_rect, 2)

        # Main player body
        player_color = CYBER_PINK if self.speed_boost_timer > 0 else CYBER_BLUE
        pygame.draw.rect(self.screen, player_color, player_rect)
        pygame.draw.rect(self.screen, glow_color, player_rect, 2)

        # Draw crosshair/targeting reticle
        center_x, center_y = int(self.player_x), int(self.player_y)
        pygame.draw.line(self.screen, CYBER_YELLOW,
                         (center_x - 8, center_y), (center_x + 8, center_y), 2)
        pygame.draw.line(self.screen, CYBER_YELLOW,
                         (center_x, center_y - 8), (center_x, center_y + 8), 2)

        # Draw minimal UI (top of screen only)
        self.draw_ui()

        # Draw game over or victory screen
        if self.game_over:
            self.draw_game_over()
        elif self.victory:
            self.draw_victory()

    def draw_ui(self):
        """Draw minimal UI at top of screen"""
        # Semi-transparent background for UI
        ui_rect = pygame.Rect(0, 0, WINDOW_WIDTH, 40)
        ui_surface = pygame.Surface((WINDOW_WIDTH, 40))
        ui_surface.set_alpha(150)
        ui_surface.fill(CYBER_BLACK)
        self.screen.blit(ui_surface, (0, 0))

        # Files collected
        files_text = self.font.render(f"Files: {self.files_collected}/{self.total_files}", True, CYBER_NEON_GREEN)
        self.screen.blit(files_text, (10, 10))

        # Ammo
        ammo_text = self.font.render(f"Ammo: {self.ammo}", True, CYBER_YELLOW)
        self.screen.blit(ammo_text, (150, 10))

        # Level
        level_text = self.font.render(f"Level: {self.level}", True, CYBER_NEON_BLUE)
        self.screen.blit(level_text, (250, 10))

        # Corruption status
        if self.corruption_timer < self.corruption_delay:
            warning_text = self.font.render(
                f"Corruption in: {(self.corruption_delay - self.corruption_timer) // 60 + 1}s",
                True, CYBER_ORANGE
            )
            self.screen.blit(warning_text, (400, 10))
        else:
            warning_text = self.font.render("CORRUPTION ACTIVE", True, CYBER_RED)
            self.screen.blit(warning_text, (400, 10))

        # Speed boost indicator
        if self.speed_boost_timer > 0:
            boost_text = self.font.render(f"SPEED BOOST: {self.speed_boost_timer // 60 + 1}s", True, CYBER_PINK)
            self.screen.blit(boost_text, (600, 10))

        # Instructions
        instructions = self.small_font.render("WASD/Arrow Keys to move, Click to shoot - Collect all files!", True,
                                              CYBER_GREEN)
        self.screen.blit(instructions, (10, WINDOW_HEIGHT - 30))

    def draw_game_over(self):
        """Draw game over screen"""
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(CYBER_BLACK)
        self.screen.blit(overlay, (0, 0))

        game_over_text = self.font.render("NEURAL NETWORK COMPROMISED", True, CYBER_RED)
        text_rect = game_over_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 30))
        self.screen.blit(game_over_text, text_rect)

        restart_text = self.font.render("Press R to restart or Q to quit", True, CYBER_NEON_BLUE)
        restart_rect = restart_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 10))
        self.screen.blit(restart_text, restart_rect)

    def draw_victory(self):
        """Draw victory screen"""
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(CYBER_BLACK)
        self.screen.blit(overlay, (0, 0))

        victory_text = self.font.render("SYSTEM SECURED - NEURAL NETWORK STABLE", True, CYBER_NEON_GREEN)
        text_rect = victory_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 30))
        self.screen.blit(victory_text, text_rect)

        next_text = self.font.render("Maze completed! Proceeding to next phase...", True, CYBER_NEON_BLUE)
        next_rect = next_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 10))
        self.screen.blit(next_text, next_rect)


# Main Unified Game Class
class UnifiedCyberGuardGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("CyberGuard Protocol v2.1")
        self.clock = pygame.time.Clock()

        # Initialize music manager
        self.music_manager = MusicManager()

        # Fonts
        self.terminal_font = pygame.font.Font(None, 24)
        self.hud_font = pygame.font.Font(None, 32)
        self.title_font = pygame.font.Font(None, 48)

        # Game phase - Updated progression
        self.phase = GamePhase.TERMINAL_INTRO

        # Terminal intro variables
        self.terminal_text = []
        self.terminal_lines = [
            "CYBERGUARD DEFENSE PROTOCOL v2.1",
            "Initializing neural firewall...",
            "Loading virus definitions...",
            "Scanning network topology...",
            "Establishing quantum encryption...",
            "",
            "THREAT DETECTED: Multiple viral intrusions",
            "Status: CRITICAL - System compromised",
            "Initiating emergency countermeasures...",
            "",
            "WARNING: Hostile code detected in sectors:",
            "- Banking modules: INFECTED",
            "- Communication arrays: COMPROMISED",
            "- Security protocols: BREACHED",
            "",
            "Message intercepted! - code 1A3C9",
            "Greetings user,",
            "...",
            "Welcome to BINARY OUTBREAK: Invasion Of The Viruses",
            "You are the ANTIVIRUS",
            "Your quest is to protect the computer system.",
            "You will encounter many computer viruses on your journey",
            "..",
            "...",
            "Losing message!!",
            "Goodbye.. for now...",
            "Target: Restore system integrity",
            "",
            "Press SPACE to begin deployment..."
        ]

        # Second terminal screen
        self.second_terminal_lines = [
            " PHASE 1 COMPLETE - Network secured",
            "Viral threats neutralized in outer systems",
            "System integrity partially restored",
            "",
            "ALERT: Core breach detected",
            "Location: Central processing units",
            "Threat level: MAXIMUM",
            "",
            "New viral signatures identified:",
            "- Advanced polymorphic variants detected",
            "- Self-replicating code clusters active",
            "- Memory corruption protocols engaged",
            "",
            "Deploying to core security perimeter...",
            "Loading enhanced countermeasures...",
            "Activating neural maze protocols...",
            "",
            "WARNING: Final stage initiated",
            "Mission critical - System survival at stake",
            "",
            "Press SPACE to enter core systems..."
        ]

        self.current_line = 0
        self.current_char = 0
        self.last_type_time = 0
        self.type_delay = 50  # milliseconds

        # Game instances
        self.platformer = None
        self.maze = None

        # Intermediate transition screens
        self.platformer_complete_lines = [
            "PERIMETER SECURED",
            "Physical access points neutralized",
            "Security barriers restored",
            "",
            "INITIATING COUNTER-ATTACK PROTOCOL",
            "Target: Eliminate viral threats",
            "Loading combat systems...",
            "",
            "Press SPACE to engage hostiles..."
        ]

        self.shooter_complete_lines = [
            "VIRAL WAVE ELIMINATED",
            "Hostile entities neutralized",
            "Immediate threats contained",
            "",
            "PREPARING FOR CORE INFILTRATION",
            "Next target: Central neural maze",
            "Advanced corruption detected",
            "",
            "Loading final phase protocols...",
            "",
            "Press SPACE to continue..."
        ]

        # Shooter game variables
        self.state = GameState.TERMINAL_INTRO
        self.player_x = SCREEN_WIDTH // 2
        self.player_y = SCREEN_HEIGHT - 100
        self.bullets: List[Bullet] = []
        self.viruses: List[Virus] = []
        self.tunnel_lines: List[TunnelLine] = []
        self.score = 0
        self.health = 100
        self.max_health = 100
        self.wave = 1
        self.viruses_killed = 0
        self.screen_shake = 0
        self.last_virus_spawn = 0

        # Initialize tunnel
        for _ in range(20):
            self.tunnel_lines.append(TunnelLine())

        # Completion screen
        self.completion_lines = [
            "SYSTEM DISINFECTION COMPLETE",
            "All viral threats eliminated",
            "System integrity: RESTORED",
            "Security protocols: UPDATED",
            "",
            "Neural networks: STABLE",
            "Data corruption: ELIMINATED",
            "Firewall status: MAXIMUM SECURITY",
            "",
            "CYBERGUARD PROTOCOL: SUCCESS",
            "Mission accomplished, agent.",
            "",
            "System ready for normal operations...",
            "Standing by for next threat assessment...",
            "",
            "Thank you for protecting our digital world.",
            "to prevent such things from actually happening use 2 factor authentication and download antiviruses"
        ]

        # Start music
        self.music_manager.start_music()

    def type_terminal_text(self):
        """Handle typewriter effect for terminal intro"""
        current_time = pygame.time.get_ticks()

        # Select appropriate lines based on phase
        if self.phase == GamePhase.TERMINAL_INTRO:
            lines = self.terminal_lines
        elif self.phase == GamePhase.SECOND_TERMINAL:
            lines = self.second_terminal_lines
        elif self.phase == GamePhase.COMPLETION:
            lines = self.completion_lines
        else:
            # Handle intermediate transition screens
            if hasattr(self, 'current_transition_lines'):
                lines = self.current_transition_lines
            else:
                return

        if current_time - self.last_type_time > self.type_delay:
            if self.current_line < len(lines):
                line = lines[self.current_line]
                if self.current_char < len(line):
                    # Add character
                    if len(self.terminal_text) <= self.current_line:
                        self.terminal_text.append("")
                    self.terminal_text[self.current_line] += line[self.current_char]
                    self.current_char += 1
                else:
                    # Move to next line
                    self.current_line += 1
                    self.current_char = 0
                    if self.current_line < len(lines):
                        self.terminal_text.append("")

            self.last_type_time = current_time

    def draw_terminal_screen(self):
        """Draw terminal-style screen"""
        self.screen.fill(BLACK)

        # Draw scanlines
        for y in range(0, SCREEN_HEIGHT, 4):
            pygame.draw.line(self.screen, (0, 30, 0), (0, y), (SCREEN_WIDTH, y), 1)

        # Draw terminal text
        y_offset = 50
        for i, line in enumerate(self.terminal_text):
            if line.strip():  # Non-empty line
                color = GREEN
                if "WARNING" in line or "CRITICAL" in line or "MAXIMUM" in line:
                    color = RED
                elif "INFECTED" in line or "COMPROMISED" in line or "BREACHED" in line:
                    color = (255, 100, 100)
                elif "CYBERGUARD" in line or "v2.1" in line or "COMPLETE" in line or "SUCCESS" in line:
                    color = BRIGHT_GREEN
                elif "ALERT" in line:
                    color = YELLOW
            else:
                color = GREEN

            text_surface = self.terminal_font.render(line, True, color)
            self.screen.blit(text_surface, (50, y_offset + i * 25))

        # Draw cursor
        lines = []
        if self.phase == GamePhase.TERMINAL_INTRO:
            lines = self.terminal_lines
        elif self.phase == GamePhase.SECOND_TERMINAL:
            lines = self.second_terminal_lines
        elif self.phase == GamePhase.COMPLETION:
            lines = self.completion_lines
        elif hasattr(self, 'current_transition_lines'):
            lines = self.current_transition_lines

        if self.current_line < len(lines):
            current_text = self.terminal_text[self.current_line] if self.current_line < len(self.terminal_text) else ""
            text_surface = self.terminal_font.render(current_text, True, GREEN)
            cursor_x = 50 + text_surface.get_width()
            cursor_y = y_offset + self.current_line * 25
            cursor_visible = (pygame.time.get_ticks() // 500) % 2
            if cursor_visible:
                pygame.draw.rect(self.screen, GREEN, (cursor_x, cursor_y, 10, 20))

        # Always show the skip instruction for intro
        if self.phase == GamePhase.TERMINAL_INTRO or self.phase == GamePhase.SECOND_TERMINAL:
            skip_text = self.terminal_font.render("Press SPACE to skip", True, WHITE)
            self.screen.blit(skip_text, (50, SCREEN_HEIGHT - 50))

    def spawn_virus(self):
        """Spawn viruses based on wave progression"""
        current_time = time.time()
        spawn_delay = max(1.0 - (self.wave * 0.1), 0.3)

        if current_time - self.last_virus_spawn > spawn_delay:
            # Choose virus type based on wave
            virus_types = list(VirusType)
            if self.wave >= 4:
                virus_type = random.choice(virus_types)
            elif self.wave >= 3:
                virus_type = random.choice(virus_types[:3])
            else:
                virus_type = random.choice(virus_types[:2])

            self.viruses.append(Virus(virus_type))
            self.last_virus_spawn = current_time

    def update_shooter_game(self):
        """Update shooter game logic"""
        # Update tunnel
        for line in self.tunnel_lines:
            line.update()

        # Spawn viruses
        self.spawn_virus()

        # Update viruses
        for virus in self.viruses[:]:
            virus.update()

            # Remove viruses that went off screen
            if virus.y > SCREEN_HEIGHT + 50:
                self.viruses.remove(virus)
                self.health -= 10  # Penalty for letting virus escape

            # Check collision with player
            player_radius = 20
            distance = math.sqrt((virus.x - self.player_x) ** 2 + (virus.y - self.player_y) ** 2)
            if distance < virus.size + player_radius:
                self.viruses.remove(virus)
                self.health -= 20
                self.screen_shake = 10

        # Update bullets
        for bullet in self.bullets[:]:
            bullet.update()

            # Remove bullets that went off screen
            if bullet.y < -10 or bullet.y > SCREEN_HEIGHT + 10:
                self.bullets.remove(bullet)
                continue

            # Check collision with viruses
            for virus in self.viruses[:]:
                distance = math.sqrt((bullet.x - virus.x) ** 2 + (bullet.y - virus.y) ** 2)
                if distance < virus.size + bullet.size:
                    self.bullets.remove(bullet)
                    virus.health -= 1
                    if virus.health <= 0:
                        self.viruses.remove(virus)
                        self.score += 10
                        self.viruses_killed += 1
                    break

        # Check wave progression
        if self.viruses_killed >= self.wave * 5:
            self.wave += 1
            self.viruses_killed = 0
            self.health = min(self.max_health, self.health + 20)  # Health bonus

            # Check if completed 2 waves
            if self.wave > 3:
                self.start_transition(self.shooter_complete_lines, GamePhase.SECOND_TERMINAL)

        # Update screen shake
        if self.screen_shake > 0:
            self.screen_shake -= 1

        # Check game over
        if self.health <= 0:
            self.state = GameState.GAME_OVER

    def start_transition(self, lines, next_phase):
        """Start a transition screen with given lines"""
        self.current_transition_lines = lines
        self.terminal_text = []
        self.current_line = 0
        self.current_char = 0
        self.next_phase = next_phase
        self.in_transition = True

    def draw_tunnel_background(self):
        """Draw the scrolling tunnel effect"""
        # Draw tunnel lines
        for line in self.tunnel_lines:
            line.draw(self.screen)

        # Draw grid effect
        for i in range(0, SCREEN_WIDTH, 100):
            color = (0, 20, 0)
            pygame.draw.line(self.screen, color, (i, 0), (i, SCREEN_HEIGHT), 1)
        for i in range(0, SCREEN_HEIGHT, 100):
            color = (0, 20, 0)
            pygame.draw.line(self.screen, color, (0, i), (SCREEN_WIDTH, i), 1)

    def draw_player(self):
        """Draw the antivirus player"""
        # Apply screen shake
        shake_x = random.randint(-self.screen_shake, self.screen_shake) if self.screen_shake > 0 else 0
        shake_y = random.randint(-self.screen_shake, self.screen_shake) if self.screen_shake > 0 else 0

        player_x = self.player_x + shake_x
        player_y = self.player_y + shake_y

        # Draw player ship (antivirus)
        points = [
            (player_x, player_y - 20),
            (player_x - 15, player_y + 15),
            (player_x, player_y + 5),
            (player_x + 15, player_y + 15)
        ]
        pygame.draw.polygon(self.screen, BRIGHT_GREEN, points)
        pygame.draw.polygon(self.screen, GREEN, points, 2)

        # Draw core
        pygame.draw.circle(self.screen, WHITE, (int(player_x), int(player_y)), 5)

    def draw_hud(self):
        """Draw the heads-up display"""
        # Health bar
        bar_width = 200
        bar_height = 20
        bar_x = 20
        bar_y = 20

        # Background
        pygame.draw.rect(self.screen, RED, (bar_x, bar_y, bar_width, bar_height))
        # Health
        health_ratio = self.health / self.max_health
        pygame.draw.rect(self.screen, GREEN, (bar_x, bar_y, bar_width * health_ratio, bar_height))
        pygame.draw.rect(self.screen, WHITE, (bar_x, bar_y, bar_width, bar_height), 2)

        # Text info
        texts = [
            f"Health: {self.health}/{self.max_health}",
            f"Score: {self.score}",
            f"Wave: {self.wave}",
            f"Viruses: {len(self.viruses)}"
        ]

        for i, text in enumerate(texts):
            surface = self.hud_font.render(text, True, GREEN)
            self.screen.blit(surface, (bar_x, bar_y + 30 + i * 25))

    def draw_game_over(self):
        """Draw game over screen"""
        self.screen.fill(BLACK)

        # Game over text
        game_over_text = self.title_font.render("SYSTEM FAILURE", True, RED)
        text_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 100))
        self.screen.blit(game_over_text, text_rect)

        # Final score
        score_text = self.hud_font.render(f"Final Score: {self.score}", True, GREEN)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
        self.screen.blit(score_text, score_rect)

        # Wave reached
        wave_text = self.hud_font.render(f"Wave Reached: {self.wave}", True, GREEN)
        wave_rect = wave_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(wave_text, wave_rect)

        # Restart instruction
        restart_text = self.hud_font.render("Press SPACE to restart", True, WHITE)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 100))
        self.screen.blit(restart_text, restart_rect)

    def restart_shooter_game(self):
        """Restart the shooter game"""
        self.state = GameState.GAME_PLAYING
        self.player_x = SCREEN_WIDTH // 2
        self.player_y = SCREEN_HEIGHT - 100
        self.bullets.clear()
        self.viruses.clear()
        self.score = 0
        self.health = self.max_health
        self.wave = 1
        self.viruses_killed = 0
        self.screen_shake = 0
        self.last_virus_spawn = 0

    def handle_input(self):
        """Handle player input"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    return False

                if event.key == pygame.K_SPACE:
                    if self.phase == GamePhase.TERMINAL_INTRO:
                        # Skip to first platformer
                        self.phase = GamePhase.FIRST_PLATFORMER
                        self.platformer = PlatformerGame(self.screen, self.clock, self.terminal_font)
                    elif self.phase == GamePhase.SECOND_TERMINAL:
                        # Skip to second platformer
                        self.phase = GamePhase.SECOND_PLATFORMER
                        self.platformer = PlatformerGame(self.screen, self.clock, self.terminal_font)
                    elif hasattr(self, 'in_transition') and self.in_transition:
                        # Handle transition screens
                        self.phase = self.next_phase
                        self.in_transition = False
                        if self.phase == GamePhase.FIRST_SHOOTER:
                            self.state = GameState.GAME_PLAYING
                        elif self.phase == GamePhase.SECOND_TERMINAL:
                            pass  # Will be handled in main loop
                        elif self.phase == GamePhase.MAZE:
                            self.maze = MazeGame(self.screen, self.clock, self.terminal_font)
                    elif self.phase == GamePhase.COMPLETION:
                        # Reset to beginning or exit
                        self.__init__()
                    elif self.phase == GamePhase.FIRST_SHOOTER:
                        if self.state == GameState.GAME_PLAYING:
                            # Shoot bullet straight up
                            bullet = Bullet(self.player_x, self.player_y - 20)
                            self.bullets.append(bullet)
                        elif self.state == GameState.GAME_OVER:
                            self.restart_shooter_game()

        # Handle platformer input
        if (self.phase == GamePhase.FIRST_PLATFORMER or self.phase == GamePhase.SECOND_PLATFORMER) and self.platformer:
            if not self.platformer.handle_events():
                return False

        # Handle maze input
        if self.phase == GamePhase.MAZE and self.maze:
            if not self.maze.handle_input():
                return False

        # Player movement for shooter
        if self.phase == GamePhase.FIRST_SHOOTER and self.state == GameState.GAME_PLAYING:
            keys = pygame.key.get_pressed()
            speed = 5
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.player_x = max(30, self.player_x - speed)
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.player_x = min(SCREEN_WIDTH - 30, self.player_x + speed)
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                self.player_y = max(30, self.player_y - speed)
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                self.player_y = min(SCREEN_HEIGHT - 30, self.player_y + speed)

        return True

    def run(self):
        """Main game loop"""
        running = True

        while running:
            # Update music
            self.music_manager.update()

            running = self.handle_input()
            if not running:
                break

            if self.phase == GamePhase.TERMINAL_INTRO:
                self.type_terminal_text()
                self.draw_terminal_screen()

            elif self.phase == GamePhase.SECOND_TERMINAL:
                self.type_terminal_text()
                self.draw_terminal_screen()

            elif hasattr(self, 'in_transition') and self.in_transition:
                # Handle transition screens
                self.type_terminal_text()
                self.draw_terminal_screen()

            elif self.phase == GamePhase.FIRST_PLATFORMER:
                if self.platformer:
                    # Update platformer
                    if not self.platformer.game_over:
                        status = self.platformer.player.update(
                            self.platformer.platforms,
                            self.platformer.spikes,
                            self.platformer.enemies
                        )
                        if status == "dead":
                            self.platformer.game_over = True
                        self.platformer.update_camera()
                        self.platformer.check_computer_interaction()

                    # Draw platformer
                    self.platformer.draw_background()
                    self.platformer.draw_level()
                    self.platformer.draw_ui()

                    if self.platformer.game_over:
                        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
                        overlay.set_alpha(200)
                        overlay.fill((0, 0, 0))
                        self.screen.blit(overlay, (0, 0))
                        game_over_text = self.terminal_font.render("GAME OVER - Press R to restart", True, (255, 0, 0))
                        text_rect = game_over_text.get_rect(center=(600, 400))
                        self.screen.blit(game_over_text, text_rect)

                        keys = pygame.key.get_pressed()
                        if keys[pygame.K_r]:
                            self.platformer = PlatformerGame(self.screen, self.clock, self.terminal_font)

                    # Check for transition to shooter
                    if self.platformer.transition_to_next:
                        self.start_transition(self.platformer_complete_lines, GamePhase.FIRST_SHOOTER)

            elif self.phase == GamePhase.FIRST_SHOOTER:
                if self.state == GameState.GAME_PLAYING:
                    self.update_shooter_game()

                    # Draw game
                    self.screen.fill(BLACK)
                    self.draw_tunnel_background()

                    # Draw game objects
                    for bullet in self.bullets:
                        bullet.draw(self.screen)

                    for virus in self.viruses:
                        virus.draw(self.screen)

                    self.draw_player()
                    self.draw_hud()

                elif self.state == GameState.GAME_OVER:
                    self.draw_game_over()

            elif self.phase == GamePhase.SECOND_PLATFORMER:
                if self.platformer:
                    # Update platformer
                    if not self.platformer.game_over:
                        status = self.platformer.player.update(
                            self.platformer.platforms,
                            self.platformer.spikes,
                            self.platformer.enemies
                        )
                        if status == "dead":
                            self.platformer.game_over = True
                        self.platformer.update_camera()
                        self.platformer.check_computer_interaction()

                    # Draw platformer
                    self.platformer.draw_background()
                    self.platformer.draw_level()
                    self.platformer.draw_ui()

                    if self.platformer.game_over:
                        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
                        overlay.set_alpha(200)
                        overlay.fill((0, 0, 0))
                        self.screen.blit(overlay, (0, 0))
                        game_over_text = self.terminal_font.render("GAME OVER - Press R to restart", True, (255, 0, 0))
                        text_rect = game_over_text.get_rect(center=(600, 400))
                        self.screen.blit(game_over_text, text_rect)

                        keys = pygame.key.get_pressed()
                        if keys[pygame.K_r]:
                            self.platformer = PlatformerGame(self.screen, self.clock, self.terminal_font)

                    # Check for transition to maze
                    if self.platformer.transition_to_next:
                        self.phase = GamePhase.MAZE
                        self.maze = MazeGame(self.screen, self.clock, self.terminal_font)

            elif self.phase == GamePhase.MAZE:
                if self.maze:
                    self.maze.update()
                    self.maze.draw()

                    if self.maze.completed:
                        self.phase = GamePhase.COMPLETION
                        self.terminal_text = []
                        self.current_line = 0
                        self.current_char = 0

            elif self.phase == GamePhase.COMPLETION:
                self.type_terminal_text()
                self.draw_terminal_screen()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    print("Starting CyberGuard Protocol...")
    print("Make sure pygame is installed: pip install pygame")
    print("Place prism.wav in the same directory for music")
    game = UnifiedCyberGuardGame()
    game.run()