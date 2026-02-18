const socket = io();

// Game state
let gameState = null;
let selectedUnit = null;
let selectedBuilding = null;
let buildMode = null; // 'unit' or 'building'
let buildType = null;
let isrMode = false;
let isrStart = null;

// Canvas setup
const canvas = document.getElementById('game-canvas');
const ctx = canvas.getContext('2d');

// Tile size
const TILE_SIZE = 25;

// Colors
const COLORS = {
    player1: '#00ff41',
    player2: '#ff0000',
    fog: 'rgba(20, 20, 30, 0.85)',
    grid: 'rgba(0, 255, 65, 0.1)',
    selected: '#ffff00',
    moveRange: 'rgba(0, 170, 255, 0.3)',
    attackRange: 'rgba(255, 0, 0, 0.3)',
    background: '#0a0e1a'
};

// Unit type icons/colors
const UNIT_COLORS = {
    soldier: '#4CAF50',
    tank: '#9C27B0',
    plane: '#2196F3',
    jeep: '#FF9800',
    anti_air: '#F44336',
    artillery: '#795548',
    missile: '#E91E63',
    anti_tank: '#009688',
    mine: '#607D88'
};

// Building colors
const BUILDING_COLORS = {
    hq: '#FFD700',
    barracks: '#8B4513',
    factory: '#696969',
    airfield: '#4169E1',
    research_lab: '#9370DB',
    power_plant: '#FF4500'
};

// Initialize canvas size
function resizeCanvas() {
    const container = canvas.parentElement;
    canvas.width = container.clientWidth;
    canvas.height = container.clientHeight;
    if (gameState) {
        renderGame();
    }
}

window.addEventListener('resize', resizeCanvas);
resizeCanvas();

// Socket event listeners
socket.on('connect', () => {
    console.log('Connected to server');
    socket.emit('get_state');
});

socket.on('game_state', (state) => {
    gameState = state;
    updateHUD();
    renderGame();
});

socket.on('message', (data) => {
    addLogEntry(data.text, data.type);
});

socket.on('error', (data) => {
    addLogEntry(data.message, 'error');
    showMessage(data.message, 2000);
});

socket.on('combat_result', (result) => {
    // Visual feedback for combat
    showMessage(`Combat: ${Math.round(result.damage)} damage!`, 1500);
});

socket.on('game_over', (data) => {
    showMessage(`GAME OVER: ${data.message}`, 5000);
});

// UI Event listeners
document.getElementById('end-turn-btn').addEventListener('click', () => {
    socket.emit('end_turn');
    clearSelection();
});

document.getElementById('new-game-btn').addEventListener('click', () => {
    if (confirm('Start a new game? Current progress will be lost.')) {
        socket.emit('new_game');
        clearSelection();
    }
});

document.getElementById('isr-btn').addEventListener('click', () => {
    isrMode = !isrMode;
    isrStart = null;
    const btn = document.getElementById('isr-btn');

    if (isrMode) {
        btn.classList.add('active');
        buildMode = null;
        buildType = null;
        selectedUnit = null;
        document.querySelectorAll('.build-btn').forEach(b => b.classList.remove('active'));
    } else {
        btn.classList.remove('active');
    }

    renderGame();
});

