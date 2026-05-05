"""
CSV Price Updater - Aplikacja do aktualizacji cen w plikach CSV
Podnosi ceny o 5% i zaokrągla do końcówki 99 zł
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import csv
import os
import math
import re
import chardet
import sys

# --- Theme & Appearance ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

ACCENT = "#6C63FF"
ACCENT_HOVER = "#5A52D5"
SUCCESS = "#2ECC71"
WARNING = "#F39C12"
BG_DARK = "#1a1a2e"
BG_CARD = "#16213e"
TEXT_PRIMARY = "#E8E8E8"
TEXT_SECONDARY = "#A0A0B0"


def detect_encoding(filepath):
    """Detect file encoding using chardet."""
    with open(filepath, "rb") as f:
        raw = f.read(100000)
    result = chardet.detect(raw)
    return result.get("encoding", "utf-8")


def detect_separator(filepath, encoding):
    """Detect CSV separator by analyzing first lines."""
    with open(filepath, "r", encoding=encoding, errors="replace") as f:
        sample = f.read(8192)
    
    candidates = [";", ",", "\t", "|"]
    scores = {}
    lines = sample.strip().split("\n")[:10]
    
    for sep in candidates:
        counts = [line.count(sep) for line in lines if line.strip()]
        if not counts or max(counts) == 0:
            scores[sep] = 0
            continue
        # Consistent count across lines = likely separator
        avg = sum(counts) / len(counts)
        variance = sum((c - avg) ** 2 for c in counts) / len(counts)
        scores[sep] = avg * 1000 - variance  # High count + low variance = good
    
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else ","


def parse_price(value_str):
    """Parse a price string, handling both comma and dot decimal separators."""
    if not value_str or not isinstance(value_str, str):
        return None
    
    cleaned = value_str.strip()
    # Remove currency symbols and whitespace
    cleaned = re.sub(r'[zZłŁPLNplnZŁ\s]', '', cleaned)
    cleaned = cleaned.strip()
    
    if not cleaned:
        return None
    
    # Detect format: "1 234,56" or "1,234.56" or "1234.56" or "1234,56"
    # Remove spaces used as thousands separators
    cleaned = cleaned.replace(" ", "").replace("\u00a0", "")
    
    # Count dots and commas
    dots = cleaned.count(".")
    commas = cleaned.count(",")
    
    try:
        if dots == 0 and commas == 0:
            return float(cleaned)
        elif dots == 0 and commas == 1:
            # "1234,56" -> comma is decimal
            return float(cleaned.replace(",", "."))
        elif dots == 1 and commas == 0:
            # "1234.56" -> dot is decimal
            return float(cleaned)
        elif dots >= 1 and commas == 1:
            # "1.234,56" -> dots are thousands, comma is decimal
            return float(cleaned.replace(".", "").replace(",", "."))
        elif commas >= 1 and dots == 1:
            # "1,234.56" -> commas are thousands, dot is decimal
            return float(cleaned.replace(",", ""))
        else:
            return float(cleaned.replace(",", "").replace(".", ""))
    except ValueError:
        return None


def round_to_99(price):
    """Round price UP to the nearest ending in 99."""
    # Formula: smallest N*100 + 99 >= price
    result = math.ceil((price - 99) / 100) * 100 + 99
    # Ensure we never decrease the price
    if result < price:
        result += 100
    return result


def format_price(price, use_comma=True):
    """Format price for display."""
    if price == int(price):
        formatted = str(int(price))
    else:
        formatted = f"{price:.2f}"
    if use_comma:
        formatted = formatted.replace(".", ",")
    return formatted


class PriceUpdaterApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("CSV Price Updater")
        self.geometry("900x720")
        self.minsize(750, 600)
        self.configure(fg_color=BG_DARK)

        self.csv_data = []
        self.csv_headers = []
        self.separator = ","
        self.encoding = "utf-8"
        self.filepath = ""
        self.original_decimal_is_comma = True
        self.percentage = 5.0

        self._build_ui()

    def _build_ui(self):
        # --- Header ---
        header = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=0, height=70)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text="📊 CSV Price Updater",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=ACCENT
        ).pack(side="left", padx=24, pady=16)

        ctk.CTkLabel(
            header, text="Podnieś ceny • Zaokrąglij do X99",
            font=ctk.CTkFont(size=13), text_color=TEXT_SECONDARY
        ).pack(side="left", padx=8, pady=16)

        # --- Main Container ---
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=16)

        # --- Step 1: File Selection ---
        self.step1 = ctk.CTkFrame(main, fg_color=BG_CARD, corner_radius=12)
        self.step1.pack(fill="x", pady=(0, 12))

        s1_header = ctk.CTkFrame(self.step1, fg_color="transparent")
        s1_header.pack(fill="x", padx=20, pady=(16, 8))

        ctk.CTkLabel(
            s1_header, text="① Wybierz plik CSV",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=TEXT_PRIMARY
        ).pack(side="left")

        s1_body = ctk.CTkFrame(self.step1, fg_color="transparent")
        s1_body.pack(fill="x", padx=20, pady=(0, 16))

        self.file_entry = ctk.CTkEntry(
            s1_body, placeholder_text="Ścieżka do pliku CSV...",
            height=40, font=ctk.CTkFont(size=13), state="disabled",
            fg_color="#0f3460", border_color=ACCENT, text_color=TEXT_PRIMARY
        )
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(
            s1_body, text="📁 Przeglądaj", width=140, height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            command=self._load_file
        ).pack(side="right")

        self.file_info_label = ctk.CTkLabel(
            self.step1, text="", font=ctk.CTkFont(size=12),
            text_color=TEXT_SECONDARY
        )
        self.file_info_label.pack(padx=20, pady=(0, 12), anchor="w")

        # --- Step 2: Column Selection ---
        self.step2 = ctk.CTkFrame(main, fg_color=BG_CARD, corner_radius=12)
        self.step2.pack(fill="x", pady=(0, 12))

        s2_header = ctk.CTkFrame(self.step2, fg_color="transparent")
        s2_header.pack(fill="x", padx=20, pady=(16, 8))

        ctk.CTkLabel(
            s2_header, text="② Wybierz kolumnę z cenami",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=TEXT_PRIMARY
        ).pack(side="left")

        s2_body = ctk.CTkFrame(self.step2, fg_color="transparent")
        s2_body.pack(fill="x", padx=20, pady=(0, 8))

        self.column_var = ctk.StringVar(value="-- wczytaj plik --")
        self.column_menu = ctk.CTkOptionMenu(
            s2_body, variable=self.column_var, values=["-- wczytaj plik --"],
            width=300, height=40, font=ctk.CTkFont(size=13),
            fg_color="#0f3460", button_color=ACCENT,
            button_hover_color=ACCENT_HOVER,
            command=self._on_column_selected
        )
        self.column_menu.pack(side="left", padx=(0, 16))

        # Percentage input
        ctk.CTkLabel(
            s2_body, text="Podwyżka (%):",
            font=ctk.CTkFont(size=13), text_color=TEXT_SECONDARY
        ).pack(side="left", padx=(16, 6))

        self.pct_entry = ctk.CTkEntry(
            s2_body, width=70, height=40, font=ctk.CTkFont(size=13),
            fg_color="#0f3460", border_color=ACCENT, text_color=TEXT_PRIMARY
        )
        self.pct_entry.insert(0, "5")
        self.pct_entry.pack(side="left")

        self.sample_label = ctk.CTkLabel(
            self.step2, text="", font=ctk.CTkFont(size=12),
            text_color=TEXT_SECONDARY, wraplength=800, justify="left"
        )
        self.sample_label.pack(padx=20, pady=(0, 12), anchor="w")

        # --- Step 3: Preview ---
        self.step3 = ctk.CTkFrame(main, fg_color=BG_CARD, corner_radius=12)
        self.step3.pack(fill="both", expand=True, pady=(0, 12))

        s3_header = ctk.CTkFrame(self.step3, fg_color="transparent")
        s3_header.pack(fill="x", padx=20, pady=(16, 8))

        ctk.CTkLabel(
            s3_header, text="③ Podgląd zmian",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=TEXT_PRIMARY
        ).pack(side="left")

        self.preview_box = ctk.CTkTextbox(
            self.step3, font=ctk.CTkFont(family="Consolas", size=12),
            fg_color="#0a0a1a", text_color=TEXT_PRIMARY,
            corner_radius=8, state="disabled"
        )
        self.preview_box.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        # --- Bottom Bar ---
        bottom = ctk.CTkFrame(main, fg_color="transparent", height=50)
        bottom.pack(fill="x")

        self.status_label = ctk.CTkLabel(
            bottom, text="Gotowy — wczytaj plik CSV aby rozpocząć",
            font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY
        )
        self.status_label.pack(side="left")

        self.save_btn = ctk.CTkButton(
            bottom, text="💾 Zapisz nowe ceny", width=200, height=44,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=SUCCESS, hover_color="#27AE60",
            command=self._save_file, state="disabled"
        )
        self.save_btn.pack(side="right")

    # ---- Logic Methods ----

    def _load_file(self):
        filepath = filedialog.askopenfilename(
            title="Wybierz plik CSV",
            filetypes=[("Pliki CSV", "*.csv"), ("Wszystkie pliki", "*.*")]
        )
        if not filepath:
            return

        self.filepath = filepath
        self.file_entry.configure(state="normal")
        self.file_entry.delete(0, "end")
        self.file_entry.insert(0, filepath)
        self.file_entry.configure(state="disabled")

        try:
            self.encoding = detect_encoding(filepath)
            self.separator = detect_separator(filepath, self.encoding)

            with open(filepath, "r", encoding=self.encoding, errors="replace") as f:
                reader = csv.reader(f, delimiter=self.separator)
                rows = list(reader)

            if len(rows) < 2:
                messagebox.showerror("Błąd", "Plik CSV jest pusty lub ma za mało wierszy.")
                return

            self.csv_headers = rows[0]
            self.csv_data = rows[1:]

            sep_name = {";" : "średnik (;)", "," : "przecinek (,)",
                        "\t": "tabulator", "|" : "pipe (|)"}.get(self.separator, self.separator)

            self.file_info_label.configure(
                text=f"✅ Wczytano {len(self.csv_data)} wierszy  •  "
                     f"Separator: {sep_name}  •  Kodowanie: {self.encoding}  •  "
                     f"Kolumny: {len(self.csv_headers)}",
                text_color=SUCCESS
            )

            display_values = [f"{i+1}. {h}" for i, h in enumerate(self.csv_headers)]
            self.column_menu.configure(values=display_values)
            self.column_var.set(display_values[0] if display_values else "")
            self._on_column_selected(None)
            self.status_label.configure(text="Plik wczytany — wybierz kolumnę z cenami", text_color=WARNING)

        except Exception as e:
            messagebox.showerror("Błąd wczytywania", f"Nie udało się wczytać pliku:\n{e}")

    def _on_column_selected(self, _):
        if not self.csv_headers:
            return

        col_text = self.column_var.get()
        match = re.match(r"(\d+)\.", col_text)
        if not match:
            return
        col_idx = int(match.group(1)) - 1
        if col_idx < 0 or col_idx >= len(self.csv_headers):
            return

        # Show sample values
        samples = []
        for row in self.csv_data[:8]:
            if col_idx < len(row):
                samples.append(row[col_idx])
        self.sample_label.configure(
            text=f"Przykładowe wartości: {' │ '.join(samples)}"
        )
        self._generate_preview(col_idx)

    def _get_percentage(self):
        try:
            val = self.pct_entry.get().replace(",", ".")
            return float(val)
        except ValueError:
            return 5.0

    def _generate_preview(self, col_idx):
        pct = self._get_percentage()
        self.preview_box.configure(state="normal")
        self.preview_box.delete("1.0", "end")

        header = f"{'Lp.':<6}{'Oryginał':<20}{'+ {p}%':<20}{'→ X99 zł':<20}\n"
        self.preview_box.insert("end", header.format(p=pct))
        self.preview_box.insert("end", "─" * 66 + "\n")

        count = 0
        errors = 0
        for i, row in enumerate(self.csv_data[:30]):
            if col_idx >= len(row):
                continue
            original_str = row[col_idx]
            price = parse_price(original_str)
            if price is None:
                errors += 1
                continue
            increased = price * (1 + pct / 100)
            final = round_to_99(increased)
            count += 1
            line = f"{count:<6}{original_str:<20}{format_price(increased):<20}{format_price(final)} zł\n"
            self.preview_box.insert("end", line)

        self.preview_box.insert("end", "\n")
        if len(self.csv_data) > 30:
            self.preview_box.insert("end", f"... i {len(self.csv_data) - 30} więcej wierszy\n")
        if errors > 0:
            self.preview_box.insert("end", f"⚠ {errors} wartości nie rozpoznano jako ceny\n")

        self.preview_box.configure(state="disabled")
        self.save_btn.configure(state="normal")
        self.status_label.configure(
            text=f"Podgląd gotowy — {count} cen do aktualizacji", text_color=SUCCESS
        )

    def _detect_original_decimal(self):
        """Check if original file uses comma as decimal separator."""
        for row in self.csv_data[:50]:
            for cell in row:
                if re.search(r'\d+,\d{1,2}$', cell.strip()):
                    return True
        return False

    def _save_file(self):
        if not self.filepath or not self.csv_data:
            return

        col_text = self.column_var.get()
        match = re.match(r"(\d+)\.", col_text)
        if not match:
            messagebox.showwarning("Uwaga", "Wybierz kolumnę z cenami.")
            return
        col_idx = int(match.group(1)) - 1
        pct = self._get_percentage()

        use_comma = self._detect_original_decimal()

        # Build output
        base, ext = os.path.splitext(self.filepath)
        output_path = base + "_nowe-ceny" + ext

        updated_count = 0
        try:
            with open(output_path, "w", encoding=self.encoding, newline="", errors="replace") as f:
                writer = csv.writer(f, delimiter=self.separator)
                writer.writerow(self.csv_headers)

                for row in self.csv_data:
                    new_row = list(row)
                    if col_idx < len(new_row):
                        price = parse_price(new_row[col_idx])
                        if price is not None:
                            increased = price * (1 + pct / 100)
                            final = round_to_99(increased)
                            new_row[col_idx] = format_price(final, use_comma=use_comma)
                            updated_count += 1
                    writer.writerow(new_row)

            self.status_label.configure(
                text=f"✅ Zapisano! {updated_count} cen zaktualizowanych → {os.path.basename(output_path)}",
                text_color=SUCCESS
            )
            messagebox.showinfo(
                "Sukces",
                f"Zaktualizowano {updated_count} cen.\n\nPlik zapisany:\n{output_path}"
            )
        except Exception as e:
            messagebox.showerror("Błąd zapisu", f"Nie udało się zapisać pliku:\n{e}")


if __name__ == "__main__":
    app = PriceUpdaterApp()
    app.mainloop()
