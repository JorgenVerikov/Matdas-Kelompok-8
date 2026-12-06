"""Matriks & SPL Solver (OBE / Gauss-Jordan) - versi terminal.

Pemakaian:
    python cli.py                              -> mode interaktif (menu)
    python cli.py "x + 2y = 5; 3x - y = 1"     -> langsung selesaikan
"""
import re
import sys
from fractions import Fraction

from solver import (
    PARAM_NAMES, VAR_NAMES, format_matrix, parse_fraction, solve,
    txt_equation, txt_frac, txt_linear, verify,
)

GARIS = "=" * 56
GARIS_TIPIS = "-" * 56

CONTOH = [
    ("Solusi tunggal: x + 2y = 5; 3x - y = 1", "x + 2y = 5; 3x - y = 1"),
    ("Solusi banyak: x + y = 2; 2x + 2y = 4", "x + y = 2; 2x + 2y = 4"),
    ("Tidak ada solusi: x + y = 1; x + y = 2", "x + y = 1; x + y = 2"),
    ("Uji 1: 2x + y = 1; x - 3y = 2", "2x + y = 1; x - 3y = 2"),
    ("Uji 2: tiga variabel", "x + y + z = 6; 2x - y + z = 3; x + 2y - z = 2"),
]


# ---------- Parsing persamaan berbentuk teks ----------
def _parse_sisi(sisi: str):
    """Pecah satu sisi persamaan menjadi ({var_index: koef}, konstanta)."""
    s = sisi.replace(" ", "").replace("*", "")
    if not s:
        raise ValueError("Salah satu ruas persamaan kosong.")
    if s[0] not in "+-":
        s = "+" + s
    token = re.findall(r"[+-][^+-]+", s)
    if "".join(token) != s:
        raise ValueError(f"Bentuk '{sisi.strip()}' tidak dikenali.")
    koef, konst = {}, Fraction(0)
    for t in token:
        tanda = -1 if t[0] == "-" else 1
        badan = t[1:]
        m_bagi = re.fullmatch(r"([xyz])/(\d+)", badan)  # bentuk x/2
        if m_bagi:
            idx = VAR_NAMES.index(m_bagi.group(1))
            koef[idx] = koef.get(idx, Fraction(0)) + tanda * Fraction(1, int(m_bagi.group(2)))
        elif badan[-1] in VAR_NAMES:
            idx = VAR_NAMES.index(badan[-1])
            angka = badan[:-1]
            nilai = Fraction(1) if angka == "" else parse_fraction(angka)
            koef[idx] = koef.get(idx, Fraction(0)) + tanda * nilai
        else:
            konst += tanda * parse_fraction(badan)
    return koef, konst


def parse_persamaan(teks: str):
    """'x + 2y = 5; 3x - y = 1' -> (matriks augmented, jumlah variabel)."""
    bagian = [p.strip() for p in teks.split(";") if p.strip()]
    if not bagian:
        raise ValueError("Tidak ada persamaan yang dimasukkan.")
    baris, maks = [], 0
    for p in bagian:
        if p.count("=") != 1:
            raise ValueError(f"Persamaan '{p}' harus memiliki tepat satu tanda '='.")
        kiri, kanan = p.split("=")
        k1, c1 = _parse_sisi(kiri)
        k2, c2 = _parse_sisi(kanan)
        koef = {i: k1.get(i, 0) - k2.get(i, 0) for i in set(k1) | set(k2)}
        maks = max(maks, max(koef) + 1 if koef else 0)
        baris.append((koef, c2 - c1))
    if maks < 2:
        maks = 2
    if maks > 3:
        raise ValueError("Variabel yang didukung hanya x, y, dan z.")
    aug = [[koef.get(j, Fraction(0)) for j in range(maks)] + [konst] for koef, konst in baris]
    return aug, maks


