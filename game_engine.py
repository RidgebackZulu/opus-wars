import random
import math
from typing import List, Dict, Tuple, Optional
from enum import Enum

class UnitType(Enum):
    SOLDIER = "soldier"
    TANK = "tank"
    PLANE = "plane"
    JEEP = "jeep"
    ANTI_AIR = "anti_air"
    ARTILLERY = "artillery"
    MISSILE = "missile"
    ANTI_TANK = "anti_tank"
    MINE = "mine"

class BuildingType(Enum):
    HQ = "hq"
    BARRACKS = "barracks"
    FACTORY = "factory"
    AIRFIELD = "airfield"
    RESEARCH_LAB = "research_lab"
    POWER_PLANT = "power_plant"

class Unit:
    UNIT_STATS = {
        UnitType.SOLDIER: {
            "health": 50, "attack": 15, "defense": 10, "move_range": 3, "vision": 2,
            "cost": 100, "upkeep": 5, "advantages": [UnitType.JEEP],
            "disadvantages": [UnitType.TANK, UnitType.ARTILLERY]
        },
        UnitType.TANK: {
            "health": 150, "attack": 45, "defense": 40, "move_range": 4, "vision": 3,
            "cost": 500, "upkeep": 25, "advantages": [UnitType.SOLDIER, UnitType.JEEP],
            "disadvantages": [UnitType.ANTI_TANK, UnitType.PLANE]
        },
        UnitType.PLANE: {
            "health": 80, "attack": 50, "defense": 20, "move_range": 8, "vision": 5,
            "cost": 800, "upkeep": 40, "advantages": [UnitType.TANK, UnitType.ARTILLERY],
            "disadvantages": [UnitType.ANTI_AIR]
        },
        UnitType.JEEP: {
            "health": 40, "attack": 10, "defense": 8, "move_range": 6, "vision": 4,
            "cost": 150, "upkeep": 8, "advantages": [], "disadvantages": [UnitType.SOLDIER, UnitType.TANK]
        },
        UnitType.ANTI_AIR: {
            "health": 60, "attack": 35, "defense": 15, "move_range": 3, "vision": 3,
            "cost": 400, "upkeep": 20, "advantages": [UnitType.PLANE],
            "disadvantages": [UnitType.TANK, UnitType.SOLDIER]
        },
        UnitType.ARTILLERY: {
            "health": 40, "attack": 60, "defense": 10, "move_range": 2, "vision": 2,
            "cost": 600, "upkeep": 30, "advantages": [UnitType.SOLDIER, UnitType.ANTI_AIR],
            "disadvantages": [UnitType.TANK, UnitType.PLANE]
        },
        UnitType.MISSILE: {
            "health": 50, "attack": 80, "defense": 15, "move_range": 1, "vision": 2,
            "cost": 1000, "upkeep": 50, "advantages": [UnitType.TANK, UnitType.ARTILLERY],
            "disadvantages": [UnitType.SOLDIER, UnitType.JEEP]
        },
        UnitType.ANTI_TANK: {
            "health": 55, "attack": 40, "defense": 12, "move_range": 3, "vision": 2,
            "cost": 350, "upkeep": 18, "advantages": [UnitType.TANK],
            "disadvantages": [UnitType.SOLDIER, UnitType.PLANE]
        },
        UnitType.MINE: {
            "health": 1, "attack": 100, "defense": 0, "move_range": 0, "vision": 0,
            "cost": 50, "upkeep": 0, "advantages": [UnitType.TANK, UnitType.JEEP],
            "disadvantages": []
        }
    }

    def __init__(self, unit_type: UnitType, player_id: int, x: int, y: int, unit_id: int):
        self.unit_type = unit_type
        self.player_id = player_id
        self.x = x
        self.y = y
        self.id = unit_id

        stats = self.UNIT_STATS[unit_type]
        self.max_health = stats["health"]
        self.current_health = self.max_health
        self.base_attack = stats["attack"]
        self.base_defense = stats["defense"]
        self.move_range = stats["move_range"]
        self.vision = stats["vision"]
        self.cost = stats["cost"]
        self.upkeep = stats["upkeep"]
        self.advantages = stats["advantages"]
        self.disadvantages = stats["disadvantages"]

        self.morale = 100  # 0-100
        self.experience = 0  # Increases with age and combat
        self.level = 1
        self.has_moved = False
        self.has_attacked = False

    def get_effective_attack(self, target_unit=None) -> float:
        """Calculate effective attack based on morale, damage, experience, and advantages"""
        damage_factor = self.current_health / self.max_health
        morale_factor = self.morale / 100
        experience_factor = 1 + (self.experience / 100) * 0.5  # Max 50% bonus from experience

        attack = self.base_attack * damage_factor * morale_factor * experience_factor

        # Type advantage/disadvantage
        if target_unit:
            if target_unit.unit_type in self.advantages:
                attack *= 1.5
            elif target_unit.unit_type in self.disadvantages:
                attack *= 0.6

        return attack

    def get_effective_defense(self, attacker_unit=None) -> float:
        """Calculate effective defense"""
        damage_factor = self.current_health / self.max_health
        morale_factor = self.morale / 100
        experience_factor = 1 + (self.experience / 100) * 0.3

        defense = self.base_defense * damage_factor * morale_factor * experience_factor

        return defense

    def take_damage(self, damage: float) -> bool:
        """Apply damage to unit. Returns True if unit is destroyed"""
        self.current_health -= damage

        # Morale decreases when taking damage
        morale_loss = (damage / self.max_health) * 20
        self.morale = max(0, self.morale - morale_loss)

        return self.current_health <= 0

    def gain_experience(self, amount: int):
        """Gain experience points"""
        self.experience += amount

        # Level up every 100 XP
        new_level = 1 + (self.experience // 100)
        if new_level > self.level:
            self.level = new_level
            self.morale = min(100, self.morale + 20)  # Morale boost on level up

    def reset_turn(self):
        """Reset unit state for new turn"""
        self.has_moved = False
        self.has_attacked = False
        # Morale slowly recovers
        self.morale = min(100, self.morale + 5)

    def to_dict(self):
        """Serialize unit to dictionary"""
        return {
            "id": self.id,
            "type": self.unit_type.value,
            "player_id": self.player_id,
            "x": self.x,
            "y": self.y,
            "health": self.current_health,
            "max_health": self.max_health,
            "morale": self.morale,
            "experience": self.experience,
            "level": self.level,
            "has_moved": self.has_moved,
            "has_attacked": self.has_attacked,
            "move_range": self.move_range,
            "vision": self.vision,
            "attack": self.base_attack,
            "defense": self.base_defense
        }

class Building:
    BUILDING_STATS = {
        BuildingType.HQ: {
            "health": 500, "cost": 0, "income": 100, "build_time": 0
        },
        BuildingType.BARRACKS: {
            "health": 200, "cost": 300, "income": 50, "build_time": 2
        },
        BuildingType.FACTORY: {
            "health": 250, "cost": 500, "income": 100, "build_time": 3
        },
        BuildingType.AIRFIELD: {
            "health": 300, "cost": 800, "income": 80, "build_time": 4
        },
        BuildingType.RESEARCH_LAB: {
            "health": 150, "cost": 600, "income": 30, "build_time": 3
        },
        BuildingType.POWER_PLANT: {
            "health": 200, "cost": 400, "income": 150, "build_time": 3
        }
    }

    def __init__(self, building_type: BuildingType, player_id: int, x: int, y: int, building_id: int):
        self.building_type = building_type
        self.player_id = player_id
        self.x = x
        self.y = y
        self.id = building_id

        stats = self.BUILDING_STATS[building_type]
        self.max_health = stats["health"]
        self.current_health = self.max_health
        self.cost = stats["cost"]
        self.income = stats["income"]
        self.build_time = stats["build_time"]
        self.turns_remaining = self.build_time
        self.is_complete = (self.build_time == 0)

    def progress_construction(self) -> bool:
        """Advance construction by one turn. Returns True if completed"""
        if not self.is_complete:
            self.turns_remaining -= 1
            if self.turns_remaining <= 0:
                self.is_complete = True
                return True
        return False

    def take_damage(self, damage: float) -> bool:
        """Apply damage. Returns True if destroyed"""
        self.current_health -= damage
        return self.current_health <= 0

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.building_type.value,
            "player_id": self.player_id,
            "x": self.x,
            "y": self.y,
            "health": self.current_health,
            "max_health": self.max_health,
            "income": self.income,
            "is_complete": self.is_complete,
            "turns_remaining": self.turns_remaining
        }

