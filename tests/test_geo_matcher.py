import pytest

from boe_radar.ingestor.geo_matcher import GeoMatcher, generar_variantes_ine


@pytest.fixture
def matcher() -> GeoMatcher:
    ccaa = [
        ("01", "Andalucía"),
        ("03", "Asturias, Principado de"),
        ("05", "Canarias"),
        ("09", "Cataluña"),
        ("11", "Extremadura"),
        ("16", "País Vasco"),
    ]
    provincias = [
        ("06", "11", "Badajoz"),
        ("17", "09", "Girona"),
        ("20", "16", "Gipuzkoa"),
        ("33", "03", "Asturias"),
        ("35", "05", "Palmas, Las"),
        ("41", "01", "Sevilla"),
    ]
    municipios = [
        ("41038", "41", "Dos Hermanas"),
        ("33037", "33", "Mieres"),
        ("17105", "17", "Mieres"),
        ("35016", "35", "Palmas de Gran Canaria, Las"),
        ("20069", "20", "Donostia/San Sebastián"),
    ]
    return GeoMatcher(ccaa=ccaa, provincias=provincias, municipios=municipios)


def test_variantes_ine() -> None:
    assert "las palmas de gran canaria" in generar_variantes_ine(
        "Palmas de Gran Canaria, Las"
    )
    assert "donostia" in generar_variantes_ine("Donostia/San Sebastián")
    assert "san sebastian" in generar_variantes_ine("Donostia/San Sebastián")


def test_match_ayuntamiento_simple(matcher: GeoMatcher) -> None:
    res = matcher.match(
        "ADMINISTRACIÓN LOCAL",
        "Resolución del Ayuntamiento de Dos Hermanas (Sevilla), referente a la convocatoria.",
    )
    assert res.ambito == "local"
    assert res.ccaa_codigo == "01"
    assert res.provincia_codigo == "41"
    assert res.municipio_codigo == "41038"


def test_desempate_homonimo_por_provincia(matcher: GeoMatcher) -> None:
    res_ast = matcher.match(
        "ADMINISTRACIÓN LOCAL", "Ayuntamiento de Mieres (Asturias)."
    )
    res_gir = matcher.match(
        "ADMINISTRACIÓN LOCAL", "Ayuntamiento de Mieres (Girona)."
    )
    assert res_ast.municipio_codigo == "33037"
    assert res_gir.municipio_codigo == "17105"


def test_nombre_cooficial_y_articulo_pospuesto(matcher: GeoMatcher) -> None:
    res_donostia = matcher.match(
        "ADMINISTRACIÓN LOCAL", "Ayuntamiento de San Sebastián (Gipuzkoa)."
    )
    res_palmas = matcher.match(
        "ADMINISTRACIÓN LOCAL",
        "Ayuntamiento de Las Palmas de Gran Canaria (Las Palmas).",
    )
    assert res_donostia.municipio_codigo == "20069"
    assert res_palmas.municipio_codigo == "35016"


def test_diputacion_provincial(matcher: GeoMatcher) -> None:
    res = matcher.match(
        "ADMINISTRACIÓN LOCAL", "Diputación Provincial de Badajoz."
    )
    assert res.ambito == "local"
    assert res.provincia_codigo == "06"
    assert res.municipio_codigo is None
