"""Matriks & SPL Solver (OBE / Gauss-Jordan) - antarmuka TUI.

Jalankan dengan:
    .venv/bin/python tui.py

TUI ini memakai Textual + Rich. Ada dua cara mengisi sistem:
  1. Tab "Persamaan"  : tulis persamaan, mis. x + 2y = 5; 3x - y = 1
  2. Tab "Koefisien"  : tulis koefisien per baris, mis. 2 1 1

Hasil ditampilkan pada tab Solusi, Langkah OBE, Verifikasi, dan Laporan.
"""
from __future__ import annotations

import re
from fractions import Fraction

from rich import box
from rich.align import Align
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import (
    Button,
    Footer,
    Header,
    Label,
    RichLog,
    Select,
    Static,
    TabbedContent,
    TabPane,
    TextArea,
)

from cli import CONTOH, laporan, parse_persamaan
from solver import (
    PARAM_NAMES,
    VAR_NAMES,
    Result,
    parse_fraction,
    solve,
    txt_equation,
    txt_frac,
    verify,
)


# ---------- Utilitas tampilan ----------
KIND_INFO = {
    "unik": ("TUNGGAL", "green", "Sistem memiliki tepat satu solusi."),
    "banyak": ("BANYAK", "yellow", "Sistem memiliki tak hingga banyak solusi."),
    "tidak_ada": ("TIDAK ADA", "red", "Sistem tidak memiliki solusi (kontradiksi)."),
}


def matrix_table(matrix, n_vars: int) -> Table:
    """Matriks augmented sebagai tabel Rich yang rapi."""
    table = Table(
        box=box.SIMPLE_HEAD,
        show_edge=False,
        pad_edge=False,
        padding=(0, 1),
        expand=False,
        header_style="bold cyan",
    )
    for j in range(n_vars):
        table.add_column(VAR_NAMES[j], justify="right", no_wrap=True)
    table.add_column("", justify="center", no_wrap=True)
    table.add_column("b", justify="right", no_wrap=True)

    for row in matrix:
        cells = [Text(txt_frac(row[j]), justify="right") for j in range(n_vars)]
        table.add_row(
            *cells,
            Text("│", style="dim"),
            Text(txt_frac(row[n_vars]), justify="right", style="yellow"),
        )
    return table


def solution_lines(result: Result) -> Text:
    """Baris-baris solusi dengan gaya yang mudah dibaca."""
    text = Text()
    for i, baris in enumerate(result.solution_lines):
        if i:
            text.append("\n")
        text.append("  " + baris, style="bold green")
    return text


def build_summary(aug, n_vars: int, result: Result) -> Group:
    label, warna, penjelasan = KIND_INFO[result.kind]
    banner = Panel(
        Align.center(
            Text.assemble(
                ("Jenis solusi: ", "bold"),
                (label, f"bold {warna}"),
                ("\n" + penjelasan, "dim"),
            )
        ),
        border_style=warna,
        padding=(0, 2),
    )

    sistem = "\n".join(
        f"  ({i}) {txt_equation(row, n_vars)}" for i, row in enumerate(aug, 1)
    )
    sistem_panel = Panel(
        Text(sistem), title="Sistem Persamaan", border_style="blue", padding=(0, 1)
    )

    isi = Text()
    if result.kind == "tidak_ada":
        isi.append(result.reason, style="bold red")
    else:
        isi.append(solution_lines(result))
        if result.kind == "banyak":
            nama = ", ".join(PARAM_NAMES[: len(result.free_cols)])
            isi.append("\n\n")
            isi.append(f"Parameter bebas: {nama}", style="bold yellow")
            isi.append(
                f"\nrank = {len(result.pivots)} · variabel = {n_vars} · "
                f"variabel bebas = {n_vars - len(result.pivots)}",
                style="dim",
            )
    solusi_panel = Panel(
        isi,
        title="Solusi",
        border_style=warna,
        padding=(0, 1),
    )

    parts = [banner, sistem_panel, solusi_panel]

    baris_nol = [
        i + 1
        for i, row in enumerate(result.final_matrix)
        if all(v == 0 for v in row)
    ]
    if baris_nol and result.kind != "tidak_ada":
        parts.append(
            Panel(
                Text(
                    "Baris " + ", ".join(map(str, baris_nol)) + " menjadi 0 = 0. "
                    "Persamaan ini kelipatan/kombinasi persamaan lain, jadi tidak "
                    "menambah batasan.",
                    style="dim",
                ),
                title="Catatan",
                border_style="dim",
                padding=(0, 1),
            )
        )

    return Group(*parts)