# ---------- Laporan ----------
def laporan(aug, n_vars: int) -> str:
    hasil = solve(aug, n_vars)
    out = []
    tambah = out.append

    tambah(GARIS)
    tambah("SISTEM PERSAMAAN")
    tambah(GARIS)
    for i, row in enumerate(aug, 1):
        tambah(f"  ({i}) {txt_equation(row, n_vars)}")
    tambah("")
    tambah("Matriks augmented:")
    tambah(format_matrix(aug, n_vars))

    tambah("")
    tambah(GARIS)
    tambah("LANGKAH OBE (Gauss-Jordan)")
    tambah(GARIS)
    if len(hasil.steps) == 1:
        tambah("Matriks sudah berbentuk eselon baris tereduksi, tidak ada OBE yang diperlukan.")
    for k, step in enumerate(hasil.steps):
        judul = step.description if k == 0 else f"Langkah {k}: {step.description}"
        tambah("")
        tambah(judul)
        tambah(format_matrix(step.matrix, n_vars))

    baris_nol = [i + 1 for i, row in enumerate(hasil.final_matrix) if all(v == 0 for v in row)]
    if baris_nol and hasil.kind != "tidak_ada":
        tambah("")
        tambah("Catatan: baris " + ", ".join(map(str, baris_nol)) +
               " menjadi 0 = 0. Persamaan itu kelipatan/kombinasi persamaan lain, "
               "jadi tidak menambah batasan.")

    tambah("")
    tambah(GARIS)
    tambah("JENIS DAN HASIL SOLUSI")
    tambah(GARIS)
    if hasil.kind == "unik":
        tambah("Jenis solusi: TUNGGAL (satu solusi)")
        for baris in hasil.solution_lines:
            tambah(f"  {baris}")
    elif hasil.kind == "banyak":
        nama = ", ".join(PARAM_NAMES[: len(hasil.free_cols)])
        tambah("Jenis solusi: BANYAK (tak hingga solusi)")
        tambah(f"Parameter bebas {nama} bernilai sembarang bilangan real.")
        for baris in hasil.solution_lines:
            tambah(f"  {baris}")
        tambah(f"(rank = {len(hasil.pivots)}, variabel = {n_vars}, "
               f"variabel bebas = {n_vars - len(hasil.pivots)})")
    else:
        tambah("Jenis solusi: TIDAK ADA solusi")
        tambah(hasil.reason)

    tambah("")
    tambah(GARIS)
    tambah("VERIFIKASI (substitusi ke persamaan asli)")
    tambah(GARIS)
    if hasil.kind == "tidak_ada":
        tambah("Tidak ada solusi untuk disubstitusikan. Kontradiksi sudah terlihat pada langkah OBE.")
        return "\n".join(out)

    sampel = []
    if hasil.kind == "unik":
        sampel.append(("Solusi", hasil.particular))
    else:
        nama = PARAM_NAMES[: len(hasil.free_cols)]
        sampel.append(("Contoh dengan " + ", ".join(f"{n} = 0" for n in nama), hasil.particular))
        for k, d in enumerate(hasil.directions):
            nilai = [p + dv for p, dv in zip(hasil.particular, d)]
            label = ", ".join(f"{n} = {1 if m == k else 0}" for m, n in enumerate(nama))
            sampel.append((f"Contoh dengan {label}", nilai))

    semua_benar = True
    for judul, nilai in sampel:
        tambah("")
        tambah(f"{judul}: " + ", ".join(f"{VAR_NAMES[j]} = {txt_frac(nilai[j])}" for j in range(n_vars)))
        for i, (teks, benar, rhs) in enumerate(verify(aug, n_vars, nilai), 1):
            semua_benar &= benar
            tanda = "[OK]" if benar else "[SALAH]"
            pembanding = "=" if benar else "!="
            tambah(f"  ({i}) {teks} {pembanding} {txt_frac(rhs)}  {tanda}")
    tambah("")
    if semua_benar:
        if hasil.kind == "banyak":
            tambah("Semua persamaan asli terpenuhi. Karena contoh dengan tiap parameter 0 dan 1 "
                   "sama-sama memenuhi, bentuk umum solusi berlaku untuk semua nilai parameter.")
        else:
            tambah("Solusi memenuhi semua persamaan asli.")
    else:
        tambah("PERINGATAN: ada persamaan yang tidak terpenuhi.")
    return "\n".join(out)


# ---------- Input interaktif ----------
def tanya(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        print()
        raise SystemExit(0)


def tanya_pilihan(prompt: str, pilihan: list) -> int:
    while True:
        s = tanya(prompt)
        if s.isdigit() and int(s) in pilihan:
            return int(s)
        print(f"  Masukkan salah satu dari: {', '.join(map(str, pilihan))}")


def input_koefisien():
    n_vars = tanya_pilihan("Jumlah variabel (2 atau 3): ", [2, 3])
    n_eq = tanya_pilihan("Jumlah persamaan (1-4): ", [1, 2, 3, 4])
    nama = ", ".join(VAR_NAMES[:n_vars])
    print(f"Isi tiap persamaan: koefisien {nama}, lalu konstanta, dipisah spasi.")
    print(f"Contoh: untuk 2x + y = 1 ketik '2 1 1'. Pecahan seperti 3/4 boleh.")
    aug = []
    for i in range(n_eq):
        while True:
            token = tanya(f"  Persamaan {i + 1}: ").split()
            if len(token) != n_vars + 1:
                print(f"  Perlu {n_vars + 1} angka ({n_vars} koefisien + 1 konstanta).")
                continue
            try:
                aug.append([parse_fraction(t) for t in token])
                break
            except ValueError as e:
                print(f"  {e}")
    return aug, n_vars


def input_teks():
    print("Ketik persamaan dipisah titik koma, mis. x + 2y = 5; 3x - y = 1")
    while True:
        try:
            return parse_persamaan(tanya("  > "))
        except ValueError as e:
            print(f"  {e}")


def pilih_contoh():
    for i, (judul, _) in enumerate(CONTOH, 1):
        print(f"  [{i}] {judul}")
    n = tanya_pilihan("Pilih contoh: ", list(range(1, len(CONTOH) + 1)))
    return parse_persamaan(CONTOH[n - 1][1])


def menu():
    print(GARIS)
    print("MATRIKS & SPL SOLVER (OBE / Gauss-Jordan)")
    print(GARIS)
    while True:
        print()
        print("  [1] Isi koefisien satu per satu")
        print("  [2] Ketik persamaan (mis. x + 2y = 5; 3x - y = 1)")
        print("  [3] Muat contoh / kasus uji")
        print("  [0] Keluar")
        pilih = tanya_pilihan("Pilih menu: ", [0, 1, 2, 3])
        if pilih == 0:
            print("Sampai jumpa.")
            return
        aug, n_vars = {1: input_koefisien, 2: input_teks, 3: pilih_contoh}[pilih]()
        print()
        print(laporan(aug, n_vars))


def main(argv):
    if len(argv) > 1:
        try:
            aug, n_vars = parse_persamaan(" ".join(argv[1:]))
        except ValueError as e:
            print(f"Kesalahan input: {e}")
            return 1
        print(laporan(aug, n_vars))
        return 0
    menu()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
