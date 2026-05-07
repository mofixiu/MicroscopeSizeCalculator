from __future__ import annotations

import sqlite3
from pathlib import Path

from core.calculator import CalculationResult


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "calculations.sqlite3"


def get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS calculations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                image_filename TEXT,
                measured_size_mm REAL NOT NULL,
                microscope_type TEXT NOT NULL,
                magnification_factor REAL NOT NULL,
                real_size_mm REAL NOT NULL,
                output_unit TEXT NOT NULL,
                output_unit_label TEXT NOT NULL,
                real_size_converted REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_calculation(result: CalculationResult, image_filename: str | None = None) -> None:
    init_db()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO calculations (
                username,
                image_filename,
                measured_size_mm,
                microscope_type,
                magnification_factor,
                real_size_mm,
                output_unit,
                output_unit_label,
                real_size_converted
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result.username,
                image_filename,
                result.measured_size_mm,
                result.microscope_type,
                result.magnification_factor,
                result.real_size_mm,
                result.output_unit,
                result.output_unit_label,
                result.real_size_converted,
            ),
        )


def fetch_calculations(limit: int | None = None) -> list[sqlite3.Row]:
    init_db()
    query = "SELECT * FROM calculations ORDER BY created_at DESC, id DESC"
    params: tuple[object, ...] = ()
    if limit is not None:
        query += " LIMIT ?"
        params = (limit,)
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
    return list(rows)


def delete_calculation(record_id: int) -> None:
    init_db()
    with get_connection() as connection:
        connection.execute("DELETE FROM calculations WHERE id = ?", (record_id,))


def clear_calculations() -> None:
    init_db()
    with get_connection() as connection:
        connection.execute("DELETE FROM calculations")