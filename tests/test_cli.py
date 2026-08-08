from pathlib import Path

from clientreport.cli import main


def test_demo_writes_html(tmp_path):
    out = tmp_path / "demo.html"
    code = main(["demo", "-o", str(out), "--no-open"])
    assert code == 0
    assert out.exists()
    assert out.read_text().startswith("<!DOCTYPE html>")


def test_init_scaffolds_config(tmp_path):
    out = tmp_path / "acme.toml"
    code = main(["init", "acme", "-o", str(out)])
    assert code == 0
    text = out.read_text()
    assert 'name = "Acme"' in text
    assert "[[source]]" in text


def test_init_refuses_overwrite(tmp_path):
    out = tmp_path / "acme.toml"
    out.write_text("existing")
    assert main(["init", "acme", "-o", str(out)]) == 1
    assert out.read_text() == "existing"


def test_run_builds_report_from_config(tmp_path):
    cfg = tmp_path / "acme.toml"
    cfg.write_text(
        '[client]\nname = "Acme"\nperiod = "last_7_days"\n'
        '[agency]\nname = "Bright"\n'
        '[[source]]\ntype = "demo"\nflavor = "ga4"\n'
    )
    out = tmp_path / "acme.html"
    code = main(["run", str(cfg), "-o", str(out)])
    assert code == 0
    assert out.exists()


def test_run_missing_config_returns_error():
    assert main(["run", "nope.toml"]) == 1


def test_connectors_lists_sources(capsys):
    assert main(["connectors"]) == 0
    out = capsys.readouterr().out
    assert "ga4" in out and "hubspot" in out and "callrail" in out
