"""
Teste de throughput real usando iperf3. Requer o binário `iperf3`
instalado (apt install iperf3) e um servidor iperf3 acessível.

Uso típico em bancada: se você tem duas interfaces de rede no PC
(uma na porta LAN do roteador, outra na porta WAN), rode
`iperf3 -s` numa ponta e aponte esse teste pro IP da outra ponta —
assim o tráfego passa DE VERDADE pelo roteador (teste de throughput
roteado, não só do link local).

Se só tem uma interface, ainda dá pra medir a saturação do link
local, mas não vai representar o throughput real de roteamento.
"""
import subprocess
import json


def run_iperf_test(host: str, port: int = 5201, duration: int = 10, reverse: bool = False) -> dict:
    """
    Roda um cliente iperf3 contra `host` e retorna throughput em Mbps.
    reverse=True testa download (servidor -> cliente) em vez de upload.
    """
    cmd = ["iperf3", "-c", host, "-p", str(port), "-t", str(duration), "-J"]
    if reverse:
        cmd.append("-R")

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=duration + 15)
    except FileNotFoundError:
        return {"error": "iperf3 não está instalado. Rode: sudo apt install iperf3", "passed": False}
    except subprocess.TimeoutExpired:
        return {"error": "iperf3 não respondeu a tempo (servidor fora do ar?)", "passed": False}

    if proc.returncode != 0:
        return {"error": proc.stderr.strip() or "Falha ao rodar iperf3", "passed": False}

    try:
        data = json.loads(proc.stdout)
        bits_per_second = data["end"]["sum_received"]["bits_per_second"]
        mbps = round(bits_per_second / 1_000_000, 2)
        retransmits = data["end"].get("sum_sent", {}).get("retransmits")
        return {
            "direction": "download" if reverse else "upload",
            "throughput_mbps": mbps,
            "retransmits": retransmits,
            "passed": mbps > 0,
        }
    except (json.JSONDecodeError, KeyError) as exc:
        return {"error": f"Não foi possível interpretar saída do iperf3: {exc}", "passed": False}
