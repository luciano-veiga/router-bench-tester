"""
App web local da bancada de teste de roteadores.

Roda um servidor na sua propria maquina (nao expoe nada pra fora) e
abre automaticamente uma pagina no navegador de onde da pra escolher
a interface de rede, opcionalmente sobrescrever o gateway/IP de
throughput, e disparar o teste com um clique.

Uso:
    python src/web_app.py

Depois disso fica em http://127.0.0.1:8765 -- pode fechar o navegador
e reabrir esse endereco a qualquer momento enquanto o script estiver
rodando.
"""
import threading
import time
import webbrowser
from typing import Optional

import psutil
import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from test_runner import run_single_test

app = FastAPI(title="Router Bench Tester")

HOST = "127.0.0.1"
PORT = 8765


class TestRequest(BaseModel):
    interface: str
    gateway_override: Optional[str] = None
    iperf_host: Optional[str] = None
    ping_duration: int = 30
    stress_duration: int = 20
    snmp_community: str = "public"


@app.get("/api/interfaces")
def list_interfaces():
    """Lista as interfaces de rede disponiveis, com status de link e IP atual."""
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()
    result = []
    for name, stat in stats.items():
        ip = None
        for addr in addrs.get(name, []):
            if addr.family.name == "AF_INET":
                ip = addr.address
                break
        result.append({"name": name, "is_up": stat.isup, "ip": ip})
    # Interfaces com link ativo primeiro, facilita achar o equipamento conectado
    result.sort(key=lambda item: (not item["is_up"], item["name"]))
    return result


@app.post("/api/test")
def run_test(req: TestRequest):
    """Dispara a bateria completa de testes contra o equipamento conectado."""
    return run_single_test(
        interface=req.interface,
        gateway_override=req.gateway_override or None,
        ping_duration=req.ping_duration,
        snmp_community=req.snmp_community,
        stress_duration=req.stress_duration,
        iperf_host=req.iperf_host or None,
    )


