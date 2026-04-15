from __future__ import annotations

import tkinter as tk


class Tooltip:
    def __init__(self, parent: tk.Widget) -> None:
        self.parent = parent
        self.window: tk.Toplevel | None = None
        self.label: tk.Label | None = None

    def show(self, text: str, x: int, y: int) -> None:
        if self.window is None:
            self.window = tk.Toplevel(self.parent)
            self.window.wm_overrideredirect(True)
            self.window.attributes("-topmost", True)
            self.label = tk.Label(
                self.window,
                text=text,
                justify="left",
                bg="#fef9e7",
                fg="#111",
                relief="solid",
                borderwidth=1,
                padx=6,
                pady=4,
                font=("TkDefaultFont", 9),
            )
            self.label.pack()
        else:
            assert self.label is not None
            self.label.configure(text=text)

        self.window.geometry(f"+{x + 12}+{y + 12}")
        self.window.deiconify()

    def hide(self) -> None:
        if self.window is not None:
            self.window.withdraw()
