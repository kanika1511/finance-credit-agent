"""
Finance Credit Follow-Up Email Agent — CLI Entry Point
========================================================
Run the agent from the command line with rich console output.

Usage:
    python main.py                    # Run with defaults (dry-run mode)
    python main.py --data path.csv    # Custom data file
    python main.py --mode smtp        # Live email sending (requires .env config)
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# Fix Windows console encoding for Unicode output
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table

import config
from agents.credit_agent import CreditFollowUpAgent

console = Console(force_terminal=True)


def setup_logging(level: str = "INFO"):
    """Configure rich logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )


def print_banner():
    """Print the application banner."""
    console.print(Panel.fit(
        "[bold cyan]Finance Credit Follow-Up Email Agent[/bold cyan]\n"
        "[dim]Automated invoice follow-up with intelligent tone escalation[/dim]\n"
        f"[dim]LLM: Gemini 2.0 Flash | Framework: LangChain[/dim]",
        border_style="cyan",
    ))


def print_results_table(summary):
    """Print a formatted results table."""
    table = Table(title="Run Summary", border_style="cyan")
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")

    table.add_row("Total Records Processed", str(summary.total_records_processed))
    table.add_row("Emails Generated", str(summary.emails_generated))
    table.add_row("Emails Sent", str(summary.emails_sent))
    table.add_row("Emails Dry-Run", str(summary.emails_dry_run))
    table.add_row("Flagged for Legal", f"[red]{summary.records_flagged_for_legal}[/red]")
    table.add_row("Errors", f"[red]{summary.errors}[/red]" if summary.errors else "0")

    console.print(table)

    if summary.flagged_records:
        flag_table = Table(title="Records Flagged for Legal Review", border_style="red")
        flag_table.add_column("Invoice No.")
        flag_table.add_column("Client")
        flag_table.add_column("Amount (INR)")
        flag_table.add_column("Days Overdue")

        for r in summary.flagged_records:
            flag_table.add_row(
                r.invoice_no, r.client_name,
                f"Rs.{r.amount:,.2f}", str(r.days_overdue),
            )
        console.print(flag_table)


def main():
    parser = argparse.ArgumentParser(
        description="Finance Credit Follow-Up Email Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--data", type=str, default=None,
        help="Path to CSV/Excel data file (default: data/sample_invoices.csv)",
    )
    parser.add_argument(
        "--mode", type=str, choices=["dry_run", "smtp"], default=None,
        help="Email mode: dry_run (default) or smtp",
    )
    parser.add_argument(
        "--api-key", type=str, default=None,
        help="Google API key (overrides .env)",
    )
    parser.add_argument(
        "--log-level", type=str, default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level",
    )

    args = parser.parse_args()
    setup_logging(args.log_level)
    print_banner()

    # Validate API key
    api_key = args.api_key or config.GOOGLE_API_KEY
    if not api_key:
        console.print(
            "[bold red]Error:[/bold red] GOOGLE_API_KEY not set. "
            "Add it to .env or pass via --api-key flag.",
        )
        sys.exit(1)

    try:
        agent = CreditFollowUpAgent(
            api_key=api_key,
            email_mode=args.mode,
            data_path=Path(args.data) if args.data else None,
        )
        summary = agent.run()
        print_results_table(summary)

        console.print(
            f"\n[green]Agent run complete.[/green] "
            f"Audit log: {config.AUDIT_DB_PATH}\n"
            f"Email log: {config.OUTPUT_DIR / 'sample_emails.json'}"
        )

    except FileNotFoundError as e:
        console.print(f"[bold red]File not found:[/bold red] {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Agent error:[/bold red] {e}")
        logging.exception("Agent run failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
