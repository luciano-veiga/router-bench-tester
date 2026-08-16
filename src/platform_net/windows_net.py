"""
Implementacao Windows das operacoes de rede especificas de SO.
Usa `ipconfig` (descoberta de gateway) e `arp` (descoberta de MAC),
nativos de qualquer instalacao Windows, sem dependencia extra.

Trata tanto a saida em ingles ("Default Gateway") quanto em
portugues ("Gateway Padrao"), ja que isso muda conforme o idioma
do Windows instalado.

Observacao: pra ping/SNMP funcionarem plenamente tambem e
recomendado instalar o Npcap (https://npcap.com/). Rodar o terminal
como Administrador evita problemas de permissao em operacoes de rede.
"""
import subprocess
import re

_LABEL_RE = re.compile(r"(?:Default Gateway|Gateway Padr[aã\u00e3]o)", re.IGNORECASE)
_IPV4_RE = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")


def _decode_ipconfig_output() -> str:
    """
    A saida do `ipconfig` usa a codepage OEM do console, que varia
    por idioma/regiao do Windows. Tenta algumas codepages comuns
    antes de desistir e decodificar ignorando erros.
    """
    raw = subprocess.check_output(["ipconfig"])
    for encoding in ("cp850", "cp860", "cp1252", "utf-8"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("cp1252", errors="ignore")


def get_default_gateway(interface: str) -> str:
    """
    Extrai o gateway padrao (o roteador sob teste) da saida do
    `ipconfig`, procurando o bloco do adaptador correspondente a
    `interface` e depois o primeiro IPv4 apos o rotulo de gateway
    (que pode estar em ingles ou portugues, e pode vir em uma linha
    separada quando o adaptador tambem tem gateway IPv6).
    """
    try:
        output = _decode_ipconfig_output()
    except subprocess.CalledProcessError:
        return None

    blocks = re.split(r"\r?\n\r?\n", output)
    candidates = [b for b in blocks if interface.lower() in b.lower()]
    candidates.append(output)  # fallback: procura em toda a saida

    for block in candidates:
        label_match = _LABEL_RE.search(block)
        if not label_match:
            continue
        # Pega um trecho generoso depois do rotulo pra cobrir o caso
        # de o IPv4 vir em uma linha de continuacao (depois de IPv6).
        chunk = block[label_match.end():label_match.end() + 300]
        ipv4_match = _IPV4_RE.search(chunk)
        if ipv4_match:
            return ipv4_match.group(0)

    return None


def get_mac_of_gateway(gateway_ip: str, interface: str) -> str:
    """Consulta a tabela ARP (via `arp -a`) pra pegar o MAC do roteador sob teste."""
    try:
        # Garante que o gateway esta na tabela ARP
        subprocess.run(["ping", "-n", "1", "-w", "1000", gateway_ip], capture_output=True)
        output = subprocess.check_output(["arp", "-a", gateway_ip], text=True)
        match = re.search(r"([0-9a-fA-F]{2}-){5}[0-9a-fA-F]{2}", output)
        if match:
            return match.group(0).replace("-", ":").upper()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return None
