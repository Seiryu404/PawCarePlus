"""Centralized Fluid Emerald SaaS design tokens and reusable CTk helpers for PawCare+.

100% pure CustomTkinter + Pillow image loading/masking + tkinter.Canvas for
subtle decorative background ovals only.
"""
from pathlib import Path
import tkinter as tk
from PIL import Image, ImageDraw, ImageOps
import customtkinter as ctk


FONT_FAMILY = "Segoe UI"
EMOJI_FONT = "Segoe UI Emoji"

THEME = {
    "canvas_bg": "#EEF3F1",
    "bg_circle_1": "#DFECE8",
    "bg_circle_2": "#E4EFEA",
    "hero_bg": "#0B3B35",
    "hero_surface": "#13524A",
    "hero_surface_hover": "#1A685E",
    "card_white": "#FFFFFF",
    "input_fill": "#F3F6F5",
    "accent_bright": "#10B981",
    "btn_primary": "#0D6E61",
    "btn_hover": "#095248",
    "mint_soft": "#ECFDF5",
    "mint_line": "#D1FAE5",
    "text_dark": "#111827",
    "text_muted": "#6B7280",
    "text_mint": "#A7F3D0",
    "soft_red": "#FEF2F2",
    "red": "#DC2626",
    "soft_amber": "#FFFBEB",
    "amber": "#D97706",
    "soft_blue": "#EFF6FF",
    "blue": "#2563EB",
    "soft_purple": "#F5F3FF",
    "purple": "#7C3AED",
    "row_hover": "#F3F6F5",
    "subtle_line": "#E5ECE9",
}

# Backwards-compatible COLORS dictionary mapped directly onto the Fluid Emerald tokens.
COLORS = {
    "navy": THEME["hero_bg"],
    "navy2": THEME["hero_surface"],
    "teal": THEME["btn_primary"],
    "teal_hover": THEME["btn_hover"],
    "mint": THEME["mint_soft"],
    "mint2": THEME["mint_soft"],
    "canvas": THEME["canvas_bg"],
    "white": THEME["card_white"],
    "ink": THEME["text_dark"],
    "muted": THEME["text_muted"],
    "line": THEME["subtle_line"],
    "line2": THEME["subtle_line"],
    "red": THEME["red"],
    "amber": THEME["amber"],
    "blue": THEME["blue"],
    "purple": THEME["purple"],
    "soft_red": THEME["soft_red"],
    "soft_amber": THEME["soft_amber"],
    "soft_blue": THEME["soft_blue"],
    "soft_purple": THEME["soft_purple"],
    "surface2": THEME["input_fill"],
    "deep_teal": THEME["hero_surface"],
    "mint_strong": THEME["mint_line"],
    "mint_line": THEME["mint_line"],
    "peach": THEME["soft_amber"],
    "lavender": THEME["soft_purple"],
    "sky": THEME["soft_blue"],
    "accent": THEME["accent_bright"],
    "accent_soft": THEME["mint_soft"],
    "accent_line": THEME["mint_line"],
    "hero_bg": THEME["hero_bg"],
    "hero_surface": THEME["hero_surface"],
    "hero_surface_hover": THEME["hero_surface_hover"],
    "input_fill": THEME["input_fill"],
    "btn_primary": THEME["btn_primary"],
    "btn_hover": THEME["btn_hover"],
    "text_mint": THEME["text_mint"],
}

RADIUS = {
    "floating": 28,
    "sidebar": 24,
    "kpi": 22,
    "card": 20,
    "demo": 16,
    "nav": 16,
    "input": 14,
    "row": 14,
    "pill": 24,
    "badge": 999,
}


