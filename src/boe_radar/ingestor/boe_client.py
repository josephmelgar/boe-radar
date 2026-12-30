from datetime import date

import httpx


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def fetch_oposiciones_boe(fecha: date) -> list[dict]:
    url = f"https://www.boe.es/datosabiertos/api/boe/sumario/{fecha:%Y%m%d}"
    resp = httpx.get(url, headers={"Accept": "application/json"}, timeout=20.0)
    if resp.status_code == 404:  # Domingos o festivos sin BOE
        return []
    resp.raise_for_status()

    resultados = []
    diarios = _as_list(
        resp.json().get("data", {}).get("sumario", {}).get("diario")
    )
    for diario in diarios:
        for seccion in _as_list(diario.get("seccion")):
            if seccion.get("codigo") != "2B":
                continue
            for depto in _as_list(seccion.get("departamento")):
                for epigrafe in _as_list(depto.get("epigrafe")):
                    for item in _as_list(epigrafe.get("item")):
                        resultados.append(
                            {
                                "boe_id": item["identificador"],
                                "fecha_publicacion": fecha,
                                "departamento": depto.get("nombre", ""),
                                "epigrafe": epigrafe.get("nombre"),
                                "titulo": item.get("titulo", ""),
                                "url_pdf": item.get("url_pdf", {}).get("texto", ""),
                                "url_html": item.get("url_html", ""),
                            }
                        )
    return resultados
