import pandas as pd
import pytest

from datalint.utils.io import (
    aggregate_chunked_results,
    load_dataset,
    validate_large_dataset,
    validate_path,
)


def test_load_csv(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("a,b\n1,x\n2,y\n", encoding="utf-8")
    df = load_dataset(str(path))
    assert list(df.columns) == ["a", "b"]
    assert len(df) == 2


def test_load_csv_with_chunksize(tmp_path):
    path = tmp_path / "data.csv"
    pd.DataFrame({"a": range(5)}).to_csv(path, index=False)
    chunks = list(load_dataset(str(path), chunksize=2))
    assert [len(c) for c in chunks] == [2, 2, 1]


def test_load_excel(tmp_path):
    pytest.importorskip("openpyxl")
    path = tmp_path / "data.xlsx"
    pd.DataFrame({"a": [1, 2], "b": ["x", "y"]}).to_excel(path, index=False)
    df = load_dataset(str(path))
    assert len(df) == 2


def test_unsupported_extension(tmp_path):
    path = tmp_path / "data.txt"
    path.write_text("hello", encoding="utf-8")
    with pytest.raises(IOError):
        load_dataset(str(path))


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_dataset(str(tmp_path / "missing.csv"))


def test_validate_path_resolves(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("a\n1\n", encoding="utf-8")
    assert validate_path(str(path)) == path.resolve()


def test_validate_large_dataset_and_aggregate(capsys):
    chunks = [
        pd.DataFrame({"a": [1, 2]}),
        pd.DataFrame({"a": [3, 4]}),
    ]

    def validation_func(chunk):
        return {
            "passed": bool(len(chunk) > 0),
            "issues": {"missing": 1},
            "recommendations": ["fix it"],
        }

    aggregated = validate_large_dataset(iter(chunks), validation_func)
    assert aggregated["passed"] is True
    assert aggregated["issues"]["missing"] == 2
    assert aggregated["recommendations"] == ["fix it"]
    assert aggregated["chunks_processed"] == 2
    assert "Processed 4 rows" in capsys.readouterr().out


def test_aggregate_chunked_results_empty():
    assert aggregate_chunked_results([]) == {
        "passed": True,
        "issues": {},
        "recommendations": [],
    }


def test_aggregate_chunked_results_merges_failures():
    results = [
        {"passed": True, "issues": {"a": 2}, "recommendations": ["r1"]},
        {"passed": False, "issues": {"a": 3, "b": "x"}, "recommendations": ["r1", "r2"]},
    ]
    aggregated = aggregate_chunked_results(results)
    assert aggregated["passed"] is False
    assert aggregated["issues"] == {"a": 5, "b": "x"}
    assert aggregated["recommendations"] == ["r1", "r2"]
