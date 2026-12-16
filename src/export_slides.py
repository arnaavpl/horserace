"""Report pack, part 3: two 1920x1080 video slides in the app's dark theme, out/slides/. Numbers from src.evaluation only."""
import plotly.graph_objects as go

from src.config import P_DEFAULT
from src.data import ROOT
from src.engine import load_cache, slice_eval
from src.evaluation import scoreboard
from src.ui import LOSSES, NAMES, verdict_word

SLIDE_DIR = ROOT / "out" / "slides"
PAGE, PANEL, LINE, TEXT, MUTED = "#0B0F14", "#121821", "#1F2937", "#E6EAF0", "#8B95A5"
GREEN, RED = "#22C55E", "#EF4444"
FONT = "Arial, Helvetica, sans-serif"


def _slide(name, title, subtitle, header, rows, footer, note=""):
    """One slide: title, subtitle, a dark table and a source line. rows: lists of text cells; verdict is the last column. note: one plain sentence under the table."""
    cols = list(zip(*rows, strict=True))
    verdict = [GREEN if v.startswith("significantly better") else RED if v.startswith("significantly worse") else TEXT
               for v in cols[-1]]
    fig = go.Figure(go.Table(
        domain={"x": [0.057, 0.943], "y": [0.2, 0.7]},
        columnwidth=[3.4, 1.6, 1.8, 1.1, 1.5, 2.3],
        header={"values": [f"<b>{h}</b>" for h in header], "fill_color": LINE, "line_color": LINE, "height": 64, "align": "left",
                "font": {"color": MUTED, "size": 26, "family": FONT}},
        cells={"values": cols, "fill_color": PANEL, "line_color": LINE, "height": 76, "align": "left",
               "font": {"color": [[TEXT] * len(rows)] * (len(header) - 1) + [verdict], "size": 30, "family": FONT}}))
    for text, y, size, colour, bold in ((title, 0.9, 64, TEXT, True), (subtitle, 0.8, 28, MUTED, False), (footer, 0.07, 22, MUTED, False), (note, 0.2, 30, TEXT, False)):
        fig.add_annotation(xref="paper", yref="paper", x=0.057, y=y, xanchor="left", yanchor="middle", showarrow=False, align="left",
                           text=f"<b>{text}</b>" if bold else text, font={"size": size, "color": colour, "family": FONT})
    fig.update_layout(width=1920, height=1080, paper_bgcolor=PAGE, plot_bgcolor=PAGE, margin={"l": 0, "r": 0, "t": 0, "b": 0})
    SLIDE_DIR.mkdir(parents=True, exist_ok=True)
    fig.write_image(SLIDE_DIR / f"{name}.png", scale=1)


def build_slides():
    """Slide 1 (return race) and slide 2 (variance race) at P = 680, h = 1."""
    part = slice_eval(load_cache(), P_DEFAULT)[1]
    board = scoreboard(part, 1, "roll21")
    mean = board["mean"][board["mean"]["benchmark"] == "zero"]
    rows = [[f"{NAMES[r.model]}, {LOSSES[r.loss].split(' (')[0]}", f"{r.model_loss:.4f}", f"{r.benchmark_loss:.4f}", f"{r.ratio:.4f}",
             f"{r.p_value:.4f}", verdict_word(r._asdict())] for r in mean.itertuples()]
    _slide("slide1_race1", "Race 1: doing nothing wins",
           f"Return forecasts against a forecast of no change. {len(part)} days, 1 day ahead. A ratio above 1 means the model is worse.",
           ["Model, loss", "Model loss (%)", "Zero forecast (%)", "Ratio", "DM p-value", "Verdict"], rows,
           "Source: src/evaluation.py on the saved forecasts. Verdicts claim a difference only if p < 0.05.",
           "DM test: the MAE gaps are too consistent to be luck (p < 0.05) and they go against the models;<br>"
           "the RMSE gaps are not significant because a few storm days dominate squared errors.")
    variance = board["variance"]
    rows = [[f"vs {NAMES[r.benchmark]}, {LOSSES[r.loss].split(' (')[0]}", f"{r.model_loss:.4f}", f"{r.benchmark_loss:.4f}", f"{r.ratio:.4f}",
             f"{r.p_value:.4f}", verdict_word(r._asdict())] for r in variance.sort_values("loss", kind="stable").itertuples()]
    _slide("slide2_race2", "Race 2: GARCH edges ahead at 1 day, not significantly",
           f"GARCH(1,1)-t variance forecasts, {len(part)} days, 1 day ahead. QLIKE is the main measure; below 1 means GARCH has the smaller loss.",
           ["GARCH, measure", "GARCH loss", "Benchmark loss", "Ratio", "DM p-value", "Verdict"], rows,
           "Source: src/evaluation.py on the saved forecasts. QLIKE has no unit; variance-RMSE is in %².",
           "DM test: GARCH's lower QLIKE is within what luck could produce (p = 0.23 and 0.67), so neither side wins.")
