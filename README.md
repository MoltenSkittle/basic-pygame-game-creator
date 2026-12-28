# Pygame Game Creator
Pygame Game Creator is a simple platform people can use to create their own 2D-platformer games using a built-in game engine and platforms to choose from. It uses Pygame to simulate each level the user creates.

## How To Run
**(Windows only)** 
At https://github.com/MoltenSkittle/basic-pygame-game-creator/releases/tag/v0.2-alpha, download the `.exe` file. Afterwards, run the .exe file, and the application will start up. 

## How To Use It
1. Launch the game creator, you will be brought to a main screen where you can either 'Load' a premade level or 'Create' a new one. Click 'Create Game'.
2. Give a name for your new game.
3. You will be loaded to the editor. There's a preview screen to the right, which shows a tiny, suspended player near the top-left of the preview screen and a coin near the bottom-right. If you want to edit their location, simply click 'Edit Player' or 'Edit Coin' on the top navigation bar and fill in the new coordinates.
**Remember that the screen resolution is only 1080 x 720.** Any platform that exceeds this length will overflow the preview screen.
4. If you want to add new platforms, click 'Add Platform,' and you'll be given a choice between quite a few platforms. A detailed guide for each separate platform is in the PLATFORMS INFORMATION RUNDOWN section below, but in short, you're able to give each platform a unique name, its own coordinates (that are based on the top-left, meaning that the coordinates you put in won't be in the centre of the platform), and its length and height. Creating a moving platform adds more parameters, including the orientation. initial direction, starting and ending coordinates for where it should travel, and the speed at which it travels.
5. You can test out your little game by clicking 'Run' in the top navigation bar. If you ever want to return to the editor screen from the game, press pause, quit, and 'Edit Game'.
6. The game doesn't save on its own! Export your newly created game by clicking 'Export' on the game editor navigation bar. This will prompt you to save a new `.json` file containing all of your game's information. If you ever wish to load it in again, head back to the main screen and click 'Load Game,' then select your `.json` file.

## Platforms Information
- Platforms --> Stationary: Unmoving, collideable, neutral platform that can be set to have a specific length, height, and be placed at specific coordinate.
- Platforms --> Bouncy: Unmoving, collideable, bouncy plat with the same properties as the stationary platform, but in addition, when the player comes in contact with this platform, they get a single decent jump boost into the air.
- Platforms --> Moving: Moving, collideable, neutral platform that has the same properties as the stationary platform but it moves, requiring additional parameters.
  - Speed refers to pixels moved per 1/60 seconds (any value under 1 is unnoticeable, this is a bug)
  - Orientation decides whether the platform moves horizontally (across) or vertically (up and down), which also switches between x-value ranges and y-value ranges.
  - Direction simply represents what direction the platform will be moving initially at first; the platform will switch directions after reaching an endpoint.
  - Starting x / starting y (depends on orientation) determines the minimum value the left / up side of the platform will reach. The platform will never go further left/up than this value.
  - Ending x / ending y determines the maximum value of the right / down side of the platform will reach. The platform will never go further right/down than this value.

- Lava --> Stationary: Unmoving, collideable, hostile platform that has the shape properties of stationary platforms but kills the player when touched.
- Lava --> Moving: Moving, collideable, hostile platform that has the shape properties of moving platforms but kills the player when touched.

- Powerups --> Jump Boost: Unmoving, uncollideble, neutral platform that has the shape properties of stationary platforms. When the player comes in contact with / goes through this area, they are granted a jump boost strength of 1.5x for 5 seconds. Note that this doesn't mean the player will jump 1.5x higher, they will jump ~2.192 times higher. (might be tweaked in the future).
- Powerups --> Speed Boost: Unmoving, uncollideable, neutral platform that has the shape properties of stationary platforms. When the player comes in contact with / goes through this area, they are granted a speed boost 2x for 5 seconds. 

## Known Bugs and Gaps
- Deleting platforms isn't a thing yet.
- Editing current platforms hasn't been formalized, meaning while creating a new game is possible, it's hard to actually edit one.
- When creating a platform whose coordinates or length stretches past the screen resolution (1080 x 720), the previewed-platform will overflow outside the preview screen.
- Creating a new platform with the same name as the old one will rewrite the old platform, only when both platforms are of the same type (e.g. you replace one bouncy platform with another)
- Creating a moving platform with the same name as a lava moving platform will raise an error (or overwrite the previous platform); this will be fixed soon.
- When a horizontally-moving platform comes in contact with the player from the side, the player teleports on top of the platform.
- Moving platforms go faster one way than the other.

## Roadmap
- [x] **v0.1 - Game Loader**
  - [x] JSON-to-Pygame converter
  - [x] Re-implementation of game engine from ParkourPro
  - [x] Free-standing game running
  - [x] JSON structure drafted
- [ ] **v0.2 - Working Towards Foundation**
  - [x] 'Create Game' and 'Edit Game' screens added and functional
  - [x] Rough interface for game creator tools
  - [x] Pygame-to-Json converter and ability to export games
  - [x] Convenient Preview screen
- [ ] **v1.0 - Full Foundation**
  - [ ] UI to create, edit, and customize platforms
    - [ ] Creating platforms
      - [x] Creating stationary platforms
      - [x] Creating moving platforms
      - [x] Creating power ups
      - [ ] Creating scrolling platforms
      - [ ] Creating enemies
    - [ ] Editing platforms
      - [x] Editing location of coin & player
      - [ ] Editing location or basic properties of all other platforms
    - [ ] Customizing platforms
      - [ ] Editing colour or extra properties of all platforms
    - [ ] Selecting platforms
- [ ] **v2.0 - Polished Interface and Advanced Features**
  - [ ] Cleaner editor interface
  - [ ] Ability to add new levels
    
More will be planned out in the future.

## Why I Made This
I was originally on my path to create more complex platforms and mechanics to further progress my 'ParkourPro' project (it's another repository of mine), but I decided that I wanted to make a tool that people can actually use to do something. I came up with the idea of making a platformer-based game creator because I know from experience that creating the levels of a platformer game can be a very repetitive process that involves tweaking numbers a lot. A game creator would make it much easier to create these levels of platformer games in the future and, in addition, it could help out with many other projects that I'm also thinking of.
