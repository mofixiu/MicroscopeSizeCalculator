from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from core.calculator import MICROSCOPE_TYPES, OUTPUT_UNITS, CalculationInput, calculate_specimen_size, format_breakdown
from db.storage import clear_calculations, delete_calculation, fetch_calculations, init_db, save_calculation


class CalculatorDesktopApp:
    def __init__(self) -> None:
        init_db()
        self.root = tk.Tk()
        self.root.title("Microscope Specimen Size Calculator")
        self.root.geometry("1200x760")
        self.root.configure(bg="#f4f4f4")

        self.image_path: str | None = None
        self.preview_photo: ImageTk.PhotoImage | None = None

        self.username_var = tk.StringVar()
        self.measured_var = tk.StringVar()
        self.microscope_var = tk.StringVar(value=list(MICROSCOPE_TYPES.keys())[0])
        self.unit_var = tk.StringVar(value="um")
        self.result_var = tk.StringVar(value="Complete a calculation to see the result.")

        self._build_styles()
        self._build_ui()
        self._refresh_history()

    def _build_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f4f4f4")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f4f4f4", foreground="#111111", font=("Helvetica", 11))
        style.configure("Title.TLabel", font=("Helvetica", 20, "bold"), foreground="#111111")
        style.configure("Section.TLabel", font=("Helvetica", 12, "bold"), foreground="#111111")
        style.configure("TButton", font=("Helvetica", 11, "bold"), padding=10)
        style.map("TButton", foreground=[("active", "#ffffff")], background=[("active", "#111111")])
        style.configure("Treeview", font=("Helvetica", 10), rowheight=28)
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"))

    def _build_ui(self) -> None:
        root_frame = ttk.Frame(self.root, padding=20)
        root_frame.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(root_frame)
        header.pack(fill=tk.X, pady=(0, 18))
        ttk.Label(header, text="Microscope Specimen Size Calculator", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Desktop phase with image upload, dropdown-based microscope selection, and SQLite history.",
            foreground="#444444",
        ).pack(anchor="w", pady=(4, 0))

        content = ttk.Frame(root_frame)
        content.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(content, style="Card.TFrame", padding=18)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = ttk.Frame(content, style="Card.TFrame", padding=18)
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        ttk.Label(left, text="Input Details", style="Section.TLabel", background="#ffffff").pack(anchor="w", pady=(0, 12))
        self._form_row(left, "Username", ttk.Entry(left, textvariable=self.username_var))
        self._form_row(left, "Measured size (mm)", ttk.Entry(left, textvariable=self.measured_var))
        self._form_row(left, "Microscope type", ttk.Combobox(left, textvariable=self.microscope_var, values=list(MICROSCOPE_TYPES.keys()), state="readonly"))
        self._form_row(left, "Output unit", ttk.Combobox(left, textvariable=self.unit_var, values=list(OUTPUT_UNITS.keys()), state="readonly"))

        browse_row = ttk.Frame(left, style="Card.TFrame")
        browse_row.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(browse_row, text="Upload specimen image", command=self._choose_image).pack(side=tk.LEFT)
        self.image_label = ttk.Label(browse_row, text="No image selected", background="#ffffff")
        self.image_label.pack(side=tk.LEFT, padx=12)

        self.preview_canvas = tk.Label(left, bg="#f0f0f0", width=46, height=12, relief="solid", bd=1)
        self.preview_canvas.pack(fill=tk.BOTH, expand=False, pady=(14, 0))

        ttk.Button(left, text="Calculate and Save", command=self._calculate).pack(fill=tk.X, pady=(16, 0))

        ttk.Label(right, text="Result", style="Section.TLabel", background="#ffffff").pack(anchor="w", pady=(0, 12))
        self.result_box = tk.Text(right, height=11, wrap=tk.WORD, bd=0, bg="#fafafa", fg="#111111", font=("Helvetica", 11))
        self.result_box.pack(fill=tk.X)
        self.result_box.insert("1.0", self.result_var.get())
        self.result_box.configure(state="disabled")

        history_header = ttk.Frame(right, style="Card.TFrame")
        history_header.pack(fill=tk.X, pady=(16, 8))
        ttk.Label(history_header, text="Saved History", style="Section.TLabel", background="#ffffff").pack(side=tk.LEFT)
        ttk.Button(history_header, text="Refresh", command=self._refresh_history).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(history_header, text="Clear All", command=self._clear_all).pack(side=tk.RIGHT)

        tree_frame = ttk.Frame(right, style="Card.TFrame")
        tree_frame.pack(fill=tk.BOTH, expand=True)
        columns = ("id", "username", "measured", "real", "unit", "microscope")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=11)
        headings = {
            "id": "ID",
            "username": "Username",
            "measured": "Measured (mm)",
            "real": "Real size",
            "unit": "Unit",
            "microscope": "Microscope",
        }
        widths = {"id": 60, "username": 110, "measured": 120, "real": 100, "unit": 80, "microscope": 150}
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscrollcommand=scrollbar.set)

        actions = ttk.Frame(right, style="Card.TFrame")
        actions.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(actions, text="Delete Selected", command=self._delete_selected).pack(side=tk.LEFT)

    def _form_row(self, parent: ttk.Frame, label: str, widget: ttk.Widget) -> None:
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text=label, background="#ffffff", width=18).pack(side=tk.LEFT)
        widget.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _choose_image(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Select specimen image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.webp")],
        )
        if not file_path:
            return
        self.image_path = file_path
        self.image_label.configure(text=file_path.split("/")[-1])
        self._show_preview(file_path)

    def _show_preview(self, file_path: str) -> None:
        image = Image.open(file_path)
        image.thumbnail((420, 220))
        self.preview_photo = ImageTk.PhotoImage(image)
        self.preview_canvas.configure(image=self.preview_photo, text="", compound="center")

    def _calculate(self) -> None:
        try:
            calculation = calculate_specimen_size(
                CalculationInput(
                    username=self.username_var.get(),
                    measured_size_mm=self.measured_var.get(),
                    microscope_type=self.microscope_var.get(),
                    output_unit=self.unit_var.get(),
                )
            )
            image_filename = Path(self.image_path).name if self.image_path else None
            save_calculation(calculation, image_filename=image_filename)
            self._write_result(format_breakdown(calculation))
            self._refresh_history()
        except Exception as error:  # noqa: BLE001 - desktop UI error surface
            messagebox.showerror("Calculation error", str(error))

    def _write_result(self, text: str) -> None:
        self.result_box.configure(state="normal")
        self.result_box.delete("1.0", tk.END)
        self.result_box.insert("1.0", text)
        self.result_box.configure(state="disabled")

    def _refresh_history(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        for record in fetch_calculations():
            self.tree.insert(
                "",
                tk.END,
                values=(
                    record["id"],
                    record["username"],
                    f'{record["measured_size_mm"]:.6g}',
                    f'{record["real_size_converted"]:.6g}',
                    record["output_unit"],
                    record["microscope_type"],
                ),
            )

    def _delete_selected(self) -> None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Delete entry", "Select a row first.")
            return
        record_id = int(self.tree.item(selected[0], "values")[0])
        delete_calculation(record_id)
        self._refresh_history()

    def _clear_all(self) -> None:
        if not messagebox.askyesno("Clear history", "Delete all saved calculations?"):
            return
        clear_calculations()
        self._refresh_history()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    CalculatorDesktopApp().run()