def build_steps(result: Result, n_vars: int) -> list[Panel]:
    """Satu panel per langkah OBE, ditambah matriks akhir."""
    panels: list[Panel] = []
    for k, step in enumerate(result.steps):
        judul = "Matriks augmented awal" if k == 0 else f"Langkah {k}"
        subtitle = "" if k == 0 else step.description
        panels.append(
            Panel(
                matrix_table(step.matrix, n_vars),
                title=Text(judul, style="bold"),
                subtitle=Text(subtitle, style="italic dim") if subtitle else None,
                border_style="cyan" if k else "blue",
                padding=(0, 1),
            )
        )

    panels.append(
        Panel(
            matrix_table(result.final_matrix, n_vars),
            title=Text("Matriks akhir", style="bold green"),
            subtitle=Text("bentuk eselon baris tereduksi", style="italic dim"),
            border_style="green",
            padding=(0, 1),
        )
    )
    return panels


def build_verification(aug, n_vars: int, result: Result) -> list[Panel]:
    if result.kind == "tidak_ada":
        return [
            Panel(
                Text(
                    "Tidak ada solusi untuk disubstitusikan. Kontradiksi sudah "
                    "terlihat pada langkah OBE.",
                    style="bold red",
                ),
                title="Verifikasi",
                border_style="red",
                padding=(0, 1),
            )
        ]

    sampel: list[tuple[str, list[Fraction]]] = []
    if result.kind == "unik":
        sampel.append(("Substitusi solusi", result.particular))
    else:
        nama = PARAM_NAMES[: len(result.free_cols)]
        sampel.append(
            ("Contoh dengan " + ", ".join(f"{n} = 0" for n in nama), result.particular)
        )
        for k, arah in enumerate(result.directions):
            nilai = [p + d for p, d in zip(result.particular, arah)]
            label = ", ".join(
                f"{n} = {1 if i == k else 0}" for i, n in enumerate(nama)
            )
            sampel.append((f"Contoh dengan {label}", nilai))

    panels: list[Panel] = []
    for judul, nilai in sampel:
        tabel = Table(
            box=box.SIMPLE_HEAD,
            show_edge=False,
            pad_edge=False,
            padding=(0, 1),
            expand=False,
        )
        tabel.add_column("#", justify="right", style="dim", no_wrap=True)
        tabel.add_column("Substitusi ke persamaan asli", no_wrap=False)
        tabel.add_column("Status", justify="center", no_wrap=True)

        semua_benar = True
        for i, (teks, benar, rhs) in enumerate(verify(aug, n_vars, nilai), 1):
            semua_benar &= benar
            if benar:
                hasil = Text(teks, style="green")
                status = Text("✓ OK", style="bold green")
            else:
                hasil = Text(f"{teks} ≠ {txt_frac(rhs)}", style="red")
                status = Text("✗ SALAH", style="bold red")
            tabel.add_row(str(i), hasil, status)

        nilai_teks = ", ".join(
            f"{VAR_NAMES[j]} = {txt_frac(nilai[j])}" for j in range(n_vars)
        )
        isi = Group(Text(nilai_teks, style="bold"), Text(), tabel)
        panels.append(
            Panel(
                isi,
                title=Text(judul, style="bold"),
                border_style="green" if semua_benar else "red",
                padding=(0, 1),
            )
        )

    if result.kind == "banyak":
        panels.append(
            Panel(
                Text(
                    "Karena contoh dengan tiap parameter 0 dan 1 sama-sama memenuhi "
                    "persamaan asli, bentuk umum solusi berlaku untuk semua nilai "
                    "parameter.",
                    style="dim",
                ),
                title="Kesimpulan",
                border_style="dim",
                padding=(0, 1),
            )
        )
    return panels


