import pytest

from app.tools.worldpop.api_backend import parse_agesex_result


def sample_result() -> dict:
    codes = ["00", "01", "05", "10", "15", "20", "25", "30", "35", "40", "45", "50", "55", "60", "65", "70", "75", "80", "85", "90"]
    rows = [
        {"class": code, "age": code, "male": 2.0, "female": 3.0}
        for code in codes
    ]
    return {
        "agesex_pyramid": rows,
        "total_population": 100.0,
        "data_source": "WorldPop offline contract sample",
    }


def test_agesex_parsing_and_age_aggregation() -> None:
    total, child, elderly, source, by_code = parse_agesex_result(sample_result())
    assert total == 100
    assert child == 20
    assert elderly == 30
    assert source == "WorldPop offline contract sample"
    assert by_code["00"] == 5


def test_parser_accepts_non_padded_numeric_classes() -> None:
    payload = sample_result()
    payload["agesex_pyramid"][0]["class"] = 0
    _, _, _, _, by_code = parse_agesex_result(payload)
    assert by_code["00"] == 5


def test_population_nonnegative() -> None:
    payload = sample_result()
    payload["agesex_pyramid"][0]["male"] = -10
    with pytest.raises(ValueError, match="cannot be negative"):
        parse_agesex_result(payload)


def test_missing_required_age_class_fails_closed() -> None:
    payload = sample_result()
    payload["agesex_pyramid"] = payload["agesex_pyramid"][:-1]
    with pytest.raises(ValueError, match="missing required age classes"):
        parse_agesex_result(payload)

