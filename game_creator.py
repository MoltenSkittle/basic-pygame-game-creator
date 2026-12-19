import copy
import json
import pygame
import random
import sys
import time
import tkinter as tk
from tkinter import filedialog

"""
Pygame Engine?

Now the sorting really matters.
- Maybe I can use JSON files to load/export games.
- Gotta set up the JSON file structure.
    - Notes for translating JSON structure to Python:
    - pygame.Rect() has to be applied to normal, bouncy, lava, player, og_player, coin_hitbox, coin_graphic
    - [0] of moving, moving_lava, og, powerup, enemies, og_enemies, scroller platforms, lava scroller platforms, and og scroller platforms
- Consider using pygame_gui
- Confirmed that the first part of the interpreter works alright. Now it's just the second part that needs tweaking.
"""

### GAME ENGINE FUNCTIONS
def check_vertical_landing(player, platform, velocity): # hitting roof / touching floor
    horizontal_overlap = (player.right > platform.left and player.left < platform.right)
    if horizontal_overlap and player.bottom == platform.top:
        return player, 0, True

    if player.colliderect(platform) == False:
        return player, velocity, False

    # Hit bottom of platform when jumping
    if player.colliderect(platform) and velocity > 0:
        player.top = platform.bottom
        velocity = 0
        return player, velocity, False

    # Landed on top
    if player.colliderect(platform) and velocity < 0:
        player.bottom = platform.top
        velocity = 0
        return player, velocity, True
    
    if player.colliderect(platform): # Moving Platforms Only
        player.bottom = platform.top
        return player, velocity, True

def check_horizontal_landing(player, platform, direction): # hitting wall to the side.
    if player.colliderect(platform) and direction == "left":
        player.left = platform.right

    if player.colliderect(platform) and direction == "right":
        player.right = platform.left

    return player


def vt_moving_platforms(platform, speed, min, max, direction):
    if platform.top <= min:
        direction = "down"
        platform.top += speed
    elif platform.bottom >= max:
        direction = "up"
        platform.top -= speed
    elif min < platform.top < max and direction == "up":
        platform.top -= speed
    elif min < platform.top < max and direction == "down":
        platform.top += speed
    return platform, direction

def hz_moving_platforms(platform, speed, min, max, direction):
    if platform.right >= max:
        direction = "left"
        platform.right -= speed
    elif platform.left <= min:
        direction = "right"
        platform.right += speed
    elif min < platform.right < max and direction == "left":
        platform.right -= speed
    elif min < platform.right < max and direction == "right":
        platform.right += speed
    return platform, direction

# start, end, speed, seconds of cd before reset, ms left before reset (for middle tuple)
def vt_scrolling_platforms(platform, min, max, speed, expressed_cooldown, constant_cooldown, direction, og_platform):
    # direction matters a lot.
    if direction == "UP":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.x == -983: # 983 is the magic number that makes everything work; it's used to set the platform outside the map
            platform.bottom = max
            platform.left = og_platform.left
        elif platform.top <= min:
            expressed_cooldown = constant_cooldown
            platform.x = -983
        elif min < platform.top < max:
            platform.y -= speed

    if direction == "DOWN":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.x == -983:
            platform.top = min
            platform.left = og_platform.left
        elif platform.bottom >= max:
            expressed_cooldown = constant_cooldown
            platform.x = -983
        elif min < platform.bottom < max:
            platform.y += speed
    return platform, expressed_cooldown

def hz_scrolling_platforms(platform, min, max, speed, expressed_cooldown, constant_cooldown, direction, og_platform):
    # direction matters a lot.
    if direction == "LEFT":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.y == -983:
            platform.right = max
            platform.top = og_platform.top
        elif platform.left <= min:
            expressed_cooldown = constant_cooldown
            platform.y = -983
        elif min < platform.left < max:
            platform.x -= speed

    if direction == "RIGHT":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.y == -983:
            platform.left = min
            platform.top = og_platform.top
        elif platform.right >= max:
            expressed_cooldown = constant_cooldown
            platform.y = -983
        elif min < platform.right < max:
            platform.x += speed
    return platform, expressed_cooldown


# Navigation between different screens of the game creator
def change_screen(current, new, active_screen):
    active_screen[current] = False
    active_screen[new] = True
    return active_screen

active_screen = {
    "main": True,
    "loaded_game": False,
}