class FogOfWar:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        # 0 = unexplored, 1-100 = fog density (100 = fully fogged), -1 = visible
        self.fog = [[100 for _ in range(width)] for _ in range(height)]
        self.last_seen = {}  # (x, y) -> turn_number

    def reveal_area(self, x: int, y: int, radius: int, turn_number: int):
        """Reveal area around a point"""
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                dist = math.sqrt(dx*dx + dy*dy)
                if dist <= radius:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.width and 0 <= ny < self.height:
                        self.fog[ny][nx] = -1  # Visible
                        self.last_seen[(nx, ny)] = turn_number

    def update_fog_recovery(self, visible_positions: set, turn_number: int):
        """Slowly recover fog in areas not currently visible"""
        for y in range(self.height):
            for x in range(self.width):
                if (x, y) not in visible_positions:
                    if self.fog[y][x] == -1:
                        # Start fogging over
                        self.fog[y][x] = 10
                    elif 0 < self.fog[y][x] < 100:
                        # Gradually increase fog
                        self.fog[y][x] = min(100, self.fog[y][x] + 15)

    def is_visible(self, x: int, y: int) -> bool:
        """Check if position is currently visible"""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.fog[y][x] == -1
        return False

    def get_fog_density(self, x: int, y: int) -> int:
        """Get fog density at position (0-100, -1 for visible)"""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.fog[y][x]
        return 100

