"""Logika Gauss-Jordan (OBE) dengan pecahan eksak. Murni teks, tanpa dependensi luar."""
from dataclasses import dataclass, field
from fractions import Fraction

VAR_NAMES = ["x", "y", "z"]
PARAM_NAMES = ["t", "s", "r"]


# ---------- Parsing & format teks ----------
def parse_fraction(text: str) -> Fraction:
    """Ubah teks seperti '3', '-2/5', '0.25' atau '0,5' menjadi Fraction."""
    text = text.strip().replace(",", ".")
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"'{text}' bukan angka atau pecahan yang valid.")


def txt_frac(f: Fraction) -> str:
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def format_matrix(m, n_vars: int, indent: str = "  ") -> str:
    """Matriks augmented sebagai teks, kolom rata kanan, garis tegak sebelum konstanta."""
    cells = [[txt_frac(v) for v in row] for row in m]
    widths = [max(len(row[j]) for row in cells) for j in range(n_vars + 1)]
    lines = []
    for row in cells:
        left = "  ".join(row[j].rjust(widths[j]) for j in range(n_vars))
        right = row[n_vars].rjust(widths[n_vars])
        lines.append(f"{indent}[ {left} | {right} ]")
    return "\n".join(lines)


def txt_linear(terms, const=None) -> str:
    """Susun ekspresi linear, mis. '2 - t' atau '(1/2)x + y'.
    terms: daftar (koefisien, nama). const: suku konstanta di depan (opsional)."""
    pieces = []
    if const is not None and (const != 0 or not any(c != 0 for c, _ in terms)):
        pieces.append((const < 0, txt_frac(abs(const))))
    for c, name in terms:
        if c == 0:
            continue
        mag = abs(c)
        if mag == 1:
            body = name
        elif mag.denominator == 1:
            body = f"{mag.numerator}{name}"
        else:
            body = f"({txt_frac(mag)}){name}"
        pieces.append((c < 0, body))
    if not pieces:
        return "0"
    out = ("-" if pieces[0][0] else "") + pieces[0][1]
    for neg, body in pieces[1:]:
        out += (" - " if neg else " + ") + body
    return out


def txt_equation(row, n_vars: int) -> str:
    lhs = txt_linear([(row[j], VAR_NAMES[j]) for j in range(n_vars)])
    return f"{lhs} = {txt_frac(row[n_vars])}"


# ---------- Hasil ----------
@dataclass
class Step:
    description: str
    matrix: list


@dataclass
class Result:
    n_vars: int
    kind: str  # "unik" | "banyak" | "tidak_ada"
    steps: list
    final_matrix: list
    pivots: list  # indeks kolom pivot per baris
    particular: list = field(default_factory=list)  # solusi dengan semua parameter = 0
    directions: list = field(default_factory=list)  # vektor arah per parameter
    free_cols: list = field(default_factory=list)
    solution_lines: list = field(default_factory=list)  # mis. ["x = 2 - t", "y = t"]
    reason: str = ""


def _copy(m):
    return [row[:] for row in m]


def _combine_desc(target, source, factor):
    k = abs(factor)
    kali = "" if k == 1 else f"{txt_frac(k)} kali "
    verb = "dikurangi" if factor > 0 else "ditambah"
    return f"Baris {target + 1} {verb} {kali}baris {source + 1}"


def solve(aug, n_vars: int) -> Result:
    """aug: matriks augmented (list of list Fraction), kolom terakhir = konstanta."""
    m = _copy(aug)
    n_rows = len(m)
    steps = [Step("Matriks augmented awal", _copy(m))]
    pivots = []
    r = 0

    for c in range(n_vars):
        if r >= n_rows:
            break
        p = next((i for i in range(r, n_rows) if m[i][c] != 0), None)
        if p is None:
            continue  # kolom tanpa pivot -> variabel bebas
        if p != r:
            alasan = f"pivot kolom {c + 1} bernilai 0" if m[r][c] == 0 else "memilih pivot"
            m[r], m[p] = m[p], m[r]
            steps.append(Step(f"Tukar baris {r + 1} dengan baris {p + 1} ({alasan})", _copy(m)))
        piv = m[r][c]
        if piv != 1:
            m[r] = [v / piv for v in m[r]]
            steps.append(Step(f"Baris {r + 1} dibagi {txt_frac(piv)} agar pivot menjadi 1", _copy(m)))
        for i in range(n_rows):
            if i != r and m[i][c] != 0:
                f = m[i][c]
                m[i] = [a - f * b for a, b in zip(m[i], m[r])]
                steps.append(Step(_combine_desc(i, r, f), _copy(m)))
        pivots.append(c)
        r += 1

    res = Result(n_vars=n_vars, kind="", steps=steps, final_matrix=_copy(m), pivots=pivots)

    for i in range(n_rows):
        if all(m[i][j] == 0 for j in range(n_vars)) and m[i][n_vars] != 0:
            res.kind = "tidak_ada"
            res.reason = (
                f"Baris {i + 1} menjadi 0 = {txt_frac(m[i][n_vars])}: ruas kiri nol, "
                f"ruas kanan tidak nol. Pernyataan ini tidak mungkin benar, "
                f"sehingga sistem tidak memiliki solusi."
            )
            return res

    free = [c for c in range(n_vars) if c not in pivots]
    if not free:
        res.kind = "unik"
        sol = [Fraction(0)] * n_vars
        for row_i, c in enumerate(pivots):
            sol[c] = m[row_i][n_vars]
        res.particular = sol
        res.solution_lines = [f"{VAR_NAMES[j]} = {txt_frac(sol[j])}" for j in range(n_vars)]
        return res

    res.kind = "banyak"
    res.free_cols = free
    params = {c: PARAM_NAMES[k] for k, c in enumerate(free)}
    particular = [Fraction(0)] * n_vars
    directions = [[Fraction(0)] * n_vars for _ in free]
    pivot_lines = {}
    for row_i, c in enumerate(pivots):
        const = m[row_i][n_vars]
        particular[c] = const
        terms = []
        for k, fc in enumerate(free):
            coef = -m[row_i][fc]
            directions[k][c] = coef
            terms.append((coef, params[fc]))
        pivot_lines[c] = f"{VAR_NAMES[c]} = {txt_linear(terms, const)}"
    for k, fc in enumerate(free):
        directions[k][fc] = Fraction(1)
    res.solution_lines = [
        pivot_lines[j] if j in pivot_lines else f"{VAR_NAMES[j]} = {params[j]}"
        for j in range(n_vars)
    ]
    res.particular = particular
    res.directions = directions
    return res


def verify(aug, n_vars, values):
    """Substitusikan values ke tiap persamaan asli.
    Kembalikan daftar (teks substitusi, benar?, ruas kanan asli)."""
    out = []
    for row in aug:
        total = sum(row[j] * values[j] for j in range(n_vars))
        pieces = []
        for j in range(n_vars):
            if row[j] == 0:
                continue
            pieces.append((row[j] < 0, f"{txt_frac(abs(row[j]))}*({txt_frac(values[j])})"))
        if pieces:
            s = ("-" if pieces[0][0] else "") + pieces[0][1]
            for neg, body in pieces[1:]:
                s += (" - " if neg else " + ") + body
        else:
            s = "0"
        out.append((f"{s} = {txt_frac(total)}", total == row[n_vars], row[n_vars]))
    return out
