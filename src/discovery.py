"""
Descobre o IP que a bancada recebeu do roteador (via DHCP) e o gateway
(que normalmente e o proprio roteador sob teste). A parte de
IP via DHCP e multiplataforma (psutil); gateway e MAC delegam pra
platform_net, que escolhe a implementacao certa (Linux ou Windows)
automaticamente.
"""
import time
import psutil
from platform_net import backend


def wait_for_ip(interface: str, timeout: float = 30.0, poll_interval: float = 1.0):
    """
    Espera a interface receber um IP via DHCP do roteador sob teste.
    Retorna o IP ou None se estourar o timeout.
    """
    start = time.time()
    while time.time() - start < timeout:
        addrs = psutil.net_if_addrs().get(interface, [])
        for addr in addrs:
            if addr.family.name == "AF_INET" and not addr.address.startswith("169.254"):
                return addr.address
        time.sleep(poll_interval)
    return None


def get_default_gateway(interface: str) -> str:
    """Descobre o gateway padrao (o roteador sob teste). Implementacao varia por SO."""
    return backend.get_default_gateway(interface)


def get_mac_of_gateway(gateway_ip: str, interface: str) -> str:
    """Descobre o MAC do roteador sob teste (identifica fabricante pelo OUI). Implementacao varia por SO."""
    return backend.get_mac_of_gateway(gateway_ip, interface)
