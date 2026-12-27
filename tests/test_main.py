import runpy
import sys

import pytest


def test_python_m_ajedrez_llama_a_cli_main(monkeypatch: pytest.MonkeyPatch) -> None:
    llamadas: list[int] = []
    monkeypatch.setattr("ajedrez.ui.cli.main", lambda: llamadas.append(1))
    monkeypatch.delitem(sys.modules, "ajedrez.__main__", raising=False)
    runpy.run_module("ajedrez", run_name="__main__")
    assert llamadas == [1]