class GameState:
    def __init__(self, width: int = 40, height: int = 30):
        self.width = width
        self.height = height
        self.turn_number = 0
        self.current_player = 1

        self.players = {
            1: {"money": 1000, "income": 100, "name": "Player 1"},
            2: {"money": 1000, "income": 100, "name": "AI Opponent"}
        }

        self.units: Dict[int, Unit] = {}
        self.buildings: Dict[int, Building] = {}
        self.next_unit_id = 1
        self.next_building_id = 1

        # Separate fog of war for each player
        self.fog_of_war = {
            1: FogOfWar(width, height),
            2: FogOfWar(width, height)
        }

        self.initialize_game()

    def initialize_game(self):
        """Set up initial game state"""
        # Player 1 HQ (bottom-left)
        hq1 = Building(BuildingType.HQ, 1, 5, self.height - 5, self.next_building_id)
        self.buildings[self.next_building_id] = hq1
        self.next_building_id += 1

        # Player 2 HQ (top-right)
        hq2 = Building(BuildingType.HQ, 2, self.width - 6, 5, self.next_building_id)
        self.buildings[self.next_building_id] = hq2
        self.next_building_id += 1

        # Starting units for Player 1
        self.spawn_unit(UnitType.SOLDIER, 1, 4, self.height - 5)
        self.spawn_unit(UnitType.SOLDIER, 1, 6, self.height - 5)
        self.spawn_unit(UnitType.TANK, 1, 5, self.height - 6)
        self.spawn_unit(UnitType.JEEP, 1, 7, self.height - 4)

        # Starting units for Player 2
        self.spawn_unit(UnitType.SOLDIER, 2, self.width - 7, 5)
        self.spawn_unit(UnitType.SOLDIER, 2, self.width - 5, 5)
        self.spawn_unit(UnitType.TANK, 2, self.width - 6, 6)
        self.spawn_unit(UnitType.JEEP, 2, self.width - 8, 4)

        # Initial fog of war reveal
        self.update_fog_of_war(1)
        self.update_fog_of_war(2)

    def spawn_unit(self, unit_type: UnitType, player_id: int, x: int, y: int) -> Optional[Unit]:
        """Create a new unit"""
        unit = Unit(unit_type, player_id, x, y, self.next_unit_id)
        self.units[self.next_unit_id] = unit
        self.next_unit_id += 1
        return unit

    def spawn_building(self, building_type: BuildingType, player_id: int, x: int, y: int) -> Optional[Building]:
        """Create a new building"""
        # Check if position is occupied
        if self.get_unit_at(x, y) or self.get_building_at(x, y):
            return None

        # Check if player can afford it
        cost = Building.BUILDING_STATS[building_type]["cost"]
        if self.players[player_id]["money"] < cost:
            return None

        self.players[player_id]["money"] -= cost

        building = Building(building_type, player_id, x, y, self.next_building_id)
        self.buildings[self.next_building_id] = building
        self.next_building_id += 1
        return building

    def get_unit_at(self, x: int, y: int) -> Optional[Unit]:
        """Get unit at position"""
        for unit in self.units.values():
            if unit.x == x and unit.y == y:
                return unit
        return None

    def get_building_at(self, x: int, y: int) -> Optional[Building]:
        """Get building at position"""
        for building in self.buildings.values():
            if building.x == x and building.y == y:
                return building
        return None

    def move_unit(self, unit_id: int, target_x: int, target_y: int) -> bool:
        """Move a unit to target position"""
        unit = self.units.get(unit_id)
        if not unit or unit.has_moved:
            return False

        # Check distance
        dist = math.sqrt((target_x - unit.x)**2 + (target_y - unit.y)**2)
        if dist > unit.move_range:
            return False

        # Check if target is occupied
        if self.get_unit_at(target_x, target_y):
            return False

        unit.x = target_x
        unit.y = target_y
        unit.has_moved = True

        # Update fog of war
        self.update_fog_of_war(unit.player_id)

        return True

    def attack_unit(self, attacker_id: int, target_id: int) -> Dict:
        """Execute attack between units"""
        attacker = self.units.get(attacker_id)
        target = self.units.get(target_id)

        if not attacker or not target or attacker.has_attacked:
            return {"success": False, "message": "Invalid attack"}

        # Check if target is in range
        dist = math.sqrt((target.x - attacker.x)**2 + (target.y - attacker.y)**2)
        attack_range = 1 if attacker.unit_type != UnitType.ARTILLERY else 3

        if dist > attack_range:
            return {"success": False, "message": "Target out of range"}

        # Calculate damage
        attacker_power = attacker.get_effective_attack(target)
        target_defense = target.get_effective_defense(attacker)

        damage = max(10, attacker_power - target_defense * 0.5)

        # Apply damage
        target_destroyed = target.take_damage(damage)

        # Counter-attack if target survives and is in range
        counter_damage = 0
        attacker_destroyed = False
        if not target_destroyed and dist <= 1:
            counter_power = target.get_effective_attack(attacker)
            attacker_defense = attacker.get_effective_defense(target)
            counter_damage = max(5, counter_power * 0.5 - attacker_defense * 0.3)
            attacker_destroyed = attacker.take_damage(counter_damage)

        # Gain experience
        if target_destroyed:
            attacker.gain_experience(50)
            self.players[attacker.player_id]["money"] += 50
        else:
            attacker.gain_experience(10)

        if attacker_destroyed:
            target.gain_experience(50)
            self.players[target.player_id]["money"] += 50

        attacker.has_attacked = True

        # Remove destroyed units
        if target_destroyed:
            del self.units[target_id]
        if attacker_destroyed:
            del self.units[attacker_id]

        return {
            "success": True,
            "damage": damage,
            "counter_damage": counter_damage,
            "target_destroyed": target_destroyed,
            "attacker_destroyed": attacker_destroyed
        }

    def perform_isr(self, player_id: int, start_x: int, start_y: int, end_x: int, end_y: int) -> bool:
        """Perform ISR (surveillance) flight"""
        cost = 200
        if self.players[player_id]["money"] < cost:
            return False

        self.players[player_id]["money"] -= cost

        # Reveal path
        steps = max(abs(end_x - start_x), abs(end_y - start_y))
        if steps == 0:
            return False

        for i in range(steps + 1):
            t = i / steps
            x = int(start_x + (end_x - start_x) * t)
            y = int(start_y + (end_y - start_y) * t)
            self.fog_of_war[player_id].reveal_area(x, y, 3, self.turn_number)

        return True

    def update_fog_of_war(self, player_id: int):
        """Update fog of war based on unit positions"""
        visible_positions = set()

        # Reveal areas around units
        for unit in self.units.values():
            if unit.player_id == player_id:
                self.fog_of_war[player_id].reveal_area(unit.x, unit.y, unit.vision, self.turn_number)

                # Mark positions as visible
                for dy in range(-unit.vision, unit.vision + 1):
                    for dx in range(-unit.vision, unit.vision + 1):
                        dist = math.sqrt(dx*dx + dy*dy)
                        if dist <= unit.vision:
                            nx, ny = unit.x + dx, unit.y + dy
                            if 0 <= nx < self.width and 0 <= ny < self.height:
                                visible_positions.add((nx, ny))

        # Reveal areas around buildings
        for building in self.buildings.values():
            if building.player_id == player_id and building.is_complete:
                self.fog_of_war[player_id].reveal_area(building.x, building.y, 2, self.turn_number)
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        nx, ny = building.x + dx, building.y + dy
                        if 0 <= nx < self.width and 0 <= ny < self.height:
                            visible_positions.add((nx, ny))

        # Update fog recovery
        self.fog_of_war[player_id].update_fog_recovery(visible_positions, self.turn_number)

    def end_turn(self):
        """End current player's turn"""
        # Progress building construction
        completed_buildings = []
        for building in self.buildings.values():
            if building.player_id == self.current_player and building.progress_construction():
                completed_buildings.append(building)

        # Calculate income
        income = 0
        for building in self.buildings.values():
            if building.player_id == self.current_player and building.is_complete:
                income += building.income

        # Pay upkeep for units
        upkeep = sum(unit.upkeep for unit in self.units.values() if unit.player_id == self.current_player)

        self.players[self.current_player]["money"] += income - upkeep
        self.players[self.current_player]["income"] = income

        # Reset all units for this player
        for unit in self.units.values():
            if unit.player_id == self.current_player:
                unit.reset_turn()

        # Switch player
        self.current_player = 2 if self.current_player == 1 else 1

        # Increment turn
        if self.current_player == 1:
            self.turn_number += 1

        # Update fog of war
        self.update_fog_of_war(self.current_player)

    def get_visible_state(self, player_id: int) -> Dict:
        """Get game state visible to a specific player"""
        visible_units = []
        for unit in self.units.values():
            if unit.player_id == player_id or self.fog_of_war[player_id].is_visible(unit.x, unit.y):
                visible_units.append(unit.to_dict())

        visible_buildings = []
        for building in self.buildings.values():
            if building.player_id == player_id or self.fog_of_war[player_id].is_visible(building.x, building.y):
                visible_buildings.append(building.to_dict())

        # Fog map
        fog_map = []
        for y in range(self.height):
            row = []
            for x in range(self.width):
                row.append(self.fog_of_war[player_id].get_fog_density(x, y))
            fog_map.append(row)

        return {
            "turn_number": self.turn_number,
            "current_player": self.current_player,
            "player_data": self.players[player_id],
            "units": visible_units,
            "buildings": visible_buildings,
            "fog_map": fog_map,
            "width": self.width,
            "height": self.height
        }

    def check_victory(self) -> Optional[int]:
        """Check if a player has won"""
        player1_has_hq = any(b.building_type == BuildingType.HQ and b.player_id == 1
                            for b in self.buildings.values())
        player2_has_hq = any(b.building_type == BuildingType.HQ and b.player_id == 2
                            for b in self.buildings.values())

        if not player1_has_hq:
            return 2
        if not player2_has_hq:
            return 1

        return None
