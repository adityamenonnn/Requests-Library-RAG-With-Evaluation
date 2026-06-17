"""
evaluate.py — Run the eval set through the RAG pipeline and compute metrics.

Metrics computed:
  Retrieval:
    hit_rate@3  — was the correct source doc in the top 3 retrieved chunks?
    hit_rate@5  — same for top 5
    MRR         — Mean Reciprocal Rank (rewards finding the answer earlier)
                  So, if first then 1/1, if second then 1/2, if third then 1/3, else 0.0
  Generation (answerable questions only):
    judge_score — LLM-as-judge rates the answer 1-5 vs expected answer

  Hallucination (trap questions only):
    declined    — did the system correctly say "not in my knowledge base"?

Outputs:
  eval_results.json       — full per-question results + aggregate metrics
  Console table           — readable summary
"""

import json
import os
import sys
import re
from pathlib import Path

# Allow imports from the project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rag import ask, retrieve, build_prompt, generate, TOP_K

console = Console()

EVAL_SET_PATH = Path(__file__).parent / "eval_set.json"
RESULTS_PATH = Path(__file__).parent.parent / "eval_results.json"

# The phrase the system uses when it can't answer — must match rag.py prompt
DECLINE_PHRASE = "not in my knowledge base"


# ---------------------------------------------------------------------------
# Retrieval metrics
# ---------------------------------------------------------------------------

def compute_hit_rate(retrieved_sources: list[str], expected_sources: list[str], k: int) -> float:
    """
    Hit rate@k: 1.0 if ANY expected source doc appears in the top-k retrieved
    chunks, else 0.0.

    Why "any"? For two-source questions, retrieving either relevant chunk is
    useful. Requiring both would be too strict for k=3.
    """
    top_k_sources = retrieved_sources[:k]
    for expected in expected_sources:
        if expected in top_k_sources:
            return 1.0
    return 0.0


def compute_reciprocal_rank(retrieved_sources: list[str], expected_sources: list[str]) -> float:
    """
    Reciprocal Rank: 1/rank of the first relevant chunk found.

    Examples:
      Correct chunk at rank 1 → RR = 1.0
      Correct chunk at rank 2 → RR = 0.5
      Correct chunk at rank 3 → RR = 0.33
      Not found in top-k     → RR = 0.0

    MRR (Mean Reciprocal Rank) is the average of RR across all questions.
    It's better than hit rate because it rewards finding the answer *earlier*.
    """
    for rank, source in enumerate(retrieved_sources, start=1):
        if source in expected_sources:
            return 1.0 / rank
    return 0.0


# ---------------------------------------------------------------------------
# LLM-as-judge
# ---------------------------------------------------------------------------

JUDGE_PROMPT_TEMPLATE = """You are an expert evaluator assessing the quality of an answer about the Python requests library.

Compare the GENERATED ANSWER to the EXPECTED ANSWER and score the generated answer on a scale of 1 to 5:

5 - Correct and complete: covers all key facts in the expected answer, no errors
4 - Mostly correct: covers the main point but missing minor details
3 - Partially correct: gets some facts right but misses important ones or has minor errors
2 - Mostly incorrect: misses the main point or contains significant errors
1 - Wrong or irrelevant: completely incorrect or unrelated

QUESTION: {question}

EXPECTED ANSWER: {expected_answer}

GENERATED ANSWER: {generated_answer}

Respond with ONLY a single integer (1, 2, 3, 4, or 5). No explanation."""


def llm_judge(question: str, expected_answer: str, generated_answer: str) -> tuple[int, str]:
    """
    Ask the LLM to score generated_answer vs expected_answer.
    Returns (score: int, judge_prompt: str) — the prompt is returned so it
    can be logged and audited.
    """
    prompt = JUDGE_PROMPT_TEMPLATE.format(
        question=question,
        expected_answer=expected_answer,
        generated_answer=generated_answer,
    )
    response = generate(prompt)

    # Parse the integer out of the response — the model sometimes adds
    # punctuation or whitespace despite instructions
    match = re.search(r"[1-5]", response)
    score = int(match.group()) if match else 1

    return score, prompt


# ---------------------------------------------------------------------------
# Hallucination check
# ---------------------------------------------------------------------------

def check_declined(answer: str) -> bool:
    """Return True if the answer contains the decline phrase."""
    return DECLINE_PHRASE.lower() in answer.lower()


# ---------------------------------------------------------------------------
# Main eval loop
# ---------------------------------------------------------------------------

