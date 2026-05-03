"""Chart rendering helper. Generates a matplotlib PNG and hands the path to the UI."""
import os
import tempfile

import matplotlib
matplotlib.use("Agg")  # headless — UI will load the PNG
import matplotlib.pyplot as plt

import ui


def show_chart(chart_type: str, labels: list, values: list, title: str = "") -> str:
    """Render a chart and display it in the Jarvis window.
    chart_type: 'bar', 'pie', 'line', 'horizontal_bar'
    labels: list of category labels
    values: list of numeric values
    """
    if not labels or not values or len(labels) != len(values):
        return "Chart needs matching labels and values lists."

    # Dark theme matching the UI
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=120)
    fig.patch.set_facecolor("#05090f")
    ax.set_facecolor("#0a1220")

    colors = ["#5ee8ff", "#8ac8ff", "#b084ff", "#7effc8", "#ffd166", "#ff7a80", "#c89bff"]

    ct = chart_type.lower()
    if ct == "bar":
        ax.bar(labels, values, color=colors[: len(values)])
    elif ct == "horizontal_bar":
        ax.barh(labels, values, color=colors[: len(values)])
    elif ct == "pie":
        ax.pie(values, labels=labels, colors=colors[: len(values)],
               autopct="%1.0f%%", textprops={"color": "#e8f1ff"})
    elif ct == "line":
        ax.plot(labels, values, color="#5ee8ff", marker="o", linewidth=2)
    else:
        plt.close(fig)
        return f"Unknown chart type: {chart_type}"

    if title:
        ax.set_title(title, color="#e8f1ff", fontsize=12)
    ax.tick_params(colors="#8ac8ff")
    for spine in ax.spines.values():
        spine.set_color("#1c2a40")
    plt.tight_layout()

    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    fig.savefig(tmp.name, facecolor="#05090f")
    plt.close(fig)

    ui.show_chart(tmp.name)
    return f"Chart rendered: {chart_type} with {len(values)} values"
