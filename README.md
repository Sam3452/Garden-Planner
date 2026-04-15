# Garden Planner (Tkinter, Standard Library Only)

A desktop garden planning app built with Python 3 and Tkinter.

## Run

1. Ensure Python 3 is installed.
2. In the project folder, run:

   ```bash
   python main.py
   ```

No external packages are required.

## Features

- Garden creation with width, height, and shape:
  - rectangle
  - square
  - l-shape
  - circle
- Canvas rendering with visible grid
- Obstacles (rectangle and circle)
  - add
  - move
  - resize
- Plant catalog (12 built-in species)
- Plant placement with valid/invalid visual feedback
- Placement rules block:
  - out-of-bounds placement
  - obstacle overlap
  - plant overlap
- Plant metadata tracked per placement:
  - species
  - planted date
  - estimated harvest date (auto-calculated)
  - watering frequency
- Hover tooltip for plant details
- Select/move/delete plants and obstacles
- Undo/redo for key actions
- Save/load plan as JSON

## Controls (Mouse + Keyboard)

### Mouse

- Select a tool in the left sidebar:
  - **Select / Move**
    - Click plant to select and drag to move
    - Click obstacle to select and drag to move
    - Drag rectangle corner handles to resize
    - Drag circle right-side handle to resize
  - **Place Plant**
    - Choose species from the catalog
    - Move mouse to see placement preview
    - Click to place
  - **Add Rectangle Obstacle**
    - Click and drag to define rectangle
  - **Add Circle Obstacle**
    - Click for center, drag for radius
  - **Delete**
    - Click plant/obstacle to delete

### Keyboard

- `Delete`: delete selected item
- `Ctrl+Z`: undo
- `Ctrl+Y`: redo

## JSON Save Format (Summary)

Top-level object:

- `version` (int)
- `saved_at` (ISO datetime string)
- `garden` (object)
  - `width` (number)
  - `height` (number)
  - `shape` (string)
  - `obstacles` (array)
    - `id`, `kind`, `x`, `y`, `width`, `height`, `radius`
  - `plants` (array)
    - `id`, `species`, `date_planted`, `estimated_harvest_date`, `watering_frequency_days`, `x`, `y`, `radius`

## Known Limitations

- L-shape is currently a fixed profile (top-right cutout using half width/height).
- Grid is axis-aligned and not clipped to non-rectangular boundaries.
- Plant symbols use short labels (first two letters), not full text labels.
- Undo/redo uses full state snapshots (simple and reliable, but not memory-optimized for very large plans).

## Next Improvements

- Configurable L-shape cutout ratio and orientation
- Snap-to-grid placement toggle
- Zoom + pan tools
- Optional plant rotation and bed grouping
- Per-plant notes/reminders and watering task timeline
- Stronger accessibility support (high-contrast themes, keyboard-only editing)
