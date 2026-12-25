"""Añade a data.json las novedades del canal RSS de brechas.es (sus 20 últimas fichas revisadas)."""
import json, re, urllib.request
import xml.etree.ElementTree as ET

RSS = "https://brechas.es/rss.xml"
RIESGO = {"muy alto": "MA", "alto": "A", "medio": "M", "bajo": "B"}

def leer(xml):
    for item in ET.fromstring(xml).iter("item"):
        url = item.findtext("link", "")
        fecha = re.search(r"-(\d{4}-\d\d-\d\d)/$", url)
        desc = re.match(r"(.+?) · riesgo (muy alto|alto|medio|bajo)\. (.*)", item.findtext("description", ""), re.S)
        if not (url.startswith("https://brechas.es/brecha/") and fecha and desc):
            continue
        datos = re.split(r"\.? Aviso del ", desc[3])[0].rstrip(".")
        yield {"fecha": fecha[1], "nombre": desc[1], "riesgo": RIESGO[desc[2]], "datos": datos, "url": url}

def main():
    actual = {b["url"]: b for b in json.load(open("data.json", encoding="utf-8"))}
    req = urllib.request.Request(RSS, headers={"User-Agent": "calendario-brechas (GitHub Actions)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        novedades = list(leer(r.read()))
    if not novedades:
        raise RuntimeError("El RSS no trae fichas reconocibles: puede que haya cambiado su formato")
    nuevas = sum(b["url"] not in actual for b in novedades)
    for b in novedades:
        previo = actual.get(b["url"], {})
        actual[b["url"]] = {**b, "datos": previo.get("datos") or b["datos"]}
    datos = sorted(actual.values(), key=lambda b: (b["fecha"], b["url"]), reverse=True)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print(f"RSS: {len(novedades)} fichas, {nuevas} nuevas; total: {len(datos)}")
    if nuevas == len(novedades):
        print("::warning::Todas las fichas del RSS eran nuevas: puede faltar alguna intermedia")

if __name__ == "__main__":
    main()
