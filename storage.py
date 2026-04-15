from __future__ import annotations

from datetime import date, datetime
import json
from pathlib import Path
import uuid
from typing import Any, Dict

from models import Garden, Obstacle, PlantPlacement


FILE_VERSION = 1


def _coerce_id(value: Any) -> str:
    text = str(value or "").strip()
    return text if text else str(uuid.uuid4())


def _date_to_str(value: date) -> str:
    return value.isoformat()


def _date_from_str(value: str) -> date:
    return date.fromisoformat(value)


def garden_to_dict(garden: Garden) -> Dict[str, Any]:
    return {
        "version": FILE_VERSION,
        "garden": {
            "width": garden.width,
            "height": garden.height,
            "shape": garden.shape,
            "obstacles": [
                {
                    "id": o.id,
                    "kind": o.kind,
                    "x": o.x,
                    "y": o.y,
                    "width": o.width,
                    "height": o.height,
                    "radius": o.radius,
                }
                for o in garden.obstacles
            ],
            "plants": [
                {
                    "id": p.id,
                    "species": p.species,
                    "date_planted": _date_to_str(p.date_planted),
                    "estimated_harvest_date": _date_to_str(p.estimated_harvest_date),
                    "watering_frequency_days": p.watering_frequency_days,
                    "x": p.x,
                    "y": p.y,
                    "radius": p.radius,
                }
                for p in garden.plants
            ],
        },
        "saved_at": datetime.now().isoformat(timespec="seconds"),
    }


def garden_from_dict(data: Dict[str, Any]) -> Garden:
    payload = data.get("garden", {})
    garden = Garden(
        width=float(payload.get("width", 20)),
        height=float(payload.get("height", 15)),
        shape=str(payload.get("shape", "rectangle")),
    )

    for item in payload.get("obstacles", []):
        garden.obstacles.append(
            Obstacle(
                id=_coerce_id(item.get("id")),
                kind=str(item.get("kind", "rectangle")),
                x=float(item.get("x", 0)),
                y=float(item.get("y", 0)),
                width=float(item.get("width", 0)),
                height=float(item.get("height", 0)),
                radius=float(item.get("radius", 0)),
            )
        )

    for item in payload.get("plants", []):
        garden.plants.append(
            PlantPlacement(
                id=_coerce_id(item.get("id")),
                species=str(item.get("species", "Unknown")),
                date_planted=_date_from_str(str(item.get("date_planted", date.today().isoformat()))),
                estimated_harvest_date=_date_from_str(
                    str(item.get("estimated_harvest_date", date.today().isoformat()))
                ),
                watering_frequency_days=int(item.get("watering_frequency_days", 3)),
                x=float(item.get("x", 0)),
                y=float(item.get("y", 0)),
                radius=float(item.get("radius", 0.3)),
            )
        )

    return garden


def save_garden_to_file(garden: Garden, file_path: str) -> None:
    path = Path(file_path)
    path.write_text(json.dumps(garden_to_dict(garden), indent=2), encoding="utf-8")


def load_garden_from_file(file_path: str) -> Garden:
    path = Path(file_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    return garden_from_dict(data)