# ---------- Aplikasi TUI ----------
class MatdasApp(App):
    """TUI solver SPL dengan metode Gauss-Jordan."""

    TITLE = "Matdas SPL Solver"
    SUB_TITLE = "Gauss-Jordan · pecahan eksak · Kelompok 8"

    CSS = """
    Screen {
        background: $surface;
    }

    #main {
        layout: horizontal;
        height: 1fr;
        padding: 0 1;
    }

    #input-pane {
        width: 42%;
        min-width: 38;
        height: 1fr;
        border: round $primary;
        padding: 0 1;
    }

    #output-pane {
        width: 58%;
        height: 1fr;
        border: round $accent;
        padding: 0 1;
    }

    .pane-title {
        color: $accent;
        text-style: bold;
        padding: 1 0 0 0;
    }

    #input-tabs, TabbedContent {
        height: 1fr;
    }

    TabPane {
        height: 1fr;
    }

    #equation-input, #coeff-input {
        height: 1fr;
    }

    #coeff-form {
        height: 1fr;
    }

    .field-row {
        height: auto;
        align-vertical: middle;
    }

    .field-row Label {
        width: auto;
        padding: 0 1 0 0;
    }

    .field-row Select {
        width: 10;
        margin-right: 1;
    }

    #coeff-help {
        color: $text-muted;
        padding: 1 0 0 0;
    }

    #examples {
        margin-top: 1;
        width: 1fr;
    }

    #actions {
        height: auto;
        padding: 1 0;
        align-horizontal: right;
    }

    #actions Button {
        margin-left: 1;
        min-width: 12;
    }

    #summary {
        padding: 1;
    }

    #steps, #verify, #report {
        height: 1fr;
        padding: 0 1;
    }
    """

    BINDINGS = [
        Binding("f5", "solve", "Selesaikan"),
        Binding("f2", "clear", "Bersihkan"),
        Binding("ctrl+q", "quit", "Keluar"),
    ]

    # Hasil terakhir, berguna untuk pengujian.
    last_result: Result | None = None
    last_aug: list | None = None
    last_n_vars: int | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="main"):
            with Vertical(id="input-pane"):
                yield Label("INPUT", classes="pane-title")
                with TabbedContent(id="input-tabs"):
                    with TabPane("Persamaan", id="tab-equation"):
                        yield TextArea(
                            id="equation-input",
                            placeholder=(
                                "Tulis satu persamaan per baris (atau pisahkan dengan ';').\n\n"
                                "Contoh:\n"
                                "x + 2y = 5\n"
                                "3x - y = 1"
                            ),
                            soft_wrap=True,
                        )
                    with TabPane("Koefisien", id="tab-coeff"):
                        with Vertical(id="coeff-form"):
                            with Horizontal(classes="field-row"):
                                yield Label("Variabel:")
                                yield Select(
                                    [("2 (x, y)", 2), ("3 (x, y, z)", 3)],
                                    value=2,
                                    id="n-vars",
                                )
                                yield Label("Persamaan:")
                                yield Select(
                                    [(str(i), i) for i in range(1, 5)],
                                    value=2,
                                    id="n-eq",
                                )
                            yield Label(
                                "Tulis koefisien tiap baris, lalu konstanta. "
                                "Pemisah spasi, '|', atau '='.",
                                id="coeff-help",
                            )
                            yield TextArea(
                                id="coeff-input",
                                placeholder=(
                                    "Contoh untuk 2 variabel:\n"
                                    "1 2 | 5\n"
                                    "3 -1 | 1\n\n"
                                    "Pecahan diperbolehkan, mis. 1/2."
                                ),
                                soft_wrap=True,
                            )

                yield Select(
                    [(judul, i) for i, (judul, _) in enumerate(CONTOH)],
                    prompt="Muat contoh / kasus uji…",
                    id="examples",
                )
                with Horizontal(id="actions"):
                    yield Button("Selesaikan", id="solve", variant="primary")
                    yield Button("Bersihkan", id="clear")
            with Vertical(id="output-pane"):
                yield Label("HASIL", classes="pane-title")
                with TabbedContent(id="output-tabs"):
                    with TabPane("Solusi", id="tab-summary"):
                        with VerticalScroll():
                            yield Static(id="summary")
                    with TabPane("Langkah OBE", id="tab-steps"):
                        yield RichLog(
                            id="steps", wrap=True, markup=False, highlight=False
                        )
                    with TabPane("Verifikasi", id="tab-verify"):
                        yield RichLog(
                            id="verify", wrap=True, markup=False, highlight=False
                        )
                    with TabPane("Laporan", id="tab-report"):
                        yield RichLog(
                            id="report", wrap=True, markup=False, highlight=False
                        )
        yield Footer()

    def on_mount(self) -> None:
        self._show_welcome()
        self.query_one("#equation-input", TextArea).focus()

    # ---------- Tampilan awal & bantuan ----------
    def _show_welcome(self) -> None:
        isi = Text()
        isi.append("Selamat datang di Matdas SPL Solver\n", style="bold")
        isi.append(
            "\nIsi sistem persamaan pada panel kiri, lalu tekan ",
        )
        isi.append("F5", style="bold cyan")
        isi.append(" atau tombol ")
        isi.append("Selesaikan", style="bold cyan")
        isi.append(".\n\n")
        isi.append("Dua cara mengisi:\n", style="bold")
        isi.append("  • Tab Persamaan : x + 2y = 5; 3x - y = 1\n")
        isi.append("  • Tab Koefisien : 1 2 | 5  (satu baris per persamaan)\n\n")
        isi.append("Contoh siap pakai juga tersedia di daftar ", style="dim")
        isi.append("Muat contoh", style="bold")
        isi.append(".", style="dim")
        self.query_one("#summary", Static).update(
            Panel(
                isi,
                title="Mulai di sini",
                border_style="blue",
                padding=(1, 2),
            )
        )

    def _show_error(self, pesan: str) -> None:
        # Jangan biarkan hasil lama tampak seperti hasil input yang salah.
        self.last_result = None
        self.last_aug = None
        self.last_n_vars = None
        for log_id in ("#steps", "#verify", "#report"):
            self.query_one(log_id, RichLog).clear()

        self.query_one("#summary", Static).update(
            Panel(
                Text(pesan, style="bold red"),
                title="Input tidak valid",
                border_style="red",
                padding=(1, 2),
            )
        )
        self.query_one("#output-tabs", TabbedContent).active = "tab-summary"
        self.notify(pesan, title="Input tidak valid", severity="error")

    # ---------- Membaca input ----------
    def _read_equations(self) -> tuple[list, int]:
        teks = self.query_one("#equation-input", TextArea).text
        baris = [b.strip() for b in re.split(r"[;\n]", teks) if b.strip()]
        if not baris:
            raise ValueError("Isi minimal satu persamaan terlebih dahulu.")
        return parse_persamaan(";".join(baris))

    def _read_coefficients(self) -> tuple[list, int]:
        pilihan_vars = self.query_one("#n-vars", Select).value
        pilihan_eq = self.query_one("#n-eq", Select).value
        if pilihan_vars is Select.BLANK or pilihan_eq is Select.BLANK:
            raise ValueError("Pilih jumlah variabel dan jumlah persamaan terlebih dahulu.")
        n_vars = int(pilihan_vars)
        n_eq = int(pilihan_eq)
        teks = self.query_one("#coeff-input", TextArea).text

        baris = [b.strip() for b in teks.splitlines() if b.strip()]
        if len(baris) != n_eq:
            raise ValueError(
                f"Butuh tepat {n_eq} baris koefisien, tetapi ditemukan {len(baris)}."
            )

        aug = []
        for i, baris_ke in enumerate(baris, 1):
            token = baris_ke.replace("|", " ").replace("=", " ").split()
            if len(token) != n_vars + 1:
                raise ValueError(
                    f"Baris {i} harus berisi {n_vars + 1} angka "
                    f"({n_vars} koefisien + 1 konstanta), bukan {len(token)}."
                )
            try:
                aug.append([parse_fraction(t) for t in token])
            except ValueError as e:
                raise ValueError(f"Baris {i}: {e}") from e
        return aug, n_vars

    def _read_input(self) -> tuple[list, int]:
        aktif = self.query_one("#input-tabs", TabbedContent).active
        if aktif == "tab-coeff":
            return self._read_coefficients()
        return self._read_equations()

    def _update_coeff_placeholder(self) -> None:
        pilihan_vars = self.query_one("#n-vars", Select).value
        pilihan_eq = self.query_one("#n-eq", Select).value
        if pilihan_vars is Select.BLANK or pilihan_eq is Select.BLANK:
            return
        n_vars = int(pilihan_vars)
        n_eq = int(pilihan_eq)
        contoh = " ".join(["1"] * n_vars)
        teks = (
            f"{n_eq} persamaan × {n_vars} variabel\n\n"
            f"Contoh:\n{contoh} | 0\n"
        )
        self.query_one("#coeff-input", TextArea).placeholder = teks
        self.query_one("#coeff-help", Label).update(
            f"Tulis {n_eq} baris; tiap baris {n_vars} koefisien + 1 konstanta. "
            "Pemisah spasi, '|', atau '='."
        )

    # ---------- Aksi ----------
    def action_solve(self) -> None:
        try:
            aug, n_vars = self._read_input()
        except ValueError as e:
            self._show_error(str(e))
            return

        result = solve(aug, n_vars)
        self.last_aug, self.last_n_vars, self.last_result = aug, n_vars, result

        self.query_one("#summary", Static).update(build_summary(aug, n_vars, result))

        langkah = self.query_one("#steps", RichLog)
        langkah.clear()
        for panel in build_steps(result, n_vars):
            langkah.write(panel)

        verifikasi = self.query_one("#verify", RichLog)
        verifikasi.clear()
        for panel in build_verification(aug, n_vars, result):
            verifikasi.write(panel)

        laporan_log = self.query_one("#report", RichLog)
        laporan_log.clear()
        laporan_log.write(Text(laporan(aug, n_vars)))

        self.query_one("#output-tabs", TabbedContent).active = "tab-summary"

        label = KIND_INFO[result.kind][0]
        self.notify(f"Jenis solusi: {label}", title="Selesai", timeout=3)

    def action_clear(self) -> None:
        self.query_one("#equation-input", TextArea).text = ""
        self.query_one("#coeff-input", TextArea).text = ""
        self.query_one("#steps", RichLog).clear()
        self.query_one("#verify", RichLog).clear()
        self.query_one("#report", RichLog).clear()
        self.last_result = None
        self._show_welcome()
        self.query_one("#equation-input", TextArea).focus()
        self.notify("Input dan hasil dibersihkan.", timeout=2)

    # ---------- Event handler ----------
    @on(Button.Pressed, "#solve")
    def _tombol_selesaikan(self, event: Button.Pressed) -> None:
        self.action_solve()

    @on(Button.Pressed, "#clear")
    def _tombol_bersihkan(self, event: Button.Pressed) -> None:
        self.action_clear()

    @on(Select.Changed, "#examples")
    def _pilih_contoh(self, event: Select.Changed) -> None:
        if event.value is Select.BLANK:
            return
        indeks = int(event.value)
        teks = CONTOH[indeks][1].replace(";", "\n")
        self.query_one("#equation-input", TextArea).text = teks
        self.query_one("#input-tabs", TabbedContent).active = "tab-equation"
        self.action_solve()

    @on(Select.Changed, "#n-vars")
    def _ubah_jumlah_variabel(self, event: Select.Changed) -> None:
        self._update_coeff_placeholder()

    @on(Select.Changed, "#n-eq")
    def _ubah_jumlah_persamaan(self, event: Select.Changed) -> None:
        self._update_coeff_placeholder()


def main() -> None:
    MatdasApp().run()


if __name__ == "__main__":
    main()
