"""Regenerate the fictional example with uv run --group examples python examples/report/chart.py."""

from pathlib import Path

from matplotlib.figure import Figure

figure = Figure(figsize=(7, 3.3), layout="constrained")
axes = figure.subplots()
categories = ["Housing", "Groceries", "Transport", "Utilities", "Leisure", "Other"]
axes.barh(categories, [850, 250, 90, 120, 90, 50], color="#CCDDE8", height=0.76, label="Budget")
axes.barh(categories, [800, 280, 100, 90, 60, 30], color="#146C76", height=0.4, label="Actual")
axes.invert_yaxis()
axes.spines[:].set_visible(False)
axes.tick_params(length=0, colors="#27405B")
axes.set_axisbelow(True)
axes.grid(axis="x", color="#E4EBF1")
axes.legend(frameon=False, loc="lower right")
axes.set_xlabel("Euros")
figure.savefig(Path(__file__).with_name("spending.pdf"))
