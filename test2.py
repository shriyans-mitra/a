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
    FIRST_SHOOTER = "first_shooter"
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
        self.transition_to_virtual = False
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
            self.transition_to_virtual = True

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


# Shooter Classes (unchanged from second game)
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


# Maze Game Classes
class MazeGame:
    def __init__(self, screen, clock, font):
        self.screen = screen
        self.clock = clock
        self.font = font
        self.small_font = pygame.font.Font(None, 24)

        # Maze dimensions
        self.cols = MAZE_COLS
        self.rows = MAZE_ROWS
        self.cell_size = min(SCREEN_WIDTH // self.cols, SCREEN_HEIGHT // self.rows)

        # Player position
        self.player_x = 1
        self.player_y = 1

        # Exit position
        self.exit_x = self.cols - 2
        self.exit_y = self.rows - 2

        # Generate maze
        self.generate_maze()

        # Game state
        self.completed = False

    def generate_maze(self):
        """Generate a maze using recursive backtracking"""
        # Initialize grid with walls
        self.grid = [[1 for _ in range(self.cols)] for _ in range(self.rows)]

        # Starting position
        start_x, start_y = 1, 1
        self.grid[start_y][start_x] = 0

        # Stack for backtracking
        stack = [(start_x, start_y)]

        # Directions: right, down, left, up
        directions = [(2, 0), (0, 2), (-2, 0), (0, -2)]

        while stack:
            current_x, current_y = stack[-1]

            # Get unvisited neighbors
            neighbors = []
            for dx, dy in directions:
                next_x, next_y = current_x + dx, current_y + dy
                if (0 < next_x < self.cols - 1 and 0 < next_y < self.rows - 1 and
                        self.grid[next_y][next_x] == 1):
                    neighbors.append((next_x, next_y, dx, dy))

            if neighbors:
                # Choose random neighbor
                next_x, next_y, dx, dy = random.choice(neighbors)

                # Remove wall between current and next cell
                wall_x, wall_y = current_x + dx // 2, current_y + dy // 2
                self.grid[wall_y][wall_x] = 0
                self.grid[next_y][next_x] = 0

                stack.append((next_x, next_y))
            else:
                stack.pop()

        # Ensure exit is accessible
        self.grid[self.exit_y][self.exit_x] = 0

    def update(self):
        """Update maze game logic"""
        # Check if player reached exit
        if self.player_x == self.exit_x and self.player_y == self.exit_y:
            self.completed = True

    def handle_input(self):
        """Handle player input for maze movement"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                new_x, new_y = self.player_x, self.player_y

                if event.key == pygame.K_LEFT or event.key == pygame.K_a:
                    new_x -= 1
                elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                    new_x += 1
                elif event.key == pygame.K_UP or event.key == pygame.K_w:
                    new_y -= 1
                elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                    new_y += 1

                # Check if new position is valid (not a wall)
                if (0 <= new_x < self.cols and 0 <= new_y < self.rows and
                        self.grid[new_y][new_x] == 0):
                    self.player_x = new_x
                    self.player_y = new_y

        return True

    def draw(self):
        """Draw the maze"""
        self.screen.fill(CYBER_BLACK)

        # Calculate offset to center maze
        offset_x = (SCREEN_WIDTH - self.cols * self.cell_size) // 2
        offset_y = (SCREEN_HEIGHT - self.rows * self.cell_size) // 2

        # Draw maze grid
        for y in range(self.rows):
            for x in range(self.cols):
                rect_x = offset_x + x * self.cell_size
                rect_y = offset_y + y * self.cell_size

                if self.grid[y][x] == 1:  # Wall
                    pygame.draw.rect(self.screen, CYBER_WALL,
                                     (rect_x, rect_y, self.cell_size, self.cell_size))
                else:  # Path
                    pygame.draw.rect(self.screen, CYBER_PATH,
                                     (rect_x, rect_y, self.cell_size, self.cell_size))

        # Draw exit
        exit_rect_x = offset_x + self.exit_x * self.cell_size
        exit_rect_y = offset_y + self.exit_y * self.cell_size
        pygame.draw.rect(self.screen, CYBER_GREEN,
                         (exit_rect_x + 2, exit_rect_y + 2,
                          self.cell_size - 4, self.cell_size - 4))

        # Draw player
        player_rect_x = offset_x + self.player_x * self.cell_size
        player_rect_y = offset_y + self.player_y * self.cell_size
        pygame.draw.rect(self.screen, CYBER_NEON_BLUE,
                         (player_rect_x + 4, player_rect_y + 4,
                          self.cell_size - 8, self.cell_size - 8))

        # Draw instructions
        instructions = self.small_font.render("WASD/Arrow Keys to move - Reach the green exit!", True, CYBER_GREEN)
        self.screen.blit(instructions, (10, 10))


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

        # Game phase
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
            "You are the ANTIVIRUS",
            "Your quest is to protect the computer system.",
            "You will encounter many computer viruses on your journey",
            "..",
            "...",
            "Loosing message!!",
            "Goodbye.. for now...",
            "Target: Restore system integrity",
            "",
            "Press SPACE to begin deployment..."
        ]
        self.current_line = 0
        self.current_char = 0
        self.last_type_time = 0
        self.type_delay = 50  # milliseconds

        # Platformer game
        self.platformer = None

        # Maze game variables
        self.maze = None
        self.maze_grid = []
        self.maze_player_x = 1
        self.maze_player_y = 1
        self.maze_exit_x = MAZE_COLS - 2
        self.maze_exit_y = MAZE_ROWS - 2

        # Intermediate transition screens
        self.shooter_complete_lines = [
            "FIRST WAVE ELIMINATED",
            "Viral threats neutralized in sector Alpha",
            "System integrity partially restored",
            "",
            "WARNING: New breach detected",
            "Location: Physical access terminal",
            "Threat level: CRITICAL",
            "",
            "Deploying to compromised terminal...",
            "Loading physical interface protocols...",
            "",
            "Press SPACE to continue mission..."
        ]

        self.platformer_complete_lines = [
            "TERMINAL SECURED",
            "Physical access points neutralized",
            "Security barriers restored",
            "",
            "ALERT: Core system breach detected",
            "Location: Central data maze",
            "Multiple viral clusters identified",
            "",
            "Initiating maze infiltration protocol...",
            "Loading navigation systems...",
            "",
            "Press SPACE to enter the maze..."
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
            "Scanning network for additional threats...",
            "New infection detected: Remote terminal",
            "Location: Network node 47B",
            "",
            "Preparing for deployment to next system...",
            "Loading transport protocols...",
            "",
            "Mission continues..."
        ]

        # Start music
        self.music_manager.start_music()

    def type_terminal_text(self):
        """Handle typewriter effect for terminal intro"""
        current_time = pygame.time.get_ticks()

        # Select appropriate lines based on phase
        if self.phase == GamePhase.TERMINAL_INTRO:
            lines = self.terminal_lines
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
                if "WARNING" in line or "CRITICAL" in line:
                    color = RED
                elif "INFECTED" in line or "COMPROMISED" in line or "BREACHED" in line:
                    color = (255, 100, 100)
                elif "CYBERGUARD" in line or "v2.1" in line or "COMPLETE" in line:
                    color = BRIGHT_GREEN
            else:
                color = GREEN

            text_surface = self.terminal_font.render(line, True, color)
            self.screen.blit(text_surface, (50, y_offset + i * 25))

        # Draw cursor
        lines = []
        if self.phase == GamePhase.TERMINAL_INTRO:
            lines = self.terminal_lines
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
        if self.phase == GamePhase.TERMINAL_INTRO:
            skip_text = self.terminal_font.render("Press SPACE to skip", True, WHITE)
            self.screen.blit(skip_text, (50, SCREEN_HEIGHT - 50))

    def spawn_virus(self):
        """Spawn viruses based on wave progression"""
        current_time = time.time()
        spawn_delay = max(1.0 - (self.wave * 0.1), 0.3)

        if current_time - self.last_virus_spawn > spawn_delay:
            # Choose virus type based on wave
            virus_types = list(VirusType)
            if self.wave >= 3:
                virus_type = random.choice(virus_types)
            elif self.wave >= 2:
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
            if self.wave > 2:
                self.start_transition(self.shooter_complete_lines, GamePhase.SECOND_PLATFORMER)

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
                        # Allow skipping intro at any time
                        self.phase = GamePhase.FIRST_SHOOTER
                        self.state = GameState.GAME_PLAYING
                    elif hasattr(self, 'in_transition') and self.in_transition:
                        # Handle transition screens
                        self.phase = self.next_phase
                        self.in_transition = False
                        if self.phase == GamePhase.SECOND_PLATFORMER:
                            self.platformer = PlatformerGame(self.screen, self.clock, self.terminal_font)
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
        if self.phase == GamePhase.SECOND_PLATFORMER and self.platformer:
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

            elif hasattr(self, 'in_transition') and self.in_transition:
                # Handle transition screens
                self.type_terminal_text()
                self.draw_terminal_screen()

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
                    if self.platformer.transition_to_virtual:
                        self.start_transition(self.platformer_complete_lines, GamePhase.MAZE)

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
                _terminal_text()
                self.draw_terminal_screen()

            elif self.phase == GamePhase.SHOOTER:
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