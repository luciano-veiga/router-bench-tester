"""
Detecta quando um roteador é conectado (link up) na interface de rede
da bancada de teste. É o gatilho que dispara a bateria de testes
automaticamente, sem o operador precisar apertar nada.
"""
import time
import psutil


def get_link_status(interface: str) -> bool:
    """Retorna True se a interface está com link físico ativo (cabo conectado)."""
    stats = psutil.net_if_stats()
    if interface not in stats:
        raise ValueError(
            f"Interface '{interface}' não encontrada. "
            f"Interfaces disponíveis: {list(stats.keys())}"
        )
    return stats[interface].isup


def wait_for_link_up(interface: str, poll_interval: float = 1.0, timeout: float = None):
    """
    Bloqueia até detectar que o link da interface subiu (equipamento
    ligado e conectado). Se timeout for None, espera indefinidamente
    (uso normal em bancada).
    """
    start = time.time()
    while True:
        if get_link_status(interface):
            return True
        if timeout is not None and (time.time() - start) > timeout:
            return False
        time.sleep(poll_interval)


def wait_for_link_down(interface: str, poll_interval: float = 1.0, timeout: float = None):
    """
    Útil para detectar quando o equipamento foi desconectado da bancada,
    sinalizando fim do ciclo de teste (ou reset inesperado durante o teste).
    """
    start = time.time()
    while True:
        if not get_link_status(interface):
            return True
        if timeout is not None and (time.time() - start) > timeout:
            return False
        time.sleep(poll_interval)
