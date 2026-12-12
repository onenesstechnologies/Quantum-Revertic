"""Turning campaign measurements into a report.

The reporter writes:

* one markdown document per technique, under ``experiments/``;
* the raw measurements, as JSON, so that the numbers can be re-read by
  something other than this code;
* the performance charts, as SVG;
* the index, which is the document a reader starts from.

The charts are written as SVG by hand rather than with a plotting
library.  That keeps the report reproducible on a machine with nothing
but the engine's own dependencies installed, and it keeps the charts in
the repository as text that can be diffed.
"""

from __future__ import annotations

import json
import os
import platform
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .board import DiscoveryBoard
from .records import Outcome
from .runner import CampaignResult

__all__ = ["CampaignReporter", "write_campaign"]


# ---------------------------------------------------------------------------
# A very small SVG plotting helper
# ---------------------------------------------------------------------------


def _escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _bar_chart(
    title: str,
    labels: Sequence[str],
    values: Sequence[float],
    unit: str = "",
    width: int = 760,
    height: int = 320,
) -> str:
    """A horizontal bar chart, drawn as SVG."""
    margin_left = 210
    margin_right = 70
    margin_top = 44
    margin_bottom = 28
    plot_width = width - margin_left - margin_right
    row_height = (height - margin_top - margin_bottom) / max(1, len(labels))
    top = max(values) if values else 1.0
    if top <= 0:
        top = 1.0
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="16" y="26" font-family="monospace" font-size="15" '
        f'font-weight="bold" fill="#111111">{_escape(title)}</text>',
    ]
    for index, (label, value) in enumerate(zip(labels, values)):
        bar_height = max(2.0, row_height * 0.62)
        y = margin_top + index * row_height
        length = (value / top) * plot_width
        colour = "#2f6f9f" if value > 0 else "#cccccc"
        parts.append(
            f'<rect x="{margin_left}" y="{y:.1f}" width="{length:.1f}" '
            f'height="{bar_height:.1f}" fill="{colour}"/>'
        )
        parts.append(
            f'<text x="{margin_left - 8}" y="{y + bar_height * 0.78:.1f}" '
            f'font-family="monospace" font-size="11" fill="#222222" '
            f'text-anchor="end">{_escape(label)}</text>'
        )
        parts.append(
            f'<text x="{margin_left + length + 6:.1f}" '
            f'y="{y + bar_height * 0.78:.1f}" font-family="monospace" '
            f'font-size="10" fill="#444444">{value:.4g}{_escape(unit)}</text>'
        )
    parts.append(
        f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" '
        f'y2="{height - margin_bottom}" stroke="#cccccc" stroke-width="1"/>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def _scatter_chart(
    title: str,
    x_labels: Sequence[str],
    x_values: Sequence[float],
    series: Sequence[Tuple[str, Sequence[float]]],
    x_unit: str = "",
    y_unit: str = "",
    width: int = 760,
    height: int = 380,
) -> str:
    """A log-log scatter chart with one series per name, drawn as SVG."""
    margin_left = 78
    margin_right = 150
    margin_top = 46
    margin_bottom = 62
    plot_width = width - margin_left - margin_right
    plot_height = height - margin_top - margin_bottom

    def log10(value: float) -> float:
        import math

        return math.log10(max(value, 1e-30))

    all_x = [log10(v) for v in x_values if v > 0]
    all_y = [
        log10(value)
        for _, values in series
        for value in values
        if value > 0
    ]
    if not all_x or not all_y:
        all_x = [0.0, 1.0]
        all_y = [0.0, 1.0]
    x_min, x_max = min(all_x), max(all_x)
    y_min, y_max = min(all_y), max(all_y)
    if x_max - x_min < 1e-9:
        x_max = x_min + 1.0
    if y_max - y_min < 1e-9:
        y_max = y_min + 1.0

    def sx(value: float) -> float:
        return margin_left + (log10(value) - x_min) / (x_max - x_min) * plot_width

    def sy(value: float) -> float:
        return margin_top + plot_height - (
            (log10(value) - y_min) / (y_max - y_min)
        ) * plot_height

    colours = ["#2f6f9f", "#b5651d", "#4f8a4f", "#8a4f8a"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="16" y="26" font-family="monospace" font-size="15" '
        f'font-weight="bold" fill="#111111">{_escape(title)}</text>',
        f'<rect x="{margin_left}" y="{margin_top}" width="{plot_width}" '
        f'height="{plot_height}" fill="none" stroke="#dddddd"/>',
    ]
    for index, label in enumerate(x_labels):
        value = x_values[index]
        if value <= 0:
            continue
        x = sx(value)
        parts.append(
            f'<text x="{x:.1f}" y="{height - margin_bottom + 18:.1f}" '
            f'font-family="monospace" font-size="10" fill="#333333" '
            f'text-anchor="middle">{_escape(label)}</text>'
        )
    for index, (name, values) in enumerate(series):
        colour = colours[index % len(colours)]
        points = []
        for value in values:
            if value <= 0:
                continue
            points.append(f"{sx(x_values[len(points)]):.1f},{sy(value):.1f}")
        if points:
            parts.append(
                f'<polyline points="{" ".join(points)}" fill="none" '
                f'stroke="{colour}" stroke-width="2"/>'
            )
        for position, value in enumerate(values):
            if value <= 0:
                continue
            parts.append(
                f'<circle cx="{sx(x_values[position]):.1f}" '
                f'cy="{sy(value):.1f}" r="3.5" fill="{colour}"/>'
            )
        parts.append(
            f'<rect x="{width - margin_right + 12}" '
            f'y="{margin_top + index * 20}" width="10" height="10" '
            f'fill="{colour}"/>'
        )
        parts.append(
            f'<text x="{width - margin_right + 28}" '
            f'y="{margin_top + index * 20 + 9}" font-family="monospace" '
            f'font-size="10" fill="#222222">{_escape(name)}</text>'
        )
    parts.append(
        f'<text x="{margin_left + plot_width / 2:.0f}" y="{height - 12}" '
        f'font-family="monospace" font-size="11" fill="#333333" '
        f'text-anchor="middle">{_escape(x_unit)}</text>'
    )
    parts.append(
        f'<text x="16" y="{margin_top + plot_height / 2:.0f}" '
        f'font-family="monospace" font-size="11" fill="#333333" '
        f'text-anchor="middle" transform="rotate(-90 16 '
        f'{margin_top + plot_height / 2:.0f})">{_escape(y_unit)}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)
