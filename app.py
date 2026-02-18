from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
from game_engine import GameState, UnitType, BuildingType
from ai_player import AIPlayer
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'opus-wars-secret-key-2024'
socketio = SocketIO(app, cors_allowed_origins="*")

# Global game state
game = None
ai = None

def initialize_game():
    global game, ai
    game = GameState(width=40, height=30)
    ai = AIPlayer(player_id=2)

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    print('Client connected')
    emit('connection_response', {'status': 'connected'})

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

@socketio.on('new_game')
def handle_new_game():
    """Start a new game"""
    initialize_game()
    state = game.get_visible_state(1)  # Player 1's view
    emit('game_state', state)
    emit('message', {'type': 'info', 'text': 'New game started! Your turn.'})

@socketio.on('get_state')
def handle_get_state():
    """Get current game state"""
    if not game:
        initialize_game()

    state = game.get_visible_state(1)
    emit('game_state', state)

@socketio.on('move_unit')
def handle_move_unit(data):
    """Move a unit"""
    if not game or game.current_player != 1:
        emit('error', {'message': 'Not your turn'})
        return

    unit_id = data.get('unit_id')
    target_x = data.get('x')
    target_y = data.get('y')

    success = game.move_unit(unit_id, target_x, target_y)

    if success:
        state = game.get_visible_state(1)
        emit('game_state', state)
        emit('message', {'type': 'success', 'text': 'Unit moved successfully'})
    else:
        emit('error', {'message': 'Cannot move unit there'})

@socketio.on('attack')
def handle_attack(data):
    """Attack a target"""
    if not game or game.current_player != 1:
        emit('error', {'message': 'Not your turn'})
        return

    attacker_id = data.get('attacker_id')
    target_id = data.get('target_id')

    result = game.attack_unit(attacker_id, target_id)

    if result['success']:
        state = game.get_visible_state(1)
        emit('game_state', state)

        message = f"Attack dealt {int(result['damage'])} damage!"
        if result['target_destroyed']:
            message += " Enemy destroyed!"
        if result['counter_damage'] > 0:
            message += f" Counter-attack: {int(result['counter_damage'])} damage"

        emit('message', {'type': 'combat', 'text': message})
        emit('combat_result', result)
    else:
        emit('error', {'message': result.get('message', 'Attack failed')})

@socketio.on('perform_isr')
def handle_isr(data):
    """Perform ISR surveillance"""
    if not game or game.current_player != 1:
        emit('error', {'message': 'Not your turn'})
        return

    start_x = data.get('start_x')
    start_y = data.get('start_y')
    end_x = data.get('end_x')
    end_y = data.get('end_y')

    success = game.perform_isr(1, start_x, start_y, end_x, end_y)

    if success:
        state = game.get_visible_state(1)
        emit('game_state', state)
        emit('message', {'type': 'info', 'text': 'ISR reconnaissance completed'})
    else:
        emit('error', {'message': 'Not enough funds for ISR ($200 required)'})

@socketio.on('build_unit')
def handle_build_unit(data):
    """Build a new unit"""
    if not game or game.current_player != 1:
        emit('error', {'message': 'Not your turn'})
        return

    unit_type_str = data.get('unit_type')
    x = data.get('x')
    y = data.get('y')

    try:
        unit_type = UnitType(unit_type_str)

        # Check if player can afford it
        cost = game.units.__class__.UNIT_STATS[unit_type]["cost"]
        if game.players[1]["money"] < cost:
            emit('error', {'message': f'Not enough money. Need ${cost}'})
            return

        # Deduct cost
        game.players[1]["money"] -= cost

        unit = game.spawn_unit(unit_type, 1, x, y)

        if unit:
            state = game.get_visible_state(1)
            emit('game_state', state)
            emit('message', {'type': 'success', 'text': f'{unit_type.value.title()} built successfully'})
        else:
            game.players[1]["money"] += cost  # Refund
            emit('error', {'message': 'Cannot build unit at that location'})
    except ValueError:
        emit('error', {'message': 'Invalid unit type'})

@socketio.on('build_building')
def handle_build_building(data):
    """Build a new building"""
    if not game or game.current_player != 1:
        emit('error', {'message': 'Not your turn'})
        return

    building_type_str = data.get('building_type')
    x = data.get('x')
    y = data.get('y')

    try:
        building_type = BuildingType(building_type_str)

        building = game.spawn_building(building_type, 1, x, y)

        if building:
            state = game.get_visible_state(1)
            emit('game_state', state)
            emit('message', {'type': 'success', 'text': f'{building_type.value.title()} construction started'})
        else:
            emit('error', {'message': 'Cannot build there or not enough money'})
    except ValueError:
        emit('error', {'message': 'Invalid building type'})

@socketio.on('end_turn')
def handle_end_turn():
    """End player's turn"""
    if not game or game.current_player != 1:
        emit('error', {'message': 'Not your turn'})
        return

    game.end_turn()

    # Check for victory
    winner = game.check_victory()
    if winner:
        state = game.get_visible_state(1)
        emit('game_state', state)
        if winner == 1:
            emit('game_over', {'winner': 'Player', 'message': 'Victory! You destroyed the enemy HQ!'})
        else:
            emit('game_over', {'winner': 'AI', 'message': 'Defeat! Your HQ was destroyed!'})
        return

    # AI turn
    emit('message', {'type': 'info', 'text': 'AI is thinking...'})
    socketio.sleep(0.5)  # Brief pause for realism

    ai.make_turn(game)
    game.end_turn()

    # Check for victory after AI turn
    winner = game.check_victory()
    if winner:
        state = game.get_visible_state(1)
        emit('game_state', state)
        if winner == 1:
            emit('game_over', {'winner': 'Player', 'message': 'Victory! You destroyed the enemy HQ!'})
        else:
            emit('game_over', {'winner': 'AI', 'message': 'Defeat! Your HQ was destroyed!'})
        return

    state = game.get_visible_state(1)
    emit('game_state', state)
    emit('message', {'type': 'info', 'text': 'Your turn!'})

@socketio.on('get_unit_info')
def handle_get_unit_info(data):
    """Get detailed unit information"""
    if not game:
        return

    unit_id = data.get('unit_id')
    unit = game.units.get(unit_id)

    if unit:
        info = unit.to_dict()
        emit('unit_info', info)

@socketio.on('get_building_info')
def handle_get_building_info(data):
    """Get detailed building information"""
    if not game:
        return

    building_id = data.get('building_id')
    building = game.buildings.get(building_id)

    if building:
        info = building.to_dict()
        emit('building_info', info)

if __name__ == '__main__':
    initialize_game()
    socketio.run(app, debug=True, host='0.0.0.0', port=6500, allow_unsafe_werkzeug=True)
