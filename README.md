# Pygame Game Creator
Pygame Game Creator is a simple platform people can use to create their own 2D-platformer games using a built-in game engine and platforms to choose from. It uses Pygame to simulate each level the user creates.

## How To Run
**(Windows only)** 
At https://github.com/MoltenSkittle/basic-pygame-game-creator/releases/tag/v0.1-alpha, download the `.exe` file and the `.json` file. Afterwards, run the .exe file, and the application will start up. 

## How To Use It
At this point, a full game-creating-tool hasn't been added yet. To test out progress so far, run the application. On the main screen, click on 'Load Game', then select the downloaded `.json` file. After the `.json` file successfully loads, click 'Play Game', and you'll be able to play the level that the program successfully interpreted from the `.json` file.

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

## Notes From Developer
There isn't an actual game-creating tool in this release. On the main screen of the .exe file, clicking 'Create Game' won't do anything, and on the loaded screen of the .exe file, creating 'Edit Game' won't do anything either. Only loading a pre-made game stored in a JSON file ('Load Game' button) and running it ('Play Game' button) work. The features essential to creating a true game creator will be added in the future.
Also, loading a JSON file of the wrong format to the application will crash the application — this will be fixed soon.

## Why I Made This
I was originally on my path to create more complex platforms and mechanics to further progress my 'ParkourPro' project (it's another repository of mine), but I decided that I wanted to make a tool that people can actually use to do something. I came up with the idea of making a platformer-based game creator because I know from experience that creating the levels of a platformer game can be a very repetitive process that involves tweaking numbers a lot. A game creator would make it much easier to create these levels of platformer games in the future and, in addition, it could help out with many other projects that I'm also thinking of.
