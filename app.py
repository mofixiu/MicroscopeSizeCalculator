from __future__ import annotations

import os
import uuid
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename

from core.calculator import (
    MICROSCOPE_TYPES,
    OUTPUT_UNITS,
    CalculationInput,
    calculate_specimen_size,
    format_breakdown,
)
from db.storage import clear_calculations, delete_calculation, fetch_calculations, init_db, save_calculation


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "microscope-size-calculator")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_image(file_storage) -> str | None:
    if file_storage is None or not file_storage.filename:
        return None
    if not allowed_file(file_storage.filename):
        raise ValueError("Please upload a PNG, JPG, JPEG, GIF, or WEBP image.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = secure_filename(file_storage.filename)
    unique_name = f"{uuid.uuid4().hex}_{filename}"
    file_path = UPLOAD_DIR / unique_name
    file_storage.save(file_path)
    return unique_name


@app.context_processor
def inject_lists():
    return {
        "microscope_types": MICROSCOPE_TYPES,
        "output_units": OUTPUT_UNITS,
    }


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    breakdown = None
    preview_url = None

    if request.method == "POST":
        try:
            username = request.form.get("username", "").strip()
            microscope_type = request.form.get("microscope_type", "").strip()
            output_unit = request.form.get("output_unit", "").strip()
            measured_size_mm = request.form.get("measured_size_mm", "").strip()
            specimen_image = request.files.get("specimen_image")

            image_filename = save_uploaded_image(specimen_image)

            calculation_input = CalculationInput(
                username=username,
                measured_size_mm=measured_size_mm,
                microscope_type=microscope_type,
                output_unit=output_unit,
            )
            result = calculate_specimen_size(calculation_input)
            breakdown = format_breakdown(result)
            save_calculation(result, image_filename=image_filename)
            if image_filename:
                preview_url = url_for("static", filename=f"uploads/{image_filename}")
            flash("Calculation saved successfully.", "success")
        except ValueError as error:
            flash(str(error), "error")

    recent_calculations = fetch_calculations(limit=5)
    return render_template(
        "index.html",
        result=result,
        breakdown=breakdown,
        preview_url=preview_url,
        recent_calculations=recent_calculations,
    )


@app.route("/history")
def history():
    records = fetch_calculations()
    return render_template("history.html", records=records)


@app.route("/history/delete/<int:record_id>", methods=["POST"])
def history_delete(record_id: int):
    delete_calculation(record_id)
    flash("Record deleted.", "success")
    return redirect(url_for("history"))


@app.route("/history/clear", methods=["POST"])
def history_clear():
    clear_calculations()
    flash("All records cleared.", "success")
    return redirect(url_for("history"))


def create_app() -> Flask:
    init_db()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return app


init_db()


if __name__ == "__main__":
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    app.run(debug=True)