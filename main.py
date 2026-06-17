"""
main.py — Interactive CLI for the RAG system.

Run:  python main.py
Then type any question about the requests library.
You'll see the retrieved chunks + the LLM's answer.
"""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rag import ask, LLM_BACKEND, OLLAMA_MODEL, GROQ_MODEL

console = Console()


def main() -> None:
    model_name = GROQ_MODEL if LLM_BACKEND == "groq" else OLLAMA_MODEL
    console.print(Panel(
        f"RAG system — requests library docs\n"
        f"LLM backend: [bold]{LLM_BACKEND}[/bold] ({model_name})\n"
        f"Type [bold]quit[/bold] to exit.",
        title="[bold green]RAG Demo[/bold green]",
    ))

    while True:
        console.print()
        question = console.input("[bold cyan]Question:[/bold cyan] ").strip()
        if question.lower() in ("quit", "exit", "q"):
            break
        if not question:
            continue

        console.print("\n[dim]Retrieving...[/dim]")
        result = ask(question)

        # Show retrieved chunks
        console.print("\n[bold yellow]Retrieved chunks:[/bold yellow]")
        for i, chunk in enumerate(result.retrieved_chunks):
            console.print(
                f"  [dim][{i+1}] {chunk.source} chunk {chunk.chunk_index} "
                f"(distance: {chunk.distance:.4f})[/dim]"
            )
            console.print(Panel(
                chunk.text[:400] + ("..." if len(chunk.text) > 400 else ""),
                expand=False,
            ))

        # Show answer
        console.print(Panel(
            result.answer,
            title="[bold green]Answer[/bold green]",
        ))


if __name__ == "__main__":
    main()
