
import customtkinter as ctk
import matplotlib
matplotlib.use("Agg")  # switched to TkAgg by FigureCanvasTkAgg import below
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from theme import COLORS, CHART_COLORS


def _style_axes(ax, fig):
    fig.patch.set_facecolor(COLORS["surface_light"])
    ax.set_facecolor(COLORS["surface_light"])
    for spine in ax.spines.values():
        spine.set_visible(False)


class ChartFrame(ctk.CTkFrame):
    """Base wrapper: holds a matplotlib Figure inside a themed CTkFrame."""

    def __init__(self, master, figsize=(3.4, 3.0), dpi=100, **kwargs):
        kwargs.setdefault("fg_color", COLORS["surface_light"])
        kwargs.setdefault("corner_radius", 10)
        super().__init__(master, **kwargs)
        self.fig = Figure(figsize=figsize, dpi=dpi)
        self.fig.patch.set_facecolor(COLORS["surface_light"])
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().configure(bg=COLORS["surface_light"], highlightthickness=0)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)

    def draw(self):
        self.canvas.draw()


class VerdictDonut(ChartFrame):
    """Donut chart showing % chance Fake vs Real for a single prediction."""

    def __init__(self, master, real_pct: float, fake_pct: float, title="Verdict Confidence", **kwargs):
        super().__init__(master, figsize=(3.2, 3.0), **kwargs)
        self.set_values(real_pct, fake_pct, title)

    def set_values(self, real_pct, fake_pct, title="Verdict Confidence"):
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        _style_axes(ax, self.fig)

        values = [max(fake_pct, 0.001), max(real_pct, 0.001)]
        colors = [CHART_COLORS["fake"], CHART_COLORS["real"]]
        wedges, _ = ax.pie(
            values, colors=colors, startangle=90, counterclock=False,
            wedgeprops=dict(width=0.38, edgecolor=COLORS["surface_light"], linewidth=2),
        )
        dominant = "FAKE" if fake_pct >= real_pct else "REAL"
        dominant_color = CHART_COLORS["fake"] if fake_pct >= real_pct else CHART_COLORS["real"]
        ax.text(0, 0.12, f"{max(fake_pct, real_pct):.0f}%", ha="center", va="center",
                 fontsize=20, fontweight="bold", color=dominant_color)
        ax.text(0, -0.18, dominant, ha="center", va="center",
                 fontsize=10, color=COLORS["text_muted"], fontweight="bold")
        ax.set_title(title, color=COLORS["text"], fontsize=11, pad=10)

        # legend
        ax.legend(
            wedges, [f"Fake  {fake_pct:.0f}%", f"Real  {real_pct:.0f}%"],
            loc="lower center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False,
            fontsize=8.5, labelcolor=COLORS["text_muted"],
        )
        ax.set_aspect("equal")
        self.fig.tight_layout()
        self.draw()


class DistributionPie(ChartFrame):
    """Pie chart for dashboard-wide Fake vs Real distribution."""

    def __init__(self, master, fake_count: int, real_count: int, **kwargs):
        super().__init__(master, figsize=(3.2, 2.9), **kwargs)
        self.set_values(fake_count, real_count)

    def set_values(self, fake_count, real_count):
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        _style_axes(ax, self.fig)

        total = fake_count + real_count
        if total == 0:
            ax.text(0.5, 0.5, "No data yet", ha="center", va="center",
                     color=COLORS["text_dim"], fontsize=11, transform=ax.transAxes)
            ax.axis("off")
            self.fig.tight_layout()
            self.draw()
            return

        values = [fake_count, real_count]
        labels = [f"Fake ({fake_count})", f"Real ({real_count})"]
        colors = [CHART_COLORS["fake"], CHART_COLORS["real"]]
        wedges, texts, autotexts = ax.pie(
            values, colors=colors, autopct=lambda p: f"{p:.0f}%" if p > 0 else "",
            startangle=90, pctdistance=0.75,
            wedgeprops=dict(edgecolor=COLORS["surface_light"], linewidth=2),
        )
        for t in autotexts:
            t.set_color(COLORS["bg"])
            t.set_fontweight("bold")
            t.set_fontsize(9)
        ax.legend(
            wedges, labels, loc="lower center", bbox_to_anchor=(0.5, -0.16),
            ncol=2, frameon=False, fontsize=8.5, labelcolor=COLORS["text_muted"],
        )
        ax.set_title("Fake vs Real (All Accounts)", color=COLORS["text"], fontsize=11, pad=8)
        ax.set_aspect("equal")
        self.fig.tight_layout()
        self.draw()


