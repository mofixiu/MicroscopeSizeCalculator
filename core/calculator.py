from __future__ import annotations

from dataclasses import dataclass


MICROSCOPE_TYPES: dict[str, float] = {
    "Compound light microscope": 40.0,
    "Stereo microscope": 20.0,
    "Fluorescence microscope": 400.0,
    "Electron microscope": 100000.0,
}

OUTPUT_UNITS: dict[str, tuple[str, float]] = {
    "nm": ("Nanometer", 1_000_000.0),
    "um": ("Micrometer", 1_000.0),
    "mm": ("Millimeter", 1.0),
    "cm": ("Centimeter", 0.1),
    "m": ("Meter", 0.001),
}


@dataclass(slots=True)
class CalculationInput:
    username: str
    measured_size_mm: str
    microscope_type: str
    output_unit: str


@dataclass(slots=True)
class CalculationResult:
    username: str
    measured_size_mm: float
    microscope_type: str
    magnification_factor: float
    output_unit: str
    output_unit_label: str
    real_size_mm: float
    real_size_converted: float


def _parse_positive_float(value: str, field_name: str) -> float:
    if value is None:
        raise ValueError(f"{field_name} is required.")
    try:
        parsed = float(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a number.") from exc
    if parsed <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return parsed


def calculate_specimen_size(calculation_input: CalculationInput) -> CalculationResult:
    username = calculation_input.username.strip()
    if not username:
        raise ValueError("Username is required.")

    microscope_type = calculation_input.microscope_type.strip()
    if microscope_type not in MICROSCOPE_TYPES:
        raise ValueError("Select a valid microscope type.")

    output_unit = calculation_input.output_unit.strip()
    if output_unit not in OUTPUT_UNITS:
        raise ValueError("Select a valid output unit.")

    measured_size_mm = _parse_positive_float(calculation_input.measured_size_mm, "Measured size")
    magnification_factor = MICROSCOPE_TYPES[microscope_type]
    real_size_mm = measured_size_mm / magnification_factor
    _, unit_factor = OUTPUT_UNITS[output_unit]
    real_size_converted = real_size_mm * unit_factor

    return CalculationResult(
        username=username,
        measured_size_mm=measured_size_mm,
        microscope_type=microscope_type,
        magnification_factor=magnification_factor,
        output_unit=output_unit,
        output_unit_label=OUTPUT_UNITS[output_unit][0],
        real_size_mm=real_size_mm,
        real_size_converted=real_size_converted,
    )


def format_breakdown(result: CalculationResult) -> str:
    return (
        f"Username: {result.username}\n"
        f"Microscope type: {result.microscope_type} ({result.magnification_factor:.0f}x)\n"
        f"Measured size: {result.measured_size_mm:.6g} mm\n"
        f"Real size in mm: {result.measured_size_mm:.6g} ÷ {result.magnification_factor:.0f} = {result.real_size_mm:.6g} mm\n"
        f"Converted to {result.output_unit_label} ({result.output_unit}): {result.real_size_mm:.6g} × {OUTPUT_UNITS[result.output_unit][1]:.6g} = {result.real_size_converted:.6g} {result.output_unit}\n"
        f"Final result: {result.real_size_converted:.6g} {result.output_unit}"
    )