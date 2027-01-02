import copy
import json
import pygame
import pygame_gui
import random
import sys
import time
import tkinter as tk
from tkinter import filedialog
import uuid

"""
Just a weird bug: If you de-focus from the file selector window when loading a file, pygame just... doesn't respond. It assumes the file manager is open but doesn't show it.
Same with Export.

I might have to add a massive function that resets all the moving/scrolling platforms and enemies when a new one is created so I don't have to duplicate code over and over.

- Functionality to rest of object buttons
    - Honestly might just do this. Then I guess more debugging the preview screen overflowing.
    - Work on getting the thingamjigy - scrolling platform final parameter to work.
    - REDO THE SCROLLER INTEPETER BECAUSE ITS PARAMETERS HAVE BEEN FIXED TO MATCH MOVING PLATFORMS'

- Deleting platforms isn't a thing yet.
- Editing current platforms hasn't been formalized, meaning while creating a new game is possible, it's hard to actually edit one.

Additions for later
- Might have to change the ["1"] to a variable that tracks the currently editing level of the editor, this comes with what level is currently being played.
- Edit existing platforms
- Add colour to each platform (to make platforms able to have the same name)
- Add a way to remember previous screens
- Sample games from prior ParkourPro levels
- Organize existing variables related to game state so that it's more organized.


REFERENCES

set_text_scale(scale: float, sub_chunk: TextLineChunkFTFont | None = None)

coin_hitbox(a) to coin_graphic(a) where a can be subbed with either x or y is:
coin_graphic(a) = (coin_hitbox(a) + 7.2

id = uuid.uuid4()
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
def vt_scrolling_platforms(platform, speed, min, max, direction, expressed_cooldown, constant_cooldown, og_platform):
    # direction matters a lot.
    if direction == "up":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.x == -9830000: # used to set the platform outside the map
            platform.bottom = max
            platform.left = og_platform.left
        elif platform.top <= min:
            expressed_cooldown = constant_cooldown
            platform.x = -9830000
        elif min < platform.top < max:
            platform.y -= speed

    if direction == "down":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.x == -9830000:
            platform.top = min
            platform.left = og_platform.left
        elif platform.bottom >= max:
            expressed_cooldown = constant_cooldown
            platform.x = -9830000
        elif min < platform.bottom < max:
            platform.y += speed
    return platform, expressed_cooldown

def hz_scrolling_platforms(platform, speed, min, max, direction, expressed_cooldown, constant_cooldown, og_platform):
    # direction matters a lot.
    if direction == "left":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.y == -9830000:
            platform.right = max
            platform.top = og_platform.top
        elif platform.left <= min:
            expressed_cooldown = constant_cooldown
            platform.y = -9830000
        elif min < platform.left < max:
            platform.x -= speed

    if direction == "right":
        print('RIGHT')
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.y == -9830000:
            platform.left = min
            platform.top = og_platform.top
        elif platform.right >= max:
            expressed_cooldown = constant_cooldown
            platform.y = -9830000
        elif min < platform.right < max:
            platform.x += speed
    return platform, expressed_cooldown

def reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms):
    blocked_left = False
    blocked_right = False
    for velocity in velocities:
        velocities[velocity] = 0
    for i in range(1, len(active_level) + 1):
        if active_level[str(i)]:
            game_info["levels"][str(i)]["player"] = game_info["levels"][str(i)]["og_player"].copy()
            game_info["levels"][str(i)]["enemies"] = copy.deepcopy(game_info["levels"][str(i)]["og_enemies"])
    for platform in og_platforms:
        if platform in moving_platforms:
            moving_platforms[platform] = copy.deepcopy(og_platforms[platform])
        elif platform in moving_lava_platforms:
            moving_lava_platforms[platform][0] = copy.deepcopy(og_platforms[platform][0])
    for platform in og_scroller_platforms:
        if platform in scroller_platforms:
            scroller_platforms[platform][1] = og_scroller_platforms[platform][1].copy()
        elif platform in lava_scroller_platforms:
            lava_scroller_platforms[platform][1] = og_scroller_platforms[platform][1].copy()
    return blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms


def enemy_find_player(enemy, player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, aggro_speed):
    if enemy.x < player.x:
        enemy.x += aggro_speed
        for platform in platforms:
            enemy = check_horizontal_landing(enemy, platforms[platform], "right")
        for platform in moving_platforms:
            enemy = check_horizontal_landing(enemy, moving_platforms[platform][0], "right")
        for lava in lava_platforms:
            enemy = check_horizontal_landing(enemy, lava_platforms[lava], "right")
        for lava in moving_lava_platforms:
            enemy = check_horizontal_landing(enemy, moving_lava_platforms[lava][0], "right")
    elif enemy.x > player.x:
        enemy.x -= aggro_speed
        for platform in platforms:
            enemy = check_horizontal_landing(enemy, platforms[platform], "left")
        for platform in moving_platforms:
            enemy = check_horizontal_landing(enemy, moving_platforms[platform][0], "left")
        for lava in lava_platforms:
            enemy = check_horizontal_landing(enemy, lava_platforms[lava], "left")
        for lava in moving_lava_platforms:
            enemy = check_horizontal_landing(enemy, moving_lava_platforms[lava][0], "left")
    return enemy

def enemy_ambush_player(enemy, player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, ambush_number):
    if ambush_number == 0:
        attack = random.randint(1, 175)
        if attack == 1:
            ambush_number = 1.5 * 60
    elif ambush_number > 0:
        ambush_number -= 1
        if enemy.x < player.x:
            enemy.x += 5.04
            for platform in platforms:
                enemy = check_horizontal_landing(enemy, platforms[platform], "right") # NOTE Adding the horizontal landing to the enemy's default monitoring behaviour will be essential later on
            for platform in moving_platforms:
                enemy = check_horizontal_landing(enemy, moving_platforms[platform][0], "right")
            for lava in lava_platforms:
                enemy = check_horizontal_landing(enemy, lava_platforms[lava], "right")
            for lava in moving_lava_platforms:
                enemy = check_horizontal_landing(enemy, moving_lava_platforms[lava][0], "right")
        elif enemy.x > player.x:
            enemy.x -= 5.04
            for platform in platforms:
                enemy = check_horizontal_landing(enemy, platforms[platform], "left")
            for platform in moving_platforms:
                enemy = check_horizontal_landing(enemy, moving_platforms[platform][0], "left")
            for lava in lava_platforms:
                enemy = check_horizontal_landing(enemy, lava_platforms[lava], "left")
            for lava in moving_lava_platforms:
                enemy = check_horizontal_landing(enemy, moving_lava_platforms[lava][0], "left")
    return enemy, ambush_number



def change_level(active_level):
    for level in active_level:
        if active_level[level]:
            new_level = level + 1
            active_level[level] = False
    active_level[new_level] = True
    return active_level

# Navigation between different screens of the game creator
def change_screen(current, new, active_screen):
    active_screen[current] = False
    active_screen[new] = True
    return active_screen

active_screen = {
    "main": True,

    # Loaded game
    "loaded": False,

    # Create game
    "create": False,

    # Editing game
    "edit": False,

    # In game
    "death": False,
    "pause": False,
    "play": False,
    "win": False,
}


def find_final_level(game_info):
    final_level = 0
    for i in range(1, len(game_info["levels"]) + 1):
        if i > final_level:
            final_level = i
    return final_level

def find_current_level(active_level):
    for level in active_level:
        if active_level[level]:
            return str(level)


def convert_to_game(data, for_preview):
    if for_preview:
        game_info = {
            "game_name": data["game_name"],
            "game_id": data["game_id"],
            "8fd415a027d03cf6828ef1c997dbda14972445a210545af64d2d142c6eaa2dad": True,
            "levels":
            {}
        }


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
                "powerups": {},
                "enemies": {},
                "og_enemies": {},
                "scroller_platforms": {},
                "lava_scroller_platforms": {},
                "og_scroller_platforms": {},
            }

            # SINGLE PARAMETER CONVERTER
            for raw_normal_platform in data["levels"][level]["normal"]:
                name = data["levels"][level]["normal"][raw_normal_platform][0]
                normal_platform = pygame.Rect(data["levels"][level]["normal"][raw_normal_platform][1][0] * PREVIEW_SCALE + 420, data["levels"][level]["normal"][raw_normal_platform][1][1] * PREVIEW_SCALE + 100, data["levels"][level]["normal"][raw_normal_platform][1][2] * PREVIEW_SCALE, data["levels"][level]["normal"][raw_normal_platform][1][3] * PREVIEW_SCALE)
                game_info["levels"][level]["normal"][raw_normal_platform] = [name, normal_platform]

            for raw_bouncy_platform in data["levels"][level]["bouncy"]:
                name = data["levels"][level]["bouncy"][raw_bouncy_platform][0]
                bouncy_platform = pygame.Rect(data["levels"][level]["bouncy"][raw_bouncy_platform][1][0] * PREVIEW_SCALE + 420, data["levels"][level]["bouncy"][raw_bouncy_platform][1][1] * PREVIEW_SCALE + 100, data["levels"][level]["bouncy"][raw_bouncy_platform][1][2] * PREVIEW_SCALE, data["levels"][level]["bouncy"][raw_bouncy_platform][1][3] * PREVIEW_SCALE)
                game_info["levels"][level]["bouncy"][raw_bouncy_platform] = [name, bouncy_platform]

            for raw_lava_platform in data["levels"][level]["lava"]:
                name = data["levels"][level]["lava"][raw_lava_platform][0]
                lava_platform = pygame.Rect(data["levels"][level]["lava"][raw_lava_platform][1][0] * PREVIEW_SCALE + 420, data["levels"][level]["lava"][raw_lava_platform][1][1] * PREVIEW_SCALE + 100, data["levels"][level]["lava"][raw_lava_platform][1][2] * PREVIEW_SCALE, data["levels"][level]["lava"][raw_lava_platform][1][3] * PREVIEW_SCALE)
                game_info["levels"][level]["lava"][raw_lava_platform] = [name, lava_platform]

            game_info["levels"][level]["player"] = pygame.Rect(data["levels"][level]["player"][0] * PREVIEW_SCALE + 420, data["levels"][level]["player"][1] * PREVIEW_SCALE + 100, data["levels"][level]["player"][2] * PREVIEW_SCALE, data["levels"][level]["player"][3] * PREVIEW_SCALE)
            game_info["levels"][level]["og_player"] = pygame.Rect(data["levels"][level]["og_player"][0] * PREVIEW_SCALE + 420, data["levels"][level]["og_player"][1] * PREVIEW_SCALE + 100, data["levels"][level]["og_player"][2] * PREVIEW_SCALE, data["levels"][level]["og_player"][3] * PREVIEW_SCALE)
            game_info["levels"][level]["coin_hitbox"] = pygame.Rect(data["levels"][level]["coin_hitbox"][0] * PREVIEW_SCALE + 420, data["levels"][level]["coin_hitbox"][1] * PREVIEW_SCALE + 100, data["levels"][level]["coin_hitbox"][2] * PREVIEW_SCALE, data["levels"][level]["coin_hitbox"][3] * PREVIEW_SCALE)

            game_info["levels"][level]["coin_graphic"] = [data["levels"][level]["coin_graphic"][0] * PREVIEW_SCALE + 420, data["levels"][level]["coin_graphic"][1] * PREVIEW_SCALE + 100]

            # MULTI PARAMETER CONVERTER
            # NOTE use raw_moving_platform[1][x] where x is where you iterate through the startpoints and endpoints to properly fit them into the preview screen, also make it work for enemies.
            for raw_moving_platform in data["levels"][level]["moving"]:
                moving_platform = pygame.Rect(data["levels"][level]["moving"][raw_moving_platform][1][0] * PREVIEW_SCALE + 420, data["levels"][level]["moving"][raw_moving_platform][1][1] * PREVIEW_SCALE + 100, data["levels"][level]["moving"][raw_moving_platform][1][2] * PREVIEW_SCALE, data["levels"][level]["moving"][raw_moving_platform][1][3] * PREVIEW_SCALE)
                game_info["levels"][level]["moving"][raw_moving_platform] = []
                game_info["levels"][level]["moving"][raw_moving_platform].append(data["levels"][level]["moving"][raw_moving_platform][0])
                game_info["levels"][level]["moving"][raw_moving_platform].append(moving_platform)
                if data["levels"][level]["moving"][raw_moving_platform][2][4] == "horizontal":
                    game_info["levels"][level]["moving"][raw_moving_platform].append([data["levels"][level]["moving"][raw_moving_platform][2][0], data["levels"][level]["moving"][raw_moving_platform][2][1] * PREVIEW_SCALE + 420, data["levels"][level]["moving"][raw_moving_platform][2][2] * PREVIEW_SCALE + 420, data["levels"][level]["moving"][raw_moving_platform][2][3], data["levels"][level]["moving"][raw_moving_platform][2][4]])
                elif data["levels"][level]["moving"][raw_moving_platform][2][4] == "vertical":
                    game_info["levels"][level]["moving"][raw_moving_platform].append([data["levels"][level]["moving"][raw_moving_platform][2][0], data["levels"][level]["moving"][raw_moving_platform][2][1] * PREVIEW_SCALE + 100, data["levels"][level]["moving"][raw_moving_platform][2][2] * PREVIEW_SCALE + 100, data["levels"][level]["moving"][raw_moving_platform][2][3], data["levels"][level]["moving"][raw_moving_platform][2][4]])

            for raw_moving_lava_platform in data["levels"][level]["moving_lava"]:
                moving_lava_platform = pygame.Rect(data["levels"][level]["moving_lava"][raw_moving_lava_platform][1][0] * PREVIEW_SCALE + 420, data["levels"][level]["moving_lava"][raw_moving_lava_platform][1][1] * PREVIEW_SCALE + 100, data["levels"][level]["moving_lava"][raw_moving_lava_platform][1][2] * PREVIEW_SCALE, data["levels"][level]["moving_lava"][raw_moving_lava_platform][1][3] * PREVIEW_SCALE)
                game_info["levels"][level]["moving_lava"][raw_moving_lava_platform] = []
                game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append(data["levels"][level]["moving_lava"][raw_moving_lava_platform][0])
                game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append(moving_lava_platform)
                if data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][4] == "horizontal":
                    game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append([data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][0], data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][1] * PREVIEW_SCALE + 420, data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][2] * PREVIEW_SCALE + 420, data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][3], data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][4]])
                elif data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][4] == "vertical":
                    game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append([data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][0], data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][1] * PREVIEW_SCALE + 100, data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][2] * PREVIEW_SCALE + 100, data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][3], data["levels"][level]["moving_lava"][raw_moving_lava_platform][2][4]])
            
            for raw_og_platform in data["levels"][level]["og"]:
                og_platform = pygame.Rect(data["levels"][level]["og"][raw_og_platform][1][0] * PREVIEW_SCALE + 420, data["levels"][level]["og"][raw_og_platform][1][1] * PREVIEW_SCALE + 100, data["levels"][level]["og"][raw_og_platform][1][2] * PREVIEW_SCALE, data["levels"][level]["og"][raw_og_platform][1][3] * PREVIEW_SCALE)
                game_info["levels"][level]["og"][raw_og_platform] = []
                game_info["levels"][level]["og"][raw_og_platform].append(data["levels"][level]["og"][raw_og_platform][0])
                game_info["levels"][level]["og"][raw_og_platform].append(og_platform)
                if data["levels"][level]["og"][raw_og_platform][2][4] == "horizontal":
                    game_info["levels"][level]["og"][raw_og_platform].append([data["levels"][level]["og"][raw_og_platform][2][0], data["levels"][level]["og"][raw_og_platform][2][1] * PREVIEW_SCALE + 420, data["levels"][level]["og"][raw_og_platform][2][2] * PREVIEW_SCALE + 420, data["levels"][level]["og"][raw_og_platform][2][3], data["levels"][level]["og"][raw_og_platform][2][4]])
                elif data["levels"][level]["og"][raw_og_platform][2][4] == "vertical":
                    game_info["levels"][level]["og"][raw_og_platform].append([data["levels"][level]["og"][raw_og_platform][2][0], data["levels"][level]["og"][raw_og_platform][2][1] * PREVIEW_SCALE + 100, data["levels"][level]["og"][raw_og_platform][2][2] * PREVIEW_SCALE + 100, data["levels"][level]["og"][raw_og_platform][2][3], data["levels"][level]["og"][raw_og_platform][2][4]])
                
            for raw_powerup in data["levels"][level]["powerups"]:
                powerup = pygame.Rect(data["levels"][level]["powerups"][raw_powerup][1][0] * PREVIEW_SCALE + 420, data["levels"][level]["powerups"][raw_powerup][1][1] * PREVIEW_SCALE + 100, data["levels"][level]["powerups"][raw_powerup][1][2] * PREVIEW_SCALE, data["levels"][level]["powerups"][raw_powerup][1][3] * PREVIEW_SCALE)
                game_info["levels"][level]["powerups"][raw_powerup] = []
                game_info["levels"][level]["powerups"][raw_powerup].append(data["levels"][level]["powerups"][raw_powerup][0])
                game_info["levels"][level]["powerups"][raw_powerup].append(powerup)
                game_info["levels"][level]["powerups"][raw_powerup].append(data["levels"][level]["powerups"][raw_powerup][2])

            for raw_enemy in data["levels"][level]["enemies"]:
                enemy = pygame.Rect(data["levels"][level]["enemies"][raw_enemy][1][0], data["levels"][level]["enemies"][raw_enemy][1][1], data["levels"][level]["enemies"][raw_enemy][1][2], data["levels"][level]["enemies"][raw_enemy][1][3])
                game_info["levels"][level]["enemies"][raw_enemy] = []
                game_info["levels"][level]["enemies"][raw_enemy].append(enemy)
                for i in range(1, 5):
                    game_info["levels"][level]["enemies"][raw_enemy].append(data["levels"][level]["enemies"][raw_enemy][i])
                
            for raw_og_enemy in data["levels"][level]["og_enemies"]:
                og_enemy = pygame.Rect(data["levels"][level]["og_enemies"][raw_og_enemy][1][0], data["levels"][level]["og_enemies"][raw_og_enemy][1][1], data["levels"][level]["og_enemies"][raw_og_enemy][1][2], data["levels"][level]["og_enemies"][raw_og_enemy][1][3])
                game_info["levels"][level]["og_enemies"][raw_og_enemy] = []
                game_info["levels"][level]["og_enemies"][raw_og_enemy].append(og_enemy)
                for i in range(1, 5):
                    game_info["levels"][level]["og_enemies"][raw_og_enemy].append(data["levels"][level]["og_enemies"][raw_og_enemy][i])
            
            for raw_scroller_platforms in data["levels"][level]["scroller_platforms"]:
                scroller_platform = pygame.Rect(data["levels"][level]["scroller_platforms"][raw_scroller_platforms][1][0], data["levels"][level]["scroller_platforms"][raw_scroller_platforms][1][1], data["levels"][level]["scroller_platforms"][raw_scroller_platforms][1][2], data["levels"][level]["scroller_platforms"][raw_scroller_platforms][1][3])
                game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms] = []
                game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms].append(scroller_platform)
                for i in range(1, 3):
                    game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms].append(data["levels"][level]["scroller_platforms"][raw_scroller_platforms][i])
                
            for raw_lava_scroller_platforms in data["levels"][level]["lava_scroller_platforms"]:
                lava_scroller_platform = pygame.Rect(data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][1][0], data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][1][1], data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][1][2], data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][1][3])
                game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms] = []
                game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms].append(lava_scroller_platform)
                for i in range(1, 3):
                    game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms].append(data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][i])
                
            for raw_og_scroller_platforms in data["levels"][level]["og_scroller_platforms"]:
                og_scroller_platform = pygame.Rect(data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][1][0], data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][1][1], data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][1][2], data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][1][3])
                game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms] = []
                game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms].append(og_scroller_platform)
                for i in range(1, 3):
                    game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms].append(data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][i])

    if not for_preview:
        game_info = {
            "game_name": data["game_name"],
            "game_id": data["game_id"],
            "8fd415a027d03cf6828ef1c997dbda14972445a210545af64d2d142c6eaa2dad": True,
            "levels":
            {}
        }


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
                "powerups": {},
                "enemies": {},
                "og_enemies": {},
                "scroller_platforms": {},
                "lava_scroller_platforms": {},
                "og_scroller_platforms": {},
            }

            # SINGLE PARAMETER CONVERTER
            for raw_normal_platform in data["levels"][level]["normal"]:
                name = data["levels"][level]["normal"][raw_normal_platform][0]
                normal_platform = pygame.Rect(data["levels"][level]["normal"][raw_normal_platform][1][0], data["levels"][level]["normal"][raw_normal_platform][1][1], data["levels"][level]["normal"][raw_normal_platform][1][2], data["levels"][level]["normal"][raw_normal_platform][1][3])
                game_info["levels"][level]["normal"][raw_normal_platform] = [name, normal_platform]

            for raw_bouncy_platform in data["levels"][level]["bouncy"]:
                name = data["levels"][level]["bouncy"][raw_bouncy_platform][0]
                bouncy_platform = pygame.Rect(data["levels"][level]["bouncy"][raw_bouncy_platform][1][0], data["levels"][level]["bouncy"][raw_bouncy_platform][1][1], data["levels"][level]["bouncy"][raw_bouncy_platform][1][2], data["levels"][level]["bouncy"][raw_bouncy_platform][1][3])
                game_info["levels"][level]["bouncy"][raw_bouncy_platform] = [name, bouncy_platform]

            for raw_lava_platform in data["levels"][level]["lava"]:
                name = data["levels"][level]["lava"][raw_lava_platform][0]
                lava_platform = pygame.Rect(data["levels"][level]["lava"][raw_lava_platform][1][0], data["levels"][level]["lava"][raw_lava_platform][1][1], data["levels"][level]["lava"][raw_lava_platform][1][2], data["levels"][level]["lava"][raw_lava_platform][1][3])
                game_info["levels"][level]["lava"][raw_lava_platform] = [name, lava_platform]

            game_info["levels"][level]["player"] = pygame.Rect(data["levels"][level]["player"][0], data["levels"][level]["player"][1], data["levels"][level]["player"][2], data["levels"][level]["player"][3])
            game_info["levels"][level]["og_player"] = pygame.Rect(data["levels"][level]["og_player"][0], data["levels"][level]["og_player"][1], data["levels"][level]["og_player"][2], data["levels"][level]["og_player"][3])

            game_info["levels"][level]["coin_hitbox"] = pygame.Rect(data["levels"][level]["coin_hitbox"][0], data["levels"][level]["coin_hitbox"][1], data["levels"][level]["coin_hitbox"][2], data["levels"][level]["coin_hitbox"][3])

            game_info["levels"][level]["coin_graphic"] = [data["levels"][level]["coin_graphic"][0], data["levels"][level]["coin_graphic"][1]]

            # MULTI PARAMETER CONVERTER
            for raw_moving_platform in data["levels"][level]["moving"]:
                moving_platform = pygame.Rect(data["levels"][level]["moving"][raw_moving_platform][1][0], data["levels"][level]["moving"][raw_moving_platform][1][1], data["levels"][level]["moving"][raw_moving_platform][1][2], data["levels"][level]["moving"][raw_moving_platform][1][3])
                game_info["levels"][level]["moving"][raw_moving_platform] = []
                game_info["levels"][level]["moving"][raw_moving_platform].append(data["levels"][level]["moving"][raw_moving_platform][0])
                game_info["levels"][level]["moving"][raw_moving_platform].append(moving_platform)
                game_info["levels"][level]["moving"][raw_moving_platform].append(data["levels"][level]["moving"][raw_moving_platform][2])
                
            for raw_moving_lava_platform in data["levels"][level]["moving_lava"]:
                moving_lava_platform = pygame.Rect(data["levels"][level]["moving_lava"][raw_moving_lava_platform][1][0], data["levels"][level]["moving_lava"][raw_moving_lava_platform][1][1], data["levels"][level]["moving_lava"][raw_moving_lava_platform][1][2], data["levels"][level]["moving_lava"][raw_moving_lava_platform][1][3])
                game_info["levels"][level]["moving_lava"][raw_moving_lava_platform] = []
                game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append(data["levels"][level]["moving_lava"][raw_moving_lava_platform][0])
                game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append(moving_lava_platform)
                game_info["levels"][level]["moving_lava"][raw_moving_lava_platform].append(data["levels"][level]["moving_lava"][raw_moving_lava_platform][2])
            
            for raw_og_platform in data["levels"][level]["og"]:
                og_platform = pygame.Rect(data["levels"][level]["og"][raw_og_platform][1][0], data["levels"][level]["og"][raw_og_platform][1][1], data["levels"][level]["og"][raw_og_platform][1][2], data["levels"][level]["og"][raw_og_platform][1][3])
                game_info["levels"][level]["og"][raw_og_platform] = []
                game_info["levels"][level]["og"][raw_og_platform].append(data["levels"][level]["og"][raw_og_platform][0])
                game_info["levels"][level]["og"][raw_og_platform].append(og_platform)
                game_info["levels"][level]["og"][raw_og_platform].append(data["levels"][level]["og"][raw_og_platform][2])

            for raw_powerup in data["levels"][level]["powerups"]:
                powerup = pygame.Rect(data["levels"][level]["powerups"][raw_powerup][1][0], data["levels"][level]["powerups"][raw_powerup][1][1], data["levels"][level]["powerups"][raw_powerup][1][2], data["levels"][level]["powerups"][raw_powerup][1][3])
                game_info["levels"][level]["powerups"][raw_powerup] = []
                game_info["levels"][level]["powerups"][raw_powerup].append(data["levels"][level]["powerups"][raw_powerup][0])
                game_info["levels"][level]["powerups"][raw_powerup].append(powerup)
                game_info["levels"][level]["powerups"][raw_powerup].append(data["levels"][level]["powerups"][raw_powerup][2])

            for raw_enemy in data["levels"][level]["enemies"]:
                enemy = pygame.Rect(data["levels"][level]["enemies"][raw_enemy][0][0], data["levels"][level]["enemies"][raw_enemy][0][1], data["levels"][level]["enemies"][raw_enemy][0][2], data["levels"][level]["enemies"][raw_enemy][0][3])
                game_info["levels"][level]["enemies"][raw_enemy] = []
                game_info["levels"][level]["enemies"][raw_enemy].append(enemy)
                for i in range(1, 5):
                    game_info["levels"][level]["enemies"][raw_enemy].append(data["levels"][level]["enemies"][raw_enemy][i])
                
            for raw_og_enemy in data["levels"][level]["og_enemies"]:
                og_enemy = pygame.Rect(data["levels"][level]["og_enemies"][raw_og_enemy][0][0], data["levels"][level]["og_enemies"][raw_og_enemy][0][1], data["levels"][level]["og_enemies"][raw_og_enemy][0][2], data["levels"][level]["og_enemies"][raw_og_enemy][0][3])
                game_info["levels"][level]["og_enemies"][raw_og_enemy] = []
                game_info["levels"][level]["og_enemies"][raw_og_enemy].append(og_enemy)
                for i in range(1, 5):
                    game_info["levels"][level]["og_enemies"][raw_og_enemy].append(data["levels"][level]["og_enemies"][raw_og_enemy][i])
            
            for raw_scroller_platforms in data["levels"][level]["scroller_platforms"]:
                scroller_platform = pygame.Rect(data["levels"][level]["scroller_platforms"][raw_scroller_platforms][1][0], data["levels"][level]["scroller_platforms"][raw_scroller_platforms][1][1], data["levels"][level]["scroller_platforms"][raw_scroller_platforms][1][2], data["levels"][level]["scroller_platforms"][raw_scroller_platforms][1][3])
                game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms] = []
                game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms].append(data["levels"][level]["scroller_platforms"][raw_scroller_platforms][0])
                game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms].append(scroller_platform)
                for i in range(2, 4):
                    game_info["levels"][level]["scroller_platforms"][raw_scroller_platforms].append(data["levels"][level]["scroller_platforms"][raw_scroller_platforms][i])

            for raw_lava_scroller_platforms in data["levels"][level]["lava_scroller_platforms"]:
                lava_scroller_platform = pygame.Rect(data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][1][0], data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][1][1], data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][1][2], data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][1][3])
                game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms] = []
                game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms].append(data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][0])
                game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms].append(lava_scroller_platform)
                for i in range(2, 4):
                    game_info["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms].append(data["levels"][level]["lava_scroller_platforms"][raw_lava_scroller_platforms][i])
                
            for raw_og_scroller_platforms in data["levels"][level]["og_scroller_platforms"]:
                og_scroller_platform = pygame.Rect(data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][1][0], data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][1][1], data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][1][2], data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][1][3])
                game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms] = []
                game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms].append(data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][0])
                game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms].append(og_scroller_platform)
                for i in range(2, 4):
                    game_info["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms].append(data["levels"][level]["og_scroller_platforms"][raw_og_scroller_platforms][i])

    return game_info


def convert_to_json(game_info):
    data = {
    "game_name": game_info["game_name"],
    "game_id": game_info["game_id"],
    "8fd415a027d03cf6828ef1c997dbda14972445a210545af64d2d142c6eaa2dad": True,
    "levels": {}
    }

    
    for level in game_info["levels"]:
        data["levels"][level] = {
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
            "powerups": {},
            "enemies": {},
            "og_enemies": {},
            "scroller_platforms": {},
            "lava_scroller_platforms": {},
            "og_scroller_platforms": {},
        }


        # SINGLE PARAMETER CONVERTER
        for platform in game_info["levels"][level]["normal"]:
            data["levels"][level]["normal"][platform] = [[]]
            data["levels"][level]["normal"][platform].insert(0, game_info["levels"][level]["normal"][platform][0])
            for i in range(4):
                data["levels"][level]["normal"][platform][1].append(game_info["levels"][level]["normal"][platform][1][i])

        for platform in game_info["levels"][level]["bouncy"]:
            data["levels"][level]["bouncy"][platform] = [[]]
            data["levels"][level]["bouncy"][platform].insert(0, game_info["levels"][level]["bouncy"][platform][0])
            for i in range(4):
                data["levels"][level]["bouncy"][platform][1].append(game_info["levels"][level]["bouncy"][platform][1][i])

        for platform in game_info["levels"][level]["lava"]:
            data["levels"][level]["lava"][platform] = [[]]
            data["levels"][level]["lava"][platform].insert(0, game_info["levels"][level]["lava"][platform][0])
            for i in range(4):
                data["levels"][level]["lava"][platform][1].append(game_info["levels"][level]["lava"][platform][1][i])

        data["levels"][level]["player"] = []
        data["levels"][level]["og_player"] = []
        data["levels"][level]["coin_hitbox"] = []
        for i in range(4):
            data["levels"][level]["player"].append(game_info["levels"][level]["player"][i])
            data["levels"][level]["og_player"].append(game_info["levels"][level]["og_player"][i])
            data["levels"][level]["coin_hitbox"].append(game_info["levels"][level]["coin_hitbox"][i])
        data["levels"][level]["coin_graphic"] = copy.deepcopy(game_info["levels"][level]["coin_graphic"])

        # MULTI PARAMETER CONVERTER
        for platform in game_info["levels"][level]["moving"]:
            data["levels"][level]["moving"][platform] = [[], []]
            data["levels"][level]["moving"][platform].insert(0, game_info["levels"][level]["og"][platform][0])
            for i in range(4):
                data["levels"][level]["moving"][platform][1].append(game_info["levels"][level]["og"][platform][1][i])
            for i in range(5):
                data["levels"][level]["moving"][platform][2].append(game_info["levels"][level]["og"][platform][2][i])
                
        for platform in game_info["levels"][level]["moving_lava"]:
            data["levels"][level]["moving_lava"][platform] = [[], []]
            data["levels"][level]["moving_lava"][platform].insert(0, game_info["levels"][level]["og"][platform][0])
            for i in range(4):
                data["levels"][level]["moving_lava"][platform][1].append(game_info["levels"][level]["og"][platform][1][i])
            for i in range(5):
                data["levels"][level]["moving_lava"][platform][2].append(game_info["levels"][level]["og"][platform][2][i])
                
        for platform in game_info["levels"][level]["og"]:
            data["levels"][level]["og"][platform] = [[], []]
            data["levels"][level]["og"][platform].insert(0, game_info["levels"][level]["og"][platform][0])
            for i in range(4):
                data["levels"][level]["og"][platform][1].append(game_info["levels"][level]["og"][platform][1][i])
            for i in range(5):
                data["levels"][level]["og"][platform][2].append(game_info["levels"][level]["og"][platform][2][i])
                
        for enemy in game_info["levels"][level]["enemies"]:
            data["levels"][level]["enemies"][enemy] = [[], []]
            for i in range(4):
                data["levels"][level]["enemies"][enemy][0].append(game_info["levels"][level]["enemies"][enemy][0][i])
            for i in range(4):
                data["levels"][level]["enemies"][enemy][1].append(game_info["levels"][level]["enemies"][enemy][1][i])
            for i in range(3):
                data["levels"][level]["enemies"][enemy].append(game_info["levels"][level]["enemies"][enemy][2 + i])
                
        for enemy in game_info["levels"][level]["og_enemies"]:
            data["levels"][level]["enemies"][enemy] = [[], []]
            for i in range(4):
                data["levels"][level]["og_enemies"][enemy][0].append(game_info["levels"][level]["og_enemies"][enemy][0][i])
            for i in range(4):
                data["levels"][level]["og_enemies"][enemy][1].append(game_info["levels"][level]["og_enemies"][enemy][1][i])
            for i in range(3):
                data["levels"][level]["og_enemies"][enemy].append(game_info["levels"][level]["og_enemies"][enemy][2 + i])

        for powerup in game_info["levels"][level]["powerups"]:
            data["levels"][level]["powerups"][powerup] = [[]]
            data["levels"][level]["powerups"][powerup].insert(0, game_info["levels"][level]["powerups"][powerup][0])
            for i in range(4):
                data["levels"][level]["powerups"][powerup][1].append(game_info["levels"][level]["powerups"][powerup][1][i])
            data["levels"][level]["powerups"][powerup].append(game_info["levels"][level]["powerups"][powerup][2])

        for scroller in game_info["levels"][level]["scroller_platforms"]:
            data["levels"][level]["scroller_platforms"][scroller] = [[], [], []]
            data["levels"][level]["scroller_platforms"][scroller].insert(0, game_info["levels"][level]["scroller_platforms"][scroller][0])
            for i in range(4):
                data["levels"][level]["scroller_platforms"][scroller][1].append(game_info["levels"][level]["scroller_platforms"][scroller][1][i])
            for i in range(5):
                data["levels"][level]["scroller_platforms"][scroller][2].append(game_info["levels"][level]["scroller_platforms"][scroller][2][i])
            for i in range(2):
                data["levels"][level]["scroller_platforms"][scroller][3].append(game_info["levels"][level]["scroller_platforms"][scroller][3][i])

        for scroller in game_info["levels"][level]["lava_scroller_platforms"]:
            data["levels"][level]["lava_scroller_platforms"][scroller] = [[], [], []]
            data["levels"][level]["lava_scroller_platforms"][scroller].insert(0, game_info["levels"][level]["lava_scroller_platforms"][scroller][0])
            for i in range(4):
                data["levels"][level]["lava_scroller_platforms"][scroller][1].append(game_info["levels"][level]["lava_scroller_platforms"][scroller][1][i])
            for i in range(5):
                data["levels"][level]["lava_scroller_platforms"][scroller][2].append(game_info["levels"][level]["lava_scroller_platforms"][scroller][2][i])
            for i in range(2):
                data["levels"][level]["lava_scroller_platforms"][scroller][3].append(game_info["levels"][level]["lava_scroller_platforms"][scroller][3][i])

        for scroller in game_info["levels"][level]["og_scroller_platforms"]:
            data["levels"][level]["og_scroller_platforms"][scroller] = [[], [], []]
            data["levels"][level]["og_scroller_platforms"][scroller].insert(0, game_info["levels"][level]["og_scroller_platforms"][scroller][0])
            for i in range(4):
                data["levels"][level]["og_scroller_platforms"][scroller][1].append(game_info["levels"][level]["og_scroller_platforms"][scroller][1][i])
            for i in range(5):
                data["levels"][level]["og_scroller_platforms"][scroller][2].append(game_info["levels"][level]["og_scroller_platforms"][scroller][2][i])
            for i in range(2):
                data["levels"][level]["og_scroller_platforms"][scroller][3].append(game_info["levels"][level]["og_scroller_platforms"][scroller][3][i])

    return data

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
    if file_path:
        with open(file_path, "r") as file:
            data = json.load(file)
        if "8fd415a027d03cf6828ef1c997dbda14972445a210545af64d2d142c6eaa2dad" not in data:
            data = "INVALID"


    return data

def save_game_file(data):
    root = tk.Tk()
    root.withdraw()

    file_path = filedialog.asksaveasfilename(
        defaultextension=".json",
        filetypes=[("JSON files", "*.json")],
        title="Save JSON file"
    )

    if file_path:
        with open(file_path, "w") as f:
            json.dump(data, f, indent=4)

    root.destroy()

def create_game_id():
    game_id = 0
    for i in range(11):
        game_id += random.randint(0, 10) * (10 ** i)
    return game_id

def create_platform_id(new_game_info, active_level):
    gen_new_id = True
    while gen_new_id == True:
        id = str(uuid.uuid4())
        for category in new_game_info["levels"][active_level]:
            for platform in new_game_info["levels"][active_level][category]:
                if id != platform:
                    gen_new_id = False
    return id

def sc_create_object():
    show_scpanel = True
    creator_title.show()
    creator_title.set_text("New Stationary Platform")
    sc_name_label.show()
    sc_name_entry.show()
    sc_coordinates_label.show()
    sc_x_label.show()
    sc_x_entry.show()
    sc_y_label.show()
    sc_y_entry.show()
    sc_length_label.show()
    sc_length_entry.show()
    sc_height_label.show()
    sc_height_entry.show()
    sc_create_button.show()

    mc_speed_label.hide()
    mc_speed_entry.hide()
    mc_orientation_label.hide()
    mc_orientation_dropdown.hide()
    mc_direction_label.hide()
    mc_direction_dropdown.hide()
    mc_starting_xy_label.hide()
    mc_starting_xy_entry.hide()
    mc_ending_xy_label.hide()
    mc_ending_xy_entry.hide()
    mc_create_button.hide()

    scrc_cd_label.hide()
    scrc_cd_entry.hide()
    scrc_create_button.hide()

    return show_scpanel

def mc_create_object():
    show_mcpanel = True
    creator_title.show()
    sc_name_label.show()
    sc_name_entry.show()
    sc_coordinates_label.show()
    sc_x_label.show()
    sc_x_entry.show()
    sc_y_label.show()
    sc_y_entry.show()
    sc_length_label.show()
    sc_length_entry.show()
    sc_height_label.show()
    sc_height_entry.show()
    sc_create_button.hide()

    scrc_cd_label.hide()
    scrc_cd_entry.hide()
    scrc_create_button.hide()

    mc_speed_label.show()
    mc_speed_entry.show()
    mc_orientation_label.show()
    mc_orientation_dropdown.show()
    mc_direction_label.show()
    mc_direction_dropdown.show()
    mc_starting_xy_label.show()
    mc_starting_xy_entry.show()
    mc_ending_xy_label.show()
    mc_ending_xy_entry.show()
    mc_create_button.show()
    return show_mcpanel

def scrc_create_object():
    show_scrcpanel = True
    creator_title.show()
    sc_name_label.show()
    sc_name_entry.show()
    sc_coordinates_label.show()
    sc_x_label.show()
    sc_x_entry.show()
    sc_y_label.show()
    sc_y_entry.show()
    sc_length_label.show()
    sc_length_entry.show()
    sc_height_label.show()
    sc_height_entry.show()
    sc_create_button.hide()
    
    mc_speed_label.show()
    mc_speed_entry.show()
    mc_orientation_label.show()
    mc_orientation_dropdown.show()
    mc_direction_label.show()
    mc_direction_dropdown.show()
    mc_starting_xy_label.show()
    mc_starting_xy_entry.show()
    mc_ending_xy_label.show()
    mc_ending_xy_entry.show()
    mc_create_button.hide()

    scrc_cd_label.show()
    scrc_cd_entry.show()
    scrc_create_button.show()

    return show_scrcpanel

def check_sc_error(creator_error):
    creator_error = False
    object_name = sc_name_entry.get_text()
    if object_name.strip() == "":
        error_creating_label.show()
        creator_error = True

    object_x = sc_x_entry.get_text()
    try:
        object_x = float(object_x)
    except ValueError:
        error_creating_label.show()
        creator_error = True


    object_y = sc_y_entry.get_text()
    try:
        object_y = float(object_y)
    except ValueError:
        error_creating_label.show()
        creator_error = True

    object_length = sc_length_entry.get_text()
    try:
        object_length = float(object_length)
    except ValueError:
        error_creating_label.show()
        creator_error = True

    object_height = sc_height_entry.get_text()
    try:
        object_height = float(object_height)
    except ValueError:
        error_creating_label.show()
        creator_error = True

    if not creator_error:
        error_creating_label.hide()

    return creator_error, object_name, object_x, object_y, object_length, object_height

def check_mc_error(creator_error):

    object_speed = mc_speed_entry.get_text()
    try:
        object_speed = float(object_speed)
    except ValueError:
        error_creating_label.show()
        creator_error = True

    starting_xy = mc_starting_xy_entry.get_text()
    try:
        starting_xy = float(starting_xy)
    except ValueError:
        error_creating_label.show()
        creator_error = True

    ending_xy = mc_ending_xy_entry.get_text()
    try:
        ending_xy = float(ending_xy)
    except ValueError:
        error_creating_label.show()
        creator_error = True

    # We don't check creator error here because hiding the creator error could disregard the errors in the sc part of the panel

    return creator_error, object_speed, starting_xy, ending_xy

def check_scrc_error(creator_error):

    cooldown = scrc_cd_entry.get_text()
    try:
        scrolling_cd = float(cooldown) * 60
    except ValueError:
        error_creating_label.show()
        creator_error = True

    return creator_error, scrolling_cd

def hide_sc_panel():
    sc_name_label.hide()
    sc_name_entry.hide()
    sc_coordinates_label.hide()
    sc_x_label.hide()
    sc_x_entry.hide()
    sc_y_label.hide()
    sc_y_entry.hide()
    sc_length_label.hide()
    sc_length_entry.hide()
    sc_height_label.hide()
    sc_height_entry.hide()
    sc_create_button.hide()
    creator_title.hide()
    show_scpanel = False
    return show_scpanel

def hide_mc_panel():
    mc_speed_label.hide()
    mc_speed_entry.hide()
    mc_orientation_label.hide()
    mc_orientation_dropdown.hide()
    mc_direction_label.hide()
    mc_direction_dropdown.hide()
    mc_starting_xy_label.hide()
    mc_starting_xy_entry.hide()
    mc_ending_xy_label.hide()
    mc_ending_xy_entry.hide()
    creator_title.hide()
    mc_create_button.hide()
    show_mcpanel = False
    return show_mcpanel

def hide_scrc_panel():
    scrc_cd_label.hide()
    scrc_cd_entry.hide()
    creator_title.hide()
    scrc_create_button.hide()
    show_scrcpanel = False
    return show_scrcpanel

game_width = 1080
game_height = 720

velocities = {}
colours = {
    "maroon": (171, 0, 0),
    "red": (255, 0, 0),
    "lava": (173, 30, 0),
    "orange": (255, 130, 18),
    "orange_brown": (153, 81, 0),
    "golden_yellow": (255, 159, 0),
    "light_yellow": (255, 243, 208),
    "lime_green": (95, 255, 0),
    "green": (0, 135, 6),
    "cyan": (0, 255, 242),
    "skyblue": (0, 184, 255),
    "royal_blue": (42, 116, 255),
    "blue": (0, 108, 212),
    "navy_blue": (0, 15, 135),
    "purple": (118, 0, 255),
    "magenta": (240, 0, 255),
    
    
    "black": (0, 0, 0),
    "dark_navy": (7, 0, 77),
    "grey": (150, 150, 150),
    "cool_grey": (224, 224, 224),
    "white": (255, 255, 255),
}
active_skin = {
    "green": True,
}


pygame.init()

screen = pygame.display.set_mode((game_width, game_height))
pygame.display.set_caption("Pygame Game Creator")
clock = pygame.time.Clock()
game_surface = pygame.Surface((game_width, game_height))

## Play Screen Umbrella STARTS

# FOR GENERAL USE
p_main_font = pygame.font.SysFont('calibri', int(50.4))
back_button_font = pygame.font.SysFont('calibri', 25)
p_button_font = pygame.font.SysFont('calibri', 35)
playagain_text = p_button_font.render("Play Again", True, colours["black"])
quit_text = p_button_font.render("Quit", True, colours["black"])
nextlevel_text = p_button_font.render("Next Level", True, colours["black"])
restart_text = p_button_font.render("Restart", True, colours["black"])
resume_text = p_button_font.render("Resume", True, colours["black"])

# Win Screen
w_main_text = p_main_font.render("You Win!", True, colours["black"])
w_playagain_button = pygame.Rect(216, 468, 167.76, 72)
w_quit_button = pygame.Rect(456.12, 468, 167.76, 72)
w_nextlevel_button = pygame.Rect(696.24, 468, 167.76, 72)
finished_game_text = p_main_font.render("You beat the game!", True, colours["black"])

# Death Screen
d_main_text = p_main_font.render("You Died!", True, colours["black"])
death_screen = pygame.Rect(144, 144, 792, 432)
d_playagain_button = pygame.Rect(215, 468, 300, 72)
d_quit_button = pygame.Rect(565, 468, 300, 72)

# Pause Button + Screen
p_main_text = p_main_font.render("Game Paused", True, colours["black"])
pause_button = pygame.Rect(1036.8, 7.2, 36, 36)
pause_button_shape1 = pygame.Rect(1047.6, 14.4, 3.6, 21.6)
pause_button_shape2 = pygame.Rect(1058.4, 14.4, 3.6, 21.6)

## Play Screen Umbrella ENDS


# Main Screen
main_button_font = pygame.font.SysFont('calibri', int(43))
main_title_text = p_main_font.render("Pygame Level Editor", True, colours["black"])
load_game_text = main_button_font.render("Load Saved Game", True, colours["black"])
load_game_button = pygame.Rect(216, 216, 648, 108)
create_game_text = main_button_font.render("Create New Game", True, colours["black"])
create_game_button = pygame.Rect(216, 378, 648, 108)

errors_font = pygame.font.SysFont('calibri', 25)
invalid_json_text = errors_font.render("Invalid JSON format.", True, colours["maroon"])
show_json_error = False


# Create Screen
create_title_text = p_main_font.render("Create New Game", True, colours["black"])
create_label_font = pygame.font.SysFont('calibri', 28)
create_gamename_label = create_label_font.render("Enter game name:", True, colours["black"])
manager_create = pygame_gui.UIManager((1080, 720))


gui_create_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(390, 550, 300, 100),
    text="Create Game",
    manager=manager_create
)

game_name_input = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(480, 250, 250, 50),
    manager=manager_create
)


show_emptygamename_error = False
empty_gamename_text = errors_font.render("Game name cannot be empty.", True, colours["maroon"])

"""
label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(300, 150, 200, 40),
    text="Enter your name:",
    manager=manager
)
"""

""" MIGHT BE USED FOR COLOURS BUT THAT'S IT
slider = pygame_gui.elements.UIHorizontalSlider(
    relative_rect=pygame.Rect(300, 300, 200, 30),
    start_value=50,
    value_range=(0, 100),
    manager=manager
)
"""

# Edit Screen

manager_edit = pygame_gui.UIManager((1080, 720))

PREVIEW_SCALE = 0.592592593
preview_panel = pygame.Rect(420, 100, 640, 426.66) # note that it has to be proportional to 1080x720.

platforms_panel = pygame.Rect(0, 100, 200, 620)
show_platformspanel = False

edit_back_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 0, 125, 50),
    text="Back",
    manager=manager_edit
)
add_platform_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(135, 0, 125, 50),
    text="Add Platform",
    manager=manager_edit,
)
exit_platforms_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 70, 30, 30),
    text="x",
    manager=manager_edit,
    visible=False,
)
edit_player_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(270, 0, 125, 50),
    text="Edit Player",
    manager=manager_edit,
)
edit_coin_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(405, 0, 125, 50),
    text="Edit Coin",
    manager=manager_edit,
)
run_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(540, 0, 125, 50),
    text="Run",
    manager=manager_edit,
)
export_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(675, 0, 125, 50),
    text="Export",
    manager=manager_edit,
)


playercoin_panel = pygame.Rect(210, 55, 200, 120)
show_playerpanel = False
show_coinpanel = False

playercoin_title = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(220, 60, 100, 30),
    text="Editing []",
    manager=manager_edit,
    visible=False,
)
playercoin_x_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(220, 80, 100, 30),
    text="X-coordinate:",
    manager=manager_edit,
    visible=False,
)
playercoin_x_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(330, 80, 70, 30),
    manager=manager_edit,
    visible=False,
)
playercoin_y_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(220, 110, 100, 30),
    text="Y-coordinate:",
    manager=manager_edit,
    visible=False,
)
playercoin_y_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(330, 110, 70, 30),
    manager=manager_edit,
    visible=False,
)
playercoin_save_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(250, 140, 50, 30),
    text="Save",
    manager=manager_edit,
    visible=False,
)

creating_object = None

platforms_section = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(25, 100, 150, 25),
    text="Platforms",
    manager=manager_edit,
    visible=False,
)
stationary_platform_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 125, 100, 50),
    text="Stationary",
    manager=manager_edit,
    visible=False,
)
bouncy_platform_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(100, 125, 100, 50),
    text="Bouncy",
    manager=manager_edit,
    visible=False,
)
moving_platform_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 175, 100, 50),
    text="Moving",
    manager=manager_edit,
    visible=False,
)
scrolling_platform_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(100, 175, 100, 50),
    text="Scrolling",
    manager=manager_edit,
    visible=False,
)


lava_section = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(25, 250, 150, 25),
    text="Lava",
    manager=manager_edit,
    visible=False,
)
stationary_lava_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 275, 100, 50),
    text="Stationary",
    manager=manager_edit,
    visible=False,
)
moving_lava_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(100, 275, 100, 50),
    text="Moving",
    manager=manager_edit,
    visible=False,
)
scrolling_lava_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 325, 100, 50),
    text="Scrolling",
    manager=manager_edit,
    visible=False,
)

powerups_section = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(25, 400, 150, 25),
    text="Powerups",
    manager=manager_edit,
    visible=False,
)
jumpboost_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 425, 100, 50),
    text="Jump Boost",
    manager=manager_edit,
    visible=False,
)
speedboost_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(100, 425, 100, 50),
    text="Speed Boost",
    manager=manager_edit,
    visible=False,
)

"""
enemies_section = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(25, 500, 150, 25),
    text="Enemies",
    manager=manager_edit,
    visible=False,
)
normal_enemy_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 525, 100, 50),
    text="Normal",
    manager=manager_edit,
    visible=False,
)
jumping_enemy_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(100, 525, 100, 50),
    text="Jumping",
    manager=manager_edit,
    visible=False,
)
ambush_enemy_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 575, 100, 50),
    text="Ambush",
    manager=manager_edit,
    visible=False,
)
bosst1_enemy_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(100, 575, 100, 50),
    text="Boss (Tier 1)",
    manager=manager_edit,
    visible=False,
)
bosst2_enemy_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(0, 625, 100, 50),
    text="Boss (Tier 2)",
    manager=manager_edit,
    visible=False,
)
"""

error_creating_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(210, 180, 160, 30),
    text="Error Creating Platform",
    manager=manager_edit,
    visible=False,
)

creator_error = False
sc_panel = pygame.Rect(200, 180, 200, 320)
show_scpanel = False

# NOTE sc stands for 'stationary-creator'
creator_title = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(200, 170, 200, 100),
    text="Creating [stationary]",
    manager=manager_edit,
    visible=False,
)
sc_name_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(200, 230, 100, 50),
    text="Name: ",
    manager=manager_edit,
    visible=False,
)
sc_name_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(210, 270, 180, 30),
    manager=manager_edit,
    visible=False,
)
sc_coordinates_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(200, 270, 200, 100),
    text="Coordinates from top-left",
    manager=manager_edit,
    visible=False,
)
sc_x_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(220, 330, 20, 20),
    text="x: ",
    manager=manager_edit,
    visible=False,
)
sc_x_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(240, 330, 60, 30),
    manager=manager_edit,
    visible=False,
)
sc_y_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(310, 330, 20, 20),
    text="y: ",
    manager=manager_edit,
    visible=False,
)
sc_y_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(330, 330, 60, 30),
    manager=manager_edit,
    visible=False,
)
sc_length_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(220, 370, 60, 20),
    text="Length: ",
    manager=manager_edit,
    visible=False,
)
sc_length_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(290, 370, 80, 30),
    manager=manager_edit,
    visible=False,
)
sc_height_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(220, 410, 60, 20),
    text="Height: ",
    manager=manager_edit,
    visible=False,
)
sc_height_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(290, 410, 80, 30),
    manager=manager_edit,
    visible=False,
)
sc_create_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(230, 450, 100, 30),
    text="Create",
    manager=manager_edit,
    visible=False,
)



enemies_creator_title = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(200, 200, 200, 100),
    text="Editing [enemy]",
    manager=manager_edit,
    visible=False,
)
"""
- monitoring range (x1 to x2, y1 to y2) 
- starting movement (left or right)
- dropdown for type of enemy
"""


mc_panel = pygame.Rect(200, 180, 200, 520)
show_mcpanel = False

# NOTE mc stands for 'moving-creator'
mc_speed_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(220, 450, 55, 20),
    text="Speed: ",
    manager=manager_edit,
    visible=False,
)
mc_speed_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(305, 440, 80, 30),
    manager=manager_edit,
    visible=False,
)
mc_orientation_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(210, 480, 85, 20),
    text="Orientation:",
    manager=manager_edit,
    visible=False,
)
mc_orientation_dropdown = pygame_gui.elements.UIDropDownMenu(
    options_list=["horizontal", "vertical"],
    starting_option="horizontal",
    relative_rect=pygame.Rect(295, 480, 95, 30),
    manager=manager_edit,
    visible=False,
)
mc_orientation = "horizontal"

mc_direction_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(210, 520, 70, 20),
    text="Direction: ",
    manager=manager_edit,
    visible=False,
)
mc_direction_dropdown = pygame_gui.elements.UIDropDownMenu(
    options_list=["left", "right"],
    starting_option="left",
    relative_rect=pygame.Rect(295, 520, 70, 30),
    manager=manager_edit,
    visible=False,
)
mc_direction = "left"

mc_starting_xy_label = pygame_gui.elements.UILabel( # dont trust these relative coords man
    relative_rect=pygame.Rect(210, 560, 100, 30),
    text="Starting x:",
    manager=manager_edit,
    visible=False,
)
mc_starting_xy_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(305, 560, 60, 30),
    manager=manager_edit,
    visible=False
)
mc_ending_xy_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(210, 590, 100, 30),
    text="Ending x:",
    manager=manager_edit,
    visible=False,
)
mc_ending_xy_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(305, 590, 60, 30),
    manager=manager_edit,
    visible=False
)
mc_create_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(235, 625, 100, 30),
    text="Create",
    manager=manager_edit,
    visible=False,
)

# NOTE scrc stands for 'scrolling-creator'
scrc_panel = pygame.Rect(200, 180, 200, 580)
show_scrcpanel = False

scrc_cd_label = pygame_gui.elements.UILabel(
    relative_rect=pygame.Rect(210, 620, 165, 30),
    text="Cooldown before reset:",
    manager=manager_edit,
    visible=False,
)
scrc_cd_entry = pygame_gui.elements.UITextEntryLine(
    relative_rect=pygame.Rect(275, 645, 60, 30),
    manager=manager_edit,
    visible=False
)
scrc_create_button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(250, 675, 100, 30),
    text="Create",
    manager=manager_edit,
    visible=False,
)

"""
A few types of edit boxes:
- Stationary (normal, lava, bouncy, maybe powerups, maybe coin, maybe player)
- Enemies (will have to look into parameters to see if they're all the same)
- Moving (normal, lava)
- Scrolling (normal, lava)
"""



# Loaded Screen
loaded_title_text = p_main_font.render("Successfully Loaded Game!", True, colours["black"])
back_text = back_button_font.render("Back", True, colours["black"])
back_button = pygame.Rect(30, 30, 170, 60)
play_game_text = main_button_font.render("Play Game", True, colours["black"])
play_game_button = pygame.Rect(216, 216, 648, 108)
edit_game_text = main_button_font.render("Edit Game", True, colours["black"])
edit_game_button = pygame.Rect(216, 378, 648, 108)



running = True
blocked_left = False
blocked_right = False

while running:
    if active_screen["main"]:
        screen.fill(colours["skyblue"]) # background
        screen.blit(main_title_text, (325, 100))
        pygame.draw.rect(screen, colours["blue"], load_game_button)
        screen.blit(load_game_text, (370, 251))
        pygame.draw.rect(screen, colours["blue"], create_game_button)
        screen.blit(create_game_text, (370, 405))
        if show_json_error:
            screen.blit(invalid_json_text, (load_game_button[0], load_game_button[1] + load_game_button[3] + 20))

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(load_game_button[0], load_game_button[0] + load_game_button[2]) and mouse_y in range(load_game_button[1], load_game_button[1] + load_game_button[3]):
                        data = load_game_file()
                        if data is not None:
                            if data == "INVALID":
                                show_json_error = True
                            else:
                                show_json_error = False
                                active_screen = change_screen("main", "loaded", active_screen)
                                
                                # Data is the raw JSON file. This is required to convert from the JSON file to something that's actually tangible.
                                game_info = convert_to_game(data, False)
                                preview_dict = convert_to_game(data, True)

                    if mouse_x in range(create_game_button[0], create_game_button[0] + create_game_button[2]) and mouse_y in range(create_game_button[1], create_game_button[1] + create_game_button[3]):
                        active_screen = change_screen("main", "create", active_screen)

        # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

    if active_screen["create"]:
        screen.fill(colours["skyblue"]) # background
        screen.blit(create_title_text, (325, 100))
        screen.blit(create_gamename_label, (250, 260))
        pygame.draw.rect(screen, colours["royal_blue"], back_button)
        screen.blit(back_text, (40, 47))

        if show_emptygamename_error:
            screen.blit(empty_gamename_text, (480, 300))

        time_delta = clock.tick(60) / 1000.0
        manager_create.update(time_delta)
        manager_create.draw_ui(screen)

        
        for event in pygame.event.get():

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(back_button[0], back_button[0] + back_button[2]) and mouse_y in range(back_button[1], back_button[1] + back_button[3]):
                        active_screen = change_screen("create", "main", active_screen)
                        show_json_error = False
                        show_emptygamename_error = False

            # Handle GUI events
            manager_create.process_events(event)
            # Update GUI
            manager_create.update(time_delta)
            # Draw GUI
            manager_create.draw_ui(screen)

            
            # Detect button clicks
            if event.type == pygame_gui.UI_BUTTON_PRESSED:
                if event.ui_element == gui_create_button:
                    game_name = game_name_input.get_text()
                    if game_name.strip() == "":
                        show_emptygamename_error = True
                    else:
                        # Set up new dictionary to prepare
                        game_id = create_game_id()
                        new_game_info = {
                            "game_name": game_name,
                            "game_id": game_id,
                            "8fd415a027d03cf6828ef1c997dbda14972445a210545af64d2d142c6eaa2dad": True,
                            "levels": {
                                "1": {
                                    "normal": {},
                                    "bouncy": {},
                                    "moving": {},
                                    "moving_lava": {},
                                    "lava": {},
                                    "og": {},
                                    "player": pygame.Rect(120, 120, 18, 18),
                                    "og_player": pygame.Rect(120, 120, 18, 18),
                                    "coin_hitbox": pygame.Rect(920, 680, 14.4, 14.4),
                                    "coin_graphic": [927.2, 687.2],
                                    "powerups": {},
                                    "enemies": {},
                                    "og_enemies": {},
                                    "scroller_platforms": {},
                                    "lava_scroller_platforms": {},
                                    "og_scroller_platforms": {}
                                    }
                                }
                            }
                        preview_dict = {
                            "game_name": game_name,
                            "game_id": game_id,
                            "8fd415a027d03cf6828ef1c997dbda14972445a210545af64d2d142c6eaa2dad": True,
                            "levels": {
                                "1": {
                                    "normal": {},
                                    "bouncy": {},
                                    "moving": {},
                                    "moving_lava": {},
                                    "lava": {},
                                    "og": {},
                                    "player": pygame.Rect(120 * PREVIEW_SCALE + 420, 120 * PREVIEW_SCALE + 100, 18 * PREVIEW_SCALE, 18 * PREVIEW_SCALE),
                                    "og_player": pygame.Rect(120 * PREVIEW_SCALE + 420, 120 * PREVIEW_SCALE + 100, 18 * PREVIEW_SCALE, 18 * PREVIEW_SCALE),
                                    "coin_hitbox": pygame.Rect(920 * PREVIEW_SCALE + 420, 680 * PREVIEW_SCALE + 100, 14.4 * PREVIEW_SCALE, 14.4 * PREVIEW_SCALE),
                                    "coin_graphic": [927.2 * PREVIEW_SCALE + 420, 687.2 * PREVIEW_SCALE + 100],
                                    "powerups": {},
                                    "enemies": {},
                                    "og_enemies": {},
                                    "scroller_platforms": {},
                                    "lava_scroller_platforms": {},
                                    "og_scroller_platforms": {}
                                    }
                                }
                            }
                        
                        active_screen = change_screen("create", "edit", active_screen)
                        show_emptygamename_error = False

            # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()




    if active_screen["edit"]:
        screen.fill(colours["skyblue"]) # background

        pygame.draw.rect(screen, colours["navy_blue"], preview_panel)

        
        platforms = preview_dict["levels"]["1"]["normal"]
        bouncy_platforms = preview_dict["levels"]["1"]["bouncy"]
        moving_platforms = preview_dict["levels"]["1"]["moving"]
        og_platforms = preview_dict["levels"]["1"]["og"].copy()
        player = preview_dict["levels"]["1"]["player"]
        coin_hitbox = preview_dict["levels"]["1"]["coin_hitbox"]
        coin_graphic = preview_dict["levels"]["1"]["coin_graphic"]
        lava_platforms = preview_dict["levels"]["1"]["lava"].copy()
        moving_lava_platforms = preview_dict["levels"]["1"]["moving_lava"]
        powerups = preview_dict["levels"]["1"]["powerups"]
        enemies = preview_dict["levels"]["1"]["enemies"]
        og_enemies = preview_dict["levels"]["1"]["og_enemies"]
        scroller_platforms = preview_dict["levels"]["1"]["scroller_platforms"]
        lava_scroller_platforms = preview_dict["levels"]["1"]["lava_scroller_platforms"]
        og_scroller_platforms = preview_dict["levels"]["1"]["og_scroller_platforms"]

         # gotta modify their coords after
        for platform in platforms:
            pygame.draw.rect(screen, colours["orange_brown"], platforms[platform][1])
        for lava in lava_platforms:
            pygame.draw.rect(screen, colours["lava"], lava_platforms[lava][1])
        for platform in bouncy_platforms:
            pygame.draw.rect(screen, colours["golden_yellow"], bouncy_platforms[platform][1])
        for platform in moving_platforms:
            pygame.draw.rect(screen, colours["orange_brown"], moving_platforms[platform][1])

            if moving_platforms[platform][2][4] == "horizontal":
                moving_platforms[platform][1], moving_platforms[platform][2][3] = hz_moving_platforms(moving_platforms[platform][1], moving_platforms[platform][2][0], moving_platforms[platform][2][1], moving_platforms[platform][2][2], moving_platforms[platform][2][3])
            if moving_platforms[platform][2][4] == "vertical":
                moving_platforms[platform][1], moving_platforms[platform][2][3] = vt_moving_platforms(moving_platforms[platform][1], moving_platforms[platform][2][0], moving_platforms[platform][2][1], moving_platforms[platform][2][2], moving_platforms[platform][2][3])


        for platform in moving_lava_platforms:
            pygame.draw.rect(screen, colours["lava"], moving_lava_platforms[platform][1])
            
            if moving_lava_platforms[platform][2][4] == "horizontal":
                moving_lava_platforms[platform][1], moving_lava_platforms[platform][2][3] = hz_moving_platforms(moving_lava_platforms[platform][1], moving_lava_platforms[platform][2][0], moving_lava_platforms[platform][2][1], moving_lava_platforms[platform][2][2], moving_lava_platforms[platform][2][3])
            
            if moving_lava_platforms[platform][2][4] == "vertical":
                moving_lava_platforms[platform][1], moving_lava_platforms[platform][2][3] = vt_moving_platforms(moving_lava_platforms[platform][1], moving_lava_platforms[platform][2][0], moving_lava_platforms[platform][2][1], moving_lava_platforms[platform][2][2], moving_lava_platforms[platform][2][3])




        for colour in active_skin:
            if active_skin[colour]:
                pygame.draw.rect(screen, colours[colour], player)
        pygame.draw.circle(screen, colours["golden_yellow"], coin_graphic, 7.2)

        for powerup in powerups:
            if powerups[powerup][2] == "speedboost":
                pygame.draw.rect(screen, colours["orange"], powerups[powerup][1])
            elif powerups[powerup][2] == "jumpboost":
                pygame.draw.rect(screen, colours["lime_green"], powerups[powerup][1])


        if show_platformspanel:
            pygame.draw.rect(screen, colours["dark_navy"], platforms_panel)
        if show_scpanel:
            pygame.draw.rect(screen, colours["navy_blue"], sc_panel)
        if show_mcpanel:
            pygame.draw.rect(screen, colours["navy_blue"], mc_panel)
        if show_scrcpanel:
            pygame.draw.rect(screen, colours["navy_blue"], scrc_panel)
        if show_playerpanel:
            pygame.draw.rect(screen, colours["navy_blue"], playercoin_panel)
        if show_coinpanel:
            pygame.draw.rect(screen, colours["navy_blue"], playercoin_panel)

        time_delta = clock.tick(60) / 1000.0
        manager_edit.update(time_delta)
        manager_edit.draw_ui(screen)

        
        for event in pygame.event.get():

            # Handle GUI events
            manager_edit.process_events(event)


            # Update GUI
            manager_edit.update(time_delta)

            # Draw GUI
            manager_edit.draw_ui(screen)

            # Detect dropdownmenu changes
            if event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
                if event.ui_element == mc_orientation_dropdown:
                    if event.text == "horizontal":
                        mc_direction_dropdown.kill() 
                        mc_direction_dropdown = pygame_gui.elements.UIDropDownMenu(
                            options_list=["left", "right"],
                            starting_option="left",
                            relative_rect=pygame.Rect(295, 520, 70, 30),
                            manager=manager_edit,
                        )
                        mc_starting_xy_label.set_text("Starting x")
                        mc_ending_xy_label.set_text("Ending x")
                        mc_direction = "left"
                    elif event.text == "vertical":
                        mc_direction_dropdown.kill() 
                        mc_direction_dropdown = pygame_gui.elements.UIDropDownMenu(
                            options_list=["up", "down"],
                            starting_option="up",
                            relative_rect=pygame.Rect(295, 520, 70, 30),
                            manager=manager_edit,
                        )
                        mc_starting_xy_label.set_text("Starting y")
                        mc_ending_xy_label.set_text("Ending y")
                        mc_direction = "up"
                    mc_orientation = event.text
                if event.ui_element == mc_direction_dropdown:
                    mc_direction = event.text
            
            # Detect button clicks
            if event.type == pygame_gui.UI_BUTTON_PRESSED:
                if event.ui_element == edit_back_button:
                    active_screen = change_screen("edit", "main", active_screen)
                    show_json_error = False
                    show_emptygamename_error = False

                if event.ui_element == edit_player_button:
                    show_playerpanel = not show_playerpanel
                    show_coinpanel = False
                    if show_playerpanel:
                        playercoin_title.show()
                        playercoin_title.set_text("Editing Player")
                        playercoin_x_label.show()
                        playercoin_x_entry.show()
                        playercoin_y_label.show()
                        playercoin_y_entry.show()
                        playercoin_save_button.show()
                    else:
                        playercoin_title.hide()
                        playercoin_x_label.hide()
                        playercoin_x_entry.hide()
                        playercoin_y_label.hide()
                        playercoin_y_entry.hide()
                        playercoin_save_button.hide()
                if event.ui_element == edit_coin_button:
                    show_playerpanel = False
                    show_coinpanel = not show_coinpanel
                    if show_coinpanel:
                        playercoin_title.show()
                        playercoin_title.set_text("Editing Coin")
                        playercoin_x_label.show()
                        playercoin_x_entry.show()
                        playercoin_y_label.show()
                        playercoin_y_entry.show()
                        playercoin_save_button.show()
                    else:
                        playercoin_title.hide()
                        playercoin_x_label.hide()
                        playercoin_x_entry.hide()
                        playercoin_y_label.hide()
                        playercoin_y_entry.hide()
                        playercoin_save_button.hide()

                if event.ui_element == playercoin_save_button: # actually edits coin location
                    object_x = float(playercoin_x_entry.get_text())
                    object_y = float(playercoin_y_entry.get_text())

                    if show_playerpanel:
                        new_game_info["levels"]["1"]["player"] = pygame.Rect(float(object_x), float(object_y), 18, 18)
                        new_game_info["levels"]["1"]["og_player"] = pygame.Rect(float(object_x), float(object_y), 18, 18)
                        preview_dict["levels"]["1"]["player"] = pygame.Rect(float(object_x) * PREVIEW_SCALE + 420, float(object_y) * PREVIEW_SCALE + 100, 18 * PREVIEW_SCALE, 18 * PREVIEW_SCALE)   
                        preview_dict["levels"]["1"]["og_player"] = pygame.Rect(float(object_x) * PREVIEW_SCALE + 420, float(object_y) * PREVIEW_SCALE + 100, 18 * PREVIEW_SCALE, 18 * PREVIEW_SCALE)      
                        show_playerpanel = False
                    if show_coinpanel:
                        new_game_info["levels"]["1"]["coin_hitbox"] = pygame.Rect(float(object_x), float(object_y), 14.4, 14.4)
                        new_game_info["levels"]["1"]["coin_graphic"] = (float(object_x) + 7.2, float(object_y) + 7.2)
                        preview_dict["levels"]["1"]["coin_hitbox"] = pygame.Rect(float(object_x) * PREVIEW_SCALE + 420, float(object_y) * PREVIEW_SCALE + 100, 14.4 * PREVIEW_SCALE, 14.4 * PREVIEW_SCALE)   
                        preview_dict["levels"]["1"]["coin_graphic"] = ((float(object_x) + 7.2) * PREVIEW_SCALE + 420, (float(object_y) + 7.2) * PREVIEW_SCALE + 100)
                        show_coinpanel = False
                        
                    
                    playercoin_title.hide()
                    playercoin_x_label.hide()
                    playercoin_x_entry.hide()
                    playercoin_y_label.hide()
                    playercoin_y_entry.hide()
                    playercoin_save_button.hide()

                if event.ui_element == run_button:
                    game_info = copy.deepcopy(new_game_info)
                    active_screen = change_screen("edit", "play", active_screen)

                    # Gotta load some other dictionaries before actually loading the game
                    active_level = {}
                    for level in game_info["levels"]:
                        active_level[level] = False
                    active_level["1"] = True
                    velocities = {"player": 0,}
                    for enemy in game_info["levels"]["1"]["enemies"]:
                        velocities[enemy] = 0
                    start_time = time.time()
                    elapsed_time = 0
                    active_speed_boost = 0
                    active_jump_boost = 0
                    move_speed = 3.6
                    jump_strength = 8.64
                    bot_jump_strength = 8.64
                    gravity = 0.72

                    for i in range(1, len(active_level) + 1):
                        if active_level[str(i)]:
                            platforms = game_info["levels"][str(i)]["normal"]
                            bouncy_platforms = game_info["levels"][str(i)]["bouncy"]
                            moving_platforms = game_info["levels"][str(i)]["moving"]
                            og_platforms = game_info["levels"][str(i)]["og"].copy()
                            player = game_info["levels"][str(i)]["player"]
                            coin_hitbox = game_info["levels"][str(i)]["coin_hitbox"]
                            coin_graphic = game_info["levels"][str(i)]["coin_graphic"]
                            lava_platforms = game_info["levels"][str(i)]["lava"].copy()
                            moving_lava_platforms = game_info["levels"][str(i)]["moving_lava"]
                            powerups = game_info["levels"][str(i)]["powerups"]
                            enemies = game_info["levels"][str(i)]["enemies"]
                            og_enemies = game_info["levels"][str(i)]["og_enemies"]
                            scroller_platforms = game_info["levels"][str(i)]["scroller_platforms"]
                            lava_scroller_platforms = game_info["levels"][str(i)]["lava_scroller_platforms"]
                            og_scroller_platforms = game_info["levels"][str(i)]["og_scroller_platforms"]

                    blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)


                if event.ui_element == export_button:
                    game_info = copy.deepcopy(new_game_info)
                    data = convert_to_json(game_info)
                    save_game_file(data)

                if event.ui_element == add_platform_button:
                    show_platformspanel = True

                    platforms_section.show()
                    stationary_platform_button.show()
                    bouncy_platform_button.show()
                    moving_platform_button.show()
                    scrolling_platform_button.show()

                    lava_section.show()
                    stationary_lava_button.show()
                    moving_lava_button.show()
                    scrolling_lava_button.show()

                    powerups_section.show()
                    speedboost_button.show()
                    jumpboost_button.show()

                    """
                    enemies_section.show()
                    normal_enemy_button.show()
                    jumping_enemy_button.show()
                    ambush_enemy_button.show()
                    bosst1_enemy_button.show()
                    bosst2_enemy_button.show()
                    """

                    exit_platforms_button.show()
                if event.ui_element == exit_platforms_button:
                    show_platformspanel = False
                    
                    platforms_section.hide()
                    stationary_platform_button.hide()
                    bouncy_platform_button.hide()
                    moving_platform_button.hide()
                    scrolling_platform_button.hide()

                    lava_section.hide()
                    stationary_lava_button.hide()
                    moving_lava_button.hide()
                    scrolling_lava_button.hide()

                    powerups_section.hide()
                    speedboost_button.hide()
                    jumpboost_button.hide()

                    """
                    enemies_section.hide()
                    normal_enemy_button.hide()
                    jumping_enemy_button.hide()
                    ambush_enemy_button.hide()
                    bosst1_enemy_button.hide()
                    bosst2_enemy_button.hide()
                    """

                    exit_platforms_button.hide()


                if event.ui_element == stationary_platform_button:
                    show_scpanel = sc_create_object()
                    creating_object = "stationary_platform_button"
                    creator_title.set_text("New Stationary Platform")
                
                if event.ui_element == bouncy_platform_button:
                    show_scpanel = sc_create_object()
                    creating_object = "bouncy_platform_button"
                    creator_title.set_text("New Bouncy Platform")
                
                if event.ui_element == stationary_lava_button:
                    show_scpanel = sc_create_object()
                    creating_object = "stationary_lava_button"
                    creator_title.set_text("New Lava Platform")
                
                if event.ui_element == jumpboost_button:
                    show_scpanel = sc_create_object()
                    creating_object = "jumpboost_button"
                    creator_title.set_text("New Jumpboost Powerup")
                
                if event.ui_element == speedboost_button:
                    show_scpanel = sc_create_object()
                    creating_object = "speedboost_button"
                    creator_title.set_text("New Speedboost Powerup")

                if event.ui_element == moving_platform_button:
                    show_mcpanel = mc_create_object()

                    creating_object = "moving_platform_button"
                    creator_title.set_text("New Moving Platform")

                if event.ui_element == moving_lava_button:
                    show_mcpanel = mc_create_object()

                    creating_object = "moving_lava_button" 
                    creator_title.set_text("New Moving Lava")

                if event.ui_element == scrolling_platform_button:
                    show_scrcpanel = scrc_create_object()

                    creating_object = "scrolling_platform_button"
                    creator_title.set_text("New Scrolling Platform")

                if event.ui_element == scrolling_lava_button:
                    show_scrcpanel = scrc_create_object()

                    creating_object = "scrolling_lava_button"
                    creator_title.set_text("New Scrolling Lava")
                    
                if event.ui_element == sc_create_button: 
                    creator_error, object_name, object_x, object_y, object_length, object_height = check_sc_error(creator_error)
                    if not creator_error:
                        id = create_platform_id(new_game_info, "1")
                        if creating_object == "stationary_platform_button":
                            new_game_info["levels"]["1"]["normal"][id] = [object_name, pygame.Rect(object_x, object_y, object_length, object_height)]
                            preview_dict["levels"]["1"]["normal"][id] = [object_name, pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE)]
                        if creating_object == "bouncy_platform_button":
                            new_game_info["levels"]["1"]["bouncy"][id] = [object_name, pygame.Rect(object_x, object_y, object_length, object_height)]
                            preview_dict["levels"]["1"]["bouncy"][id] = [object_name, pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE)]
                        if creating_object == "stationary_lava_button":
                            new_game_info["levels"]["1"]["lava"][id] = [object_name, pygame.Rect(object_x, object_y, object_length, object_height)]
                            preview_dict["levels"]["1"]["lava"][id] = [object_name, pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE)]
                        if creating_object == "jumpboost_button":
                            new_game_info["levels"]["1"]["powerups"][id] = [object_name, pygame.Rect(object_x, object_y, object_length, object_height), "jumpboost"]
                            preview_dict["levels"]["1"]["powerups"][id] = [object_name, pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE), "jumpboost"]
                        if creating_object == "speedboost_button":
                            new_game_info["levels"]["1"]["powerups"][id] = [object_name, pygame.Rect(object_x, object_y, object_length, object_height), "speedboost"]
                            preview_dict["levels"]["1"]["powerups"][id] = [object_name, pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE), "speedboost"]
                        show_scpanel = hide_sc_panel()


                if event.ui_element == mc_create_button:
                    creator_error, object_name, object_x, object_y, object_length, object_height = check_sc_error(creator_error)
                    creator_error, object_speed, starting_xy, ending_xy = check_mc_error(creator_error)

                    if not creator_error:
                        object_orientation = mc_orientation
                        object_direction = mc_direction
                        id = create_platform_id(new_game_info, "1")
                        if creating_object == "moving_platform_button":
                            new_game_info["levels"]["1"]["moving"][id] = []
                            new_game_info["levels"]["1"]["moving"][id].append(object_name)
                            new_game_info["levels"]["1"]["moving"][id].append(pygame.Rect(object_x, object_y, object_length, object_height))
                            new_game_info["levels"]["1"]["moving"][id].append([object_speed, starting_xy, ending_xy, object_direction, object_orientation])

                            preview_dict["levels"]["1"]["moving"][id] = []
                            preview_dict["levels"]["1"]["moving"][id].append(object_name)
                            preview_dict["levels"]["1"]["moving"][id].append(pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE))
                            if object_orientation == "horizontal":
                                preview_dict["levels"]["1"]["moving"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 420, ending_xy * PREVIEW_SCALE + 420, object_direction, object_orientation])                            
                            elif object_orientation == "vertical":
                                preview_dict["levels"]["1"]["moving"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 100, ending_xy * PREVIEW_SCALE + 100, object_direction, object_orientation])
                        
                        elif creating_object == "moving_lava_button":
                            new_game_info["levels"]["1"]["moving_lava"][id] = []
                            new_game_info["levels"]["1"]["moving_lava"][id].append(object_name)
                            new_game_info["levels"]["1"]["moving_lava"][id].append(pygame.Rect(object_x, object_y, object_length, object_height))
                            new_game_info["levels"]["1"]["moving_lava"][id].append([object_speed, starting_xy, ending_xy, object_direction, object_orientation])
                            
                            preview_dict["levels"]["1"]["moving_lava"][id] = []
                            preview_dict["levels"]["1"]["moving_lava"][id].append(object_name)
                            preview_dict["levels"]["1"]["moving_lava"][id].append(pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE))
                            if object_orientation == "horizontal":
                                preview_dict["levels"]["1"]["moving_lava"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 420, ending_xy * PREVIEW_SCALE + 420, object_direction, object_orientation])                            
                            elif object_orientation == "vertical":
                                preview_dict["levels"]["1"]["moving_lava"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 100, ending_xy * PREVIEW_SCALE + 100, object_direction, object_orientation])
                        
                        new_game_info["levels"]["1"]["og"][id] = []
                        new_game_info["levels"]["1"]["og"][id].append(object_name)
                        new_game_info["levels"]["1"]["og"][id].append(pygame.Rect(object_x, object_y, object_length, object_height))
                        new_game_info["levels"]["1"]["og"][id].append([object_speed, starting_xy, ending_xy, object_direction, object_orientation])
                        preview_dict["levels"]["1"]["og"][id] = []
                        preview_dict["levels"]["1"]["og"][id].append(object_name)
                        preview_dict["levels"]["1"]["og"][id].append(pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE))
                        if new_game_info["levels"]["1"]["og"][id][2][4] == "horizontal":
                            preview_dict["levels"]["1"]["og"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 420, ending_xy * PREVIEW_SCALE + 420, object_direction, object_orientation])
                        elif new_game_info["levels"]["1"]["og"][id][2][4] == "vertical":
                            preview_dict["levels"]["1"]["og"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 100, ending_xy * PREVIEW_SCALE + 100, object_direction, object_orientation])

                        # Resetting other moving platforms
                        for platform in preview_dict["levels"]["1"]["og"]:
                            if platform in preview_dict["levels"]["1"]["moving"]:
                                preview_dict["levels"]["1"]["moving"][platform][1] = copy.deepcopy(preview_dict["levels"]["1"]["og"][platform][1])
                                preview_dict["levels"]["1"]["moving"][platform][2][3] = copy.deepcopy(preview_dict["levels"]["1"]["og"][platform][2][3])
                            elif platform in preview_dict["levels"]["1"]["moving_lava"]:
                                preview_dict["levels"]["1"]["moving_lava"][platform][1] = copy.deepcopy(preview_dict["levels"]["1"]["og"][platform][1])
                                preview_dict["levels"]["1"]["moving_lava"][platform][2][3] = copy.deepcopy(preview_dict["levels"]["1"]["og"][platform][2][3]) 
                        show_scpanel = hide_sc_panel()
                        show_mcpanel = hide_mc_panel()
                        show_scrcpanel = hide_scrc_panel()

                if event.ui_element == scrc_create_button:
                    # A Scrolling platform has four independent parameters: its name, its coordinates and dimensions, its movement properties (speed, start/endpoint, dir/orien),
                    # and the cooldown information. The cooldowns are stored in a list [a, b] where the first element is the expressed cooldown (actively tracks how much time is left
                    # before it can reset), whereas the second element is the constant cooldown (declares the number of seconds* for what a full cooldown lasts). The constant cooldown
                    # doesn't change. *Not sure whether the cooldown is measured in seconds, x/60 seconds, or per milisecond.
                    creator_error, object_name, object_x, object_y, object_length, object_height = check_sc_error(creator_error)
                    creator_error, object_speed, starting_xy, ending_xy = check_mc_error(creator_error)
                    creator_error, scrolling_cd = check_scrc_error(creator_error)

                    if not creator_error:
                        object_orientation = mc_orientation
                        object_direction = mc_direction
                        id = create_platform_id(new_game_info, "1")
                        if creating_object == "scrolling_platform_button":
                            new_game_info["levels"]["1"]["scroller_platforms"][id] = []
                            new_game_info["levels"]["1"]["scroller_platforms"][id].append(object_name)
                            new_game_info["levels"]["1"]["scroller_platforms"][id].append(pygame.Rect(object_x, object_y, object_length, object_height))
                            new_game_info["levels"]["1"]["scroller_platforms"][id].append([object_speed, starting_xy, ending_xy, object_direction, object_orientation])
                            new_game_info["levels"]["1"]["scroller_platforms"][id].append([0, scrolling_cd])

                            preview_dict["levels"]["1"]["scroller_platforms"][id] = []
                            preview_dict["levels"]["1"]["scroller_platforms"][id].append(object_name)
                            preview_dict["levels"]["1"]["scroller_platforms"][id].append(pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE))
                            if new_game_info["levels"]["1"]["scroller_platforms"][id][2][4] == "horizontal":
                                preview_dict["levels"]["1"]["scroller_platforms"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 420, ending_xy * PREVIEW_SCALE + 420, object_direction, object_orientation])
                            elif new_game_info["levels"]["1"]["scroller_platforms"][id][2][4] == "vertical":
                                preview_dict["levels"]["1"]["scroller_platforms"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 100, ending_xy * PREVIEW_SCALE + 100, object_direction, object_orientation])
                            preview_dict["levels"]["1"]["scroller_platforms"][id].append([0, scrolling_cd])

                        elif creating_object == "scrolling_lava_button":
                            new_game_info["levels"]["1"]["lava_scroller_platforms"][id] = []
                            new_game_info["levels"]["1"]["lava_scroller_platforms"][id].append(object_name)
                            new_game_info["levels"]["1"]["lava_scroller_platforms"][id].append(pygame.Rect(object_x, object_y, object_length, object_height))
                            new_game_info["levels"]["1"]["lava_scroller_platforms"][id].append([object_speed, starting_xy, ending_xy, object_direction, object_orientation])
                            new_game_info["levels"]["1"]["lava_scroller_platforms"][id].append([0, scrolling_cd])

                            preview_dict["levels"]["1"]["lava_scroller_platforms"][id] = []
                            preview_dict["levels"]["1"]["lava_scroller_platforms"][id].append(object_name)
                            preview_dict["levels"]["1"]["lava_scroller_platforms"][id].append(pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE))
                            if new_game_info["levels"]["1"]["lava_scroller_platforms"][id][2][4] == "horizontal":
                                preview_dict["levels"]["1"]["lava_scroller_platforms"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 420, ending_xy * PREVIEW_SCALE + 420, object_direction, object_orientation])
                            elif new_game_info["levels"]["1"]["lava_scroller_platforms"][id][2][4] == "vertical":
                                preview_dict["levels"]["1"]["lava_scroller_platforms"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 100, ending_xy * PREVIEW_SCALE + 100, object_direction, object_orientation])
                            preview_dict["levels"]["1"]["scroller_platforms"][id].append([0, scrolling_cd])

                        new_game_info["levels"]["1"]["og_scroller_platforms"][id] = []
                        new_game_info["levels"]["1"]["og_scroller_platforms"][id].append(object_name)
                        new_game_info["levels"]["1"]["og_scroller_platforms"][id].append(pygame.Rect(object_x, object_y, object_length, object_height))
                        new_game_info["levels"]["1"]["og_scroller_platforms"][id].append([object_speed, starting_xy, ending_xy, object_direction, object_orientation])
                        new_game_info["levels"]["1"]["og_scroller_platforms"][id].append([0, scrolling_cd])
                        preview_dict["levels"]["1"]["og_scroller_platforms"][id] = []
                        preview_dict["levels"]["1"]["og_scroller_platforms"][id].append(object_name)
                        preview_dict["levels"]["1"]["og_scroller_platforms"][id].append(pygame.Rect(object_x * PREVIEW_SCALE + 420, object_y * PREVIEW_SCALE + 100, object_length * PREVIEW_SCALE, object_height * PREVIEW_SCALE))
                        if new_game_info["levels"]["1"]["og_scroller_platforms"][id][2][4] == "horizontal":
                            preview_dict["levels"]["1"]["og_scroller_platforms"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 420, ending_xy * PREVIEW_SCALE + 420, object_direction, object_orientation])
                        elif new_game_info["levels"]["1"]["og_scroller_platforms"][id][2][4] == "vertical":
                            preview_dict["levels"]["1"]["og_scroller_platforms"][id].append([object_speed, starting_xy * PREVIEW_SCALE + 100, ending_xy * PREVIEW_SCALE + 100, object_direction, object_orientation])
                        preview_dict["levels"]["1"]["og_scroller_platforms"][id].append([0, scrolling_cd])

                        # Resetting other scrolling platforms
                        for platform in preview_dict["levels"]["1"]["og_scroller_platforms"]:
                            if platform in preview_dict["levels"]["1"]["scroller_platforms"]:
                                preview_dict["levels"]["1"]["scroller_platforms"][platform][1] = copy.deepcopy(preview_dict["levels"]["1"]["og_scroller_platforms"][platform][1])
                                preview_dict["levels"]["1"]["scroller_platforms"][platform][3] = copy.deepcopy([0, preview_dict["levels"]["1"]["og_scroller_platforms"][platform][3][1]])
                            elif platform in preview_dict["levels"]["1"]["lava_scroller_platforms"]:
                                preview_dict["levels"]["1"]["lava_scroller_platforms"][platform][1] = copy.deepcopy(preview_dict["levels"]["1"]["og_scroller_platforms"][platform][1])
                                preview_dict["levels"]["1"]["lava_scroller_platforms"][platform][3] = copy.deepcopy([0, preview_dict["levels"]["1"]["og_scroller_platforms"][platform][3][1]]) 

                    

        # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()


    if active_screen["loaded"]:
        screen.fill(colours["skyblue"]) # background
        screen.blit(loaded_title_text, (270, 100))
        pygame.draw.rect(screen, colours["royal_blue"], back_button)
        screen.blit(back_text, (40, 47))
        pygame.draw.rect(screen, colours["blue"], play_game_button)
        screen.blit(play_game_text, (420, 251))
        pygame.draw.rect(screen, colours["blue"], edit_game_button)
        screen.blit(edit_game_text, (420, 405))

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(back_button[0], back_button[0] + back_button[2]) and mouse_y in range(back_button[1], back_button[1] + back_button[3]):
                        active_screen = change_screen("loaded", "main", active_screen)
                        show_edit_error = False
                        show_json_error = False
                        show_emptygamename_error = False
                    if mouse_x in range(play_game_button[0], play_game_button[0] + play_game_button[2]) and mouse_y in range(play_game_button[1], play_game_button[1] + play_game_button[3]):
                        show_json_error = False
                        show_emptygamename_error = False
                        active_screen = change_screen("loaded", "play", active_screen)

                        # Gotta load some other dictionaries before actually loading the game
                        active_level = {}
                        for level in game_info["levels"]:
                            active_level[level] = False
                        active_level["1"] = True
                        velocities = {"player": 0,}
                        for enemy in game_info["levels"]["1"]["enemies"]:
                            velocities[enemy] = 0
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                        move_speed = 3.6
                        jump_strength = 8.64
                        bot_jump_strength = 8.64
                        gravity = 0.72

                        for i in range(1, len(active_level) + 1):
                            if active_level[str(i)]:
                                platforms = game_info["levels"][str(i)]["normal"]
                                bouncy_platforms = game_info["levels"][str(i)]["bouncy"]
                                moving_platforms = game_info["levels"][str(i)]["moving"]
                                og_platforms = game_info["levels"][str(i)]["og"].copy()
                                player = game_info["levels"][str(i)]["player"]
                                coin_hitbox = game_info["levels"][str(i)]["coin_hitbox"]
                                coin_graphic = game_info["levels"][str(i)]["coin_graphic"]
                                lava_platforms = game_info["levels"][str(i)]["lava"].copy()
                                moving_lava_platforms = game_info["levels"][str(i)]["moving_lava"]
                                powerups = game_info["levels"][str(i)]["powerups"]
                                enemies = game_info["levels"][str(i)]["enemies"]
                                og_enemies = game_info["levels"][str(i)]["og_enemies"]
                                scroller_platforms = game_info["levels"][str(i)]["scroller_platforms"]
                                lava_scroller_platforms = game_info["levels"][str(i)]["lava_scroller_platforms"]
                                og_scroller_platforms = game_info["levels"][str(i)]["og_scroller_platforms"]

                        blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)

                    if mouse_x in range(edit_game_button[0], edit_game_button[0] + edit_game_button[2]) and mouse_y in range(edit_game_button[1], edit_game_button[1] + edit_game_button[3]):
                        new_game_info = copy.deepcopy(game_info)
                        active_screen = change_screen("loaded", "edit", active_screen)
        
        # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
    
    if active_screen["death"]:
        pygame.draw.rect(screen, colours["light_yellow"], death_screen)
        screen.blit(d_main_text, (432, 198))
        pygame.draw.rect(screen, colours["royal_blue"], d_playagain_button)
        screen.blit(playagain_text, (285, 487.4))
        pygame.draw.rect(screen, colours["red"], d_quit_button)
        screen.blit(quit_text, (680, 487.4))
        active_speed_boost = 0
        active_jump_boost = 0

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(int(d_playagain_button[0]), int(d_playagain_button[0]) + int(d_playagain_button[2])) and mouse_y in range(int(d_playagain_button[1]), int(d_playagain_button[1]) + int(d_playagain_button[3])):
                        active_screen = change_screen("death", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                    if mouse_x in range(int(d_quit_button[0]), int(d_quit_button[0]) + int(d_quit_button[2])) and mouse_y in range(int(d_quit_button[1]), int(d_quit_button[1]) + int(d_quit_button[3])):
                        active_screen = change_screen("death", "loaded", active_screen)
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

        
    if active_screen["pause"]:
        pygame.draw.rect(screen, colours["light_yellow"], death_screen)
        screen.blit(p_main_text, (432, 198))
        pygame.draw.rect(screen, colours["royal_blue"], w_playagain_button)
        screen.blit(restart_text, (241, 486))
        pygame.draw.rect(screen, colours["red"], w_quit_button)
        screen.blit(quit_text, (503, 486))
        pygame.draw.rect(screen, colours["green"], w_nextlevel_button)
        screen.blit(resume_text, (717.024, 486))

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(w_playagain_button[0], w_playagain_button[0] + w_playagain_button[2]) and mouse_y in range(w_playagain_button[1], w_playagain_button[1] + w_playagain_button[3]):
                        active_screen = change_screen("pause", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                    if mouse_x in range(w_quit_button[0], w_quit_button[0] + w_quit_button[2]) and mouse_y in range(w_quit_button[1], w_quit_button[1] + w_quit_button[3]):
                        active_screen = change_screen("pause", "loaded", active_screen)
                    if mouse_x in range(w_nextlevel_button[0], w_nextlevel_button[0] + w_nextlevel_button[2]) and mouse_y in range(w_nextlevel_button[1], w_nextlevel_button[1] + w_nextlevel_button[3]):
                        active_screen = change_screen("pause", "play", active_screen)
                        start_time = time.time()
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
    
    if active_screen["win"]:
        time_font = pygame.font.SysFont('calibri', int(18))
        time_text = time_font.render(f"Beaten in {elapsed_time:.2f} seconds", True, colours["black"])
        for i in range(1, len(active_level) + 1):
                pygame.draw.circle(screen, colours["navy_blue"], game_info["levels"][str(i)]["coin_graphic"], 7.2)
        for colour in active_skin:
            if active_skin[colour]:
                pygame.draw.rect(screen, colours[colour], player)

        # Using death screen features just for convenience. May change later.
        pygame.draw.rect(screen, colours["light_yellow"], death_screen)
        screen.blit(time_text, (442, 270))
        final_level = find_final_level(game_info)
        current_level = find_current_level(active_level)

        if final_level != int(current_level):
            screen.blit(w_main_text, (432, 198))
            pygame.draw.rect(screen, colours["royal_blue"], w_playagain_button)
            screen.blit(restart_text, (241, 486))
            pygame.draw.rect(screen, colours["red"], w_quit_button)
            screen.blit(quit_text, (503, 486))
            pygame.draw.rect(screen, colours["green"], w_nextlevel_button)
            screen.blit(resume_text, (717.024, 486))
        if final_level == int(current_level):
            screen.blit(finished_game_text, (342, 198))
            pygame.draw.rect(screen, colours["royal_blue"], d_playagain_button)
            screen.blit(playagain_text, (285, 487.4))
            pygame.draw.rect(screen, colours["red"], d_quit_button)
            screen.blit(quit_text, (680, 487.4))

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # Left click
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(int(w_playagain_button[0]), int(w_playagain_button[0] + w_playagain_button[2])) and mouse_y in range(int(w_playagain_button[1]), int(w_playagain_button[1] + w_playagain_button[3])) and final_level != int(current_level):
                        active_screen = change_screen("win", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                    if mouse_x in range(int(w_quit_button[0]), int(w_quit_button[0] + w_quit_button[2])) and mouse_y in range(int(w_quit_button[1]), int(w_quit_button[1] + w_quit_button[3])) and final_level != int(current_level):
                        active_screen = change_screen("win", "loaded", active_screen)
                    if mouse_x in range(int(w_nextlevel_button[0]), int(w_nextlevel_button[0] + w_nextlevel_button[2])) and mouse_y in range(int(w_nextlevel_button[1]), int(w_nextlevel_button[1] + w_nextlevel_button[3])) and final_level != int(current_level):
                        active_level = change_level(active_level)
                        active_screen = change_screen("win", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                    if mouse_x in range(int(d_playagain_button[0]), int(d_playagain_button[0] + d_playagain_button[2])) and mouse_y in range(int(d_playagain_button[1]), int(d_playagain_button[1] + d_playagain_button[3])) and final_level == int(current_level):
                        active_screen = change_screen("win", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                    if mouse_x in range(int(d_quit_button[0]), int(d_quit_button[0] + d_quit_button[2])) and mouse_y in range(int(d_quit_button[1]), int(d_quit_button[1] + d_quit_button[3])) and final_level == int(current_level):
                        active_screen = change_screen("win", "loaded", active_screen)
            # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()


    if active_screen["play"]:
        screen.fill(colours["navy_blue"]) # default background

        for i in range(1, len(active_level) + 1):
            if active_level[str(i)]:
                platforms = game_info["levels"][str(i)]["normal"]
                bouncy_platforms = game_info["levels"][str(i)]["bouncy"]
                moving_platforms = game_info["levels"][str(i)]["moving"]
                og_platforms = game_info["levels"][str(i)]["og"].copy()
                player = game_info["levels"][str(i)]["player"]
                coin_hitbox = game_info["levels"][str(i)]["coin_hitbox"]
                coin_graphic = game_info["levels"][str(i)]["coin_graphic"]
                lava_platforms = game_info["levels"][str(i)]["lava"].copy()
                moving_lava_platforms = game_info["levels"][str(i)]["moving_lava"]
                powerups = game_info["levels"][str(i)]["powerups"]
                enemies = game_info["levels"][str(i)]["enemies"]
                og_enemies = game_info["levels"][str(i)]["og_enemies"]
                scroller_platforms = game_info["levels"][str(i)]["scroller_platforms"]
                lava_scroller_platforms = game_info["levels"][str(i)]["lava_scroller_platforms"]
                og_scroller_platforms = game_info["levels"][str(i)]["og_scroller_platforms"]

        player.y -= velocities["player"]
        for enemy in enemies:
            enemies[enemy][0].y -= velocities[enemy]

            
        grounded = {"player": False}
        for enemy in game_info["levels"]["1"]["enemies"]:
            grounded[enemy] = False

        
        if active_speed_boost > 0:
            active_speed_boost -= 1
            move_speed = 7.2
        else:
            move_speed = 3.6

        if active_jump_boost > 0:
            active_jump_boost -= 1
            jump_strength = 12.96
        else:
            jump_strength = 8.64

        for platform in platforms:
            player, velocities["player"], landed = check_vertical_landing(player, platforms[platform][1], velocities["player"])
            if landed:
                grounded["player"] = True
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], platforms[platform][1], velocities[enemy])
                if landed:
                    grounded[enemy] = True

        for platform in moving_platforms:
            player, velocities["player"], landed = check_vertical_landing(player, moving_platforms[platform][1], velocities["player"])
            if landed:
                grounded["player"] = True
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], moving_platforms[platform][0], velocities[enemy])
                if landed:
                    grounded[enemy] = True

        for platform in scroller_platforms:
            player, velocities["player"], landed = check_vertical_landing(player, scroller_platforms[platform][1], velocities["player"])
            if landed:
                grounded["player"] = True
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], scroller_platforms[platform][1], velocities[enemy])
                if landed:
                    grounded[enemy] = True 


        for platform in bouncy_platforms:
            if player.colliderect(bouncy_platforms[platform][1]):
                velocities["player"] = 12.24
                grounded["player"] = False
            for enemy in enemies:
                if enemies[enemy][0].colliderect(bouncy_platforms[platform][1]):
                    velocities[enemy] = 12.24
                    grounded[enemy] = False


        for lava in lava_platforms:
            for enemy in enemies:
                if enemies[enemy][0].colliderect(lava_platforms[lava]):
                    enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], lava_platforms[lava][1], velocities[enemy])
                    if landed:
                        grounded[enemy] = True

        for lava in moving_lava_platforms:
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], moving_lava_platforms[lava][0], velocities[enemy])
                if landed:
                    grounded[enemy] = True

        for lava in lava_scroller_platforms:
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], lava_scroller_platforms[lava][1], velocities[enemy])


        for powerup in powerups:
            if player.colliderect(powerups[powerup][1]):
                if powerups[powerup][2] == "speedboost":
                    active_speed_boost = 300
                elif powerups[powerup][2] == "jumpboost":
                    active_jump_boost = 300


        for enemy in enemies:
            if player.x in range(int(enemies[enemy][1][0]), int(enemies[enemy][1][1])) and player.y in range(int(enemies[enemy][1][2]), int(enemies[enemy][1][3])):
                if enemies[enemy][3] == "normal":
                    enemies[enemy][0] = enemy_find_player(enemies[enemy][0], player, platforms[1], moving_platforms, lava_platforms, moving_lava_platforms, 2.16)
                elif enemies[enemy][3] == "jumping":
                    enemies[enemy][0] = enemy_find_player(enemies[enemy][0], player, platforms[1], moving_platforms, lava_platforms, moving_lava_platforms, 2.016)
                elif enemies[enemy][3] == "bosst1":
                    enemies[enemy][0] = enemy_find_player(enemies[enemy][0], player, platforms[1], moving_platforms, lava_platforms, moving_lava_platforms, 3.6)
                elif enemies[enemy][3] == "ambush":
                    enemies[enemy][0], enemies[enemy][4] = enemy_ambush_player(enemies[enemy][0], player, platforms[1], moving_platforms, lava_platforms, moving_lava_platforms, enemies[enemy][4])
                    if enemies[enemy][4] == 0:
                        if enemies[enemy][2] == "left":
                            if enemies[enemy][0].left <= enemies[enemy][1][0]:
                                enemies[enemy][2] = "right"
                            else:
                                enemies[enemy][0].x -= 0.72
                        if enemies[enemy][2] == "right":
                            if enemies[enemy][0].right >= enemies[enemy][1][1]:
                                enemies[enemy][2] = "left"
                            else:
                                enemies[enemy][0].x += 0.72
                    elif enemies[enemy][4] > 0:
                        if grounded[enemy]:
                            velocities[enemy] += bot_jump_strength
                            grounded[enemy] = False
                elif enemies[enemy][3] == "bosst2":
                    enemies[enemy][0] = enemy_find_player(enemies[enemy][0], player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, 8.64)
                    if grounded[enemy]:
                        velocities[enemy] += bot_jump_strength
                        grounded[enemy] = False
            else:
                if enemies[enemy][2] == "left":
                    if enemies[enemy][0].left <= enemies[enemy][1][0]:
                        enemies[enemy][2] = "right"
                    else:
                        enemies[enemy][0].x -= 0.72
                if enemies[enemy][2] == "right":
                    if enemies[enemy][0].right >= enemies[enemy][1][1]:
                        enemies[enemy][2] = "left"
                    else:
                        enemies[enemy][0].x += 0.72
            if enemies[enemy][3] == "jumping":
                random_number = random.randint(1, 200)
                if random_number == 1:
                    if grounded[enemy]:
                        velocities[enemy] += bot_jump_strength
                        grounded[enemy] = False
            if enemies[enemy][3] == "bosst1":
                random_number = random.randint(1, 75)
                if random_number == 1:
                    if grounded[enemy]:
                        velocities[enemy] += bot_jump_strength
                        grounded[enemy] = False

            if player.colliderect(enemies[enemy][0]):
                active_screen = change_screen("play", "death", active_screen)

        if not grounded["player"]:
            velocities["player"] -= gravity
        for enemy in enemies:
            if not grounded[enemy]:
                velocities[enemy] -= gravity

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                    if grounded["player"]:
                        velocities["player"] += jump_strength
                        grounded["player"] = False
                if event.key == pygame.K_r:
                    blocked_left, blocked_right, velocities, active_level, game_info, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, game_info, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                    start_time = time.time()
                    elapsed_time = 0
                    active_speed_boost = 0
                    active_jump_boost = 0
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(pause_button[0], pause_button[0] + pause_button[2]) and mouse_y in range(pause_button[1], pause_button[1] + pause_button[3]):
                        active_screen = change_screen("play", "pause", active_screen)
                        end_time = time.time()
                        elapsed_time += (end_time - start_time)

        
        # Get the state of all keys
        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            player.x -= move_speed
            for platform in platforms:
                player = check_horizontal_landing(player, platforms[platform][1], "left")
            for platform in moving_platforms:
                player = check_horizontal_landing(player, moving_platforms[platform][1], "left")
            for platform in scroller_platforms:
                player = check_horizontal_landing(player, scroller_platforms[platform][1], "left")
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            player.x += move_speed
            for platform in platforms:
                player = check_horizontal_landing(player, platforms[platform][1], "right")
            for platform in moving_platforms:
                player = check_horizontal_landing(player, moving_platforms[platform][1], "right")
            for platform in scroller_platforms:
                player = check_horizontal_landing(player, scroller_platforms[platform][1], "right")

        if player.colliderect(coin_hitbox):
            active_screen = change_screen("play", "win", active_screen)
            end_time = time.time()
            elapsed_time += end_time - start_time
        for lava in lava_platforms:
            if player.colliderect(lava_platforms[lava][1]):
                active_screen = change_screen("play", "death", active_screen)
        for lava in moving_lava_platforms:
            if player.colliderect(moving_lava_platforms[lava][0]):
                active_screen = change_screen("play", "death", active_screen)


        # Different for every level
        for platform in platforms:
            pygame.draw.rect(screen, colours["orange_brown"], platforms[platform][1])
        for lava in lava_platforms:
            pygame.draw.rect(screen, colours["lava"], lava_platforms[lava][1])
        for platform in bouncy_platforms:
            pygame.draw.rect(screen, colours["golden_yellow"], bouncy_platforms[platform][1])
        for platform in moving_platforms:
            pygame.draw.rect(screen, colours["orange_brown"], moving_platforms[platform][1])
            if moving_platforms[platform][2][4] == "horizontal":
                moving_platforms[platform][1], moving_platforms[platform][2][3] = hz_moving_platforms(moving_platforms[platform][1], moving_platforms[platform][2][0], moving_platforms[platform][2][1], moving_platforms[platform][2][2], moving_platforms[platform][2][3])
                preview_dict["levels"]["1"]["moving"][platform][1], preview_dict["levels"]["1"]["moving"][platform][2][3] = hz_moving_platforms(preview_dict["levels"]["1"]["moving"][platform][1], preview_dict["levels"]["1"]["moving"][platform][2][0], preview_dict["levels"]["1"]["moving"][platform][2][1], preview_dict["levels"]["1"]["moving"][platform][2][2], preview_dict["levels"]["1"]["moving"][platform][2][3])
            if moving_platforms[platform][2][4] == "vertical":
                moving_platforms[platform][1], moving_platforms[platform][2][3] = vt_moving_platforms(moving_platforms[platform][1], moving_platforms[platform][2][0], moving_platforms[platform][2][1], moving_platforms[platform][2][2], moving_platforms[platform][2][3])
        
        for platform in moving_lava_platforms:
            pygame.draw.rect(screen, colours["lava"], moving_lava_platforms[platform][1])
            
            if moving_lava_platforms[platform][2][4] == "horizontal":
                moving_lava_platforms[platform][1], moving_lava_platforms[platform][2][3] = hz_moving_platforms(moving_lava_platforms[platform][1], moving_lava_platforms[platform][2][0], moving_lava_platforms[platform][2][1], moving_lava_platforms[platform][2][2], moving_lava_platforms[platform][2][3])
            
            if moving_lava_platforms[platform][2][4] == "vertical":
                moving_lava_platforms[platform][1], moving_lava_platforms[platform][2][3] = vt_moving_platforms(moving_lava_platforms[platform][1], moving_lava_platforms[platform][2][0], moving_lava_platforms[platform][2][1], moving_lava_platforms[platform][2][2], moving_lava_platforms[platform][2][3])

        for platform in scroller_platforms:
            pygame.draw.rect(screen, colours["orange_brown"], scroller_platforms[platform][1])
            if scroller_platforms[platform][2][4] == "vertical":
                scroller_platforms[platform][1], scroller_platforms[platform][3][0]= vt_scrolling_platforms(scroller_platforms[platform][1], scroller_platforms[platform][2][0], scroller_platforms[platform][2][1], scroller_platforms[platform][2][2], scroller_platforms[platform][2][3], scroller_platforms[platform][3][0], scroller_platforms[platform][3][1], og_scroller_platforms[platform][1])
            elif scroller_platforms[platform][2][4] == "horizontal":
                scroller_platforms[platform][1], scroller_platforms[platform][3][0]= hz_scrolling_platforms(scroller_platforms[platform][1], scroller_platforms[platform][2][0], scroller_platforms[platform][2][1], scroller_platforms[platform][2][2], scroller_platforms[platform][2][3], scroller_platforms[platform][3][0], scroller_platforms[platform][3][1], og_scroller_platforms[platform][1])
            
        for platform in lava_scroller_platforms:
            pygame.draw.rect(screen, colours["lava"], lava_scroller_platforms[platform][1])

            if lava_scroller_platforms[platform][2][4] == "vertical":
                lava_scroller_platforms[platform][1], lava_scroller_platforms[platform][3][0]= vt_scrolling_platforms(lava_scroller_platforms[platform][1], lava_scroller_platforms[platform][2][0], lava_scroller_platforms[platform][2][1], lava_scroller_platforms[platform][2][2], lava_scroller_platforms[platform][2][3], lava_scroller_platforms[platform][3][0], lava_scroller_platforms[platform][3][1], og_scroller_platforms[platform][1])
            elif lava_scroller_platforms[platform][2][4] == "horizontal":
                lava_scroller_platforms[platform][1], lava_scroller_platforms[platform][3][0]= hz_scrolling_platforms(lava_scroller_platforms[platform][1], lava_scroller_platforms[platform][2][0], lava_scroller_platforms[platform][2][1], lava_scroller_platforms[platform][2][2], lava_scroller_platforms[platform][2][3], lava_scroller_platforms[platform][3][0], lava_scroller_platforms[platform][3][1], og_scroller_platforms[platform][1])

        for colour in active_skin:
            if active_skin[colour]:
                pygame.draw.rect(screen, colours[colour], player)
        pygame.draw.circle(screen, colours["golden_yellow"], coin_graphic, 7.2)

        for powerup in powerups:
            if powerups[powerup][2] == "speedboost":
                pygame.draw.rect(screen, colours["orange"], powerups[powerup][1])
            elif powerups[powerup][2] == "jumpboost":
                pygame.draw.rect(screen, colours["lime_green"], powerups[powerup][1])

        for enemy in enemies:
            pygame.draw.rect(screen, colours["lava"], enemies[enemy][0])

        pygame.draw.rect(screen, colours["grey"], pause_button)
        pygame.draw.rect(screen, colours["white"], pause_button_shape1)
        pygame.draw.rect(screen, colours["white"], pause_button_shape2)
        

    clock.tick(60)
    pygame.display.flip()