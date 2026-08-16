"""
Bancada automatizada de teste de roteadores (linha de comando).

Fluxo:
1. Espera detectar link na interface (equipamento conectado e ligado)
2. Roda o motor de teste compartilhado (test_runner.run_single_test)
3. Mostra relatorio pass/fail e salva no historico

Uso:
    python src/main.py --iface eth0
    python src/main.py --iface eth0 --iperf-host 192.168.1.254 --snmp-community public
"""
import argparse
import sys

from link_detector import wait_for_link_up, wait_for_link_down
from test_runner import run_single_test
from report import print_report, save_result
from rich.console import Console

console = Console()


def main():
    parser = argparse.ArgumentParser(description="Bancada automatizada de teste de roteadores")
    parser.add_argument("--iface", required=True, help="Interface de rede da bancada (ex: eth0)")
    parser.add_argument("--dhcp-timeout", type=float, default=30.0)
    parser.add_argument("--gateway-override", default=None, help="Forca um IP de gateway especifico")
    parser.add_argument("--ping-duration", type=int, default=30)
    parser.add_argument("--snmp-community", default="public")
    parser.add_argument("--stress-duration", type=int, default=20)
    parser.add_argument("--iperf-host", default=None, help="IP de um servidor iperf3 do outro lado do roteador")
    parser.add_argument("--iperf-duration", type=int, default=10)
    parser.add_argument("--loop", action="store_true", help="Fica testando equipamento apos equipamento sem parar")
    args = parser.parse_args()

    while True:
        console.print(f"[cyan]Aguardando conectar equipamento na interface {args.iface}...[/cyan]")
        wait_for_link_up(args.iface)
        console.print("[green]Link detectado![/green] Rodando bateria de testes...")

        results = run_single_test(
            interface=args.iface,
            gateway_override=args.gateway_override,
            dhcp_timeout=args.dhcp_timeout,
            ping_duration=args.ping_duration,
            snmp_community=args.snmp_community,
            stress_duration=args.stress_duration,
            iperf_host=args.iperf_host,
            iperf_duration=args.iperf_duration,
        )

        if results.get("error"):
            console.print(f"[bold red]{results['error']}[/bold red]")

        print_report(results)
        save_result(results, mac_address=results.get("mac_address"), gateway_ip=results.get("gateway_ip"))

        if not args.loop:
            break

        console.print("\n[cyan]Desconecte o equipamento pra liberar a bancada pro proximo teste...[/cyan]")
        wait_for_link_down(args.iface)
        console.print("[green]Pronto pro proximo equipamento.[/green]\n")


if __name__ == "__main__":
    sys.exit(main())
