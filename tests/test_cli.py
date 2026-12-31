from __future__ import annotations

import json

import pytest

from phykit.cli import main


def test_free_fall_cli(capsys):
    assert main(["free-fall", "--height", "4.9"]) == 0
    out = capsys.readouterr().out
    assert "t = 1 s" in out


def test_ohm_cli(capsys):
    assert main(["ohm", "--voltage", "12", "--resistance", "4"]) == 0
    assert "I = 3 A" in capsys.readouterr().out


def test_resistors_cli(capsys):
    assert main(["resistors", "--mode", "parallel", "6", "3"]) == 0
    assert "R = 2 Ω" in capsys.readouterr().out


def test_collision_cli(capsys):
    code = main(["collision", "--m1", "1", "--v1", "4", "--m2", "1", "--v2", "0"])
    assert code == 0
    out = capsys.readouterr().out
    assert "v1' = 0 m/s" in out
    assert "v2' = 4 m/s" in out


def test_missing_required_argument_exits():
    with pytest.raises(SystemExit):
        main(["ohm", "--voltage", "12"])


def test_coulomb_cli(capsys):
    assert main(["coulomb", "--q1", "1e-6", "--q2", "1e-6", "--distance", "1"]) == 0
    assert "F = 0.00899 N" in capsys.readouterr().out


def test_efield_cli(capsys):
    assert main(["efield", "--charge", "2e-6", "--distance", "0.5"]) == 0
    assert "E =" in capsys.readouterr().out


def test_capacitor_cli(capsys):
    code = main(["capacitor", "--area", "0.01", "--distance", "0.001", "--epsilon-r", "4"])
    assert code == 0
    assert "C =" in capsys.readouterr().out


def test_plot_cli_writes_file(tmp_path, capsys):
    out = tmp_path / "vt.svg"
    code = main(
        ["plot", "--kind", "vt", "--v0", "0", "--a", "2", "--t", "5", "--out", str(out)]
    )
    assert code == 0
    assert out.exists()
    assert out.read_text(encoding="utf-8").startswith("<svg")
    assert "已写入" in capsys.readouterr().out


def test_plot_cli_prints_svg(capsys):
    assert main(["plot", "--kind", "sine", "--amplitude", "2", "--frequency", "1"]) == 0
    assert "<svg" in capsys.readouterr().out


def test_plot_cli_missing_argument(capsys):
    assert main(["plot", "--kind", "vt", "--v0", "0"]) == 2
    assert "缺少参数" in capsys.readouterr().err


def test_plot_cli_invalid_value(capsys):
    assert main(["plot", "--kind", "projectile", "--v0", "20", "--angle", "120"]) == 2
    assert "参数错误" in capsys.readouterr().err


def test_ampere_cli(capsys):
    assert main(["ampere", "--b", "0.5", "--current", "2", "--length", "0.3"]) == 0
    assert "F = 0.3 N" in capsys.readouterr().out


def test_lorentz_cli(capsys):
    code = main(["lorentz", "--charge", "1.6e-19", "--velocity", "1e6", "--b", "0.5"])
    assert code == 0
    assert "F = 8e-14 N" in capsys.readouterr().out


def test_faraday_cli(capsys):
    code = main(["faraday", "--turns", "100", "--delta-flux", "0.02", "--delta-t", "0.1"])
    assert code == 0
    assert "E = 20 V" in capsys.readouterr().out


def test_boyle_cli(capsys):
    code = main(["boyle", "--p1", "1e5", "--v1", "2", "--v2", "1"])
    assert code == 0
    assert "p2 = 2e+05 Pa" in capsys.readouterr().out


def test_ideal_gas_cli(capsys):
    code = main(
        ["ideal-gas", "--pressure", "101325", "--volume", "0.0224", "--temperature", "273.15"]
    )
    assert code == 0
    assert "n = 0.9994 mol" in capsys.readouterr().out


def test_ideal_gas_cli_missing_argument():
    with pytest.raises(SystemExit):
        main(["ideal-gas", "--pressure", "101325"])


def test_snell_cli(capsys):
    assert main(["snell", "--n1", "1", "--theta", "30", "--n2", "1.5"]) == 0
    assert "θ2 = 19.47 °" in capsys.readouterr().out


def test_lens_cli(capsys):
    code = main(["lens", "--f", "0.1", "--u", "0.3"])
    assert code == 0
    out = capsys.readouterr().out
    assert "v = 0.15 m" in out
    assert "m = 0.5" in out


