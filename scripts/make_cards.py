"""Title and end cards for the video: out/slides/slide0_title.png and slide3_end.png (1920x1080, same dark theme as slides 1-2).

Run: python -m scripts.make_cards   (or python scripts/make_cards.py from the project folder). Reuses the colours and
fonts of src/export_slides.py; contains no results other than the one sentence on the end card.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.graph_objects as go

from src.export_slides import FONT, GREEN, LINE, MUTED, PAGE, SLIDE_DIR, TEXT


def card(name, lines):
    """lines: (text, y, size, colour, bold) from the top. Draws a rule above the first line and saves the PNG."""
    fig = go.Figure()
    for text, y, size, colour, bold in lines:
        fig.add_annotation(xref="paper", yref="paper", x=0.057, y=y, xanchor="left", yanchor="middle", showarrow=False,
                           align="left", text=f"<b>{text}</b>" if bold else text,
                           font={"size": size, "color": colour, "family": FONT})
    fig.add_shape(type="line", xref="paper", yref="paper", x0=0.057, x1=0.943, y0=0.82, y1=0.82, line={"color": GREEN, "width": 4})
    fig.add_shape(type="line", xref="paper", yref="paper", x0=0.057, x1=0.943, y0=0.15, y1=0.15, line={"color": LINE, "width": 2})
    fig.update_layout(width=1920, height=1080, paper_bgcolor=PAGE, plot_bgcolor=PAGE, margin={"l": 0, "r": 0, "t": 0, "b": 0},
                      xaxis={"visible": False}, yaxis={"visible": False})
    SLIDE_DIR.mkdir(parents=True, exist_ok=True)
    fig.write_image(SLIDE_DIR / f"{name}.png", scale=1)


def main():
    card("slide0_title", [
        ("Can a model beat doing nothing?", 0.68, 76, TEXT, True),
        ("Forecasting Henry Hub natural gas", 0.57, 54, TEXT, False),
        ("FIN41660 Financial Econometrics", 0.42, 34, MUTED, False),
        ("[Name 1]   [Name 2]   [Name 3]   [Name 4]", 0.30, 34, TEXT, False),
        ("Group project, December 2026", 0.08, 24, MUTED, False)])
    card("slide3_end", [
        ("Doing nothing wins the mean race;", 0.64, 66, TEXT, True),
        ("nobody significantly wins the volatility race", 0.52, 66, TEXT, True),
        ("A win is claimed only when the Diebold-Mariano p-value is below 0.05.", 0.36, 30, MUTED, False),
        ("FIN41660 Financial Econometrics   [Name 1]   [Name 2]   [Name 3]   [Name 4]", 0.08, 24, MUTED, False)])


if __name__ == "__main__":
    main()
