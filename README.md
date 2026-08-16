# Router Bench Tester

Ferramenta de bancada para testar roteadores automaticamente antes de
liberar pra instalação (equipamento novo ou devolução de cliente).
Conecta o roteador no computador, roda o app, e ele sozinho detecta
o equipamento, roda a bateria de testes e mostra se passou ou reprovou.

Segundo projeto da minha série de ferramentas open-source para
NOC/ISP (o primeiro foi o [noc-onboarding-tracker](https://github.com/luciano-veiga/noc-onboarding-tracker)).

![Router Bench Tester rodando no navegador](docs/screenshot.png)

## O que é testado

- **Link e DHCP**: detecta quando o equipamento é conectado e se ele
  distribui IP corretamente
- **Ping/estabilidade**: perda de pacote, latência e jitter por um
  período (pega resets intermitentes que um ping único não pegaria)
- **Saúde via SNMP**: uptime, descrição do sistema, quando o
  equipamento expõe SNMP
- **Stress test (fallback)**: se não tem SNMP, gera carga na interface
  web do roteador e observa se ele mantém a responsividade sob carga
- **Throughput (opcional)**: upload e download reais via iperf3, se
  você tiver um servidor iperf3 do outro lado do roteador (ex: segunda
  interface de rede do PC ligada na porta WAN)
- **Relatório pass/fail** salvo em SQLite (`router_tests.db`) com MAC
  do equipamento, pra rastrear defeito recorrente por modelo/lote

## Duas formas de usar

### App web (recomendado)

Interface local no navegador: escolhe a interface de rede num
dropdown, aperta "Rodar teste" e acompanha o resultado em tempo real,
sem precisar digitar comando nenhum.

```bash
python src/web_app.py
```

Abre automaticamente em `http://127.0.0.1:8765`. No Windows, dá pra
criar um atalho de duplo clique (`iniciar_bancada.bat`) pra abrir
sem precisar do terminal.

### CLI (linha de comando)

Pra rodar em modo contínuo numa bancada física, testando equipamento
atrás de equipamento sem intervenção manual:

```bash
python src/main.py --iface eth0 --loop
```

## Compatibilidade

Funciona em **Linux** e **Windows**. A ferramenta detecta o sistema
operacional automaticamente (`src/platform_net/`) e usa os comandos
nativos de cada um (`ip route`/`ip neigh` no Linux, `ipconfig`/`arp`
no Windows) sem precisar de configuração manual. O parser do Windows
também lida com o `ipconfig` tanto em português quanto em inglês.

## Instalação (Linux)

```bash
git clone https://github.com/luciano-veiga/router-bench-tester.git
cd router-bench-tester
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
sudo apt install iperf3   # opcional, só se for testar throughput roteado
```

### Uso (Linux)

```bash
sudo python src/web_app.py
# ou, modo CLI contínuo:
sudo python src/main.py --iface eth0 --loop
```

(precisa de `sudo` pra algumas operações de rede, como ler `ip neigh`
e enviar ping — dependendo da distro, dá pra liberar `CAP_NET_RAW` pro
usuário e rodar sem sudo)

## Instalação (Windows)

```powershell
git clone https://github.com/luciano-veiga/router-bench-tester.git
cd router-bench-tester
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

- Instale o **iperf3 para Windows** (opcional, só pra teste de
  throughput): baixe em https://iperf.fr/iperf-download.php e
  adicione a pasta ao PATH
- Instale o **Npcap** (https://npcap.com/) — usado por baixo dos
  panos em operações de rede de baixo nível
- Descubra o nome exato da sua interface com `ipconfig` (geralmente
  algo como `Ethernet` ou `Ethernet 2`)

### Uso (Windows)

Abra o PowerShell **como Administrador**:

```powershell
python src\web_app.py
```

Ou crie um atalho `iniciar_bancada.bat` na raiz do projeto:

```bat
@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python src\web_app.py
pause
```

Dê duplo clique nele sempre que quiser abrir a bancada, sem precisar
digitar nada no terminal.

## Estrutura

```
src/
  link_detector.py     -> detecta conexão/desconexão do equipamento
  discovery.py           -> descobre IP do equipamento via DHCP
  platform_net/            -> descoberta de gateway/MAC (Linux e Windows)
  ping_test.py                -> teste de ping/jitter/perda de pacote
  snmp_health.py                -> consulta SNMP de saúde
  stress_test.py                  -> fallback de stress via HTTP
  throughput_test.py                -> teste de throughput via iperf3
  test_runner.py                      -> motor de teste compartilhado
  report.py                             -> relatório visual + histórico SQLite
  main.py                                 -> CLI (modo bancada contínua)
  web_app.py                               -> app web local (FastAPI)
```

## Roadmap

- Teste multi-porta usando switch gerenciável ou relé pra alternar
  entre as portas LAN do roteador automaticamente
- Power cycle automático (relé controlado por script) pra testar se o
  equipamento volta a subir sozinho depois de reiniciado
- Teste de Wi-Fi via adaptador USB dedicado na bancada (conecta na
  rede padrão do roteador e mede RSSI + throughput)
- Leitor de código de barras/QR pra vincular o teste ao número de
  série do equipamento automaticamente
- Dashboard de histórico de defeitos por modelo/lote a partir do
  SQLite

## Licença

MIT
