import math
import queue
import time
import tkinter as tk

from utils import get_live_system_stats


class FridayUI:
    def __init__(self, on_close) -> None:
        self.on_close = on_close
        self.queue = queue.Queue()

        self.root = tk.Tk()
        self.root.title("FRIDAY")
        self.root.geometry("820x480")
        self.root.minsize(700, 420)
        self.root.configure(bg="#120c08")
        self.root.protocol("WM_DELETE_WINDOW", self._handle_close)
        self.root.overrideredirect(True)
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.root.geometry(f"{screen_w}x{screen_h}+0+0")
        self.root.attributes("-topmost", False)

        self.canvas = tk.Canvas(self.root, bg="#120c08", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self._active = False
        self._pulse_phase = 0.0
        self._sweep_angle = -1.2
        self._speaking = False
        self._wake_flash_until = 0.0

        self._center = (0.0, 0.0)
        self._radius_outer = 0.0
        self._radius_mid = 0.0
        self._radius_inner = 0.0
        self._radius_core_ring = 0.0
        self._radius_core = 0.0

        self.grid_spacing = 24

        self.grid_tag = "grid"
        self.hud_tag = "hud"
        self.tick_tag = "ticks"
        self.text_tag = "text"

        self.ring_outer = 0
        self.ring_mid = 0
        self.ring_inner = 0
        self.core_ring = 0
        self.core = 0
        self.sweep_line = 0
        self.sweep_dot = 0

        self.tick_ids_major = []
        self.tick_ids_minor = []

        self.text_ids: dict[str, int] = {}
        self._needs_text_refresh = True

        self._status_text = "ONLINE"
        self._last_heard = ""
        self._response_text = ""
        self._stats_text = "CPU -- | RAM --"
        self._subtitle_text = ""
        self._subtitle_until = 0.0
        self._listening = False

        self.root.bind("<Configure>", self._on_resize)
        self.root.bind("<Escape>", self._handle_close)
        self.root.after(30, self._animate)
        self.root.after(50, self._process_queue)
        self.root.after(1000, self._update_stats)

    def _ensure_hud(self) -> None:
        if self.ring_outer:
            return

        self.ring_outer = self.canvas.create_oval(0, 0, 0, 0, outline="#ff6a00", width=2, tags=(self.hud_tag,))
        self.ring_mid = self.canvas.create_oval(0, 0, 0, 0, outline="#ff8b2c", width=2, tags=(self.hud_tag,))
        self.ring_inner = self.canvas.create_oval(0, 0, 0, 0, outline="#ffb66d", width=2, tags=(self.hud_tag,))
        self.core_ring = self.canvas.create_oval(0, 0, 0, 0, outline="#ffb66d", width=2, tags=(self.hud_tag,))
        self.core = self.canvas.create_oval(0, 0, 0, 0, fill="#ff9a3c", outline="", tags=(self.hud_tag,))
        self.sweep_line = self.canvas.create_line(0, 0, 0, 0, fill="#ff7a1a", width=2, tags=(self.hud_tag,))
        self.sweep_dot = self.canvas.create_oval(0, 0, 0, 0, fill="#ff7a1a", outline="", tags=(self.hud_tag,))
        self.canvas.itemconfig(self.sweep_line, state="hidden")
        self.canvas.itemconfig(self.sweep_dot, state="hidden")

    def _ensure_text(self) -> None:
        if self.text_ids:
            return

        self.text_ids["title"] = self.canvas.create_text(
            0,
            0,
            text="F.R.I.D.A.Y",
            fill="#ffd5a6",
            font=("Segoe UI Semibold", 30),
            anchor="s",
            tags=(self.text_tag,),
        )
        self.text_ids["status"] = self.canvas.create_text(
            0,
            0,
            text="ONLINE",
            fill="#ff9a3c",
            font=("Segoe UI", 11, "bold"),
            anchor="ne",
            tags=(self.text_tag,),
        )
        self.text_ids["listening"] = self.canvas.create_text(
            0,
            0,
            text="Idle",
            fill="#ffb66d",
            font=("Segoe UI", 11),
            anchor="nw",
            tags=(self.text_tag,),
        )
        self.text_ids["heard"] = self.canvas.create_text(
            0,
            0,
            text="Heard: --",
            fill="#f5d7b3",
            font=("Segoe UI", 11),
            anchor="nw",
            width=420,
            tags=(self.text_tag,),
        )
        self.text_ids["response"] = self.canvas.create_text(
            0,
            0,
            text="Response: --",
            fill="#ffe7c9",
            font=("Segoe UI", 11),
            anchor="nw",
            width=420,
            tags=(self.text_tag,),
        )
        self.text_ids["commands"] = self.canvas.create_text(
            0,
            0,
            text=self._commands_text(),
            fill="#c49a70",
            font=("Segoe UI", 10),
            anchor="ne",
            width=360,
            tags=(self.text_tag,),
        )
        self.text_ids["stats"] = self.canvas.create_text(
            0,
            0,
            text=self._stats_text,
            fill="#b8926b",
            font=("Segoe UI", 10),
            anchor="ne",
            tags=(self.text_tag,),
        )
        self.text_ids["subtitle"] = self.canvas.create_text(
            0,
            0,
            text="",
            fill="#ffd5a6",
            font=("Segoe UI Semibold", 16),
            anchor="s",
            width=900,
            tags=(self.text_tag,),
        )

    def _commands_text(self) -> str:
        return (
            "System / Utility:\n"
            "- what's the date\n"
            "- what day is it\n"
            "- battery level\n"
            "- system info\n"
            "- what's on my screen\n"
            "- take a screenshot\n"
            "- volume up / down / mute\n"
            "\n"
            "Apps & Websites:\n"
            "- open spotify\n"
            "- open discord\n"
            "- open gmail\n"
            "- open github\n"
            "- open vs code\n"
            "- open website <url>\n"
            "- open app <name>\n"
            "\n"
            "Control:\n"
            "- repeat that\n"
            "- stop talking\n"
            "- help\n"
            "- stealth mode / verbose mode / normal mode\n"
            "\n"
            "Productivity:\n"
            "- set a timer for 5 minutes\n"
            "- cancel timer\n"
            "- what timers are running\n"
            "- set a reminder\n"
            "\n"
            "Files:\n"
            "- open downloads folder\n"
            "- search for file called ___\n"
            "- create a text file called ___\n"
            "\n"
            "System Actions:\n"
            "- lock my computer\n"
            "- sleep the computer\n"
            "- restart computer\n"
            "\n"
            "Basics:\n"
            "- open youtube\n"
            "- open google\n"
            "- what time is it\n"
            "- friday turn off / friday turn on\n"
            "- exit"
        )

    def _draw_grid(self, width: int, height: int) -> None:
        self.canvas.delete(self.grid_tag)

        if width <= 0 or height <= 0:
            return

        spacing = self.grid_spacing
        for x in range(0, width + 1, spacing):
            self.canvas.create_line(x, 0, x, height, fill="#1c120c", width=1, tags=(self.grid_tag,))
        for y in range(0, height + 1, spacing):
            self.canvas.create_line(0, y, width, y, fill="#1c120c", width=1, tags=(self.grid_tag,))

        self.canvas.tag_lower(self.grid_tag)

    def _draw_ticks(self) -> None:
        self.canvas.delete(self.tick_tag)
        self.tick_ids_major.clear()
        self.tick_ids_minor.clear()

        total_ticks = 96
        outer = self._radius_outer
        major_len = max(6, int(outer * 0.12))
        minor_len = max(4, int(outer * 0.07))

        for i in range(total_ticks):
            angle = (math.pi * 2 * i) / total_ticks
            is_major = i % 6 == 0
            length = major_len if is_major else minor_len
            inner = outer - length
            x1 = self._center[0] + math.cos(angle) * inner
            y1 = self._center[1] + math.sin(angle) * inner
            x2 = self._center[0] + math.cos(angle) * outer
            y2 = self._center[1] + math.sin(angle) * outer
            color = "#ff9a3c" if is_major else "#d46a1a"
            tick_id = self.canvas.create_line(
                x1,
                y1,
                x2,
                y2,
                fill=color,
                width=2 if is_major else 1,
                tags=(self.hud_tag, self.tick_tag),
            )
            if is_major:
                self.tick_ids_major.append(tick_id)
            else:
                self.tick_ids_minor.append(tick_id)

    def _layout_hud(self) -> None:
        cx, cy = self._center
        self.canvas.coords(
            self.ring_outer,
            cx - self._radius_outer,
            cy - self._radius_outer,
            cx + self._radius_outer,
            cy + self._radius_outer,
        )
        self.canvas.coords(
            self.ring_mid,
            cx - self._radius_mid,
            cy - self._radius_mid,
            cx + self._radius_mid,
            cy + self._radius_mid,
        )
        self.canvas.coords(
            self.ring_inner,
            cx - self._radius_inner,
            cy - self._radius_inner,
            cx + self._radius_inner,
            cy + self._radius_inner,
        )
        self.canvas.coords(
            self.core_ring,
            cx - self._radius_core_ring,
            cy - self._radius_core_ring,
            cx + self._radius_core_ring,
            cy + self._radius_core_ring,
        )
        self.canvas.coords(
            self.core,
            cx - self._radius_core,
            cy - self._radius_core,
            cx + self._radius_core,
            cy + self._radius_core,
        )

    def _layout_text(self, width: int, height: int) -> None:
        margin = 24
        spacing = 28
        text_x = margin

        cx, cy = self._center
        title_y = cy - self._radius_outer - 28
        if title_y < margin:
            title_y = margin
        info_start = title_y + spacing * 2

        self.canvas.coords(self.text_ids["title"], cx, title_y)
        self.canvas.coords(self.text_ids["status"], width - margin, title_y + 2)
        self.canvas.coords(self.text_ids["stats"], width - margin, title_y + spacing * 2)
        self.canvas.coords(self.text_ids["listening"], text_x, info_start)
        self.canvas.coords(self.text_ids["heard"], text_x, info_start + spacing)
        self.canvas.coords(self.text_ids["response"], text_x, info_start + spacing * 2)
        self.canvas.coords(self.text_ids["commands"], width - margin, title_y + spacing * 5)
        self.canvas.coords(self.text_ids["subtitle"], width / 2, height - margin)

    def _refresh_text(self) -> None:
        status = self._status_text
        if self._active and status == "ONLINE":
            status = "ONLINE / ACTIVE"
        elif status == "OFFLINE":
            status = "OFFLINE"

        listening = "Listening..." if self._listening else "Idle"
        heard = "Heard: --" if not self._last_heard else f"Heard: {self._last_heard}"
        response = "Response: --" if not self._response_text else f"Response: {self._response_text}"
        now = time.monotonic()
        subtitle = self._subtitle_text if now < self._subtitle_until else ""

        self.canvas.itemconfig(self.text_ids["status"], text=status)
        self.canvas.itemconfig(self.text_ids["stats"], text=self._stats_text)
        self.canvas.itemconfig(self.text_ids["listening"], text=listening)
        self.canvas.itemconfig(self.text_ids["heard"], text=heard)
        self.canvas.itemconfig(self.text_ids["response"], text=response)
        self.canvas.itemconfig(self.text_ids["commands"], text=self._commands_text())
        self.canvas.itemconfig(self.text_ids["subtitle"], text=subtitle)

    def _blend_color(self, color_a: str, color_b: str, t: float) -> str:
        def to_rgb(hex_color: str) -> tuple[int, int, int]:
            return (int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16))

        a_r, a_g, a_b = to_rgb(color_a)
        b_r, b_g, b_b = to_rgb(color_b)
        r = int(a_r + (b_r - a_r) * t)
        g = int(a_g + (b_g - a_g) * t)
        b = int(a_b + (b_b - a_b) * t)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _animate(self) -> None:
        if self._radius_outer <= 0:
            self.root.after(30, self._animate)
            return

        now = time.monotonic()
        wake_flash = now < self._wake_flash_until

        if self._active:
            self._pulse_phase += 0.08
            self._sweep_angle += 0.04
            base_pulse = (math.sin(self._pulse_phase) + 1.0) / 2.0
        else:
            base_pulse = 0.0

        boost = 1.0
        if self._listening:
            boost += 0.5
        if self._speaking:
            boost += 0.35
        if wake_flash:
            boost += 0.75
        pulse = min(1.0, base_pulse * boost)

        outer = self._radius_outer + int(4 * pulse)
        mid = self._radius_mid + int(2 * pulse)
        inner = self._radius_inner + int(2 * pulse)
        core_ring = self._radius_core_ring + int(2 * pulse)
        core = self._radius_core + int(1 * pulse)

        cx, cy = self._center
        self.canvas.coords(self.ring_outer, cx - outer, cy - outer, cx + outer, cy + outer)
        self.canvas.coords(self.ring_mid, cx - mid, cy - mid, cx + mid, cy + mid)
        self.canvas.coords(self.ring_inner, cx - inner, cy - inner, cx + inner, cy + inner)
        self.canvas.coords(self.core_ring, cx - core_ring, cy - core_ring, cx + core_ring, cy + core_ring)
        self.canvas.coords(self.core, cx - core, cy - core, cx + core, cy + core)

        if self._active:
            sweep_len = outer
            x2 = cx + math.cos(self._sweep_angle) * sweep_len
            y2 = cy + math.sin(self._sweep_angle) * sweep_len
            self.canvas.coords(self.sweep_line, cx, cy, x2, y2)
            self.canvas.coords(self.sweep_dot, x2 - 3, y2 - 3, x2 + 3, y2 + 3)
            self.canvas.itemconfig(self.sweep_line, state="normal")
            self.canvas.itemconfig(self.sweep_dot, state="normal")
        else:
            self.canvas.itemconfig(self.sweep_line, state="hidden")
            self.canvas.itemconfig(self.sweep_dot, state="hidden")

        ring_color = self._blend_color("#ff6a00", "#ffb66d", pulse) if self._active else "#5b3213"
        mid_color = self._blend_color("#ff8b2c", "#ffd2a6", pulse) if self._active else "#6b3a16"
        inner_color = self._blend_color("#ffb66d", "#ffe1c2", pulse) if self._active else "#7a4a22"
        core_color = self._blend_color("#ff8a1f", "#ffd8b0", pulse) if self._active else "#8a4a18"

        self.canvas.itemconfig(self.ring_outer, outline=ring_color)
        self.canvas.itemconfig(self.ring_mid, outline=mid_color)
        self.canvas.itemconfig(self.ring_inner, outline=inner_color)
        self.canvas.itemconfig(self.core_ring, outline=inner_color)
        self.canvas.itemconfig(self.core, fill=core_color)

        self.root.after(30, self._animate)

    def _on_resize(self, event) -> None:
        width = max(1, event.width)
        height = max(1, event.height)
        min_dim = min(width, height)
        self._radius_outer = min_dim * 0.36
        target_y = height * 0.56
        min_y = self._radius_outer + 24
        max_y = height - self._radius_outer - 24
        if min_y > max_y:
            center_y = height / 2
        else:
            center_y = max(min_y, min(target_y, max_y))
        self._center = (width / 2, center_y)
        self._radius_mid = self._radius_outer * 0.72
        self._radius_inner = self._radius_outer * 0.52
        self._radius_core_ring = self._radius_outer * 0.26
        self._radius_core = self._radius_outer * 0.12

        self._draw_grid(width, height)
        self._ensure_hud()
        self._ensure_text()
        self._layout_hud()
        self._draw_ticks()
        self._layout_text(width, height)
        self._refresh_text()
        self.canvas.tag_raise(self.hud_tag)
        self.canvas.tag_raise(self.text_tag)

    def _handle_close(self, _event=None) -> None:
        if callable(self.on_close):
            self.on_close()
        self.close()

    def _update_stats(self) -> None:
        try:
            self._stats_text = get_live_system_stats()
        except Exception:
            self._stats_text = "CPU -- | RAM --"
        self._needs_text_refresh = True
        self.root.after(2000, self._update_stats)

    def _process_queue(self) -> None:
        while True:
            try:
                func, args = self.queue.get_nowait()
            except queue.Empty:
                break
            try:
                func(*args)
                self._needs_text_refresh = True
            except Exception:
                pass
        if self._needs_text_refresh and self.text_ids:
            self._refresh_text()
            self._needs_text_refresh = False
        self.root.after(50, self._process_queue)

    def post(self, func, *args) -> None:
        self.queue.put((func, args))

    def set_status(self, is_on: bool) -> None:
        self._status_text = "ONLINE" if is_on else "OFFLINE"
        if not is_on:
            self.set_active(False)

    def set_last_heard(self, text: str) -> None:
        self._last_heard = text or ""
        if self._last_heard:
            self._subtitle_text = self._last_heard
            self._subtitle_until = time.monotonic() + 4.0
            self._needs_text_refresh = True

    def set_response(self, text: str) -> None:
        self._response_text = text or ""

    def set_listening(self, listening: bool) -> None:
        self._listening = listening
        self._needs_text_refresh = True

    def set_speaking(self, speaking: bool) -> None:
        self._speaking = speaking
        self._needs_text_refresh = True

    def set_active(self, active: bool) -> None:
        self._active = active
        self._needs_text_refresh = True

    def flash_wake(self) -> None:
        self._wake_flash_until = time.monotonic() + 0.8

    def close(self) -> None:
        if self.root.winfo_exists():
            self.root.quit()
            self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()