def test_lens_cli_invalid_value(capsys):
    # 物距等于焦距不成像，统一按参数错误处理（退出码 2）
    assert main(["lens", "--f", "0.1", "--u", "0.1"]) == 2
    assert "参数错误" in capsys.readouterr().err


def test_pendulum_cli(capsys):
    assert main(["pendulum", "--length", "1"]) == 0
    assert capsys.readouterr().out == "单摆周期 T = 2.007 s\n"


def test_pendulum_invalid_length(capsys):
    assert main(["pendulum", "--length", "0", "--json"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "摆长" in captured.err


def _json_line(capsys):
    out = capsys.readouterr().out
    return json.loads(out)


def test_plot_json_prints_the_svg_as_the_result(capsys):
    assert main(["plot", "--kind", "sine", "--amplitude", "2", "--frequency", "1", "--json"]) == 0
    payload = _json_line(capsys)
    assert payload["command"] == "plot"
    assert payload["result"]["svg"].startswith("<svg")


def test_json_output_is_one_parseable_line(capsys):
    assert main(["ohm", "--voltage", "12", "--resistance", "4", "--json"]) == 0
    assert _json_line(capsys) == {"command": "ohm", "result": {"current_A": 3.0}}


def test_json_output_keeps_full_precision(capsys):
    assert main(["ohm", "--voltage", "10", "--resistance", "3", "--json"]) == 0
    payload = _json_line(capsys)
    # 文本输出保留 4 位有效数字，JSON 不走 _fmt
    assert payload["result"]["current_A"] == pytest.approx(10 / 3, rel=0, abs=1e-12)
    assert str(payload["result"]["current_A"]).startswith("3.3333333333333335")


def test_json_covers_every_subcommand(capsys):
    cases = [
        (["free-fall", "--height", "4.9"], {"time_s", "speed_mps"}),
        (["uniform", "--v0", "1", "--a", "2", "--t", "3"], {"velocity_mps", "displacement_m"}),
        (["projectile", "--v0", "10", "--angle", "45"], {"range_m", "height_m", "flight_time_s"}),
        (["power", "--voltage", "12", "--resistance", "4"], {"power_W"}),
        (["resistors", "6", "3"], {"resistance_ohm"}),
        (["coulomb", "--q1", "1e-6", "--q2", "1e-6", "--distance", "1"], {"force_N"}),
        (["efield", "--charge", "2e-6", "--distance", "0.5"], {"field_N_per_C"}),
        (["capacitor", "--area", "0.01", "--distance", "0.001"], {"capacitance_F"}),
        (["ke", "--mass", "2", "--velocity", "3"], {"energy_J"}),
        (["pe", "--mass", "2", "--height", "3"], {"energy_J"}),
        (["collision", "--m1", "1", "--v1", "4", "--m2", "1", "--v2", "0"], {"v1_after_mps", "v2_after_mps"}),
        (
            ["collision", "--m1", "1", "--v1", "4", "--m2", "1", "--v2", "0", "--type", "inelastic"],
            {"velocity_mps", "energy_lost_J"},
        ),
        (["ampere", "--b", "0.5", "--current", "2", "--length", "0.3"], {"force_N"}),
        (["lorentz", "--charge", "1.6e-19", "--velocity", "1e6", "--b", "0.5"], {"force_N"}),
        (["faraday", "--turns", "100", "--delta-flux", "0.02", "--delta-t", "0.1"], {"emf_V"}),
        (["boyle", "--p1", "1e5", "--v1", "2", "--v2", "1"], {"pressure_Pa"}),
        (
            ["ideal-gas", "--pressure", "101325", "--volume", "0.0224", "--temperature", "273.15"],
            {"amount_mol"},
        ),
        (["snell", "--n1", "1", "--theta", "30", "--n2", "1.5"], {"angle2_deg"}),
        (["lens", "--f", "0.1", "--u", "0.3"], {"image_distance_m", "magnification"}),
        (["pendulum", "--length", "1"], {"period_s"}),
    ]
    for argv, keys in cases:
        assert main([*argv, "--json"]) == 0
        payload = _json_line(capsys)
        assert payload["command"] == argv[0]
        assert set(payload["result"]) == keys


def test_text_output_is_unchanged_without_the_flag(capsys):
    assert main(["ohm", "--voltage", "12", "--resistance", "4"]) == 0
    assert capsys.readouterr().out == "电流 I = 3 A\n"