def convert_to_game(data):
    game_info = {
        "levels":
        {}
    }

    pygame.display.set_caption(data["game_name"])

    for level in data["levels"]:
        game_info["levels"][level] = {
            "normal": {},
            "bouncy": {},
            "moving": {},
            "moving_lava": {},
            "lava": {},
            "og": {},
            "player": {},
            "og_player": {},
            "coin_hitbox": {},
            "coin_graphic": {},
            "powerup": {},
            "enemies": {},
            "og_enemies": {},
            "scroller_platforms": {},
            "lava_scroller_platforms": {},
            "og_scroller_platforms": {},
        }

        # SINGLE PARAMETER CONVERTER
        for raw_normal_platform in data["levels"][level]["normal"]:
            normal_platform = pygame.Rect(data["levels"][level]["normal"][raw_normal_platform][0], data["levels"][level]["normal"][raw_normal_platform][1], data["levels"][level]["normal"][raw_normal_platform][2], data["levels"][level]["normal"][raw_normal_platform][3])
            game_info["levels"][level]["normal"][raw_normal_platform] = normal_platform

        for raw_bouncy_platform in data["levels"][level]["bouncy"]:
            bouncy_platform = pygame.Rect(data["levels"][level]["bouncy"][raw_bouncy_platform][0], data["levels"][level]["bouncy"][raw_bouncy_platform][1], data["levels"][level]["bouncy"][raw_bouncy_platform][2], data["levels"][level]["bouncy"][raw_bouncy_platform][3])
            game_info["levels"][level]["bouncy"][raw_bouncy_platform] = bouncy_platform

        for raw_lava_platform in data["levels"][level]["lava"]:
            lava_platform = pygame.Rect(data["levels"][level]["lava"][raw_lava_platform][0], data["levels"][level]["lava"][raw_lava_platform][1], data["levels"][level]["lava"][raw_lava_platform][2], data["levels"][level]["lava"][raw_lava_platform][3])
            game_info["levels"][level]["lava"][raw_lava_platform] = lava_platform

        game_info["levels"][level]["player"] = pygame.Rect(data["levels"][level]["player"][0], data["levels"][level]["player"][1], data["levels"][level]["player"][2], data["levels"][level]["player"][3])

        game_info["levels"][level]["og_player"] = pygame.Rect(data["levels"][level]["og_player"][0], data["levels"][level]["og_player"][1], data["levels"][level]["og_player"][2], data["levels"][level]["og_player"][3])

        game_info["levels"][level]["coin_hitbox"] = pygame.Rect(data["levels"][level]["coin_hitbox"][0], data["levels"][level]["coin_hitbox"][1], data["levels"][level]["coin_hitbox"][2], data["levels"][level]["coin_hitbox"][3])

        game_info["levels"][level]["coin_graphic"] = [data["levels"][level]["coin_graphic"][0], data["levels"][level]["coin_graphic"][1]]


        """ TESTING SINGLE PARAMETER FOR NOW.
        # MULTI PARAMETER CONVERTER
        for raw_moving_platform in data["levels"][level]["moving"]:
            moving_platform = pygame.Rect(raw_moving_platform[0][0], raw_moving_platform[0][1], raw_moving_platform[0][2], raw_moving_platform[0][3])
            game_info["levels"][level]["moving"][raw_moving_platform] = []
            game_info["levels"][level]["moving"][raw_moving_platform].append(moving_platform)
            game_info["levels"][level]["moving"][raw_moving_platform].append(raw_moving_platform[1])
            
        for raw_moving_lava_platform in data["levels"][level]["moving_lava"]:
            moving_lava_platform = pygame.Rect(raw_moving_lava_platform[0][0], raw_moving_lava_platform[0][1], raw_moving_lava_platform[0][2], raw_moving_lava_platform[0][3])
            game_info["levels"][level]["moving_lava"][raw_moving_lava_platform] = []
            game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append(moving_lava_platform)
            game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append(raw_moving_lava_platform[1])
            
        for raw_og_platform in data["levels"][level]["og"]:
            moving_og_platform = pygame.Rect(raw_og_platform[0][0], raw_og_platform[0][1], raw_og_platform[0][2], raw_og_platform[0][3])
            game_info["levels"][level]["og"][raw_og_platform] = []
            game_info["levels"][level]["og"][raw_og_platform].append(moving_og_platform)
            game_info["levels"][level]["og"][raw_og_platform].append(raw_og_platform[1])
            
        for raw_powerup in data["levels"][level]["powerup"]:
            powerup = pygame.Rect(raw_powerup[0][0], raw_powerup[0][1], raw_powerup[0][2], raw_powerup[0][3])
            game_info["levels"][level]["powerup"][raw_powerup] = []
            game_info["levels"][level]["powerup"][raw_powerup].append(powerup)
            game_info["levels"][level]["powerup"][raw_powerup].append(raw_powerup[1])
            
        for raw_enemy in data["levels"][level]["enemies"]:
            enemy = pygame.Rect(raw_enemy[0][0], raw_enemy[0][1], raw_enemy[0][2], raw_enemy[0][3])
            game_info["levels"][level]["enemies"][raw_enemy] = []
            game_info["levels"][level]["enemies"][raw_enemy].append(enemy)
            for i in range(1, 5):
                game_info["levels"][level]["enemies"][raw_enemy].append(raw_enemy[i])
            
        for raw_og_enemy in data["levels"][level]["og_enemies"]:
            og_enemy = pygame.Rect(raw_og_enemy[0][0], raw_og_enemy[0][1], raw_og_enemy[0][2], raw_og_enemy[0][3])
            game_info["levels"][level]["og_enemies"][raw_og_enemy] = []
            game_info["levels"][level]["og_enemies"][raw_og_enemy].append(og_enemy)
            for i in range(1, 5):
                game_info["levels"][level]["og_enemies"][raw_og_enemy].append(raw_og_enemy[i])
            
        for raw_scroller_platforms in data["levels"][level]["scroller_platforms"]:
            scroller_platform = pygame.Rect(raw_scroller_platforms[0][0], raw_scroller_platforms[0][1], raw_scroller_platforms[0][2], raw_scroller_platforms[0][3])
            game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms] = []
            game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms].append(scroller_platform)
            for i in range(1, 3):
                game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms].append(raw_scroller_platforms[i])
            
        for raw_lava_scroller_platforms in data["levels"][level]["lava_scroller_platforms"]:
            lava_scroller_platform = pygame.Rect(raw_lava_scroller_platforms[0][0], raw_lava_scroller_platforms[0][1], raw_lava_scroller_platforms[0][2], raw_lava_scroller_platforms[0][3])
            game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms] = []
            game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms].append(lava_scroller_platform)
            for i in range(1, 3):
                game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms].append(raw_lava_scroller_platforms[i])
            
        for raw_og_scroller_platforms in data["levels"][level]["og_scroller_platforms"]:
            og_scroller_platform = pygame.Rect(raw_og_scroller_platforms[0][0], raw_og_scroller_platforms[0][1], raw_og_scroller_platforms[0][2], raw_og_scroller_platforms[0][3])
            game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms] = []
            game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms].append(og_scroller_platform)
            for i in range(1, 3):
                game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms].append(raw_og_scroller_platforms[i])
                """

    return game_info

