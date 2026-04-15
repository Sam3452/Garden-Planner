from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import List
import uuid


@dataclass
class PlantSpecies:
    name: str
    days_to_harvest: int
    watering_frequency_days: int
    spacing: float
    color: str


@dataclass
class Obstacle:
    kind: str  # rectangle | circle
    x: float
    y: float
    width: float = 0.0
    height: float = 0.0
    radius: float = 0.0
    id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass
class PlantPlacement:
    species: str
    date_planted: date
    estimated_harvest_date: date
    watering_frequency_days: int
    x: float
    y: float
    radius: float
    id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass
class Garden:
    width: float
    height: float
    shape: str  # rectangle | square | l-shape | circle
    obstacles: List[Obstacle] = field(default_factory=list)
    plants: List[PlantPlacement] = field(default_factory=list)
