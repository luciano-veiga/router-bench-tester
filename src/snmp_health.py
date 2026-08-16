"""
Consulta SNMP basica para verificar saude do equipamento: uptime,
descricao do sistema e (quando o fabricante expoe) CPU/memoria.

Usa a API assincrona do pysnmp 7.x (a versao 4.x antiga nao funciona
mais em Python 3.12+, pois dependia do modulo `asyncore`, removido
da biblioteca padrao).

Muitos CPEs baratos nao tem SNMP habilitado por padrao -- nesse caso
o teste retorna snmp_available=False e a ferramenta cai pro
stress_test.py como alternativa de verificacao de saude.
"""
import asyncio
from pysnmp.hlapi.v3arch.asyncio import (
    get_cmd, SnmpEngine, CommunityData, UdpTransportTarget,
    ContextData, ObjectType, ObjectIdentity
)

# OIDs padrao do MIB-2, funcionam na grande maioria dos equipamentos
OID_SYS_DESCR = "1.3.6.1.2.1.1.1.0"
OID_SYS_UPTIME = "1.3.6.1.2.1.1.3.0"
OID_SYS_NAME = "1.3.6.1.2.1.1.5.0"


async def _query_oid(host: str, community: str, port: int, timeout: int, oid: str):
    snmp_engine = SnmpEngine()
    transport = await UdpTransportTarget.create((host, port), timeout=timeout, retries=1)
    error_indication, error_status, error_index, var_binds = await get_cmd(
        snmp_engine,
        CommunityData(community, mpModel=1),  # mpModel=1 -> SNMPv2c
        transport,
        ContextData(),
        ObjectType(ObjectIdentity(oid)),
    )
    if error_indication or error_status:
        return None
    for var_bind in var_binds:
        return str(var_bind[1])
    return None


async def _get_snmp_health_async(host: str, community: str, port: int, timeout: int) -> dict:
    result = {"snmp_available": False, "host": host}
    fields = [
        ("sys_descr", OID_SYS_DESCR),
        ("sys_uptime", OID_SYS_UPTIME),
        ("sys_name", OID_SYS_NAME),
    ]
    for label, oid in fields:
        try:
            value = await _query_oid(host, community, port, timeout, oid)
            if value is not None:
                result[label] = value
                result["snmp_available"] = True
        except Exception:
            continue
    return result


def get_snmp_health(host: str, community: str = "public", port: int = 161, timeout: int = 3) -> dict:
    """
    Tenta consultar sysDescr, sysUpTime e sysName via SNMP v2c.
    Retorna dict com snmp_available=False se o equipamento nao responder
    (comum em CPEs residenciais sem SNMP habilitado).
    """
    try:
        return asyncio.run(_get_snmp_health_async(host, community, port, timeout))
    except Exception as exc:
        return {"snmp_available": False, "host": host, "error": str(exc)}