def run_eval(k: int = TOP_K, results_path: Path = RESULTS_PATH) -> dict:
    """
    Run every question in the eval set through the RAG pipeline.
    Compute per-question and aggregate metrics.
    Write results to results_path and return the results dict.
    """
    eval_set = json.loads(EVAL_SET_PATH.read_text())

    per_question_results = []

    console.print(Panel(
        f"Running eval on {len(eval_set)} questions (top-k={k})\n"
        f"Results will be saved to: {results_path}",
        title="[bold green]Evaluation[/bold green]",
    ))

    for item in eval_set:
        qid = item["id"]
        question = item["question"]
        expected_answer = item["expected_answer"]
        expected_sources = item["expected_source_docs"]
        is_answerable = item["is_answerable"]

        console.print(f"\n[bold]Q{qid}:[/bold] {question}")

        # --- Run RAG ---
        result = ask(question, k=k)
        retrieved_sources = [c.source for c in result.retrieved_chunks]
        generated_answer = result.answer

        console.print(f"  [dim]Retrieved: {retrieved_sources[:3]}[/dim]")
        console.print(f"  [dim]Answer: {generated_answer[:120]}...[/dim]" if len(generated_answer) > 120 else f"  [dim]Answer: {generated_answer}[/dim]")

        # --- Retrieval metrics (only for answerable questions) ---
        if is_answerable:
            hit_at_3 = compute_hit_rate(retrieved_sources, expected_sources, k=3)
            hit_at_5 = compute_hit_rate(retrieved_sources, expected_sources, k=5)
            rr = compute_reciprocal_rank(retrieved_sources, expected_sources)
        else:
            # Trap questions have no expected source — retrieval metrics are N/A
            hit_at_3 = None
            hit_at_5 = None
            rr = None

        # --- Generation metric (only for answerable questions) ---
        judge_score = None
        judge_prompt = None
        if is_answerable:
            console.print(f"  [dim]Running LLM judge...[/dim]", end="")
            judge_score, judge_prompt = llm_judge(question, expected_answer, generated_answer)
            console.print(f" score={judge_score}/5")

        # --- Hallucination check (only for trap questions) ---
        correctly_declined = None
        if not is_answerable:
            correctly_declined = check_declined(generated_answer)
            status = "[green]✓ correctly declined[/green]" if correctly_declined else "[red]✗ HALLUCINATED[/red]"
            console.print(f"  Trap question: {status}")

        per_question_results.append({
            "id": qid,
            "question": question,
            "expected_answer": expected_answer,
            "expected_source_docs": expected_sources,
            "is_answerable": is_answerable,
            "generated_answer": generated_answer,
            "retrieved_sources": retrieved_sources,
            "hit_at_3": hit_at_3,
            "hit_at_5": hit_at_5,
            "reciprocal_rank": rr,
            "judge_score": judge_score,
            "judge_prompt": judge_prompt,
            "correctly_declined": correctly_declined,
        })

    # --- Aggregate metrics ---
    answerable = [r for r in per_question_results if r["is_answerable"]]
    trap = [r for r in per_question_results if not r["is_answerable"]]

    agg = {
        "hit_rate_at_3": sum(r["hit_at_3"] for r in answerable) / len(answerable),
        "hit_rate_at_5": sum(r["hit_at_5"] for r in answerable) / len(answerable),
        "mrr": sum(r["reciprocal_rank"] for r in answerable) / len(answerable),
        "avg_judge_score": sum(r["judge_score"] for r in answerable) / len(answerable),
        "hallucination_rate": sum(1 for r in trap if not r["correctly_declined"]) / len(trap),
        "decline_rate": sum(1 for r in trap if r["correctly_declined"]) / len(trap),
        "n_answerable": len(answerable),
        "n_trap": len(trap),
        "k": k,
    }

    output = {
        "config": {"k": k, "results_path": str(results_path)},
        "aggregate": agg,
        "per_question": per_question_results,
    }

    results_path.write_text(json.dumps(output, indent=2))
    console.print(f"\n[green]Results saved to {results_path}[/green]")

    return output


# ---------------------------------------------------------------------------
# Print summary table
# ---------------------------------------------------------------------------

def print_summary(results: dict) -> None:
    agg = results["aggregate"]
    per_q = results["per_question"]

    console.print("\n")

    # Aggregate table
    table = Table(title=f"Aggregate Metrics (k={agg['k']})", show_header=True)
    table.add_column("Metric", style="bold")
    table.add_column("Value")

    table.add_row("Hit Rate@3",       f"{agg['hit_rate_at_3']:.2%}")
    table.add_row("Hit Rate@5",       f"{agg['hit_rate_at_5']:.2%}")
    table.add_row("MRR",              f"{agg['mrr']:.3f}")
    table.add_row("Avg Judge Score",  f"{agg['avg_judge_score']:.2f} / 5")
    table.add_row("Decline Rate",     f"{agg['decline_rate']:.2%}  ({int(agg['decline_rate']*agg['n_trap'])}/{agg['n_trap']} trap Qs)")
    table.add_row("Hallucination Rate", f"{agg['hallucination_rate']:.2%}")
    console.print(table)

    # Per-question table
    q_table = Table(title="Per-Question Results", show_header=True)
    q_table.add_column("ID",      width=4)
    q_table.add_column("Question",width=45)
    q_table.add_column("Hit@3",   width=6)
    q_table.add_column("Hit@5",   width=6)
    q_table.add_column("RR",      width=6)
    q_table.add_column("Judge",   width=6)
    q_table.add_column("Trap OK", width=8)

    for r in per_q:
        q_table.add_row(
            str(r["id"]),
            r["question"][:44],
            ("✓" if r["hit_at_3"] else "✗") if r["hit_at_3"] is not None else "—",
            ("✓" if r["hit_at_5"] else "✗") if r["hit_at_5"] is not None else "—",
            f"{r['reciprocal_rank']:.2f}" if r["reciprocal_rank"] is not None else "—",
            str(r["judge_score"]) if r["judge_score"] is not None else "—",
            ("✓" if r["correctly_declined"] else "✗") if r["correctly_declined"] is not None else "—",
        )
    console.print(q_table)

    # Print the judge prompt once so it's auditable
    console.print(Panel(
        JUDGE_PROMPT_TEMPLATE.split("Respond with")[0].strip(),
        title="[bold yellow]Judge Prompt Template (auditable)[/bold yellow]",
        expand=False,
    ))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    results = run_eval(k=TOP_K, results_path=RESULTS_PATH)
    print_summary(results)
