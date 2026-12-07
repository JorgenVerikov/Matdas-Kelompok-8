# Matdas Kelompok 8 — Solver SPL Gauss-Jordan

Program penyelesaian sistem persamaan linear (SPL) 2–3 variabel dengan metode
**Gauss-Jordan (OBE)**. Perhitungan memakai pecahan eksak (`Fraction`), sehingga
hasil seperti `5/7` tidak berubah menjadi desimal yang dibulatkan.

Tersedia dua antarmuka:

- **TUI** (`tui.py`) — antarmuka terminal interaktif berbasis Textual + Rich.
- **CLI** (`cli.py`) — menu teks sederhana untuk terminal biasa.

## Fitur

- Menerima persamaan berbentuk teks, mis. `x + 2y = 5; 3x - y = 1`.
- Menerima input koefisien per baris, mis. `1 2 | 5`.
- Menampilkan langkah OBE satu per satu beserta matriksnya.
- Menjelaskan jenis solusi: **tunggal**, **banyak** (dengan parameter bebas),
  atau **tidak ada**.
- Memverifikasi solusi dengan substitusi ke persamaan asli.
- Menyediakan contoh dan kasus uji siap pakai.

## Instalasi

Dibutuhkan Python 3.10 atau lebih baru. Disarankan memakai virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Menjalankan TUI

```bash
source .venv/bin/activate
python tui.py
```

Di dalam TUI:

| Tombol | Fungsi |
| --- | --- |
| `F5` | Hitung / selesaikan sistem |
| `F2` | Bersihkan input dan hasil |
| `Ctrl+Q` | Keluar |

Pilih tab **Persamaan** untuk menulis persamaan, atau tab **Koefisien** untuk
mengisi matriks per baris. Contoh siap pakai tersedia pada daftar
**Muat contoh / kasus uji**.

Hasil dibagi menjadi empat tab: **Solusi**, **Langkah OBE**, **Verifikasi**, dan
**Laporan**.

## Menjalankan CLI

```bash
python cli.py
python cli.py "x + 2y = 5; 3x - y = 1"
```

Tanpa argumen, `cli.py` menampilkan menu interaktif.

## Format input

### Mode persamaan

Satu persamaan per baris, atau pisahkan dengan `;`.

```text
x + 2y = 5
3x - y = 1
```

Variabel yang didukung: `x`, `y`, `z`. Pecahan seperti `3/4` dan desimal seperti
`0,5` diperbolehkan.

### Mode koefisien

Satu baris per persamaan: koefisien `x y z`, lalu konstanta. Pemisah boleh spasi,
`|`, atau `=`.

```text
1 2 | 5
3 -1 | 1
```

## Pengujian

```bash
source .venv/bin/activate
pytest
```

## Struktur file

| File | Keterangan |
| --- | --- |
| `solver.py` | Logika Gauss-Jordan, parsing pecahan, format matriks, verifikasi. |
| `cli.py` | Parser persamaan teks, laporan, dan menu CLI. |
| `tui.py` | Aplikasi TUI interaktif (Textual + Rich). |
| `test_solver.py` | Pengujian solver dan parser. |
| `test_tui.py` | Uji asap TUI secara headless. |
| `requirements.txt` | Dependensi Python. |
