from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def main() -> None:
    # Values copied from Table 6 (Variety axis: Soy / Iron / Frt.)
    models = ["deepseek", "gemini", "glm", "qwen"]
    soy = np.array([71.4, 68.9, 74.6, 73.7])
    iron = np.array([63.1, 68.8, 64.4, 67.5])
    frt = np.array([28.9, 48.2, 45.2, 31.6])

    x = np.arange(len(models))
    width = 0.24

    fig, ax = plt.subplots(figsize=(7.2, 3.6))

    b1 = ax.bar(x - width, soy, width, label="Soybeans", color="#4C78A8")
    b2 = ax.bar(x, iron, width, label="Iron Ore", color="#F58518")
    b3 = ax.bar(x + width, frt, width, label="Freight Agreements", color="#54A24B")

    ax.set_ylabel("Accuracy (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(models)
    ax.set_ylim(0, 100)
    ax.grid(axis="y", linestyle="--", linewidth=0.6, alpha=0.5)
    ax.legend(ncols=3, loc="upper center", bbox_to_anchor=(0.5, 1.22), frameon=False)

    def add_labels(bars):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    add_labels(b1)
    add_labels(b2)
    add_labels(b3)

    fig.tight_layout()

    out_dir = Path(__file__).resolve().parents[1] / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "variety_breakdown.pdf").unlink(missing_ok=True)
    (out_dir / "variety_breakdown.png").unlink(missing_ok=True)
    fig.savefig(out_dir / "variety_breakdown.pdf", bbox_inches="tight")
    fig.savefig(out_dir / "variety_breakdown.png", dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    main()



