import pygame
import sys

# Initialize
pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Platformer Game")
clock = pygame.time.Clock()

# Colors
WHITE = (255, 255, 255)
BLUE = (0, 102, 255)
GRAY = (180, 180, 180)
RED = (255, 0, 0)

# Constants
GRAVITY = 1
JUMP_VELOCITY = -15
PLAYER_SPEED = 5

# Player
player = pygame.Rect(100, 500, 30, 30)
player_velocity_y = 0
on_ground = False

# Platforms, enemies, spikes
platforms = [
    pygame.Rect(100, 500, 150, 30),
    pygame.Rect(300, 400, 150, 30),
    pygame.Rect(500, 300, 120, 30),
    pygame.Rect(650, 200, 100, 30),
]

enemies = [
    pygame.Rect(130, 470, 20, 20),
    pygame.Rect(350, 370, 20, 20),
    pygame.Rect(680, 170, 20, 20),
]

spikes = [
    pygame.Rect(x, HEIGHT - 30, 30, 30) for x in range(0, WIDTH, 30)
]

# Goal (computer)
goal = pygame.Rect(670, 170, 20, 20)

# Game loop
running = True
while running:
    screen.fill((10, 10, 40))

    # Events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    # Movement
    keys = pygame.key.get_pressed()
    dx = 0
    if keys[pygame.K_a]:
        dx = -PLAYER_SPEED
    if keys[pygame.K_d]:
        dx = PLAYER_SPEED
    if keys[pygame.K_w] and on_ground:
        player_velocity_y = JUMP_VELOCITY
        on_ground = False

    player.x += dx
    player_velocity_y += GRAVITY
    player.y += player_velocity_y

    # Collision with platforms
    on_ground = False
    for plat in platforms:
        if player.colliderect(plat) and player_velocity_y >= 0:
            player.bottom = plat.top
            player_velocity_y = 0
            on_ground = True

    # Collision with enemies or spikes
    for enemy in enemies:
        if player.colliderect(enemy):
            print("Hit by enemy! Game Over.")
            pygame.quit()
            sys.exit()

    for spike in spikes:
        if player.colliderect(spike):
            print("Hit a spike! Game Over.")
            pygame.quit()
            sys.exit()

    # Win condition
    if player.colliderect(goal):
        print("You reached the computer! You win!")
        pygame.quit()
        sys.exit()

    # Draw platforms
    for plat in platforms:
        pygame.draw.rect(screen, GRAY, plat)

    # Draw enemies
    for enemy in enemies:
        pygame.draw.rect(screen, RED, enemy)

    # Draw spikes (triangles)
    for spike in spikes:
        pygame.draw.polygon(screen, RED, [
            (spike.left, spike.bottom),
            (spike.centerx, spike.top),
            (spike.right, spike.bottom)
        ])

    # Draw goal
    pygame.draw.rect(screen, (0, 255, 0), goal)  # green goal

    # Draw player
    pygame.draw.rect(screen, BLUE, player)

    pygame.display.flip()
    clock.tick(60)