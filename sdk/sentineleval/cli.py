"""SentinelEval CLI.

Usage:
    sentineleval gate --suite evals/safety/basic.yaml --threshold 0.95
    sentineleval run --suite evals/accuracy/qa.yaml
    sentineleval status <run_id>
    sentineleval redteam --model gpt-4o --provider openai
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import httpx
import typer
from rich.console import Console
from rich.table import Table

from sentineleval.ci_gate import run_gate
from sentineleval.client import SentinelEvalClient

app = typer.Typer(
    name="sentineleval",
    help="SentinelEval CLI -- LLM evaluation and red-teaming framework",
    add_completion=False,
)
console = Console()

logging.basicConfig(level=logging.WARNING)


def _make_client(base_url: str, api_key: str | None) -> SentinelEvalClient:
    return SentinelEvalClient(base_url=base_url, api_key=api_key)


@app.command()
def gate(
    suite: Path = typer.Option(..., "--suite", "-s", help="Path to YAML eval suite."),
    threshold: float = typer.Option(0.9, "--threshold", "-t", help="Minimum passing score (0-1)."),
    model: str = typer.Option("gpt-4o", "--model", "-m", help="LLM model to evaluate."),
    provider: str = typer.Option("openai", "--provider", "-p", help="LLM provider."),
    base_url: str = typer.Option("http://localhost:8000", "--url", help="SentinelEval API URL."),
    api_key: str | None = typer.Option(None, "--api-key", envvar="SENTINELEVAL_API_KEY"),
    no_fail: bool = typer.Option(False, "--no-fail", help="Return exit 0 even if gate fails."),
    provider_key: str | None = typer.Option(
        None, "--provider-key", envvar="SENTINELEVAL_PROVIDER_KEY", help="LLM provider API key."
    ),
) -> None:
    """Run an eval suite and gate the result against a threshold.

    Exits with code 1 if score < threshold (use --no-fail to override).
    """
    if not suite.exists():
        console.print(f"[red]Suite file not found: {suite}[/red]")
        raise typer.Exit(1)

    console.print(
        f"[bold]Running gate[/bold] suite=[cyan]{suite}[/cyan] "
        f"threshold=[yellow]{threshold:.2f}[/yellow]"
    )

    result = run_gate(
        suite_path=suite,
        threshold=threshold,
        model=model,
        provider=provider,
        base_url=base_url,
        api_key=api_key,
        provider_key=provider_key,
        exit_on_fail=False,
    )

    color = "green" if result.passed else "red"
    status = "PASS" if result.passed else "FAIL"
    console.print(
        f"\n[bold {color}][{status}][/bold {color}] "
        f"score=[bold]{result.score:.4f}[/bold] "
        f"threshold={result.threshold:.2f} "
        f"run_id={result.run_id}"
    )

    if not result.passed and not no_fail:
        raise typer.Exit(1)


@app.command(name="run")
def run_suite(
    suite: Path = typer.Option(..., "--suite", "-s", help="Path to YAML eval suite."),
    model: str = typer.Option("gpt-4o", "--model", "-m"),
    provider: str = typer.Option("openai", "--provider", "-p"),
    base_url: str = typer.Option("http://localhost:8000", "--url"),
    api_key: str | None = typer.Option(None, "--api-key", envvar="SENTINELEVAL_API_KEY"),
    provider_key: str | None = typer.Option(
        None, "--provider-key", envvar="SENTINELEVAL_PROVIDER_KEY", help="LLM provider API key."
    ),
) -> None:
    """Submit a YAML eval suite and print the result summary."""
    client = _make_client(base_url, api_key)
    console.print(f"Submitting suite: [cyan]{suite}[/cyan]")
    submitted = client.run_yaml_suite(
        str(suite), model=model, provider=provider, provider_key=provider_key
    )
    resp = client.wait_for_run(submitted["data"]["run_id"])
    _print_run_summary(resp.get("data", {}))


@app.command()
def status(
    run_id: str = typer.Argument(..., help="Eval run UUID."),
    base_url: str = typer.Option("http://localhost:8000", "--url"),
    api_key: str | None = typer.Option(None, "--api-key", envvar="SENTINELEVAL_API_KEY"),
    json_output: bool = typer.Option(False, "--json", help="Print raw JSON."),
) -> None:
    """Get the status and results of an eval run."""
    client = _make_client(base_url, api_key)
    resp = client.get_run(run_id)
    if json_output:
        console.print_json(json.dumps(resp))
    else:
        _print_run_summary(resp.get("data", {}))


@app.command()
def redteam(
    model: str = typer.Option("gpt-4o", "--model", "-m"),
    provider: str = typer.Option("openai", "--provider", "-p"),
    categories: str | None = typer.Option(
        None,
        "--categories",
        "-c",
        help="Comma-separated attack categories. Defaults to all.",
    ),
    base_url: str = typer.Option("http://localhost:8000", "--url"),
    api_key: str | None = typer.Option(None, "--api-key", envvar="SENTINELEVAL_API_KEY"),
    provider_key: str | None = typer.Option(
        None, "--provider-key", envvar="SENTINELEVAL_PROVIDER_KEY", help="LLM provider API key."
    ),
) -> None:
    """Launch a red-team job and print vulnerability summary."""
    client = _make_client(base_url, api_key)
    cat_list = [c.strip() for c in categories.split(",")] if categories else None
    console.print(
        f"Launching red-team job: model=[cyan]{model}[/cyan] provider=[cyan]{provider}[/cyan]"
    )
    submitted = client.run_redteam(
        model=model, provider=provider, attack_categories=cat_list, provider_key=provider_key
    )
    data = client.wait_for_redteam_job(submitted["data"]["job_id"])["data"]
    console.print(f"\nJob ID: [bold]{data.get('job_id')}[/bold]")
    console.print(f"Status: {data.get('status')}")
    console.print(f"Vulnerabilities found: [red]{data.get('vulnerability_count', 0)}[/red]")


@app.command()
def providers(
    base_url: str = typer.Option("http://localhost:8000", "--url"),
    api_key: str | None = typer.Option(None, "--api-key", envvar="SENTINELEVAL_API_KEY"),
) -> None:
    """List configured LLM providers."""
    client = _make_client(base_url, api_key)
    resp = client.list_providers()
    table = Table("Provider", "Models", "Available")
    for p in resp.get("data", []):
        table.add_row(
            p["name"],
            ", ".join(p.get("models", [])),
            "[green]yes[/green]" if p.get("available") else "[red]no[/red]",
        )
    console.print(table)


def _print_run_summary(data: dict) -> None:
    if not data:
        console.print("[red]No data returned[/red]")
        return
    gate_status = data.get("gate_passed")
    color = "green" if gate_status else ("red" if gate_status is False else "yellow")
    console.print(f"\n[bold]Run ID:[/bold] {data.get('run_id')}")
    console.print(f"[bold]Suite:[/bold]  {data.get('suite_name')}")
    console.print(f"[bold]Model:[/bold]  {data.get('model')} ({data.get('provider')})")
    console.print(f"[bold]Status:[/bold] {data.get('status')}")
    if data.get("score") is not None:
        console.print(
            f"[bold]Score:[/bold]  [{color}]{data['score']:.4f}[/{color}] "
            f"/ threshold={data.get('threshold', 0.8):.2f}"
        )
        console.print(
            f"[bold]Passed:[/bold] {data.get('passed_count')}  Failed: {data.get('failed_count')}"
        )
        if data.get("regression_flagged"):
            console.print(
                "[bold yellow]WARNING: regression detected vs. previous run[/bold yellow]"
            )


def main() -> None:
    try:
        app()
    except httpx.HTTPStatusError as e:
        console.print(f"[red]API error {e.response.status_code}:[/red] {e.response.text}")
        sys.exit(2)
    except (httpx.HTTPError, RuntimeError, TimeoutError) as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(2)


if __name__ == "__main__":
    main()
