"""
Muitos CPEs baratos não expõem SNMP, então esse módulo serve como
verificação alternativa de saúde: gera carga de requisições contra a
interface web do roteador e observa se ele mantém a responsividade
(ou trava/reseta sob carga — sintoma clássico de defeito de hardware
ou memória insuficiente).
"""
import time
import concurrent.futures
import requests


def run_stress_test(host: str, duration: int = 30, concurrency: int = 10, port: int = 80) -> dict:
    """
    Dispara requisições HTTP concorrentes contra a interface de
    gerência do roteador por `duration` segundos. Retorna taxa de
    sucesso e tempo médio de resposta.
    """
    url = f"http://{host}:{port}/"
    results = {"total_requests": 0, "successful": 0, "failed": 0, "response_times_ms": []}
    stop_at = time.time() + duration

    def worker():
        local_results = []
        while time.time() < stop_at:
            start = time.time()
            try:
                resp = requests.get(url, timeout=2)
                elapsed_ms = (time.time() - start) * 1000
                local_results.append(("ok" if resp.status_code < 500 else "fail", elapsed_ms))
            except requests.RequestException:
                local_results.append(("fail", None))
        return local_results

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(worker) for _ in range(concurrency)]
        for future in concurrent.futures.as_completed(futures):
            for status, elapsed_ms in future.result():
                results["total_requests"] += 1
                if status == "ok":
                    results["successful"] += 1
                    if elapsed_ms is not None:
                        results["response_times_ms"].append(elapsed_ms)
                else:
                    results["failed"] += 1

    if results["response_times_ms"]:
        results["avg_response_time_ms"] = round(
            sum(results["response_times_ms"]) / len(results["response_times_ms"]), 2
        )
    else:
        results["avg_response_time_ms"] = None

    results["success_rate_percent"] = (
        round((results["successful"] / results["total_requests"]) * 100, 2)
        if results["total_requests"] else 0
    )
    # Critério simples: se manteve mais de 95% de sucesso sob carga, passou.
    results["passed"] = results["success_rate_percent"] >= 95
    del results["response_times_ms"]  # não precisa ir pro relatório final
    return results
