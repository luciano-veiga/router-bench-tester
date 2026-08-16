"""
Nucleo da bateria de testes, compartilhado entre o CLI (main.py) e o
backend web (web_app.py). Assume que o equipamento ja esta conectado
(link ativo) no momento da chamada -- quem decide esperar o link
subir e cada front-end (CLI espera; o app web assume que o usuario
so aperta o botao depois de conectar).
"""
from link_detector import get_link_status
from discovery import wait_for_ip, get_default_gateway, get_mac_of_gateway
from ping_test import run_ping_test
from snmp_health import get_snmp_health
from stress_test import run_stress_test
from throughput_test import run_iperf_test


def run_single_test(
    interface: str,
    gateway_override: str = None,
    dhcp_timeout: float = 15.0,
    ping_duration: int = 30,
    snmp_community: str = "public",
    stress_duration: int = 20,
    iperf_host: str = None,
    iperf_duration: int = 10,
) -> dict:
    """Roda a bateria completa de testes contra o equipamento conectado em `interface`."""
    if not get_link_status(interface):
        return {
            "overall_passed": False,
            "error": f"Sem link na interface '{interface}'. Verifique se o equipamento esta ligado e conectado.",
            "tests": {},
        }

    ip = wait_for_ip(interface, timeout=dhcp_timeout)
    if not ip:
        return {
            "overall_passed": False,
            "error": "Nao recebeu IP via DHCP do equipamento.",
            "tests": {"dhcp": {"passed": False}},
        }

    gateway = gateway_override or get_default_gateway(interface)
    if not gateway:
        return {
            "overall_passed": False,
            "error": "Nao foi possivel descobrir o gateway (roteador). Tente informar o IP manualmente.",
            "tests": {"gateway_discovery": {"passed": False}},
        }

    mac = get_mac_of_gateway(gateway, interface)

    tests = {}
    tests["ping"] = run_ping_test(gateway, duration=ping_duration)

    snmp_result = get_snmp_health(gateway, community=snmp_community)
    tests["snmp_health"] = snmp_result

    if not snmp_result.get("snmp_available"):
        tests["stress_test"] = run_stress_test(gateway, duration=stress_duration)

    if iperf_host:
        tests["throughput_upload"] = run_iperf_test(iperf_host, duration=iperf_duration)
        tests["throughput_download"] = run_iperf_test(iperf_host, duration=iperf_duration, reverse=True)

    overall_passed = all(t.get("passed", True) for t in tests.values() if isinstance(t, dict))

    return {
        "ip": ip,
        "gateway_ip": gateway,
        "mac_address": mac,
        "tests": tests,
        "overall_passed": overall_passed,
    }