class ConfusionMatrixHeatmap(ChartFrame):
    """Confusion matrix rendered as a color-graded heatmap (complements the
    numeric table already shown elsewhere in the dashboard)."""

    def __init__(self, master, matrix, labels, **kwargs):
        super().__init__(master, figsize=(3.4, 3.0), **kwargs)
        self.set_values(matrix, labels)

    def set_values(self, matrix, labels):
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        _style_axes(ax, self.fig)

        import numpy as np
        arr = np.array(matrix)
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
            "amber_teal", [COLORS["surface_light"], CHART_COLORS["real"]]
        )
        im = ax.imshow(arr, cmap=cmap, vmin=0, vmax=arr.max() if arr.max() else 1)

        ax.set_xticks(range(len(labels)))
        ax.set_yticks(range(len(labels)))
        ax.set_xticklabels([f"Pred: {l}" for l in labels], color=COLORS["text_muted"], fontsize=8.5)
        ax.set_yticklabels([f"True: {l}" for l in labels], color=COLORS["text_muted"], fontsize=8.5)
        ax.tick_params(length=0)

        max_val = arr.max() if arr.size else 1
        for i in range(arr.shape[0]):
            for j in range(arr.shape[1]):
                val = arr[i, j]
                text_color = COLORS["bg"] if val > max_val * 0.5 else COLORS["text"]
                ax.text(j, i, str(val), ha="center", va="center",
                         color=text_color, fontsize=13, fontweight="bold")

        ax.set_title("Confusion Matrix", color=COLORS["text"], fontsize=11, pad=10)
        self.fig.tight_layout()
        self.draw()


class RiskGauge(ChartFrame):
    """Semi-circular gauge for a single account's 0-100 risk score, built
    from simple Wedge patches (more reliable across matplotlib versions
    than a polar-bar approach)."""

    def __init__(self, master, **kwargs):
        super().__init__(master, figsize=(3.2, 2.0), **kwargs)
        self.set_value(0, "Low")

    def set_value(self, score, level):
        from matplotlib.patches import Wedge

        self.fig.clear()
        ax = self.fig.add_subplot(111)
        _style_axes(ax, self.fig)

        colors = {"Low": CHART_COLORS["real"], "Medium": CHART_COLORS["flagged"], "High": CHART_COLORS["fake"]}
        color = colors.get(level, COLORS["primary"])

        # background track (0-180 degrees)
        ax.add_patch(Wedge((0, 0), 1.0, 0, 180, width=0.32, facecolor=COLORS["surface"], edgecolor=None))
        # value arc, mapped from score (0-100) onto (180-0) degrees
        angle = 180 * max(0, min(100, score)) / 100
        ax.add_patch(Wedge((0, 0), 1.0, 180 - angle, 180, width=0.32, facecolor=color, edgecolor=None))

        ax.text(0, -0.05, f"{score}%", ha="center", va="center", fontsize=20,
                 fontweight="bold", color=color)
        ax.text(0, -0.32, f"{level} Risk", ha="center", va="center", fontsize=10,
                 color=COLORS["text_muted"])

        ax.set_xlim(-1.15, 1.15)
        ax.set_ylim(-0.5, 1.15)
        ax.set_aspect("equal")
        ax.axis("off")

        self.fig.tight_layout()
        self.draw()