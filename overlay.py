"""
VoiceAxis Floating Overlay — always-on-top animated companion orb.
Blue = listening, Green = speaking, Grey = idle.
"""

import tkinter as tk
import math


class VoiceAxisOverlay:
    """Floating 200x260 window with animated orb and conversation text."""

    THEMES = {
        "idle": {
            "rings": ["#1f2937", "#374151", "#4b5563", "#6b7280"],
            "core": "#6b7280",
            "highlight": "#9ca3af",
            "label": "#9ca3af",
            "speed": 0.03,
            "amp": 4,
            "status": "READY",
        },
        "listening": {
            "rings": ["#1e3a5f", "#1d4ed8", "#2563eb", "#3b82f6"],
            "core": "#3b82f6",
            "highlight": "#60a5fa",
            "label": "#60a5fa",
            "speed": 0.09,
            "amp": 14,
            "status": "LISTENING",
        },
        "speaking": {
            "rings": ["#14532d", "#15803d", "#16a34a", "#22c55e"],
            "core": "#22c55e",
            "highlight": "#4ade80",
            "label": "#4ade80",
            "speed": 0.13,
            "amp": 9,
            "status": "SPEAKING",
        },
    }

    BG = "#0d1117"

    def __init__(self):
        self.state = "idle"
        self.lines = ["VoiceAxis Ready", "Say a command..."]
        self._running = False
        self._phase = 0.0
        self._drag_x = 0
        self._drag_y = 0
        self.root = None
        self.canvas = None

    # ── Public API (thread-safe under GIL) ──

    def set_state(self, state):
        """Set overlay state: 'idle', 'listening', or 'speaking'."""
        if state in self.THEMES:
            self.state = state

    def add_line(self, text):
        """Push a new conversation line (keeps last 2)."""
        self.lines = [self.lines[-1], text[:60]]

    # ── Lifecycle ──

    def start(self):
        """Build and run the overlay (blocks — call on main thread or dedicated thread)."""
        self._running = True
        self.root = tk.Tk()
        self.root.title("VoiceAxis")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.92)
        self.root.configure(bg=self.BG)

        # Position: bottom-right corner of screen
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"200x260+{sw - 220}+{sh - 320}")

        # Single canvas for everything
        self.canvas = tk.Canvas(
            self.root, width=200, height=260,
            bg=self.BG, highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Dragging — bind to canvas
        self.canvas.bind("<Button-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_move)

        # Right-click to close
        self.canvas.bind("<Button-3>", lambda e: self.stop())

        # Start animation loop
        self._animate()
        self.root.mainloop()

    def stop(self):
        """Shut down the overlay."""
        self._running = False
        try:
            if self.root:
                self.root.after(0, self.root.destroy)
        except Exception:
            pass

    # ── Drag ──

    def _on_drag_start(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag_move(self, event):
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    # ── Animation ──

    def _animate(self):
        if not self._running:
            return

        theme = self.THEMES.get(self.state, self.THEMES["idle"])
        self._phase += theme["speed"]

        self.canvas.delete("all")

        # ── Draw background card with rounded feel ──
        self._rounded_rect(4, 4, 196, 256, 18, fill="#161b22", outline="#30363d", width=1)

        cx, cy = 100, 105  # Orb center

        # ── Outer pulsing rings ──
        ring_colors = theme["rings"]
        for i, color in enumerate(ring_colors):
            offset_phase = self._phase + i * 0.6
            pulse = math.sin(offset_phase) * theme["amp"]
            r = 55 + i * 12 + pulse
            width = max(1, 3 - i * 0.5)
            self.canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                outline=color, width=width
            )

        # ── Core orb ──
        base_pulse = math.sin(self._phase) * (theme["amp"] * 0.3)
        r_core = 30 + base_pulse
        self.canvas.create_oval(
            cx - r_core, cy - r_core, cx + r_core, cy + r_core,
            fill=theme["core"], outline=theme["highlight"], width=2
        )

        # ── Inner highlight (reflection) ──
        r_inner = r_core * 0.45
        offset_y = -r_core * 0.2
        self.canvas.create_oval(
            cx - r_inner, cy + offset_y - r_inner,
            cx + r_inner, cy + offset_y + r_inner,
            fill=theme["highlight"], outline=""
        )

        # ── Status label inside orb ──
        self.canvas.create_text(
            cx, cy + 5,
            text=theme["status"],
            font=("Segoe UI", 7, "bold"),
            fill="white"
        )

        # ── Conversation text ──
        self.canvas.create_text(
            100, 210,
            text=self.lines[0],
            font=("Segoe UI", 7),
            fill="#6b7280",
            width=180,
            anchor="center"
        )
        self.canvas.create_text(
            100, 235,
            text=self.lines[1],
            font=("Segoe UI", 8, "bold"),
            fill=theme["label"],
            width=180,
            anchor="center"
        )

        # Next frame (~30 fps)
        self.root.after(33, self._animate)

    def _rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        """Draw a rounded rectangle on the canvas."""
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1,
        ]
        return self.canvas.create_polygon(points, smooth=True, **kwargs)


# ── Standalone test ──
if __name__ == "__main__":
    import time
    import threading

    ov = VoiceAxisOverlay()

    def test_cycle():
        time.sleep(2)
        ov.set_state("listening")
        ov.add_line("🎤 Listening...")
        time.sleep(3)
        ov.set_state("speaking")
        ov.add_line("Opening YouTube for music")
        time.sleep(3)
        ov.set_state("idle")
        ov.add_line("What else can I do?")
        time.sleep(3)
        ov.set_state("listening")
        ov.add_line("🎤 Listening...")

    threading.Thread(target=test_cycle, daemon=True).start()
    ov.start()
