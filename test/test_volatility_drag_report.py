"""Testes unitários para simulation/volatility_drag_report.py."""
from __future__ import annotations

import io
import json
from contextlib import redirect_stdout

import pytest

from simulation.volatility_drag_report import (
    build_volatility_drag_report,
    main,
    render_markdown,
    simulate_inverse_path,
)


def test_choque_em_v_mostra_drag_negativo_exato():
    # BTC cai 20% (1 -> 0.8) e sobe 25% (0.8 -> 1.0): retorno BTC = 0%.
    # Token -1x sobe 20% (1 -> 1.2) e cai 25% (1.2 -> 0.9): retorno = -10%!
    res = simulate_inverse_path(("-1/5", "1/4"), leverage=-1)
    assert res["underlying_return_pct"] == "0.0000%"
    assert res["daily_rebalanced_return_pct"] == "-10.0000%"
    assert res["naive_target_return_pct"] == "0.0000%"
    assert res["drag_exact"] == "-1/10"
    assert res["wiped_out"] is False


def test_relatorio_deterministico_e_cli():
    r1 = build_volatility_drag_report()
    r2 = build_volatility_drag_report()
    assert r1["sha256"] == r2["sha256"]
    assert "choque_em_v" in render_markdown(r1)

    buf = io.StringIO()
    with redirect_stdout(buf):
        assert main(["--format", "json"]) == 0
    assert len(json.loads(buf.getvalue())["regimes"]) == 4


def test_rejeita_float_e_lista_vazia():
    with pytest.raises(ValueError):
        simulate_inverse_path(())
    with pytest.raises(ValueError):
        simulate_inverse_path((0.1,))
