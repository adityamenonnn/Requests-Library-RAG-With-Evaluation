"""
visualize.py — Generate comparison charts from eval results.

Produces:
  charts/ablation_comparison.png   — bar chart comparing chunk_size=400 vs 200
  charts/per_question_scores.png   — per-question judge scores for both configs
  charts/retrieval_ranks.png       — reciprocal rank per question (chunk_size=400)

Run after evaluate.py and run_ablation.py have both completed.
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")   # non-interactive backend — works without a display
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

RESULTS_400 = Path("eval_results_chunk400.json")
RESULTS_200 = Path("eval_results_chunk200.json")
OUT_DIR = Path("charts")
OUT_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------

def load(path: Path) -> dict:
    return json.loads(path.read_text())

r400 = load(RESULTS_400)
r200 = load(RESULTS_200)

agg400 = r400["aggregate"]
agg200 = r200["aggregate"]

# Answerable questions only for per-question charts
pq400 = [q for q in r400["per_question"] if q["is_answerable"]]
pq200 = [q for q in r200["per_question"] if q["is_answerable"]]

question_labels = [f"Q{q['id']}" for q in pq400]

# ---------------------------------------------------------------------------
# Chart 1: Aggregate metric comparison (bar chart)
# ---------------------------------------------------------------------------

metrics = ["Hit Rate@3", "Hit Rate@5", "MRR", "Avg Judge Score (÷5)"]
vals400 = [
    agg400["hit_rate_at_3"],
    agg400["hit_rate_at_5"],
    agg400["mrr"],
    agg400["avg_judge_score"] / 5,   # normalise to 0-1 for comparison
]
vals200 = [
    agg200["hit_rate_at_3"],
    agg200["hit_rate_at_5"],
    agg200["mrr"],
    agg200["avg_judge_score"] / 5,
]

x = np.arange(len(metrics))
width = 0.35

fig, ax = plt.subplots(figsize=(9, 5))
bars400 = ax.bar(x - width/2, vals400, width, label="chunk_size=400 (default)", color="#4C72B0")
bars200 = ax.bar(x + width/2, vals200, width, label="chunk_size=200 (ablation)", color="#DD8452")

ax.set_ylabel("Score (0–1)")
ax.set_title("Ablation Comparison: chunk_size=400 vs chunk_size=200")
ax.set_xticks(x)
ax.set_xticklabels(metrics)
ax.set_ylim(0, 1.15)
ax.legend()
ax.grid(axis="y", linestyle="--", alpha=0.5)

# Annotate bars with values
for bar in bars400:
    ax.annotate(f"{bar.get_height():.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8)
for bar in bars200:
    ax.annotate(f"{bar.get_height():.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8)

fig.tight_layout()
out = OUT_DIR / "ablation_comparison.png"
fig.savefig(out, dpi=150)
print(f"Saved: {out}")
plt.close()

# ---------------------------------------------------------------------------
# Chart 2: Per-question judge scores
# ---------------------------------------------------------------------------

scores400 = [q["judge_score"] for q in pq400]
scores200 = [q["judge_score"] for q in pq200]

x = np.arange(len(question_labels))

fig, ax = plt.subplots(figsize=(13, 5))
bars400 = ax.bar(x - width/2, scores400, width, label="chunk_size=400", color="#4C72B0")
bars200 = ax.bar(x + width/2, scores200, width, label="chunk_size=200", color="#DD8452")

ax.set_ylabel("Judge Score (1–5)")
ax.set_title("Per-Question Judge Scores: chunk_size=400 vs chunk_size=200")
ax.set_xticks(x)
ax.set_xticklabels(question_labels, rotation=45)
ax.set_ylim(0, 6)
ax.axhline(y=agg400["avg_judge_score"], color="#4C72B0", linestyle="--", alpha=0.6,
           label=f"avg 400 ({agg400['avg_judge_score']:.2f})")
ax.axhline(y=agg200["avg_judge_score"], color="#DD8452", linestyle="--", alpha=0.6,
           label=f"avg 200 ({agg200['avg_judge_score']:.2f})")
ax.legend(fontsize=8)
ax.grid(axis="y", linestyle="--", alpha=0.4)

fig.tight_layout()
out = OUT_DIR / "per_question_scores.png"
fig.savefig(out, dpi=150)
print(f"Saved: {out}")
plt.close()

# ---------------------------------------------------------------------------
# Chart 3: Reciprocal rank per question (chunk_size=400 only)
# ---------------------------------------------------------------------------

rr_vals = [q["reciprocal_rank"] for q in pq400]
colors = ["#c0392b" if rr < 1.0 else "#27ae60" for rr in rr_vals]

fig, ax = plt.subplots(figsize=(13, 4))
ax.bar(question_labels, rr_vals, color=colors)
ax.set_ylabel("Reciprocal Rank (1/rank)")
ax.set_title("Retrieval: Reciprocal Rank per Question (chunk_size=400)\n"
             "Green = correct chunk at rank 1 | Red = correct chunk at rank 2+")
ax.set_ylim(0, 1.2)
ax.axhline(y=agg400["mrr"], color="navy", linestyle="--",
           label=f"MRR = {agg400['mrr']:.3f}")
ax.legend()
ax.grid(axis="y", linestyle="--", alpha=0.4)

green_patch = mpatches.Patch(color="#27ae60", label="rank 1 (RR=1.0)")
red_patch = mpatches.Patch(color="#c0392b", label="rank 2+ (RR<1.0)")
ax.legend(handles=[green_patch, red_patch,
                   mpatches.Patch(color="navy", label=f"MRR={agg400['mrr']:.3f}")])

fig.tight_layout()
out = OUT_DIR / "retrieval_ranks.png"
fig.savefig(out, dpi=150)
print(f"Saved: {out}")
plt.close()

print("\nAll charts saved to charts/")
