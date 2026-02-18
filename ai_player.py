import random
import math
from typing import List, Dict, Tuple, Optional
from game_engine import GameState, Unit, Building, UnitType, BuildingType

class AIPlayer:
    """AI opponent that plays fairly using fog of war"""

    def __init__(self, player_id: int):
        self.player_id = player_id
        self.strategy_weights = {
            "aggressive": 0.4,
            "defensive": 0.3,
            "economic": 0.3
        }
        self.last_known_enemy_positions = {}  # Track last seen enemy units
        self.exploration_targets = []

    def make_turn(self, game_state: GameState):
        """Execute AI turn"""
        # Get visible game state
        state = game_state.get_visible_state(self.player_id)

        # Update knowledge of enemy positions
        self._update_enemy_knowledge(state)

        # Decide strategy for this turn
        strategy = self._decide_strategy(state, game_state)

        # Execute turn based on strategy
        if strategy == "economic":
            self._execute_economic_strategy(game_state, state)
        elif strategy == "aggressive":
            self._execute_aggressive_strategy(game_state, state)
        else:
            self._execute_defensive_strategy(game_state, state)

        # Always try to use ISR if we have money and unexplored areas
        self._perform_reconnaissance(game_state, state)

    def _update_enemy_knowledge(self, state: Dict):
        """Update knowledge about enemy unit positions"""
        current_time = state["turn_number"]

        for unit_data in state["units"]:
            if unit_data["player_id"] != self.player_id:
                unit_id = unit_data["id"]
                self.last_known_enemy_positions[unit_id] = {
                    "x": unit_data["x"],
                    "y": unit_data["y"],
                    "type": unit_data["type"],
                    "last_seen": current_time
                }

    def _decide_strategy(self, state: Dict, game_state: GameState) -> str:
        """Decide which strategy to use this turn"""
        money = state["player_data"]["money"]
        my_units = [u for u in state["units"] if u["player_id"] == self.player_id]
        enemy_units = [u for u in state["units"] if u["player_id"] != self.player_id]

        # If we have few units, focus on economy
        if len(my_units) < 3:
            return "economic"

        # If we see many enemy units nearby, be defensive
        if len(enemy_units) > len(my_units):
            return "defensive"

        # If we have money and units, be aggressive
        if money > 500 and len(my_units) >= 5:
            return "aggressive"

        # Default to economic
        return "economic"

    def _execute_economic_strategy(self, game_state: GameState, state: Dict):
        """Focus on building economy and units"""
        money = state["player_data"]["money"]

        # Build buildings if we can afford them
        my_buildings = [b for b in state["buildings"] if b["player_id"] == self.player_id]

        if money >= 500 and len(my_buildings) < 5:
            # Find a good location near HQ
            hq = next((b for b in my_buildings if b["type"] == "hq"), None)
            if hq:
                # Try to build a factory or power plant
                building_type = BuildingType.FACTORY if random.random() > 0.5 else BuildingType.POWER_PLANT

                # Find empty adjacent spot
                for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0)]:
                    x, y = hq["x"] + dx, hq["y"] + dy
                    if 0 <= x < state["width"] and 0 <= y < state["height"]:
                        if not game_state.get_unit_at(x, y) and not game_state.get_building_at(x, y):
                            game_state.spawn_building(building_type, self.player_id, x, y)
                            break

        # Build units if we have money
        if money >= 400:
            self._build_units(game_state, state)

        # Move units to explore and defend
        self._move_units_explore(game_state, state)

    def _execute_aggressive_strategy(self, game_state: GameState, state: Dict):
        """Focus on attacking enemy units and buildings"""
        my_units = [u for u in state["units"] if u["player_id"] == self.player_id]
        enemy_units = [u for u in state["units"] if u["player_id"] != self.player_id]

        # Attack visible enemies
        for unit_data in my_units:
            if unit_data["has_attacked"]:
                continue

            unit = game_state.units.get(unit_data["id"])
            if not unit:
                continue

            # Find closest enemy
            closest_enemy = None
            closest_dist = float('inf')

            for enemy_data in enemy_units:
                dist = math.sqrt((enemy_data["x"] - unit.x)**2 + (enemy_data["y"] - unit.y)**2)
                if dist < closest_dist:
                    closest_dist = dist
                    closest_enemy = enemy_data

            # Attack if in range
            if closest_enemy and closest_dist <= 1:
                game_state.attack_unit(unit.id, closest_enemy["id"])
            elif closest_enemy and closest_dist <= 3 and unit.unit_type == UnitType.ARTILLERY:
                game_state.attack_unit(unit.id, closest_enemy["id"])

        # Move units toward known enemy positions
        self._move_units_attack(game_state, state)

        # Build offensive units
        if state["player_data"]["money"] >= 500:
            self._build_offensive_units(game_state, state)

    def _execute_defensive_strategy(self, game_state: GameState, state: Dict):
        """Focus on defending base and key positions"""
        my_units = [u for u in state["units"] if u["player_id"] == self.player_id]
        enemy_units = [u for u in state["units"] if u["player_id"] != self.player_id]

        # Attack enemies that are close
        for unit_data in my_units:
            if unit_data["has_attacked"]:
                continue

            unit = game_state.units.get(unit_data["id"])
            if not unit:
                continue

            # Find enemies in attack range
            for enemy_data in enemy_units:
                dist = math.sqrt((enemy_data["x"] - unit.x)**2 + (enemy_data["y"] - unit.y)**2)
                if dist <= 1:
                    game_state.attack_unit(unit.id, enemy_data["id"])
                    break

        # Move units to defensive positions
        self._move_units_defend(game_state, state)

        # Build defensive units
        if state["player_data"]["money"] >= 300:
            self._build_defensive_units(game_state, state)

    def _build_units(self, game_state: GameState, state: Dict):
        """Build a balanced mix of units"""
        money = state["player_data"]["money"]
        my_buildings = [b for b in state["buildings"] if b["player_id"] == self.player_id]

        # Find HQ or another building to spawn near
        spawn_building = next((b for b in my_buildings if b["type"] == "hq"), None)
        if not spawn_building and my_buildings:
            spawn_building = my_buildings[0]

        if not spawn_building:
            return

        # Choose unit type based on money
        unit_types = []
        if money >= 800:
            unit_types = [UnitType.PLANE, UnitType.TANK, UnitType.MISSILE]
        elif money >= 500:
            unit_types = [UnitType.TANK, UnitType.ARTILLERY, UnitType.ANTI_AIR]
        elif money >= 300:
            unit_types = [UnitType.ANTI_TANK, UnitType.JEEP, UnitType.SOLDIER]
        else:
            unit_types = [UnitType.SOLDIER, UnitType.JEEP]

        unit_type = random.choice(unit_types)

        # Find empty spot near building
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (2, 0), (-2, 0)]:
            x, y = spawn_building["x"] + dx, spawn_building["y"] + dy
            if 0 <= x < state["width"] and 0 <= y < state["height"]:
                if not game_state.get_unit_at(x, y) and not game_state.get_building_at(x, y):
                    game_state.spawn_unit(unit_type, self.player_id, x, y)
                    break

    def _build_offensive_units(self, game_state: GameState, state: Dict):
        """Build offensive units like tanks and planes"""
        my_buildings = [b for b in state["buildings"] if b["player_id"] == self.player_id]
        spawn_building = next((b for b in my_buildings if b["type"] == "hq"), my_buildings[0] if my_buildings else None)

        if not spawn_building:
            return

        unit_type = random.choice([UnitType.TANK, UnitType.PLANE, UnitType.ARTILLERY])

        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1)]:
            x, y = spawn_building["x"] + dx, spawn_building["y"] + dy
            if 0 <= x < state["width"] and 0 <= y < state["height"]:
                if not game_state.get_unit_at(x, y):
                    game_state.spawn_unit(unit_type, self.player_id, x, y)
                    break

    def _build_defensive_units(self, game_state: GameState, state: Dict):
        """Build defensive units"""
        my_buildings = [b for b in state["buildings"] if b["player_id"] == self.player_id]
        spawn_building = next((b for b in my_buildings if b["type"] == "hq"), my_buildings[0] if my_buildings else None)

        if not spawn_building:
            return

        unit_type = random.choice([UnitType.ANTI_AIR, UnitType.ANTI_TANK, UnitType.SOLDIER])

        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            x, y = spawn_building["x"] + dx, spawn_building["y"] + dy
            if 0 <= x < state["width"] and 0 <= y < state["height"]:
                if not game_state.get_unit_at(x, y):
                    game_state.spawn_unit(unit_type, self.player_id, x, y)
                    break

    def _move_units_explore(self, game_state: GameState, state: Dict):
        """Move units to explore fog of war"""
        my_units = [u for u in state["units"] if u["player_id"] == self.player_id and not u["has_moved"]]

        for unit_data in my_units:
            unit = game_state.units.get(unit_data["id"])
            if not unit:
                continue

            # Find fogged areas
            best_target = self._find_exploration_target(state, unit.x, unit.y)

            if best_target:
                tx, ty = best_target
                # Move toward target
                dx = 1 if tx > unit.x else (-1 if tx < unit.x else 0)
                dy = 1 if ty > unit.y else (-1 if ty < unit.y else 0)

                new_x = unit.x + dx * min(unit.move_range, abs(tx - unit.x))
                new_y = unit.y + dy * min(unit.move_range, abs(ty - unit.y))

                if not game_state.get_unit_at(new_x, new_y):
                    game_state.move_unit(unit.id, new_x, new_y)

    def _move_units_attack(self, game_state: GameState, state: Dict):
        """Move units toward enemy positions"""
        my_units = [u for u in state["units"] if u["player_id"] == self.player_id and not u["has_moved"]]
        enemy_units = [u for u in state["units"] if u["player_id"] != self.player_id]

        for unit_data in my_units:
            unit = game_state.units.get(unit_data["id"])
            if not unit:
                continue

            # Find closest enemy
            target = None
            min_dist = float('inf')

            for enemy in enemy_units:
                dist = math.sqrt((enemy["x"] - unit.x)**2 + (enemy["y"] - unit.y)**2)
                if dist < min_dist:
                    min_dist = dist
                    target = enemy

            # If no visible enemies, use last known positions
            if not target and self.last_known_enemy_positions:
                for enemy_id, pos in self.last_known_enemy_positions.items():
                    dist = math.sqrt((pos["x"] - unit.x)**2 + (pos["y"] - unit.y)**2)
                    if dist < min_dist:
                        min_dist = dist
                        target = pos

            if target:
                # Move toward enemy
                dx = 1 if target["x"] > unit.x else (-1 if target["x"] < unit.x else 0)
                dy = 1 if target["y"] > unit.y else (-1 if target["y"] < unit.y else 0)

                new_x = max(0, min(state["width"] - 1, unit.x + dx * unit.move_range))
                new_y = max(0, min(state["height"] - 1, unit.y + dy * unit.move_range))

                if not game_state.get_unit_at(new_x, new_y):
                    game_state.move_unit(unit.id, new_x, new_y)

    def _move_units_defend(self, game_state: GameState, state: Dict):
        """Move units to defensive positions around HQ"""
        my_units = [u for u in state["units"] if u["player_id"] == self.player_id and not u["has_moved"]]
        my_buildings = [b for b in state["buildings"] if b["player_id"] == self.player_id]

        hq = next((b for b in my_buildings if b["type"] == "hq"), None)
        if not hq:
            return

        for unit_data in my_units:
            unit = game_state.units.get(unit_data["id"])
            if not unit:
                continue

            # Stay within defensive perimeter of HQ
            dist_to_hq = math.sqrt((unit.x - hq["x"])**2 + (unit.y - hq["y"])**2)

            if dist_to_hq > 8:
                # Move closer to HQ
                dx = 1 if hq["x"] > unit.x else -1
                dy = 1 if hq["y"] > unit.y else -1

                new_x = unit.x + dx * min(unit.move_range, int(dist_to_hq))
                new_y = unit.y + dy * min(unit.move_range, int(dist_to_hq))

                if not game_state.get_unit_at(new_x, new_y):
                    game_state.move_unit(unit.id, new_x, new_y)

    def _find_exploration_target(self, state: Dict, x: int, y: int) -> Optional[Tuple[int, int]]:
        """Find a good exploration target in fogged areas"""
        fog_map = state["fog_map"]

        # Look for fogged areas
        candidates = []
        for dy in range(-10, 10):
            for dx in range(-10, 10):
                nx, ny = x + dx, y + dy
                if 0 <= nx < state["width"] and 0 <= ny < state["height"]:
                    if fog_map[ny][nx] > 50:  # Fogged
                        dist = math.sqrt(dx*dx + dy*dy)
                        candidates.append((nx, ny, dist))

        if candidates:
            # Sort by distance and pick closest
            candidates.sort(key=lambda c: c[2])
            return (candidates[0][0], candidates[0][1])

        return None

    def _perform_reconnaissance(self, game_state: GameState, state: Dict):
        """Use ISR to scout enemy territory"""
        money = state["player_data"]["money"]

        if money < 200:
            return

        # Find our HQ or a unit to start ISR from
        my_buildings = [b for b in state["buildings"] if b["player_id"] == self.player_id]
        my_units = [u for u in state["units"] if u["player_id"] == self.player_id]

        start_pos = None
        if my_buildings:
            hq = next((b for b in my_buildings if b["type"] == "hq"), my_buildings[0])
            start_pos = (hq["x"], hq["y"])
        elif my_units:
            start_pos = (my_units[0]["x"], my_units[0]["y"])

        if not start_pos:
            return

        # Find fogged area to scout
        target = self._find_exploration_target(state, start_pos[0], start_pos[1])

        if target:
            game_state.perform_isr(self.player_id, start_pos[0], start_pos[1], target[0], target[1])
