"""
run_ablation.py — Re-ingest with chunk_size=200 and re-run eval.

Saves:
  eval_results_chunk400.json  — copy of the main eval results (chunk_size=400)
  eval_results_chunk200.json  — ablation results (chunk_size=200)

Run after evaluate.py has already produced eval_results.json.
"""

import json
import shutil
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

import ingest as ingest_module
import rag as rag_module
from eval.evaluate import run_eval, print_summary
from rich.console import Console
from rich.panel import Panel

console = Console()

# ---------------------------------------------------------------------------
# Step 1: Copy existing chunk-400 results
# ---------------------------------------------------------------------------

src = Path("eval_results.json")
dst_400 = Path("eval_results_chunk400.json")

if not src.exists():
    console.print("[red]eval_results.json not found — run evaluate.py first.[/red]")
    sys.exit(1)

shutil.copy(src, dst_400)
console.print(f"[green]Copied {src} → {dst_400}[/green]")

# ---------------------------------------------------------------------------
# Step 2: Re-ingest with chunk_size=200
# ---------------------------------------------------------------------------

console.print(Panel(
    "Re-ingesting corpus with CHUNK_SIZE=200 into chroma_db_chunk200/",
    title="[bold yellow]Ablation: chunk_size=200[/bold yellow]",
))

ingest_module.CHUNK_SIZE = 200
ingest_module.CHROMA_DIR = "chroma_db_chunk200"
ingest_module.ingest()

# ---------------------------------------------------------------------------
# Step 3: Point rag.py at the new DB and re-run eval
# ---------------------------------------------------------------------------

rag_module.CHROMA_DIR = "chroma_db_chunk200"
rag_module._collection = None   # force reconnect to new DB
rag_module._model = None        # reload model cleanly

console.print(Panel(
    "Running eval against chunk_size=200 embeddings",
    title="[bold yellow]Ablation Eval[/bold yellow]",
))

results_200 = run_eval(k=5, results_path=Path("eval_results_chunk200.json"))
print_summary(results_200)

# ---------------------------------------------------------------------------
# Step 4: Print comparison
# ---------------------------------------------------------------------------

results_400 = json.loads(dst_400.read_text())
agg_400 = results_400["aggregate"]
agg_200 = results_200["aggregate"]

console.print("\n[bold]Ablation Comparison[/bold]")

from rich.table import Table
table = Table(title="chunk_size=400 vs chunk_size=200")
table.add_column("Metric")
table.add_column("chunk_size=400 (default)")
table.add_column("chunk_size=200 (ablation)")
table.add_column("Delta")

def delta(a, b, pct=False):
    d = b - a
    if pct:
        return f"{d:+.2%}"
    return f"{d:+.3f}"

table.add_row("Hit Rate@3",      f"{agg_400['hit_rate_at_3']:.2%}", f"{agg_200['hit_rate_at_3']:.2%}", delta(agg_400['hit_rate_at_3'], agg_200['hit_rate_at_3'], pct=True))
table.add_row("Hit Rate@5",      f"{agg_400['hit_rate_at_5']:.2%}", f"{agg_200['hit_rate_at_5']:.2%}", delta(agg_400['hit_rate_at_5'], agg_200['hit_rate_at_5'], pct=True))
table.add_row("MRR",             f"{agg_400['mrr']:.3f}",           f"{agg_200['mrr']:.3f}",           delta(agg_400['mrr'], agg_200['mrr']))
table.add_row("Avg Judge Score", f"{agg_400['avg_judge_score']:.2f}",f"{agg_200['avg_judge_score']:.2f}",delta(agg_400['avg_judge_score'], agg_200['avg_judge_score']))

console.print(table)
