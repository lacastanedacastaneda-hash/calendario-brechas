"""Añade a data.json las brechas nuevas o revisadas, consultando el registro público de brechas.es."""
import datetime as dt, json, time, urllib.request

API = "https://brechas.es/mcp"
RIESGO = {"very_high": "MA", "high": "A", "medium": "M", "low": "B"}

def pagina(desde, offset):
    filtro = {"dateFrom": desde} if desde else {}
    cuerpo = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "search_breaches",
        "arguments": {**filtro, "limit": 20, "offset": offset}}}
    req = urllib.request.Request(API, json.dumps(cuerpo).encode(), {
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
        "User-Agent": "calendario-brechas (GitHub Actions)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)["result"]
    if res.get("isError"):
        raise RuntimeError(res["content"][0]["text"])
    return res["structuredContent"]

def main():
    actual = {b["url"]: b for b in json.load(open("data.json", encoding="utf-8"))}
    # Sin historial anterior a diciembre de 2026 se descarga el registro completo.
    completo = not any(b["fecha"] < "2026-12-01" for b in actual.values())
    desde = None if completo else (dt.date.today() - dt.timedelta(days=45)).isoformat()
    offset, vistas = 0, 0
    while offset is not None:
        res = pagina(desde, offset)
        for n in res["notices"]:
            previo = actual.get(n["url"], {})
            actual[n["url"]] = {"fecha": n["notifiedOn"], "nombre": n["company"],
                "riesgo": RIESGO[n["risk"]], "datos": previo.get("datos") or n["dataSummary"], "url": n["url"]}
            vistas += 1
        offset = res["nextOffset"]
        time.sleep(3)  # el servicio limita a 30 consultas por minuto
    datos = sorted(actual.values(), key=lambda b: (b["fecha"], b["url"]), reverse=True)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print(f"Consultadas {vistas}; total en data.json: {len(datos)}")

if __name__ == "__main__":
    main()