def font_ui(size: int = 10, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def font_emoji(size: int = 18) -> ctk.CTkFont:
    return ctk.CTkFont(family=EMOJI_FONT, size=size)


def draw_sage_bg_circles(canvas: tk.Canvas) -> None:
    """Draw soft overlapping organic circles behind floating login cards."""
    canvas.delete("bg_circle")
    w = max(canvas.winfo_width(), 1200)
    h = max(canvas.winfo_height(), 720)
    canvas.create_oval(
        -w * 0.14, -h * 0.22, w * 0.34, h * 0.56,
        fill=THEME["bg_circle_1"], outline="", tags="bg_circle"
    )
    canvas.create_oval(
        w * 0.68, h * 0.42, w * 1.16, h * 1.18,
        fill=THEME["bg_circle_2"], outline="", tags="bg_circle"
    )
    canvas.create_oval(
        w * 0.42, -h * 0.28, w * 0.80, h * 0.26,
        fill=THEME["bg_circle_2"], outline="", tags="bg_circle"
    )
    canvas.tag_lower("bg_circle")


def attach_focus_ring(widget, target=None) -> None:
    """Show a crisp emerald focus ring on borderless soft-filled inputs."""
    ring = target or widget

    def _on_in(_event):
        try:
            ring.configure(border_width=2, border_color=THEME["accent_bright"])
        except Exception:
            pass

    def _on_out(_event):
        try:
            ring.configure(border_width=0, border_color=THEME["input_fill"])
        except Exception:
            pass

    widget.bind("<FocusIn>", _on_in, add="+")
    widget.bind("<FocusOut>", _on_out, add="+")


def make_card(parent, corner_radius: int = RADIUS["card"], fg_color: str | None = None, border_width: int = 0) -> ctk.CTkFrame:
    return ctk.CTkFrame(
        parent,
        fg_color=fg_color or THEME["card_white"],
        corner_radius=corner_radius,
        border_width=border_width,
        border_color=THEME["subtle_line"],
    )


def make_pill_button(
    parent,
    text: str,
    command,
    width: int = 160,
    height: int = 44,
    fg_color: str | None = None,
    hover_color: str | None = None,
    text_color: str | None = None,
    font_size: int = 11,
) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=RADIUS["pill"],
        fg_color=fg_color or THEME["btn_primary"],
        hover_color=hover_color or THEME["btn_hover"],
        text_color=text_color or THEME["card_white"],
        border_width=0,
        font=font_ui(font_size, "bold"),
    )


def make_badge(parent, text: str, fg_color: str | None = None, text_color: str | None = None) -> ctk.CTkFrame:
    box = ctk.CTkFrame(parent, fg_color=fg_color or THEME["mint_soft"], corner_radius=RADIUS["badge"])
    ctk.CTkLabel(
        box, text=text, text_color=text_color or THEME["btn_primary"],
        font=font_ui(8, "bold")
    ).pack(padx=11, pady=4)
    return box


def make_soft_entry(parent, placeholder: str = "", height: int = 46, show: str = "") -> ctk.CTkEntry:
    entry = ctk.CTkEntry(
        parent,
        height=height,
        corner_radius=RADIUS["input"],
        border_width=0,
        border_color=THEME["input_fill"],
        fg_color=THEME["input_fill"],
        text_color=THEME["text_dark"],
        placeholder_text=placeholder,
        show=show,
        font=font_ui(11),
    )
    attach_focus_ring(entry)
    return entry


def load_rounded_photo(
    path: Path,
    size: tuple[int, int],
    radius: int = 20,
    centering: tuple[float, float] = (0.5, 0.45),
) -> ctk.CTkImage | None:
    """Cover-crop a photo to ``size`` with smooth anti-aliased rounded corners."""
    if not path.exists():
        return None
    try:
        width, height = int(size[0]), int(size[1])
        source = Image.open(path).convert("RGBA")
        scale = 2
        hi_w, hi_h = width * scale, height * scale
        fitted = ImageOps.fit(
            source,
            (hi_w, hi_h),
            method=Image.Resampling.LANCZOS,
            centering=centering,
        )
        mask = Image.new("L", (hi_w, hi_h), 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle(
            (0, 0, hi_w - 1, hi_h - 1),
            radius=max(0, int(radius * scale)),
            fill=255,
        )
        fitted.putalpha(mask)
        final = fitted.resize((width, height), Image.Resampling.LANCZOS)
        return ctk.CTkImage(light_image=final, dark_image=final, size=(width, height))
    except Exception:
        return None
