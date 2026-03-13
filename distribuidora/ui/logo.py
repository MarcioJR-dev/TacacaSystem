from __future__ import annotations

from pathlib import Path

import customtkinter as ctk
from PIL import Image

from distribuidora.config import APP_PATHS


def logo_path() -> Path | None:
    assets_dirs = [
        APP_PATHS.base_dir / "assets",
        APP_PATHS.base_dir / "_internal" / "assets",
        Path.cwd() / "assets",
    ]

    for folder in assets_dirs:
        if not folder.exists():
            continue
        for candidate in sorted(folder.iterdir()):
            if candidate.is_file() and candidate.suffix.lower() in {".png", ".jpg", ".jpeg"}:
                return candidate
    return None


def create_logo_label(parent, width_limit: int = 120) -> ctk.CTkLabel:
    path = logo_path()
    if not path:
        return ctk.CTkLabel(
            parent,
            text="Tacaca",
            font=("Segoe UI", 20, "bold"),
            text_color="#0BA95A",
        )

    try:
        pil_img = Image.open(path)
        width, height = pil_img.size
        if width_limit > 0 and width > width_limit:
            ratio = width_limit / float(width)
            new_size = (int(width * ratio), int(height * ratio))
            pil_img = pil_img.resize(new_size, Image.Resampling.LANCZOS)

        image = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
        label = ctk.CTkLabel(parent, text="", image=image)
        label.image = image
        return label
    except Exception:
        return ctk.CTkLabel(
            parent,
            text="Tacaca",
            font=("Segoe UI", 20, "bold"),
            text_color="#0BA95A",
        )
