"""
Ponto único de acesso às operações de rede que mudam entre Linux e
Windows (descoberta de gateway e MAC do equipamento). O resto do
projeto (ping, SNMP, throughput, stress test) já é multiplataforma
e não precisa passar por aqui.

Uso no resto do código:
    from platform_net import backend
    gateway = backend.get_default_gateway(interface)
    mac = backend.get_mac_of_gateway(gateway, interface)
"""
import platform as _platform

_system = _platform.system()

if _system == "Windows":
    from platform_net import windows_net as backend
elif _system == "Linux":
    from platform_net import linux_net as backend
else:
    raise RuntimeError(
        f"Sistema operacional '{_system}' não suportado. "
        f"Essa ferramenta funciona em Linux e Windows."
    )
