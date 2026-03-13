from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    base_dir: Path
    data_dir: Path
    attachments_dir: Path
    exports_dir: Path
    database_path: Path

    @classmethod
    def discover(cls) -> "AppPaths":
        if getattr(sys, "frozen", False):
            base_dir = Path(sys.executable).resolve().parent
        else:
            base_dir = Path(__file__).resolve().parent.parent

        data_dir = base_dir / "data"
        attachments_dir = data_dir / "attachments"
        exports_dir = base_dir / "exports"
        database_path = data_dir / "app.db"

        for folder in (data_dir, attachments_dir, exports_dir):
            folder.mkdir(parents=True, exist_ok=True)

        return cls(
            base_dir=base_dir,
            data_dir=data_dir,
            attachments_dir=attachments_dir,
            exports_dir=exports_dir,
            database_path=database_path,
        )


APP_PATHS = AppPaths.discover()
