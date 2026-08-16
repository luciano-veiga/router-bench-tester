"""
Implementação Linux das operações de rede específicas de SO.
Usa os comandos `ip route` e `ip neigh`, nativos de qualquer
distribuição Linux moderna (pacote iproute2).
"""
import subprocess
import re


def get_default_gateway(interface: str) -> str:
    """
    Extrai o gateway padrão para a interface, que na bancada é
    tipicamente o próprio roteador sob teste (DUT).
    """
    try:
        output = subprocess.check_output(
            ["ip", "route", "show", "dev", interface], text=True
        )
        match = re.search(r"default via (\d+\.\d+\.\d+\.\d+)", output)
        if match:
            return match.group(1)
        # fallback: procura em `ip route` geral
        output_all = subprocess.check_output(["ip", "route"], text=True)
        for line in output_all.splitlines():
            if line.startswith("default") and interface in line:
                match = re.search(r"default via (\d+\.\d+\.\d+\.\d+)", line)
                if match:
                    return match.group(1)
    except subprocess.CalledProcessError:
        pass
    return None


def get_mac_of_gateway(gateway_ip: str, interface: str) -> str:
    """Consulta a tabela ARP (via `ip neigh`) pra pegar o MAC do roteador sob teste."""
    try:
        subprocess.run(["ping", "-c", "1", "-W", "1", "-I", interface, gateway_ip],
                        capture_output=True)
        output = subprocess.check_output(["ip", "neigh", "show", gateway_ip], text=True)
        match = re.search(r"lladdr ([0-9a-fA-F:]{17})", output)
        if match:
            return match.group(1).upper()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return None
