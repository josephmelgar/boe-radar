import argparse
import time
from datetime import date, timedelta

from boe_radar.ingestor.pipeline import ingest_fecha


def run_backfill(
    dias: int, fecha_fin: date | None = None, pausa: float = 0.2
) -> None:
    fin = fecha_fin or date.today()
    inicio = fin - timedelta(days=dias - 1)

    total_convocatorias = 0
    total_locales = 0
    total_con_municipio = 0
    dias_con_boe = 0
    errores = 0

    print(f"Iniciando backfill de {dias} días ({inicio} -> {fin})...")

    for offset in range(dias):
        fecha_actual = inicio + timedelta(days=offset)
        try:
            res = ingest_fecha(fecha_actual)
            if res["total"] > 0:
                dias_con_boe += 1
                total_convocatorias += res["total"]
                total_locales += res["local"]
                total_con_municipio += res["con_municipio"]
                print(
                    f"[{fecha_actual}] +{res['total']} conv. "
                    f"(locales: {res['local']}, municipio: {res['con_municipio']})"
                )
            else:
                print(f"[{fecha_actual}] Sin boletín (domingo/festivo)")
        except Exception as exc:
            errores += 1
            print(f"[{fecha_actual}] ERROR: {exc}")

        if pausa > 0:
            time.sleep(pausa)

    cobertura = (
        (total_con_municipio / total_locales * 100) if total_locales else 0.0
    )

    print("\n--- Resumen Backfill ---")
    print(f"Días procesados con BOE : {dias_con_boe}/{dias}")
    print(f"Total convocatorias : {total_convocatorias}")
    print(f"Convocatorias locales : {total_locales}")
    print(
        f"Con municipio asignado : {total_con_municipio} ({cobertura:.1f}% de cobertura)"
    )
    print(f"Errores : {errores}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Backfill histórico del BOE")
    parser.add_argument(
        "--dias",
        type=int,
        default=60,
        help="Número de días hacia atrás (por defecto 60)",
    )
    parser.add_argument(
        "--hasta",
        type=date.fromisoformat,
        default=None,
        help="Fecha final YYYY-MM-DD (por defecto hoy)",
    )
    args = parser.parse_args()
    run_backfill(dias=args.dias, fecha_fin=args.hasta)


if __name__ == "__main__":
    main()
