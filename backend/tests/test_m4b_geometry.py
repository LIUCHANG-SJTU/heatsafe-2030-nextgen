import pytest
from pyproj import CRS, Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union

from app.tools.demo_aoi import (
    CANDIDATE_SIZE_M,
    REFINEMENT_OFFSET_M,
    build_refinement_candidates,
    build_search_geometry,
    deduplicate_candidates,
)


@pytest.fixture(scope="module")
def search():
    return build_search_geometry()


def test_m4b_search_envelope_size(search) -> None:
    polygon = shape(search.geometry_projected)
    west, south, east, north = polygon.bounds
    assert CRS.from_user_input(search.projected_crs).is_projected
    assert east - west == 30_000
    assert north - south == 30_000
    assert polygon.area == 900_000_000


def test_m4b_base_candidate_count(search) -> None:
    assert search.base_rows == search.base_columns == 6
    assert len(search.candidates) == 36
    assert len({candidate.candidate_id for candidate in search.candidates}) == 36


def test_m4b_candidate_exact_5km(search) -> None:
    for candidate in search.candidates:
        west, south, east, north = candidate.bounds_projected
        assert east - west == CANDIDATE_SIZE_M
        assert north - south == CANDIDATE_SIZE_M


def test_m4b_candidate_area(search) -> None:
    polygons = [shape(candidate.geometry_projected) for candidate in search.candidates]
    assert all(polygon.area == 25_000_000 for polygon in polygons)
    assert unary_union(polygons).area == shape(search.geometry_projected).area
    assert sum(polygon.area for polygon in polygons) == unary_union(polygons).area


def test_m4b_candidate_250m_divisibility(search) -> None:
    assert CANDIDATE_SIZE_M % 250 == 0
    assert all(candidate.future_grid_count == 400 for candidate in search.candidates)
    assert all(candidate.coarse_grid_count == 25 for candidate in search.candidates)


def test_m4b_crs_roundtrip(search) -> None:
    candidate = search.candidates[0]
    transformer = Transformer.from_crs(
        "EPSG:4326", search.projected_crs, always_xy=True
    )
    roundtripped = transform(transformer.transform, shape(candidate.geometry_wgs84))
    assert roundtripped.hausdorff_distance(shape(candidate.geometry_projected)) < 0.001


def test_m4b_refinement_offsets(search) -> None:
    source = search.candidates[14]
    refined = build_refinement_candidates([source], search)
    source_centroid = shape(source.geometry_projected).centroid
    offsets = {
        (
            round(shape(candidate.geometry_projected).centroid.x - source_centroid.x),
            round(shape(candidate.geometry_projected).centroid.y - source_centroid.y),
        )
        for candidate in refined
    }
    assert offsets == {
        (0, 0),
        (REFINEMENT_OFFSET_M, 0),
        (-REFINEMENT_OFFSET_M, 0),
        (0, REFINEMENT_OFFSET_M),
        (0, -REFINEMENT_OFFSET_M),
        (REFINEMENT_OFFSET_M, REFINEMENT_OFFSET_M),
        (REFINEMENT_OFFSET_M, -REFINEMENT_OFFSET_M),
        (-REFINEMENT_OFFSET_M, REFINEMENT_OFFSET_M),
        (-REFINEMENT_OFFSET_M, -REFINEMENT_OFFSET_M),
    }


def test_m4b_candidate_deduplication(search) -> None:
    candidate = search.candidates[0]
    duplicate = candidate.model_copy(
        update={"candidate_id": "M4B-B-DUPLICATE", "source_candidate_ids": ["duplicate"]}
    )
    deduplicated = deduplicate_candidates([candidate, duplicate])
    assert len(deduplicated) == 1
    assert deduplicated[0].source_candidate_ids == [candidate.candidate_id, "duplicate"]
