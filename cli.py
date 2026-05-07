from __future__ import annotations

from core.calculator import MICROSCOPE_TYPES, OUTPUT_UNITS, CalculationInput, calculate_specimen_size, format_breakdown
from db.storage import init_db, save_calculation


def select_from_menu(title: str, options: list[str]) -> str:
    print(title)
    for index, option in enumerate(options, start=1):
        print(f"  {index}. {option}")
    while True:
        choice = input("Select an option: ").strip()
        if choice.isdigit():
            index = int(choice)
            if 1 <= index <= len(options):
                return options[index - 1]
        print("Invalid selection. Try again.")


def main() -> None:
    init_db()
    print("Microscope Specimen Size Calculator")
    username = input("Username: ").strip()
    measured_size_mm = input("Measured specimen size in mm: ").strip()
    microscope_type = select_from_menu("Microscope type:", list(MICROSCOPE_TYPES.keys()))
    output_unit = select_from_menu("Output unit:", list(OUTPUT_UNITS.keys()))

    result = calculate_specimen_size(
        CalculationInput(
            username=username,
            measured_size_mm=measured_size_mm,
            microscope_type=microscope_type,
            output_unit=output_unit,
        )
    )
    save_calculation(result)
    print()
    print(format_breakdown(result))


if __name__ == "__main__":
    main()