INDEX_HTML = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="UTF-8">
<title>Router Bench Tester</title>
<style>
  body { font-family: -apple-system, Segoe UI, Arial, sans-serif; background: #0f1115; color: #e6e6e6;
         max-width: 720px; margin: 40px auto; padding: 0 20px; }
  h1 { font-size: 22px; margin-bottom: 4px; }
  .subtitle { color: #9aa0a6; margin-bottom: 28px; font-size: 14px; }
  label { display: block; margin-top: 16px; font-size: 13px; color: #b5b9bf; }
  select, input { width: 100%; padding: 9px; margin-top: 6px; background: #1b1e24; border: 1px solid #333;
                  color: #e6e6e6; border-radius: 6px; font-size: 14px; box-sizing: border-box; }
  .row { display: flex; gap: 12px; }
  .row > div { flex: 1; }
  button { margin-top: 22px; padding: 12px 18px; background: #2f6fed; color: white; border: none;
           border-radius: 6px; font-size: 15px; cursor: pointer; width: 100%; }
  button:hover { background: #2660d1; }
  button:disabled { background: #444; cursor: default; }
  #status { margin-top: 16px; font-size: 14px; color: #9aa0a6; }
  #result { margin-top: 24px; }
  table { width: 100%; border-collapse: collapse; margin-top: 12px; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid #2a2d33; font-size: 13px; }
  th { color: #9aa0a6; font-weight: 500; }
  .pass { color: #3ddc84; font-weight: 600; }
  .fail { color: #ff5c5c; font-weight: 600; }
  .na { color: #d9a441; font-weight: 600; }
  .banner { margin-top: 18px; padding: 16px; border-radius: 8px; text-align: center; font-weight: 700;
            font-size: 15px; }
  .banner.pass { background: #123321; color: #3ddc84; }
  .banner.fail { background: #3a1414; color: #ff5c5c; }
  .refresh { background: none; border: 1px solid #333; color: #9aa0a6; width: auto; padding: 6px 10px;
             margin-top: 8px; font-size: 12px; }
</style>
</head>
<body>
  <h1>Router Bench Tester</h1>
  <div class="subtitle">Selecione a interface conectada ao equipamento e rode o teste.</div>

  <label>Interface de rede</label>
  <select id="interface"></select>
  <button class="refresh" onclick="loadInterfaces()">Atualizar lista</button>

  <div class="row">
    <div>
      <label>Gateway (opcional, se nao detectar sozinho)</label>
      <input id="gateway" placeholder="ex: 192.168.1.1">
    </div>
    <div>
      <label>Servidor iperf3 (opcional, throughput)</label>
      <input id="iperf" placeholder="ex: 192.168.2.10">
    </div>
  </div>

  <button id="runBtn" onclick="runTest()">Rodar teste</button>
  <div id="status"></div>
  <div id="result"></div>

<script>
async function loadInterfaces() {
  const select = document.getElementById('interface');
  select.innerHTML = '<option>Carregando...</option>';
  const resp = await fetch('/api/interfaces');
  const items = await resp.json();
  select.innerHTML = '';
  for (const item of items) {
    const opt = document.createElement('option');
    opt.value = item.name;
    const statusLabel = item.is_up ? 'link ativo' : 'sem link';
    opt.textContent = `${item.name} (${statusLabel}${item.ip ? ', ' + item.ip : ''})`;
    select.appendChild(opt);
  }
}

function statusClass(passed) {
  if (passed === true) return 'pass';
  if (passed === false) return 'fail';
  return 'na';
}
function statusLabel(passed) {
  if (passed === true) return 'OK';
  if (passed === false) return 'FALHOU';
  return 'N/A';
}

async function runTest() {
  const btn = document.getElementById('runBtn');
  const status = document.getElementById('status');
  const resultDiv = document.getElementById('result');
  btn.disabled = true;
  resultDiv.innerHTML = '';
  status.textContent = 'Rodando testes, isso pode levar de 30 a 60 segundos...';

  const body = {
    interface: document.getElementById('interface').value,
    gateway_override: document.getElementById('gateway').value || null,
    iperf_host: document.getElementById('iperf').value || null,
  };

  try {
    const resp = await fetch('/api/test', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    });
    const data = await resp.json();
    status.textContent = '';

    if (data.error) {
      resultDiv.innerHTML = `<div class="banner fail">${data.error}</div>`;
      btn.disabled = false;
      return;
    }

    let rows = '';
    for (const [name, testData] of Object.entries(data.tests || {})) {
      if (typeof testData !== 'object') continue;
      const details = Object.entries(testData)
        .filter(([k]) => k !== 'passed')
        .map(([k, v]) => `${k}=${v}`).join(', ');
      rows += `<tr><td>${name}</td><td class="${statusClass(testData.passed)}">${statusLabel(testData.passed)}</td><td>${details}</td></tr>`;
    }

    const bannerClass = data.overall_passed ? 'pass' : 'fail';
    const bannerText = data.overall_passed ? 'EQUIPAMENTO APROVADO' : 'EQUIPAMENTO REPROVADO';

    resultDiv.innerHTML = `
      <table>
        <thead><tr><th>Teste</th><th>Resultado</th><th>Detalhes</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <div class="banner ${bannerClass}">${bannerText}</div>
      <div style="margin-top:10px; font-size:12px; color:#9aa0a6;">
        IP: ${data.ip || '-'} | Gateway: ${data.gateway_ip || '-'} | MAC: ${data.mac_address || '-'}
      </div>
    `;
  } catch (err) {
    status.textContent = '';
    resultDiv.innerHTML = `<div class="banner fail">Erro ao rodar teste: ${err}</div>`;
  }
  btn.disabled = false;
}

loadInterfaces();
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_HTML


def _open_browser():
    time.sleep(1.2)
    webbrowser.open(f"http://{HOST}:{PORT}")


if __name__ == "__main__":
    threading.Thread(target=_open_browser, daemon=True).start()
    print(f"Abrindo http://{HOST}:{PORT} no navegador...")
    uvicorn.run(app, host=HOST, port=PORT)
