from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform

from app.grid import build_pilot_grid


def test_projected_grid_size_and_count() -> None:
    grid = build_pilot_grid()
    assert len(grid.cells) == 100
    assert grid.rows == grid.columns == 10
    assert grid.grid_size_meters == 250
    for cell in grid.cells:
        polygon = shape(cell.geometry_projected)
        west, south, east, north = polygon.bounds
        assert east - west == 250
        assert north - south == 250
        assert cell.area_m2 == 62_500


def test_grid_polygons_do_not_overlap() -> None:
    polygons = [shape(cell.geometry_projected) for cell in build_pilot_grid().cells]
    total_area = sum(polygon.area for polygon in polygons)
    union_area = polygons[0].union(polygons[1])
    for polygon in polygons[2:]:
        union_area = union_area.union(polygon)
    assert union_area.area == total_area


def test_grid_crs_roundtrip() -> None:
    grid = build_pilot_grid()
    cell = grid.cells[0]
    to_projected = Transformer.from_crs(
        "EPSG:4326", grid.projected_crs, always_xy=True
    )
    roundtripped = transform(to_projected.transform, shape(cell.geometry_wgs84))
    original = shape(cell.geometry_projected)
    assert roundtripped.hausdorff_distance(original) < 0.001


def test_utm_crs_is_derived_for_hangzhou_centroid() -> None:
    grid = build_pilot_grid()
    assert grid.projected_crs == "EPSG:32651"
    west, south, east, north = grid.bbox_wgs84
    assert 119 < west < east < 121
    assert 29 < south < north < 31

