### Preface
GPT-incremental is my first project, built to combine several areas of python programming in order to produce an enjoyable experience. Originally, the game was designed to be a simple progam ran in CLI.

## Screenshots
<img width="629" height="981" alt="_game-screenshot" src="https://github.com/user-attachments/assets/9aa3b762-9547-4b6c-9154-25a4f74c274d" />

## About GPT-incremental
A terminal-style incremental game where you build and upgrade your own AI. Themed in catppuccin mocha.

## Features
- Incremental gameplay: Earn money over time, and invest it back into your AI
- Upgrade system: Several upgrades that improve your AI's daily users, processing power and more
- Web terminal gameplay: The game is run through a browser-based terminal interface
- Save codes: Generate save codes to save your progress
- Tutorial: Simple text-based tutorial to guide you through the basics of the game

## Playing the game
Game link (easiest method to play): [GPT-Incremental](https://gpt-incremental.onrender.com/)

OR run locally (if game link isnt working):
1. Clone the repository: 
```sh
git clone https://github.com/AltereddStudios/GPT-incremental.git
cd GPT-incremental
```

2. Install dependencies: 
```sh
pip install fastapi uvicorn prompt_toolkit
```

3. Start the development server: 
```sh
uvicorn api.index:app --reload
```

4. Open the game by navigating to: http://localhost:8000

## Save system
The game's save system revolves around save codes.

The game serialises its curent state into a JSON file, compresses the data using zlib and encodes it using url-safe Base64

Players can generate and copy a save code to load later. The player must ensure to generate and copy a save code before exiting as the save code only captures progress at a certain point in time.

## AI declaration
AI was used in this project to help develop the save-system and connect it to the backend
