from __future__ import annotations

import math
from typing import Optional

from models import Garden, Obstacle, PlantPlacement


def _distance(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.hypot(x2 - x1, y2 - y1)


def point_in_garden(garden: Garden, x: float, y: float) -> bool:
    if x < 0 or y < 0 or x > garden.width or y > garden.height:
        return False

    if garden.shape == "rectangle":
        return True

    if garden.shape == "square":
        side = min(garden.width, garden.height)
        return 0 <= x <= side and 0 <= y <= side

    if garden.shape == "l-shape":
        cut_x = garden.width * 0.5
        cut_y = garden.height * 0.5
        return x <= cut_x or y >= cut_y

    if garden.shape == "circle":
        cx = garden.width * 0.5
        cy = garden.height * 0.5
        r = min(garden.width, garden.height) * 0.5
        return _distance(x, y, cx, cy) <= r

    return False


def _sample_circle_points(cx: float, cy: float, radius: float, samples: int = 16):
    yield cx, cy
    for i in range(samples):
        a = 2 * math.pi * i / samples
        yield cx + math.cos(a) * radius, cy + math.sin(a) * radius


def plant_fits_garden(garden: Garden, x: float, y: float, radius: float) -> bool:
    for px, py in _sample_circle_points(x, y, radius, samples=24):
        if not point_in_garden(garden, px, py):
            return False
    return True


def obstacle_fits_garden(garden: Garden, obstacle: Obstacle) -> bool:
    if obstacle.kind == "rectangle":
        corners = [
            (obstacle.x, obstacle.y),
            (obstacle.x + obstacle.width, obstacle.y),
            (obstacle.x, obstacle.y + obstacle.height),
            (obstacle.x + obstacle.width, obstacle.y + obstacle.height),
        ]
        return all(point_in_garden(garden, x, y) for x, y in corners)

    if obstacle.kind == "circle":
        return all(
            point_in_garden(garden, x, y)
            for x, y in _sample_circle_points(obstacle.x, obstacle.y, obstacle.radius, samples=24)
        )

    return False


def _rect_rect_intersect(ax: float, ay: float, aw: float, ah: float, bx: float, by: float, bw: float, bh: float) -> bool:
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def _circle_circle_intersect(ax: float, ay: float, ar: float, bx: float, by: float, br: float) -> bool:
    return _distance(ax, ay, bx, by) < (ar + br)


def _circle_rect_intersect(cx: float, cy: float, r: float, rx: float, ry: float, rw: float, rh: float) -> bool:
    nearest_x = max(rx, min(cx, rx + rw))
    nearest_y = max(ry, min(cy, ry + rh))
    return _distance(cx, cy, nearest_x, nearest_y) < r


def obstacle_intersects_obstacle(a: Obstacle, b: Obstacle) -> bool:
    if a.kind == "rectangle" and b.kind == "rectangle":
        return _rect_rect_intersect(a.x, a.y, a.width, a.height, b.x, b.y, b.width, b.height)

    if a.kind == "circle" and b.kind == "circle":
        return _circle_circle_intersect(a.x, a.y, a.radius, b.x, b.y, b.radius)

    circle, rect = (a, b) if a.kind == "circle" else (b, a)
    return _circle_rect_intersect(circle.x, circle.y, circle.radius, rect.x, rect.y, rect.width, rect.height)


def plant_intersects_obstacle(plant_x: float, plant_y: float, plant_r: float, obstacle: Obstacle) -> bool:
    if obstacle.kind == "rectangle":
        return _circle_rect_intersect(plant_x, plant_y, plant_r, obstacle.x, obstacle.y, obstacle.width, obstacle.height)
    return _circle_circle_intersect(plant_x, plant_y, plant_r, obstacle.x, obstacle.y, obstacle.radius)


def plant_intersects_plant(a: PlantPlacement, b: PlantPlacement) -> bool:
    return _circle_circle_intersect(a.x, a.y, a.radius, b.x, b.y, b.radius)


def validate_obstacle_placement(
    garden: Garden,
    candidate: Obstacle,
    ignore_obstacle_id: Optional[str] = None,
) -> bool:
    if candidate.kind not in {"rectangle", "circle"}:
        return False

    if candidate.kind == "rectangle" and (candidate.width <= 0 or candidate.height <= 0):
        return False

    if candidate.kind == "circle" and candidate.radius <= 0:
        return False

    if not obstacle_fits_garden(garden, candidate):
        return False

    for obstacle in garden.obstacles:
        if obstacle.id == ignore_obstacle_id:
            continue
        if obstacle_intersects_obstacle(candidate, obstacle):
            return False

    for plant in garden.plants:
        if plant_intersects_obstacle(plant.x, plant.y, plant.radius, candidate):
            return False

    return True


def validate_plant_placement(
    garden: Garden,
    x: float,
    y: float,
    radius: float,
    ignore_plant_id: Optional[str] = None,
) -> bool:
    if radius <= 0:
        return False

    if not plant_fits_garden(garden, x, y, radius):
        return False

    for obstacle in garden.obstacles:
        if plant_intersects_obstacle(x, y, radius, obstacle):
            return False

    for plant in garden.plants:
        if plant.id == ignore_plant_id:
            continue
        if _circle_circle_intersect(x, y, radius, plant.x, plant.y, plant.radius):
            return False

    return True


def point_in_obstacle(obstacle: Obstacle, x: float, y: float) -> bool:
    if obstacle.kind == "rectangle":
        return obstacle.x <= x <= obstacle.x + obstacle.width and obstacle.y <= y <= obstacle.y + obstacle.height
    return _distance(x, y, obstacle.x, obstacle.y) <= obstacle.radius


def point_in_plant(plant: PlantPlacement, x: float, y: float) -> bool:
    return _distance(x, y, plant.x, plant.y) <= plant.radius