// Build unit buttons
document.querySelectorAll('[data-unit]').forEach(btn => {
    btn.addEventListener('click', () => {
        const unitType = btn.getAttribute('data-unit');

        if (buildMode === 'unit' && buildType === unitType) {
            // Deselect
            buildMode = null;
            buildType = null;
            btn.classList.remove('active');
        } else {
            // Select
            buildMode = 'unit';
            buildType = unitType;
            document.querySelectorAll('.build-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedUnit = null;
            isrMode = false;
            document.getElementById('isr-btn').classList.remove('active');
        }

        renderGame();
    });
});

// Build building buttons
document.querySelectorAll('[data-building]').forEach(btn => {
    btn.addEventListener('click', () => {
        const buildingType = btn.getAttribute('data-building');

        if (buildMode === 'building' && buildType === buildingType) {
            // Deselect
            buildMode = null;
            buildType = null;
            btn.classList.remove('active');
        } else {
            // Select
            buildMode = 'building';
            buildType = buildingType;
            document.querySelectorAll('.build-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedUnit = null;
            isrMode = false;
            document.getElementById('isr-btn').classList.remove('active');
        }

        renderGame();
    });
});

// Canvas click handler
canvas.addEventListener('click', (e) => {
    if (!gameState) return;

    const rect = canvas.getBoundingClientRect();
    const x = Math.floor((e.clientX - rect.left) / TILE_SIZE);
    const y = Math.floor((e.clientY - rect.top) / TILE_SIZE);

    handleCanvasClick(x, y);
});

// Canvas right-click handler (for attacks)
canvas.addEventListener('contextmenu', (e) => {
    e.preventDefault();

    if (!gameState || !selectedUnit) return;

    const rect = canvas.getBoundingClientRect();
    const x = Math.floor((e.clientX - rect.left) / TILE_SIZE);
    const y = Math.floor((e.clientY - rect.top) / TILE_SIZE);

    handleAttack(x, y);
});

function handleCanvasClick(x, y) {
    // ISR mode
    if (isrMode) {
        if (!isrStart) {
            isrStart = { x, y };
            addLogEntry('ISR: Select end point', 'info');
        } else {
            socket.emit('perform_isr', {
                start_x: isrStart.x,
                start_y: isrStart.y,
                end_x: x,
                end_y: y
            });
            isrMode = false;
            isrStart = null;
            document.getElementById('isr-btn').classList.remove('active');
        }
        renderGame();
        return;
    }

    // Build mode
    if (buildMode === 'unit') {
        socket.emit('build_unit', {
            unit_type: buildType,
            x: x,
            y: y
        });
        buildMode = null;
        buildType = null;
        document.querySelectorAll('.build-btn').forEach(b => b.classList.remove('active'));
        renderGame();
        return;
    }

    if (buildMode === 'building') {
        socket.emit('build_building', {
            building_type: buildType,
            x: x,
            y: y
        });
        buildMode = null;
        buildType = null;
        document.querySelectorAll('.build-btn').forEach(b => b.classList.remove('active'));
        renderGame();
        return;
    }

    // Unit selection and movement
    const clickedUnit = getUnitAt(x, y);

    if (clickedUnit) {
        if (clickedUnit.player_id === 1) {
            // Select our unit
            selectedUnit = clickedUnit;
            updateUnitInfo(clickedUnit);
            renderGame();
        }
    } else if (selectedUnit && !selectedUnit.has_moved) {
        // Move selected unit
        const dist = Math.sqrt(Math.pow(x - selectedUnit.x, 2) + Math.pow(y - selectedUnit.y, 2));
        if (dist <= selectedUnit.move_range) {
            socket.emit('move_unit', {
                unit_id: selectedUnit.id,
                x: x,
                y: y
            });
            selectedUnit = null;
            clearUnitInfo();
        }
    } else {
        selectedUnit = null;
        clearUnitInfo();
    }

    renderGame();
}

function handleAttack(x, y) {
    const targetUnit = getUnitAt(x, y);

    if (targetUnit && targetUnit.player_id !== 1 && selectedUnit && !selectedUnit.has_attacked) {
        const dist = Math.sqrt(Math.pow(x - selectedUnit.x, 2) + Math.pow(y - selectedUnit.y, 2));
        const attackRange = selectedUnit.type === 'artillery' ? 3 : 1;

        if (dist <= attackRange) {
            socket.emit('attack', {
                attacker_id: selectedUnit.id,
                target_id: targetUnit.id
            });
        } else {
            addLogEntry('Target out of range', 'error');
        }
    }
}

function getUnitAt(x, y) {
    if (!gameState) return null;

    return gameState.units.find(u => u.x === x && u.y === y);
}

function getBuildingAt(x, y) {
    if (!gameState) return null;

    return gameState.buildings.find(b => b.x === x && b.y === y);
}

// Rendering
function renderGame() {
    if (!gameState) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Background
    ctx.fillStyle = COLORS.background;
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Grid
    drawGrid();

    // Fog of war
    drawFogOfWar();

    // Buildings
    gameState.buildings.forEach(building => {
        drawBuilding(building);
    });

    // Units
    gameState.units.forEach(unit => {
        drawUnit(unit);
    });

    // Selection highlight
    if (selectedUnit) {
        drawSelection(selectedUnit.x, selectedUnit.y);
        drawMoveRange(selectedUnit);
    }

    // ISR visualization
    if (isrMode && isrStart) {
        drawISRStart(isrStart.x, isrStart.y);
    }
}

function drawGrid() {
    ctx.strokeStyle = COLORS.grid;
    ctx.lineWidth = 1;

    // Vertical lines
    for (let x = 0; x <= gameState.width; x++) {
        ctx.beginPath();
        ctx.moveTo(x * TILE_SIZE, 0);
        ctx.lineTo(x * TILE_SIZE, gameState.height * TILE_SIZE);
        ctx.stroke();
    }

    // Horizontal lines
    for (let y = 0; y <= gameState.height; y++) {
        ctx.beginPath();
        ctx.moveTo(0, y * TILE_SIZE);
        ctx.lineTo(gameState.width * TILE_SIZE, y * TILE_SIZE);
        ctx.stroke();
    }
}

function drawFogOfWar() {
    for (let y = 0; y < gameState.height; y++) {
        for (let x = 0; x < gameState.width; x++) {
            const fogDensity = gameState.fog_map[y][x];

            if (fogDensity > 0) {
                ctx.fillStyle = COLORS.fog;
                ctx.globalAlpha = fogDensity / 100;
                ctx.fillRect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
                ctx.globalAlpha = 1;
            }
        }
    }
}

function drawUnit(unit) {
    const x = unit.x * TILE_SIZE;
    const y = unit.y * TILE_SIZE;

    // Unit body
    const color = unit.player_id === 1 ? COLORS.player1 : COLORS.player2;
    const unitTypeColor = UNIT_COLORS[unit.type] || '#FFFFFF';

    // Outer glow
    ctx.shadowColor = color;
    ctx.shadowBlur = 10;

    // Main shape
    ctx.fillStyle = unitTypeColor;
    ctx.beginPath();

    switch (unit.type) {
        case 'soldier':
            ctx.arc(x + TILE_SIZE / 2, y + TILE_SIZE / 2, TILE_SIZE / 3, 0, Math.PI * 2);
            break;
        case 'tank':
            ctx.fillRect(x + 4, y + 4, TILE_SIZE - 8, TILE_SIZE - 8);
            break;
        case 'plane':
            ctx.moveTo(x + TILE_SIZE / 2, y + 3);
            ctx.lineTo(x + TILE_SIZE - 3, y + TILE_SIZE - 3);
            ctx.lineTo(x + TILE_SIZE / 2, y + TILE_SIZE - 6);
            ctx.lineTo(x + 3, y + TILE_SIZE - 3);
            ctx.closePath();
            break;
        case 'jeep':
            ctx.fillRect(x + 6, y + 6, TILE_SIZE - 12, TILE_SIZE - 12);
            break;
        default:
            ctx.fillRect(x + 5, y + 5, TILE_SIZE - 10, TILE_SIZE - 10);
    }

    ctx.fill();
    ctx.shadowBlur = 0;

    // Border
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.stroke();

    // Health bar
    const healthPercent = unit.health / unit.max_health;
    const barWidth = TILE_SIZE - 4;
    const barHeight = 3;

    ctx.fillStyle = '#000';
    ctx.fillRect(x + 2, y + TILE_SIZE - 5, barWidth, barHeight);

    ctx.fillStyle = healthPercent > 0.5 ? '#00ff00' : (healthPercent > 0.25 ? '#ffff00' : '#ff0000');
    ctx.fillRect(x + 2, y + TILE_SIZE - 5, barWidth * healthPercent, barHeight);

    // Level indicator
    if (unit.level > 1) {
        ctx.fillStyle = '#FFD700';
        ctx.font = 'bold 10px Courier New';
        ctx.fillText(unit.level, x + 2, y + 10);
    }

    // Status indicators
    if (unit.has_moved) {
        ctx.fillStyle = 'rgba(128, 128, 128, 0.5)';
        ctx.fillRect(x, y, TILE_SIZE, TILE_SIZE);
    }
}

function drawBuilding(building) {
    const x = building.x * TILE_SIZE;
    const y = building.y * TILE_SIZE;

    const color = building.player_id === 1 ? COLORS.player1 : COLORS.player2;
    const buildingColor = BUILDING_COLORS[building.type] || '#888888';

    // Building shape (larger than units)
    ctx.fillStyle = buildingColor;
    ctx.fillRect(x + 2, y + 2, TILE_SIZE - 4, TILE_SIZE - 4);

    // Border
    ctx.strokeStyle = color;
    ctx.lineWidth = 3;
    ctx.strokeRect(x + 2, y + 2, TILE_SIZE - 4, TILE_SIZE - 4);

    // Under construction indicator
    if (!building.is_complete) {
        ctx.fillStyle = 'rgba(255, 165, 0, 0.5)';
        ctx.fillRect(x + 2, y + 2, TILE_SIZE - 4, TILE_SIZE - 4);

        ctx.fillStyle = '#FFA500';
        ctx.font = 'bold 10px Courier New';
        ctx.fillText(building.turns_remaining, x + TILE_SIZE / 2 - 3, y + TILE_SIZE / 2 + 3);
    }

    // HQ indicator
    if (building.type === 'hq') {
        ctx.fillStyle = '#FFD700';
        ctx.font = 'bold 12px Courier New';
        ctx.fillText('HQ', x + 4, y + 15);
    }
}

function drawSelection(x, y) {
    ctx.strokeStyle = COLORS.selected;
    ctx.lineWidth = 3;
    ctx.setLineDash([5, 5]);
    ctx.strokeRect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
    ctx.setLineDash([]);
}

function drawMoveRange(unit) {
    ctx.fillStyle = COLORS.moveRange;

    for (let dy = -unit.move_range; dy <= unit.move_range; dy++) {
        for (let dx = -unit.move_range; dx <= unit.move_range; dx++) {
            const dist = Math.sqrt(dx * dx + dy * dy);
            if (dist <= unit.move_range) {
                const tx = unit.x + dx;
                const ty = unit.y + dy;

                if (tx >= 0 && tx < gameState.width && ty >= 0 && ty < gameState.height) {
                    ctx.fillRect(tx * TILE_SIZE, ty * TILE_SIZE, TILE_SIZE, TILE_SIZE);
                }
            }
        }
    }
}

function drawISRStart(x, y) {
    ctx.strokeStyle = '#FFA500';
    ctx.lineWidth = 3;
    ctx.setLineDash([5, 5]);
    ctx.strokeRect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
    ctx.setLineDash([]);

    // Crosshair
    ctx.beginPath();
    ctx.moveTo(x * TILE_SIZE + TILE_SIZE / 2, y * TILE_SIZE);
    ctx.lineTo(x * TILE_SIZE + TILE_SIZE / 2, (y + 1) * TILE_SIZE);
    ctx.moveTo(x * TILE_SIZE, y * TILE_SIZE + TILE_SIZE / 2);
    ctx.lineTo((x + 1) * TILE_SIZE, y * TILE_SIZE + TILE_SIZE / 2);
    ctx.stroke();
}

// HUD updates
function updateHUD() {
    document.getElementById('turn-number').textContent = gameState.turn_number;
    document.getElementById('money').textContent = `$${gameState.player_data.money}`;
    document.getElementById('income').textContent = `$${gameState.player_data.income}/turn`;
}

function updateUnitInfo(unit) {
    const infoPanel = document.getElementById('unit-info');

    const healthPercent = Math.round((unit.health / unit.max_health) * 100);
    const moralePercent = Math.round(unit.morale);

    infoPanel.innerHTML = `
        <div class="unit-details">
            <div class="unit-header">
                <span class="unit-name">${unit.type.replace('_', ' ')}</span>
                <span class="unit-level">LVL ${unit.level}</span>
            </div>

            <div class="stat-row">
                <span class="stat-label">Health</span>
            </div>
            <div class="health-bar">
                <div class="health-fill" style="width: ${healthPercent}%"></div>
                <div class="bar-text">${Math.round(unit.health)}/${unit.max_health}</div>
            </div>

            <div class="stat-row">
                <span class="stat-label">Morale</span>
            </div>
            <div class="morale-bar">
                <div class="morale-fill" style="width: ${moralePercent}%"></div>
                <div class="bar-text">${moralePercent}%</div>
            </div>

            <div class="stat-row">
                <span class="stat-label">Attack</span>
                <span class="stat-value">${unit.attack}</span>
            </div>

            <div class="stat-row">
                <span class="stat-label">Defense</span>
                <span class="stat-value">${unit.defense}</span>
            </div>

            <div class="stat-row">
                <span class="stat-label">Move Range</span>
                <span class="stat-value">${unit.move_range}</span>
            </div>

            <div class="stat-row">
                <span class="stat-label">Vision</span>
                <span class="stat-value">${unit.vision}</span>
            </div>

            <div class="stat-row">
                <span class="stat-label">Experience</span>
                <span class="stat-value">${unit.experience} XP</span>
            </div>

            <div class="stat-row">
                <span class="stat-label">Position</span>
                <span class="stat-value">(${unit.x}, ${unit.y})</span>
            </div>
        </div>
    `;
}

function clearUnitInfo() {
    document.getElementById('unit-info').innerHTML = '<div class="no-selection">Select a unit to view details</div>';
}

function clearSelection() {
    selectedUnit = null;
    buildMode = null;
    buildType = null;
    isrMode = false;
    isrStart = null;
    clearUnitInfo();
    document.querySelectorAll('.build-btn').forEach(b => b.classList.remove('active'));
    document.getElementById('isr-btn').classList.remove('active');
}

// Combat log
function addLogEntry(text, type = 'info') {
    const logContainer = document.getElementById('combat-log');
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    entry.textContent = `[${new Date().toLocaleTimeString()}] ${text}`;

    logContainer.insertBefore(entry, logContainer.firstChild);

    // Keep max 20 entries
    while (logContainer.children.length > 20) {
        logContainer.removeChild(logContainer.lastChild);
    }
}

// Message overlay
function showMessage(text, duration = 2000) {
    const overlay = document.getElementById('message-overlay');
    overlay.textContent = text;
    overlay.classList.add('show');

    setTimeout(() => {
        overlay.classList.remove('show');
    }, duration);
}

// Initialize
socket.emit('new_game');
