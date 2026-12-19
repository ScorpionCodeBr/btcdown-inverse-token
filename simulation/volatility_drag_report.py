#!/usr/bin/env python3
"""Relatório educativo de decaimento de volatilidade (volatility drag) do BTCDOWN.

Compara o retorno exato de um token inverso ``-1x`` com rebalanceamento diário
contra o benchmark ingênuo ``-1 * retorno_acumulado_do_ativo`` em regimes clássicos:
- mercado lateral volátil (chop);
- tendência de baixa consistente;
- tendência de alta consistente;
- choque em V (queda e recuperação total ao preço inicial).

Aritmética exata via ``Fraction`` — zero floats nas composições diárias.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from fractions import Fraction
from typing import Any

DEFAULT_REGIMES: dict[str, tuple[str, ...]] = {
    "lateral_volatil": ("0.10", "-0.0909090909", "0.10", "-0.0909090909"),
    "tendencia_baixa": ("-0.05", "-0.05", "-0.05", "-0.05"),
    "tendencia_alta": ("0.05", "0.05", "0.05", "0.05"),
    "choque_em_v": ("-0.20", "0.25"),
}


def _canonical_sha256(payload: dict[str, Any]) -> str:
    raw = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def simulate_inverse_path(
    daily_returns: tuple[str | Fraction | int, ...],
    *,
    leverage: int = -1,
) -> dict[str, Any]:
    """Compara o caminho composto diário com ``leverage * retorno_acumulado``."""
    if not daily_returns:
        raise ValueError("daily_returns não pode ser vazio")
    if isinstance(leverage, bool) or not isinstance(leverage, int) or leverage == 0:
        raise ValueError("leverage deve ser um inteiro diferente de zero")

    underlying_nav = Fraction(1)
    token_nav = Fraction(1)
    wiped_out = False

    for raw in daily_returns:
        if isinstance(raw, bool) or isinstance(raw, float):
            raise ValueError(f"retorno diário deve ser str/int/Fraction, não {raw!r}")
        r = Fraction(raw)
        underlying_nav *= Fraction(1) + r
        step = Fraction(1) + leverage * r
        if step <= 0:
            token_nav = Fraction(0)
            wiped_out = True
        elif not wiped_out:
            token_nav *= step

    underlying_ret = underlying_nav - 1
    token_ret = token_nav - 1
    naive_expected = leverage * underlying_ret
    drag = token_ret - naive_expected
    return {
        "days": len(daily_returns),
        "underlying_return_pct": f"{float(underlying_ret) * 100:.4f}%",
        "daily_rebalanced_return_pct": f"{float(token_ret) * 100:.4f}%",
        "naive_target_return_pct": f"{float(naive_expected) * 100:.4f}%",
        "volatility_drag_pct": f"{float(drag) * 100:.4f}%",
        "drag_exact": f"{drag.numerator}/{drag.denominator}",
        "wiped_out": wiped_out,
    }


def build_volatility_drag_report(
    regimes: dict[str, tuple[str | Fraction | int, ...]] | None = None,
) -> dict[str, Any]:
    """Gera relatório comparativo de *volatility drag* para um conjunto de regimes."""
    source = DEFAULT_REGIMES if regimes is None else regimes
    rows = [
        {"regime": name, **simulate_inverse_path(path, leverage=-1)}
        for name, path in source.items()
    ]
    core: dict[str, Any] = {
        "schema_version": 1,
        "leverage": -1,
        "regimes": rows,
    }
    return {**core, "sha256": _canonical_sha256(core)}


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Relatório de Decaimento de Volatilidade — BTCDOWN (-1x diário)",
        "",
        f"- **SHA-256 canônico:** `{report['sha256']}`",
        "",
        "| Regime | Dias | Retorno BTC | Retorno -1x Diário | Alvo Ingênuo (-1x acum.) | Volatility Drag |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    lines.extend(
        f"| `{r['regime']}` | {r['days']} | {r['underlying_return_pct']} | "
        f"{r['daily_rebalanced_return_pct']} | {r['naive_target_return_pct']} | "
        f"{r['volatility_drag_pct']} |"
        for r in report["regimes"]
    )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera relatório comparativo de volatility drag para BTCDOWN (-1x diário)."
    )
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args(argv)
    report = build_volatility_drag_report()
    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
