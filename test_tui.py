"""Uji asap untuk antarmuka TUI (dijalankan headless oleh Textual)."""
import asyncio

from textual.widgets import Select, TabbedContent, TextArea

from tui import MatdasApp


def _jalankan(skenario):
    async def runner():
        app = MatdasApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await skenario(app, pilot)

    asyncio.run(runner())


def test_tui_menyelesaikan_persamaan():
    async def skenario(app, pilot):
        app.query_one("#equation-input", TextArea).text = "x + 2y = 5\n3x - y = 1"
        await pilot.click("#solve")
        await pilot.pause()
        assert app.last_result.kind == "unik"
        assert [str(v) for v in app.last_result.particular] == ["1", "2"]

    _jalankan(skenario)


def test_tui_mode_koefisien():
    async def skenario(app, pilot):
        app.query_one("#input-tabs", TabbedContent).active = "tab-coeff"
        app.query_one("#n-vars", Select).value = 2
        app.query_one("#n-eq", Select).value = 2
        app.query_one("#coeff-input", TextArea).text = "2 1 | 1\n1 -3 | 2"
        await pilot.click("#solve")
        await pilot.pause()
        assert app.last_result.kind == "unik"
        assert [str(v) for v in app.last_result.particular] == ["5/7", "-3/7"]

    _jalankan(skenario)


def test_tui_contoh_banyak_dan_tidak_ada():
    async def skenario(app, pilot):
        kinds = []
        for indeks in range(5):
            app.query_one("#examples", Select).value = indeks
            await pilot.pause()
            kinds.append(app.last_result.kind)
        assert kinds == ["unik", "banyak", "tidak_ada", "unik", "unik"]

    _jalankan(skenario)


def test_tui_input_tidak_valid():
    async def skenario(app, pilot):
        app.query_one("#equation-input", TextArea).text = "x + 2y = 5"
        await pilot.click("#solve")
        await pilot.pause()
        assert app.last_result.kind == "banyak"

        app.query_one("#equation-input", TextArea).text = "x + y"
        await pilot.pause(0.1)
        await pilot.click("#solve")
        await pilot.pause()
        assert app.last_result is None

    _jalankan(skenario)
