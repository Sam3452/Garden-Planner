from __future__ import annotations

from datetime import date
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import geometry
from models import Obstacle
from planner_controller import PlannerController
from tooltip import Tooltip


class GardenPlannerView:
    def __init__(self, root: tk.Tk, controller: PlannerController) -> None:
        self.root = root
        self.controller = controller

        self.margin = 24
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0

        self.mode_var = tk.StringVar(value="select")
        self.shape_var = tk.StringVar(value=self.controller.garden.shape)
        self.width_var = tk.StringVar(value=str(self.controller.garden.width))
        self.height_var = tk.StringVar(value=str(self.controller.garden.height))

        self.selected_plant_id: str | None = None
        self.selected_obstacle_id: str | None = None
        self.preview_plant_pos: tuple[float, float] | None = None
        self.preview_plant_valid = False
        self.drag_state: dict | None = None

        self.tooltip = Tooltip(root)
        self.status_var = tk.StringVar(value="Ready")

        self._build_ui()
        self._bind_events()
        self.refresh()

    def _build_ui(self) -> None:
        self.root.title("Garden Planner")
        self.root.geometry("1200x760")

        container = ttk.Frame(self.root)
        container.pack(fill="both", expand=True)

        sidebar = ttk.Frame(container, padding=10)
        sidebar.pack(side="left", fill="y")

        canvas_wrap = ttk.Frame(container)
        canvas_wrap.pack(side="left", fill="both", expand=True)

        ttk.Label(sidebar, text="Garden Planner", font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(0, 8))

        form = ttk.LabelFrame(sidebar, text="Garden")
        form.pack(fill="x", pady=4)

        ttk.Label(form, text="Width").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        ttk.Entry(form, textvariable=self.width_var, width=10).grid(row=0, column=1, sticky="ew", padx=6, pady=4)
        ttk.Label(form, text="Height").grid(row=1, column=0, sticky="w", padx=6, pady=4)
        ttk.Entry(form, textvariable=self.height_var, width=10).grid(row=1, column=1, sticky="ew", padx=6, pady=4)
        ttk.Label(form, text="Shape").grid(row=2, column=0, sticky="w", padx=6, pady=4)
        shape_menu = ttk.Combobox(form, textvariable=self.shape_var, state="readonly", width=12)
        shape_menu["values"] = ("rectangle", "square", "l-shape", "circle")
        shape_menu.grid(row=2, column=1, sticky="ew", padx=6, pady=4)
        ttk.Button(form, text="Create / Reset", command=self._create_garden).grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=6, pady=(6, 8)
        )

        tools = ttk.LabelFrame(sidebar, text="Tools")
        tools.pack(fill="x", pady=6)
        for value, text in [
            ("select", "Select / Move"),
            ("place_plant", "Place Plant"),
            ("add_rect", "Add Rectangle Obstacle"),
            ("add_circle", "Add Circle Obstacle"),
            ("delete", "Delete"),
        ]:
            ttk.Radiobutton(tools, text=text, value=value, variable=self.mode_var).pack(anchor="w", padx=6, pady=2)

        plants_frame = ttk.LabelFrame(sidebar, text="Plant Catalog")
        plants_frame.pack(fill="both", expand=True, pady=6)

        self.plant_listbox = tk.Listbox(plants_frame, exportselection=False, height=14)
        self.plant_listbox.pack(fill="both", expand=True, padx=6, pady=6)
        for species in self.controller.catalog:
            self.plant_listbox.insert("end", f"{species.name} ({species.days_to_harvest}d)")
        self.plant_listbox.select_set(0)

        actions = ttk.Frame(sidebar)
        actions.pack(fill="x", pady=6)
        ttk.Button(actions, text="Undo", command=self._undo).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ttk.Button(actions, text="Redo", command=self._redo).pack(side="left", fill="x", expand=True, padx=(3, 0))

        file_row = ttk.Frame(sidebar)
        file_row.pack(fill="x", pady=(2, 6))
        ttk.Button(file_row, text="Save", command=self._save).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ttk.Button(file_row, text="Load", command=self._load).pack(side="left", fill="x", expand=True, padx=(3, 0))

        ttk.Button(sidebar, text="Delete Selected", command=self._delete_selected).pack(fill="x", pady=(0, 6))

        self.canvas = tk.Canvas(canvas_wrap, bg="#f5f7fa", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        status = ttk.Label(self.root, textvariable=self.status_var, anchor="w")
        status.pack(fill="x", padx=8, pady=(0, 8))

    def _bind_events(self) -> None:
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.canvas.bind("<Motion>", self._on_canvas_motion)
        self.canvas.bind("<Leave>", lambda _e: self.tooltip.hide())
        self.plant_listbox.bind("<<ListboxSelect>>", lambda _e: self.refresh())

        self.root.bind("<Delete>", lambda _e: self._delete_selected())
        self.root.bind("<Control-z>", lambda _e: self._undo())
        self.root.bind("<Control-y>", lambda _e: self._redo())

    def _selected_species_name(self) -> str:
        idx = self.plant_listbox.curselection()
        if not idx:
            return self.controller.catalog[0].name
        return self.controller.catalog[idx[0]].name

    def _create_garden(self) -> None:
        try:
            width = float(self.width_var.get())
            height = float(self.height_var.get())
        except ValueError:
            messagebox.showerror("Invalid input", "Width and height must be numeric values.")
            return

        shape = self.shape_var.get().strip().lower()
        if shape not in {"rectangle", "square", "l-shape", "circle"}:
            messagebox.showerror("Invalid shape", "Choose one of: rectangle, square, l-shape, circle.")
            return

        if not self.controller.set_garden(width, height, shape):
            messagebox.showerror("Invalid garden", "Width and height must be greater than zero.")
            return

        if shape == "square":
            side = min(width, height)
            self.width_var.set(str(side))
            self.height_var.set(str(side))

        self.selected_plant_id = None
        self.selected_obstacle_id = None
        self.preview_plant_pos = None
        self.drag_state = None
        self.status_var.set("Garden reset.")
        self.refresh()

    def _undo(self) -> None:
        if self.controller.undo():
            self.selected_plant_id = None
            self.selected_obstacle_id = None
            self.status_var.set("Undo.")
            self.refresh()

    def _redo(self) -> None:
        if self.controller.redo():
            self.selected_plant_id = None
            self.selected_obstacle_id = None
            self.status_var.set("Redo.")
            self.refresh()

    def _save(self) -> None:
        file_path = filedialog.asksaveasfilename(
            title="Save Garden Plan",
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if not file_path:
            return
        try:
            self.controller.save_to_file(file_path)
            self.status_var.set(f"Saved: {file_path}")
        except OSError as exc:
            messagebox.showerror("Save error", str(exc))

    def _load(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Load Garden Plan",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if not file_path:
            return
        try:
            self.controller.load_from_file(file_path)
            self.width_var.set(str(self.controller.garden.width))
            self.height_var.set(str(self.controller.garden.height))
            self.shape_var.set(self.controller.garden.shape)
            self.selected_plant_id = None
            self.selected_obstacle_id = None
            self.preview_plant_pos = None
            self.drag_state = None
            self.status_var.set(f"Loaded: {file_path}")
            self.refresh()
        except (OSError, ValueError) as exc:
            messagebox.showerror("Load error", str(exc))

    def _delete_selected(self) -> None:
        changed = False
        if self.selected_plant_id:
            changed = self.controller.delete_plant(self.selected_plant_id)
        elif self.selected_obstacle_id:
            changed = self.controller.delete_obstacle(self.selected_obstacle_id)

        if changed:
            self.selected_plant_id = None
            self.selected_obstacle_id = None
            self.status_var.set("Deleted selected item.")
            self.refresh()

    def _on_canvas_configure(self, _event: tk.Event) -> None:
        self.refresh()

    def _update_transform(self) -> None:
        g = self.controller.garden
        cw = max(100, self.canvas.winfo_width())
        ch = max(100, self.canvas.winfo_height())
        usable_w = max(20, cw - 2 * self.margin)
        usable_h = max(20, ch - 2 * self.margin)
        self.scale = min(usable_w / g.width, usable_h / g.height)
        draw_w = g.width * self.scale
        draw_h = g.height * self.scale
        self.offset_x = (cw - draw_w) / 2
        self.offset_y = (ch - draw_h) / 2

    def _to_canvas(self, x: float, y: float) -> tuple[float, float]:
        return self.offset_x + x * self.scale, self.offset_y + y * self.scale

    def _to_garden(self, cx: float, cy: float) -> tuple[float, float]:
        return (cx - self.offset_x) / self.scale, (cy - self.offset_y) / self.scale

    def _draw_grid(self) -> None:
        g = self.controller.garden
        step = max(1, int(max(g.width, g.height) / 30))

        for x in range(0, int(g.width) + 1, step):
            x0, y0 = self._to_canvas(x, 0)
            x1, y1 = self._to_canvas(x, g.height)
            self.canvas.create_line(x0, y0, x1, y1, fill="#dce3ea")

        for y in range(0, int(g.height) + 1, step):
            x0, y0 = self._to_canvas(0, y)
            x1, y1 = self._to_canvas(g.width, y)
            self.canvas.create_line(x0, y0, x1, y1, fill="#dce3ea")

    def _draw_garden_boundary(self) -> None:
        g = self.controller.garden

        if g.shape in {"rectangle", "square", "l-shape"}:
            if g.shape == "l-shape":
                points = [
                    (0, 0),
                    (g.width * 0.5, 0),
                    (g.width * 0.5, g.height * 0.5),
                    (g.width, g.height * 0.5),
                    (g.width, g.height),
                    (0, g.height),
                ]
                cpoints = []
                for x, y in points:
                    cx, cy = self._to_canvas(x, y)
                    cpoints.extend([cx, cy])
                self.canvas.create_polygon(*cpoints, outline="#34495e", fill="#eef6ed", width=2)
            else:
                x0, y0 = self._to_canvas(0, 0)
                x1, y1 = self._to_canvas(g.width, g.height)
                self.canvas.create_rectangle(x0, y0, x1, y1, outline="#34495e", fill="#eef6ed", width=2)
        elif g.shape == "circle":
            cx, cy = self._to_canvas(g.width * 0.5, g.height * 0.5)
            r = min(g.width, g.height) * 0.5 * self.scale
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#34495e", fill="#eef6ed", width=2)

    def _draw_obstacles(self) -> None:
        for obstacle in self.controller.garden.obstacles:
            selected = obstacle.id == self.selected_obstacle_id
            outline = "#f1c40f" if selected else "#616a6b"
            width = 2 if selected else 1

            if obstacle.kind == "rectangle":
                x0, y0 = self._to_canvas(obstacle.x, obstacle.y)
                x1, y1 = self._to_canvas(obstacle.x + obstacle.width, obstacle.y + obstacle.height)
                self.canvas.create_rectangle(x0, y0, x1, y1, fill="#95a5a6", stipple="gray25", outline=outline, width=width)
                if selected:
                    for hx, hy in [
                        (obstacle.x, obstacle.y),
                        (obstacle.x + obstacle.width, obstacle.y),
                        (obstacle.x, obstacle.y + obstacle.height),
                        (obstacle.x + obstacle.width, obstacle.y + obstacle.height),
                    ]:
                        cx, cy = self._to_canvas(hx, hy)
                        self.canvas.create_rectangle(cx - 4, cy - 4, cx + 4, cy + 4, fill="#f1c40f", outline="#7d6608")
            else:
                cx, cy = self._to_canvas(obstacle.x, obstacle.y)
                r = obstacle.radius * self.scale
                self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#95a5a6", stipple="gray25", outline=outline, width=width)
                if selected:
                    hx, hy = self._to_canvas(obstacle.x + obstacle.radius, obstacle.y)
                    self.canvas.create_rectangle(hx - 4, hy - 4, hx + 4, hy + 4, fill="#f1c40f", outline="#7d6608")

    def _draw_plants(self) -> None:
        for plant in self.controller.garden.plants:
            species = self.controller.get_species(plant.species)
            color = species.color if species else "#2ecc71"
            selected = plant.id == self.selected_plant_id
            outline = "#f1c40f" if selected else "#145a32"
            width = 2 if selected else 1

            cx, cy = self._to_canvas(plant.x, plant.y)
            r = plant.radius * self.scale
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=color, outline=outline, width=width)
            self.canvas.create_text(cx, cy, text=plant.species[:2], fill="white", font=("TkDefaultFont", 8, "bold"))

    def _draw_place_preview(self) -> None:
        if self.mode_var.get() != "place_plant" or not self.preview_plant_pos:
            return
        species = self.controller.get_species(self._selected_species_name())
        if not species:
            return

        x, y = self.preview_plant_pos
        cx, cy = self._to_canvas(x, y)
        r = max(0.15, species.spacing * 0.5) * self.scale
        color = "#2ecc71" if self.preview_plant_valid else "#e74c3c"
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=color, width=2, dash=(4, 3))

    def _draw_drag_preview(self) -> None:
        if not self.drag_state:
            return

        action = self.drag_state.get("action")
        current_x = self.drag_state.get("current_x")
        current_y = self.drag_state.get("current_y")

        if current_x is None or current_y is None:
            return

        if action == "create_rect":
            x0 = self.drag_state["start_x"]
            y0 = self.drag_state["start_y"]
            rx = min(x0, current_x)
            ry = min(y0, current_y)
            rw = abs(current_x - x0)
            rh = abs(current_y - y0)
            candidate = Obstacle(kind="rectangle", x=rx, y=ry, width=rw, height=rh)
            valid = self.controller.can_place_obstacle(candidate)
            color = "#27ae60" if valid else "#c0392b"
            c0x, c0y = self._to_canvas(rx, ry)
            c1x, c1y = self._to_canvas(rx + rw, ry + rh)
            self.canvas.create_rectangle(c0x, c0y, c1x, c1y, outline=color, width=2, dash=(4, 3))

        elif action == "create_circle":
            cx = self.drag_state["start_x"]
            cy = self.drag_state["start_y"]
            radius = math.hypot(current_x - cx, current_y - cy)
            candidate = Obstacle(kind="circle", x=cx, y=cy, radius=radius)
            valid = self.controller.can_place_obstacle(candidate)
            color = "#27ae60" if valid else "#c0392b"
            ccx, ccy = self._to_canvas(cx, cy)
            r = radius * self.scale
            self.canvas.create_oval(ccx - r, ccy - r, ccx + r, ccy + r, outline=color, width=2, dash=(4, 3))

        elif action in {"move_plant", "move_obstacle", "resize_rect", "resize_circle"}:
            candidate = self._candidate_from_drag()
            if not candidate:
                return

            valid = candidate[1]
            color = "#27ae60" if valid else "#c0392b"
            obj = candidate[0]

            if isinstance(obj, Obstacle):
                if obj.kind == "rectangle":
                    x0, y0 = self._to_canvas(obj.x, obj.y)
                    x1, y1 = self._to_canvas(obj.x + obj.width, obj.y + obj.height)
                    self.canvas.create_rectangle(x0, y0, x1, y1, outline=color, width=2, dash=(4, 3))
                else:
                    cx, cy = self._to_canvas(obj.x, obj.y)
                    r = obj.radius * self.scale
                    self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=color, width=2, dash=(4, 3))
            else:
                cx, cy, radius = obj
                ccx, ccy = self._to_canvas(cx, cy)
                r = radius * self.scale
                self.canvas.create_oval(ccx - r, ccy - r, ccx + r, ccy + r, outline=color, width=2, dash=(4, 3))

    def refresh(self) -> None:
        self._update_transform()
        self.canvas.delete("all")
        self._draw_grid()
        self._draw_garden_boundary()
        self._draw_obstacles()
        self._draw_plants()
        self._draw_place_preview()
        self._draw_drag_preview()

    def _hit_test_plant(self, x: float, y: float) -> str | None:
        for plant in reversed(self.controller.garden.plants):
            if geometry.point_in_plant(plant, x, y):
                return plant.id
        return None

    def _near(self, ax: float, ay: float, bx: float, by: float, tolerance_px: float = 8.0) -> bool:
        tol = tolerance_px / self.scale
        return math.hypot(ax - bx, ay - by) <= tol

    def _rect_handle_hit(self, obstacle_id: str, x: float, y: float) -> str | None:
        obstacle = self.controller.get_obstacle(obstacle_id)
        if not obstacle or obstacle.kind != "rectangle":
            return None
        handles = {
            "nw": (obstacle.x, obstacle.y),
            "ne": (obstacle.x + obstacle.width, obstacle.y),
            "sw": (obstacle.x, obstacle.y + obstacle.height),
            "se": (obstacle.x + obstacle.width, obstacle.y + obstacle.height),
        }
        for name, (hx, hy) in handles.items():
            if self._near(x, y, hx, hy):
                return name
        return None

    def _circle_handle_hit(self, obstacle_id: str, x: float, y: float) -> bool:
        obstacle = self.controller.get_obstacle(obstacle_id)
        if not obstacle or obstacle.kind != "circle":
            return False
        return self._near(x, y, obstacle.x + obstacle.radius, obstacle.y)

    def _hit_test_obstacle(self, x: float, y: float) -> str | None:
        for obstacle in reversed(self.controller.garden.obstacles):
            if geometry.point_in_obstacle(obstacle, x, y):
                return obstacle.id
        return None

    def _on_canvas_press(self, event: tk.Event) -> None:
        x, y = self._to_garden(event.x, event.y)
        mode = self.mode_var.get()

        if mode == "place_plant":
            species = self._selected_species_name()
            if self.controller.add_plant(species, x, y, planted=date.today()):
                self.status_var.set(f"Placed {species}.")
                self.selected_obstacle_id = None
                self.selected_plant_id = None
                self.refresh()
            else:
                self.status_var.set("Invalid plant placement.")
            return

        if mode == "add_rect":
            self.drag_state = {"action": "create_rect", "start_x": x, "start_y": y, "current_x": x, "current_y": y}
            self.refresh()
            return

        if mode == "add_circle":
            self.drag_state = {"action": "create_circle", "start_x": x, "start_y": y, "current_x": x, "current_y": y}
            self.refresh()
            return

        if mode == "delete":
            plant_id = self._hit_test_plant(x, y)
            if plant_id and self.controller.delete_plant(plant_id):
                self.status_var.set("Plant deleted.")
                self.refresh()
                return
            obstacle_id = self._hit_test_obstacle(x, y)
            if obstacle_id and self.controller.delete_obstacle(obstacle_id):
                self.status_var.set("Obstacle deleted.")
                self.refresh()
            return

        plant_id = self._hit_test_plant(x, y)
        if plant_id:
            plant = self.controller.get_plant(plant_id)
            if plant:
                self.selected_plant_id = plant_id
                self.selected_obstacle_id = None
                self.drag_state = {
                    "action": "move_plant",
                    "id": plant_id,
                    "start_x": x,
                    "start_y": y,
                    "current_x": x,
                    "current_y": y,
                    "orig_x": plant.x,
                    "orig_y": plant.y,
                    "radius": plant.radius,
                }
                self.refresh()
                return

        obstacle_id = self._hit_test_obstacle(x, y)
        if obstacle_id:
            obstacle = self.controller.get_obstacle(obstacle_id)
            if obstacle:
                self.selected_obstacle_id = obstacle_id
                self.selected_plant_id = None
                if obstacle.kind == "rectangle":
                    handle = self._rect_handle_hit(obstacle_id, x, y)
                    if handle:
                        self.drag_state = {
                            "action": "resize_rect",
                            "id": obstacle_id,
                            "handle": handle,
                            "start_x": x,
                            "start_y": y,
                            "current_x": x,
                            "current_y": y,
                            "orig": (obstacle.x, obstacle.y, obstacle.width, obstacle.height),
                        }
                    else:
                        self.drag_state = {
                            "action": "move_obstacle",
                            "id": obstacle_id,
                            "start_x": x,
                            "start_y": y,
                            "current_x": x,
                            "current_y": y,
                            "orig_x": obstacle.x,
                            "orig_y": obstacle.y,
                        }
                else:
                    if self._circle_handle_hit(obstacle_id, x, y):
                        self.drag_state = {
                            "action": "resize_circle",
                            "id": obstacle_id,
                            "start_x": x,
                            "start_y": y,
                            "current_x": x,
                            "current_y": y,
                            "orig_radius": obstacle.radius,
                            "center_x": obstacle.x,
                            "center_y": obstacle.y,
                        }
                    else:
                        self.drag_state = {
                            "action": "move_obstacle",
                            "id": obstacle_id,
                            "start_x": x,
                            "start_y": y,
                            "current_x": x,
                            "current_y": y,
                            "orig_x": obstacle.x,
                            "orig_y": obstacle.y,
                        }
                self.refresh()
                return

        self.selected_plant_id = None
        self.selected_obstacle_id = None
        self.drag_state = None
        self.refresh()

    def _on_canvas_drag(self, event: tk.Event) -> None:
        if not self.drag_state:
            return
        x, y = self._to_garden(event.x, event.y)
        self.drag_state["current_x"] = x
        self.drag_state["current_y"] = y
        self.refresh()

    def _candidate_from_drag(self):
        if not self.drag_state:
            return None

        action = self.drag_state["action"]
        current_x = self.drag_state.get("current_x", self.drag_state.get("start_x"))
        current_y = self.drag_state.get("current_y", self.drag_state.get("start_y"))

        if action == "move_plant":
            dx = current_x - self.drag_state["start_x"]
            dy = current_y - self.drag_state["start_y"]
            nx = self.drag_state["orig_x"] + dx
            ny = self.drag_state["orig_y"] + dy
            radius = self.drag_state["radius"]
            plant = self.controller.get_plant(self.drag_state["id"])
            if not plant:
                return None
            valid = self.controller.can_place_plant(
                plant.species,
                nx,
                ny,
                ignore_plant_id=self.drag_state["id"],
            )
            return (nx, ny, radius), valid

        if action == "move_obstacle":
            obstacle = self.controller.get_obstacle(self.drag_state["id"])
            if not obstacle:
                return None
            dx = current_x - self.drag_state["start_x"]
            dy = current_y - self.drag_state["start_y"]
            candidate = Obstacle(
                id=obstacle.id,
                kind=obstacle.kind,
                x=self.drag_state["orig_x"] + dx,
                y=self.drag_state["orig_y"] + dy,
                width=obstacle.width,
                height=obstacle.height,
                radius=obstacle.radius,
            )
            valid = self.controller.can_place_obstacle(candidate, ignore_obstacle_id=obstacle.id)
            return candidate, valid

        if action == "resize_rect":
            obstacle = self.controller.get_obstacle(self.drag_state["id"])
            if not obstacle:
                return None
            x, y, w, h = self.drag_state["orig"]
            dx = current_x - self.drag_state["start_x"]
            dy = current_y - self.drag_state["start_y"]
            handle = self.drag_state["handle"]

            if "e" in handle:
                w += dx
            if "s" in handle:
                h += dy
            if "w" in handle:
                x += dx
                w -= dx
            if "n" in handle:
                y += dy
                h -= dy

            candidate = Obstacle(id=obstacle.id, kind="rectangle", x=x, y=y, width=w, height=h)
            valid = w > 0.2 and h > 0.2 and self.controller.can_place_obstacle(candidate, ignore_obstacle_id=obstacle.id)
            return candidate, valid

        if action == "resize_circle":
            obstacle = self.controller.get_obstacle(self.drag_state["id"])
            if not obstacle:
                return None
            cx = self.drag_state["center_x"]
            cy = self.drag_state["center_y"]
            radius = math.hypot(current_x - cx, current_y - cy)
            candidate = Obstacle(id=obstacle.id, kind="circle", x=cx, y=cy, radius=radius)
            valid = radius > 0.2 and self.controller.can_place_obstacle(candidate, ignore_obstacle_id=obstacle.id)
            return candidate, valid

        return None

    def _on_canvas_release(self, event: tk.Event) -> None:
        if not self.drag_state:
            return

        x, y = self._to_garden(event.x, event.y)
        self.drag_state["current_x"] = x
        self.drag_state["current_y"] = y
        action = self.drag_state["action"]

        if action == "create_rect":
            x0 = self.drag_state["start_x"]
            y0 = self.drag_state["start_y"]
            rx = min(x0, x)
            ry = min(y0, y)
            rw = abs(x - x0)
            rh = abs(y - y0)
            obstacle = Obstacle(kind="rectangle", x=rx, y=ry, width=rw, height=rh)
            if self.controller.add_obstacle(obstacle):
                self.status_var.set("Rectangle obstacle added.")
            else:
                self.status_var.set("Invalid rectangle obstacle.")

        elif action == "create_circle":
            cx = self.drag_state["start_x"]
            cy = self.drag_state["start_y"]
            radius = math.hypot(x - cx, y - cy)
            obstacle = Obstacle(kind="circle", x=cx, y=cy, radius=radius)
            if self.controller.add_obstacle(obstacle):
                self.status_var.set("Circle obstacle added.")
            else:
                self.status_var.set("Invalid circle obstacle.")

        elif action in {"move_plant", "move_obstacle", "resize_rect", "resize_circle"}:
            candidate = self._candidate_from_drag()
            if candidate:
                obj, valid = candidate
                if valid:
                    if action == "move_plant":
                        self.controller.move_plant(self.drag_state["id"], obj[0], obj[1])
                        self.status_var.set("Plant moved.")
                    else:
                        self.controller.update_obstacle(self.drag_state["id"], obj)
                        self.status_var.set("Obstacle updated.")
                else:
                    self.status_var.set("Invalid move/resize.")

        self.drag_state = None
        self.refresh()

    def _tooltip_text_for_plant(self, plant_id: str) -> str:
        plant = self.controller.get_plant(plant_id)
        if not plant:
            return ""
        return (
            f"Species: {plant.species}\n"
            f"Planted: {plant.date_planted.isoformat()}\n"
            f"Harvest: {plant.estimated_harvest_date.isoformat()}\n"
            f"Watering: every {plant.watering_frequency_days} days"
        )

    def _on_canvas_motion(self, event: tk.Event) -> None:
        x, y = self._to_garden(event.x, event.y)

        if self.mode_var.get() == "place_plant":
            self.preview_plant_pos = (x, y)
            self.preview_plant_valid = self.controller.can_place_plant(self._selected_species_name(), x, y)
            self.refresh()

        plant_id = self._hit_test_plant(x, y)
        if plant_id:
            self.tooltip.show(self._tooltip_text_for_plant(plant_id), event.x_root, event.y_root)
        else:
            self.tooltip.hide()

        inside = geometry.point_in_garden(self.controller.garden, x, y)
        place = "inside" if inside else "outside"
        self.status_var.set(f"x={x:.2f}, y={y:.2f} ({place} garden)")
