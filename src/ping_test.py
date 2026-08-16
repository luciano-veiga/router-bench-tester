"""
Teste de ping contínuo para pegar perda de pacote, jitter e latência
média — inclusive instabilidades que só aparecem depois de um tempo
(reset intermitente, superaquecimento, etc), por isso o teste roda
por um período em vez de um ping único.
"""
from icmplib import ping


def run_ping_test(host: str, duration: int = 60, interval: float = 1.0) -> dict:
    """
    Executa pings repetidos contra o host por `duration` segundos.
    Retorna um dicionário com estatísticas agregadas.
    """
    count = max(1, int(duration / interval))
    result = ping(host, count=count, interval=interval, timeout=2, privileged=False)

    return {
        "host": host,
        "packets_sent": result.packets_sent,
        "packets_received": result.packets_received,
        "packet_loss_percent": round(result.packet_loss * 100, 2),
        "rtt_min_ms": result.min_rtt,
        "rtt_avg_ms": result.avg_rtt,
        "rtt_max_ms": result.max_rtt,
        "jitter_ms": round(result.jitter, 2) if hasattr(result, "jitter") else None,
        "is_alive": result.is_alive,
        # Critério simples de aprovação: sem perda de pacote e latência
        # abaixo de 5ms (equipamento na mesma rede local, sem WAN).
        "passed": result.is_alive and result.packet_loss == 0 and (result.avg_rtt or 999) < 5,
    }
