"""Exportación CSV de medidas."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any


class CsvDataLogger:
    def __init__(self, file_path: Path, fieldnames: list[str] | None = None):
        self.file_path = file_path
        self.fieldnames = fieldnames or []
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    def write_rows(self, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
        if not rows:
            return

        headers = fieldnames or self.fieldnames or list(rows[0].keys())

        normalized_rows: list[dict[str, Any]] = []
        for row in rows:
            normalized_rows.append({header: row.get(header, None) for header in headers})

        write_header = not self.file_path.exists() or self.file_path.stat().st_size == 0

        with self.file_path.open("a", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore")
            if write_header:
                writer.writeheader()
            writer.writerows(normalized_rows)


class CsvPathBuilder:
    """Generador de rutas CSV con estructura consistente por secuencia."""

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def build(self, relative_dir: str, filename_prefix: str, filename: str | None = None) -> Path:
        if filename:
            requested_path = Path(filename)
            if requested_path.suffix.lower() != ".csv":
                requested_path = requested_path.with_suffix(".csv")

            if requested_path.is_absolute() or requested_path.parent != Path("."):
                requested_path.parent.mkdir(parents=True, exist_ok=True)
                return requested_path

            file_name = requested_path.name
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_name = f"{filename_prefix}_{timestamp}.csv"

        target_dir = self.base_dir / relative_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        return target_dir / file_name