# Loads game files
def load_game_file():
    data = None
    root = tk.Tk()
    root.withdraw()

    # Stores the absolute path of the selected file in file_path
    file_path = filedialog.askopenfilename(

        # Sets the title of the file manager window to "Open Game"
        title="Open Game",
        
        # Types of files the user can search through; forcibly makes the user to search through JSON files
        filetypes=[
            ("Game files", "*.json"),
        ]
    )

    root.destroy()

    print(file_path)

    with open(file_path, "r") as file:
        data = json.load(file)
    return data

game_width = 1080
game_height = 720

velocities = {}
colours = {
    "cool_grey": (224, 224, 224),
    "blue": (0, 108, 212),
    "black": (0, 0, 0),
}

pygame.init()

main_button_font = pygame.font.SysFont('calibri', int(43))

load_game_text = main_button_font.render("Load Saved Game", True, colours["black"])
load_game_button = pygame.Rect(216, 216, 648, 108)

create_game_text = main_button_font.render("Create New Game", True, colours["black"])
create_game_button = pygame.Rect(216, 378, 648, 108)

screen = pygame.display.set_mode((game_width, game_height))
pygame.display.set_caption("Pygame Game Creator")
clock = pygame.time.Clock()
game_surface = pygame.Surface((game_width, game_height))

running = True
while running:

    if active_screen["main"]:
        screen.fill(colours["cool_grey"]) # background
        pygame.draw.rect(screen, colours["blue"], load_game_button)
        screen.blit(load_game_text, (252, 251))
        pygame.draw.rect(screen, colours["blue"], create_game_button)
        screen.blit(create_game_text, (252, 385))


        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(load_game_button[0], load_game_button[0] + load_game_button[2]) and mouse_y in range(load_game_button[1], load_game_button[1] + load_game_button[3]):
                        data = load_game_file()
                        if data is not None:

                            # Data is the raw JSON file. This is required to convert from the JSOn file to something that's actually tangible.
                            game_info = convert_to_game(data)
                            print(game_info)
                            active_screen = change_screen("loaded_game", "main", active_screen)

                    if mouse_x in range(create_game_button[0], create_game_button[0] + create_game_button[2]) and mouse_y in range(create_game_button[1], create_game_button[1] + create_game_button[3]):
                        print('create game pressed!')


        # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

    if active_screen["loaded_game"]:
        # bois this is where the fully loaded game should come!


        # Handling exiting the game
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
        

    clock.tick(60)
    pygame.display.flip()