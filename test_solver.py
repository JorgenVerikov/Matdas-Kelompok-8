from fractions import Fraction as F

from cli import parse_persamaan, laporan
from solver import parse_fraction, solve, verify


def aug(rows):
    return [[F(v) for v in r] for r in rows]


def test_contoh_1():
    r = solve(aug([[1, 2, 5], [3, -1, 1]]), 2)
    assert r.kind == "unik" and r.particular == [1, 2]


def test_banyak():
    r = solve(aug([[1, 1, 2], [2, 2, 4]]), 2)
    assert r.kind == "banyak"
    assert r.solution_lines == ["x = 2 - t", "y = t"]


def test_tidak_ada():
    assert solve(aug([[1, 1, 1], [1, 1, 2]]), 2).kind == "tidak_ada"


def test_uji_1():
    a = aug([[2, 1, 1], [1, -3, 2]])
    r = solve(a, 2)
    assert r.particular == [F(5, 7), F(-3, 7)]
    assert all(ok for _, ok, _ in verify(a, 2, r.particular))


def test_uji_2():
    r = solve(aug([[1, 1, 1, 6], [2, -1, 1, 3], [1, 2, -1, 2]]), 3)
    assert r.particular == [1, 2, 3]


def test_pivot_nol_tukar():
    r = solve(aug([[0, 1, 2], [1, 1, 3]]), 2)
    assert r.kind == "unik" and r.particular == [1, 2]
    assert any("Tukar" in s.description for s in r.steps)


def test_tiga_var_bebas():
    a = aug([[1, 1, 1, 3], [2, 2, 2, 6], [1, 0, 0, 1]])
    r = solve(a, 3)
    assert r.kind == "banyak"
    for d in r.directions:
        assert all(sum(row[j] * d[j] for j in range(3)) == 0 for row in a)
    assert all(ok for _, ok, _ in verify(a, 3, r.particular))


def test_parse_fraction():
    assert parse_fraction("-3/7") == F(-3, 7)
    assert parse_fraction("0,5") == F(1, 2)


def test_parser_persamaan():
    a, n = parse_persamaan("x + 2y = 5; 3x - y = 1")
    assert n == 2 and a == aug([[1, 2, 5], [3, -1, 1]])
    a, n = parse_persamaan("x + y + z = 6; 2x - y + z = 3; x + 2y - z = 2")
    assert n == 3 and a[1] == aug([[2, -1, 1, 3]])[0]
    a, n = parse_persamaan("x/2 + y = 3 + 1; 2 = x")  # variabel/konstanta di dua sisi
    assert a[0] == [F(1, 2), F(1), F(4)] and a[1] == [F(-1), F(0), F(-2)]


def test_laporan_uji_1():
    a, n = parse_persamaan("2x + y = 1; x - 3y = 2")
    teks = laporan(a, n)
    assert "x = 5/7" in teks and "y = -3/7" in teks and "TUNGGAL" in teks
    assert "[SALAH]" not in teks
