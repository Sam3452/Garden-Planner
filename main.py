from __future__ import annotations

import tkinter as tk

from canvas_view import GardenPlannerView
from planner_controller import PlannerController


def main() -> None:
    root = tk.Tk()
    controller = PlannerController()
    GardenPlannerView(root, controller)
    root.mainloop()


if __name__ == "__main__":
    main()
