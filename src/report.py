"""
Monta o relatório final da bancada: mostra pass/fail bem visível no
terminal (pra quem tá de pé olhando de longe) e salva histórico em
SQLite pra rastrear defeitos recorrentes por modelo/lote de equipamento.
"""
import sqlite3
import json
import time
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

DB_PATH = "router_tests.db"


def init_db(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS test_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            mac_address TEXT,
            gateway_ip TEXT,
            overall_result TEXT,
            raw_results TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_result(results: dict, mac_address: str, gateway_ip: str, db_path: str = DB_PATH):
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    overall = "PASSOU" if results.get("overall_passed") else "FALHOU"
    conn.execute(
        "INSERT INTO test_runs (timestamp, mac_address, gateway_ip, overall_result, raw_results) "
        "VALUES (?, ?, ?, ?, ?)",
        (time.strftime("%Y-%m-%d %H:%M:%S"), mac_address, gateway_ip, overall, json.dumps(results)),
    )
    conn.commit()
    conn.close()


def print_report(results: dict):
    """Exibe o resultado no terminal com destaque visual pass/fail."""
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Teste")
    table.add_column("Resultado")
    table.add_column("Detalhes")

    for test_name, test_data in results.get("tests", {}).items():
        if not isinstance(test_data, dict):
            continue
        passed = test_data.get("passed")
        if passed is True:
            status = "[bold green]OK[/bold green]"
        elif passed is False:
            status = "[bold red]FALHOU[/bold red]"
        else:
            status = "[yellow]N/A[/yellow]"
        details = ", ".join(
            f"{k}={v}" for k, v in test_data.items() if k not in ("passed",)
        )
        table.add_row(test_name, status, details[:80])

    console.print(table)

    overall = results.get("overall_passed")
    if overall:
        console.print(Panel("[bold green]EQUIPAMENTO APROVADO[/bold green]", expand=False))
    else:
        console.print(Panel("[bold red]EQUIPAMENTO REPROVADO — verificar defeito[/bold red]", expand=False))
