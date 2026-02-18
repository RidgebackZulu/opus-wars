# OPUS WARS - Tactical Turn-Based War Game

A modern, web-based turn-based strategy game featuring fog of war mechanics, AI opponent, and realistic combat simulation.

## Features

### Core Gameplay
- **Turn-Based Combat**: Strategic gameplay where every decision matters
- **Fog of War**: Both players have independent fog of war - even AI must scout to find you
- **AI Opponent**: Fair AI that uses fog of war and doesn't cheat
- **Multiple Unit Types**: 9 distinct units with unique capabilities
  - Soldiers, Tanks, Planes, Jeeps, Anti-Air, Artillery, Missiles, Anti-Tank, Mines
- **Base Building**: 5 building types to expand your economy
  - HQ, Barracks, Factory, Airfield, Research Lab, Power Plant
- **Economy System**: Earn money through buildings and combat victories
- **Unit Progression**: Units gain experience and level up through combat
- **ISR Reconnaissance**: Deploy surveillance planes to scout enemy territory

### Combat Mechanics
- Unit stats affected by **morale**, **damage**, and **experience**
- Type advantages/disadvantages (e.g., Anti-Air vs Planes)
- Multi-factor combat calculations considering:
  - Unit health percentage
  - Morale level (0-100)
  - Experience bonuses
  - Type matchups
- Counter-attacks for close combat
- Artillery has extended range (3 tiles vs 1 tile for others)

### Fog of War System
- Each player has independent fog of war
- Fog slowly recovers when units leave area
- Different units have different vision ranges
- Buildings provide vision around them
- ISR flights reveal paths temporarily

## Installation

### Requirements
- Python 3.8+
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install flask flask-socketio python-socketio eventlet numpy
```

## Running the Game

Start the server:
```bash
python app.py
```

Then open your browser to:
```
http://localhost:6500
```

The game will start automatically!

## How to Play

### Controls

#### Movement
1. Click on your unit (green color) to select it
2. Click on a destination within the blue highlighted range
3. Unit will move to that position

#### Attack
1. Select your unit
2. **Right-click** on an enemy unit (red color)
3. Combat will be resolved automatically

#### Build Units
1. Click a unit type in the left sidebar "BUILD UNITS" panel
2. Click on the map where you want to spawn it (near your HQ)
3. Cost will be deducted from your funds

#### Build Buildings
1. Click a building type in the right sidebar "BUILD BASE" panel
2. Click on an empty map tile
3. Building will take several turns to complete

#### ISR Reconnaissance
1. Click the "ISR" button (costs $200)
2. Click start position
3. Click end position
4. A surveillance path will be revealed

#### End Turn
1. Click "END TURN" button when finished
2. AI will take its turn
3. Your turn begins again

### Unit Guide

| Unit | Cost | Health | Attack | Defense | Move | Vision | Strengths |
|------|------|--------|--------|---------|------|--------|-----------|
| Soldier | $100 | 50 | 15 | 10 | 3 | 2 | Cheap, balanced |
| Tank | $500 | 150 | 45 | 40 | 4 | 3 | Strong vs infantry |
| Plane | $800 | 80 | 50 | 20 | 8 | 5 | Fast, high vision |
| Jeep | $150 | 40 | 10 | 8 | 6 | 4 | Scout, fast |
| Anti-Air | $400 | 60 | 35 | 15 | 3 | 3 | Destroys planes |
| Artillery | $600 | 40 | 60 | 10 | 2 | 2 | Range 3 attack |
| Missile | $1000 | 50 | 80 | 15 | 1 | 2 | Massive damage |
| Anti-Tank | $350 | 55 | 40 | 12 | 3 | 2 | Counters tanks |
| Mine | $50 | 1 | 100 | 0 | 0 | 0 | Area denial |

### Building Guide

| Building | Cost | Income | Build Time | Description |
|----------|------|--------|------------|-------------|
| HQ | Free | $100 | 0 | Main base, lose if destroyed |
| Barracks | $300 | $50 | 2 turns | Infantry training |
| Factory | $500 | $100 | 3 turns | Vehicle production |
| Airfield | $800 | $80 | 4 turns | Aircraft operations |
| Research | $600 | $30 | 3 turns | Technology research |
| Power Plant | $400 | $150 | 3 turns | High income |

### Strategy Tips

1. **Scout Early**: Use Jeeps and ISR to find the enemy before they find you
2. **Protect Your HQ**: Losing it means game over
3. **Economy First**: Build power plants and factories for steady income
4. **Combined Arms**: Mix unit types for type advantages
5. **Watch Morale**: Damaged units fight poorly - pull them back to recover
6. **Experience Matters**: Keep veteran units alive - they get stronger
7. **Control Vision**: Use fog of war to your advantage
8. **Artillery Range**: Position artillery behind front lines for safe bombardment

## Technical Details

### Architecture
- **Backend**: Flask + Flask-SocketIO (Python)
- **Frontend**: HTML5 Canvas + JavaScript
- **Communication**: WebSocket for real-time updates
- **AI**: Strategic AI with multiple behaviors (aggressive, defensive, economic)

### Game Engine Features
- Turn-based state machine
- Independent fog of war per player
- Combat resolution with multiple factors
- Economic simulation
- AI pathfinding and decision making
- Experience and leveling system

## Victory Conditions

Destroy the enemy HQ to win the game!

## Development

### Project Structure
```
opus-wars/
├── app.py              # Flask server & WebSocket handlers
├── game_engine.py      # Core game logic, units, combat
├── ai_player.py        # AI opponent implementation
├── requirements.txt    # Python dependencies
├── templates/
│   └── index.html     # Main game HTML
└── static/
    ├── style.css      # Modern tactical UI styling
    └── game.js        # Frontend game logic & rendering
```

### Extending the Game

#### Adding New Units
1. Add to `UnitType` enum in `game_engine.py`
2. Add stats to `Unit.UNIT_STATS` dictionary
3. Add color to `UNIT_COLORS` in `game.js`
4. Add build button to HTML

#### Adding New Buildings
1. Add to `BuildingType` enum in `game_engine.py`
2. Add stats to `Building.BUILDING_STATS` dictionary
3. Add color to `BUILDING_COLORS` in `game.js`
4. Add build button to HTML

## License

This game is provided as-is for educational and entertainment purposes.

## Credits

Developed with Claude Code - Tactical command interface inspired by modern military simulations.

---

**Good luck, Commander!** 🎖️
