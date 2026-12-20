import shutil
from pathlib import Path

import pytest

from geofraud.__main__ import main
from geofraud.loading import DATA_DIR
from geofraud.report import build_analysis


def test_cli_prints_full_report(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main([])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "GEOTECH ACCOUNT-TAKEOVER CASE" in captured.out
    assert "PART 2 - RULE METRICS" in captured.out


def test_cli_sql_mode_prints_only_shared_devices(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["--sql"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "A8:20:66:58:8D:41" in captured.out
    assert "GEOTECH ACCOUNT-TAKEOVER CASE" not in captured.out


def test_cli_writes_output_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(["--output-dir", str(tmp_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Wrote:" in captured.out
    assert (tmp_path / "part1_transaction_evidence.csv").exists()


def test_cli_accepts_a_new_transaction_in_an_alternate_data_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange: copy the case tables and append a new Thao transaction on A8.
    case_dir = tmp_path / "case_with_new_transaction"
    shutil.copytree(DATA_DIR, case_dir)
    with (case_dir / "transactions.csv").open("a", encoding="utf-8") as handle:
        handle.write(
            "22,Thao,2020-09-19 20:45,9000000,Apple,38.897300,-77.037500,"
            "156.33.242.12,A8:20:66:58:8D:41\n"
        )

    # Act
    exit_code = main(["--data-dir", str(case_dir)])
    captured = capsys.readouterr()
    analysis = build_analysis(case_dir)

    # Assert
    assert exit_code == 0
    assert "#22" in captured.out
    assert "(22 rows)" in captured.out
    assert "case_with_new_transaction" in captured.out
    assert len(analysis.transactions) == 22
    assert analysis.shared_devices[0].transaction_ids == (
        2,
        8,
        17,
        18,
        19,
        20,
        22,
    )
    assert analysis.shared_devices[0].transaction_count == 7
