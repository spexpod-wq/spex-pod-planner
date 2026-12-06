import json

from spex_pod_planner.cli import main


def test_plan_json(capsys):
    rc = main(["plan", "--people", "4", "--call-pods", "2", "--room-w", "8000", "--room-d", "6000", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert data["placed"] == 3 and data["privacy"][0]["band"] == "high"


def test_plan_exit_code_when_it_does_not_fit(capsys):
    rc = main(["plan", "--people", "6", "--room-w", "2000", "--room-d", "2000"])
    assert rc == 2
    assert "Placed 0 of 1" in capsys.readouterr().out


def test_plan_rejects_bad_input(capsys):
    assert main(["plan", "--people", "0", "--room-w", "5000", "--room-d", "5000"]) == 1


def test_layout_writes_svg_and_csv(tmp_path, capsys):
    svg, csv_ = tmp_path / "plan.svg", tmp_path / "plan.csv"
    rc = main(["layout", "--room-w", "6000", "--room-d", "4000", "--models", "spex-two-max",
               "--svg", str(svg), "--csv", str(csv_)])
    assert rc == 0
    assert svg.read_text().startswith("<svg") and "spex-two-max" in csv_.read_text()


def test_recommend_and_list(capsys):
    assert main(["recommend", "--people", "3"]) == 0
    assert "SpeX Four Max" in capsys.readouterr().out
    assert main(["list"]) == 0
    assert main(["recommend", "--people", "9"]) == 1
