from __future__ import annotations

from datetime import date, timedelta
import json
from typing import List, Optional

import geometry
from models import Garden, Obstacle, PlantPlacement, PlantSpecies
import storage


class PlannerController:
    def __init__(self) -> None:
        self.catalog: List[PlantSpecies] = self._build_catalog()
        self.garden = Garden(width=20, height=15, shape="rectangle")
        self.undo_stack: List[str] = []
        self.redo_stack: List[str] = []

    def _build_catalog(self) -> List[PlantSpecies]:
        return [
            PlantSpecies("Tomato", 80, 2, 0.7, "#e74c3c"),
            PlantSpecies("Carrot", 70, 3, 0.4, "#f39c12"),
            PlantSpecies("Lettuce", 45, 2, 0.4, "#2ecc71"),
            PlantSpecies("Cucumber", 60, 2, 0.8, "#27ae60"),
            PlantSpecies("Bell Pepper", 75, 2, 0.7, "#e67e22"),
            PlantSpecies("Spinach", 40, 2, 0.35, "#1e8449"),
            PlantSpecies("Onion", 90, 4, 0.35, "#d4ac0d"),
            PlantSpecies("Potato", 95, 3, 0.8, "#a04000"),
            PlantSpecies("Broccoli", 85, 3, 0.75, "#145a32"),
            PlantSpecies("Zucchini", 55, 2, 0.9, "#7dcea0"),
            PlantSpecies("Pea", 65, 2, 0.45, "#58d68d"),
            PlantSpecies("Radish", 30, 2, 0.3, "#c0392b"),
            PlantSpecies("Strawberries", 85, 2, 0.5, "#d63031"),
            PlantSpecies("Courgette", 55, 2, 0.9, "#6ab04c"),
            PlantSpecies("Pumpkin", 100, 3, 1.1, "#f0932b"),
            PlantSpecies("Garlic", 240, 5, 0.35, "#c7a86b"),
            PlantSpecies("Lavednar", 90, 4, 0.55, "#8e44ad"),
            PlantSpecies("Ptotatoes", 95, 3, 0.8, "#8e5a2b"),
            PlantSpecies("Peas", 65, 2, 0.45, "#78e08f"),
        ]

    def _snapshot(self) -> str:
        return json.dumps(storage.garden_to_dict(self.garden), sort_keys=True)

    def _restore_snapshot(self, snapshot: str) -> None:
        self.garden = storage.garden_from_dict(json.loads(snapshot))

    def _record_before_change(self) -> str:
        return self._snapshot()

    def _record_after_change(self, before: str) -> None:
        after = self._snapshot()
        if before != after:
            self.undo_stack.append(before)
            self.redo_stack.clear()

    def set_garden(self, width: float, height: float, shape: str) -> bool:
        if width <= 0 or height <= 0:
            return False

        if shape == "square":
            side = min(width, height)
            width, height = side, side

        before = self._record_before_change()
        self.garden = Garden(width=width, height=height, shape=shape)
        self._record_after_change(before)
        return True

    def get_species(self, name: str) -> Optional[PlantSpecies]:
        return next((s for s in self.catalog if s.name == name), None)

    def add_obstacle(self, obstacle: Obstacle) -> bool:
        before = self._record_before_change()
        if not geometry.validate_obstacle_placement(self.garden, obstacle):
            return False
        self.garden.obstacles.append(obstacle)
        self._record_after_change(before)
        return True

    def update_obstacle(self, obstacle_id: str, candidate: Obstacle) -> bool:
        target = self.get_obstacle(obstacle_id)
        if not target:
            return False

        before = self._record_before_change()
        if not geometry.validate_obstacle_placement(self.garden, candidate, ignore_obstacle_id=obstacle_id):
            return False

        target.kind = candidate.kind
        target.x = candidate.x
        target.y = candidate.y
        target.width = candidate.width
        target.height = candidate.height
        target.radius = candidate.radius

        self._record_after_change(before)
        return True

    def delete_obstacle(self, obstacle_id: str) -> bool:
        before = self._record_before_change()
        original_count = len(self.garden.obstacles)
        self.garden.obstacles = [o for o in self.garden.obstacles if o.id != obstacle_id]
        self._record_after_change(before)
        return len(self.garden.obstacles) != original_count

    def add_plant(self, species_name: str, x: float, y: float, planted: Optional[date] = None) -> bool:
        species = self.get_species(species_name)
        if not species:
            return False

        planted_date = planted or date.today()
        harvest = planted_date + timedelta(days=species.days_to_harvest)
        radius = max(0.15, species.spacing * 0.5)

        before = self._record_before_change()
        if not geometry.validate_plant_placement(self.garden, x, y, radius):
            return False

        placement = PlantPlacement(
            species=species.name,
            date_planted=planted_date,
            estimated_harvest_date=harvest,
            watering_frequency_days=species.watering_frequency_days,
            x=x,
            y=y,
            radius=radius,
        )
        self.garden.plants.append(placement)
        self._record_after_change(before)
        return True

    def move_plant(self, plant_id: str, x: float, y: float) -> bool:
        plant = self.get_plant(plant_id)
        if not plant:
            return False

        before = self._record_before_change()
        if not geometry.validate_plant_placement(self.garden, x, y, plant.radius, ignore_plant_id=plant_id):
            return False

        plant.x = x
        plant.y = y
        self._record_after_change(before)
        return True

    def delete_plant(self, plant_id: str) -> bool:
        before = self._record_before_change()
        original_count = len(self.garden.plants)
        self.garden.plants = [p for p in self.garden.plants if p.id != plant_id]
        self._record_after_change(before)
        return len(self.garden.plants) != original_count

    def get_plant(self, plant_id: str) -> Optional[PlantPlacement]:
        return next((p for p in self.garden.plants if p.id == plant_id), None)

    def get_obstacle(self, obstacle_id: str) -> Optional[Obstacle]:
        return next((o for o in self.garden.obstacles if o.id == obstacle_id), None)

    def can_place_plant(self, species_name: str, x: float, y: float, ignore_plant_id: Optional[str] = None) -> bool:
        species = self.get_species(species_name)
        if not species:
            return False
        radius = max(0.15, species.spacing * 0.5)
        return geometry.validate_plant_placement(self.garden, x, y, radius, ignore_plant_id=ignore_plant_id)

    def can_place_obstacle(self, obstacle: Obstacle, ignore_obstacle_id: Optional[str] = None) -> bool:
        return geometry.validate_obstacle_placement(self.garden, obstacle, ignore_obstacle_id=ignore_obstacle_id)

    def undo(self) -> bool:
        if not self.undo_stack:
            return False
        current = self._snapshot()
        snapshot = self.undo_stack.pop()
        self.redo_stack.append(current)
        self._restore_snapshot(snapshot)
        return True

    def redo(self) -> bool:
        if not self.redo_stack:
            return False
        current = self._snapshot()
        snapshot = self.redo_stack.pop()
        self.undo_stack.append(current)
        self._restore_snapshot(snapshot)
        return True

    def save_to_file(self, file_path: str) -> None:
        storage.save_garden_to_file(self.garden, file_path)

    def load_from_file(self, file_path: str) -> None:
        self.garden = storage.load_garden_from_file(file_path)
        self.undo_stack.clear()
        self.redo_stack.clear()
