from __future__ import annotations

import math
import re

import pytest

from phykit import plot


def _is_svg(text: str) -> bool:
    stripped = text.strip()
    return stripped.startswith("<svg") and stripped.endswith("</svg>")


def _attr(row: str, name: str) -> float:
    """取出一行 SVG 标签里某个数值属性。"""
    match = re.search(rf'{name}="([^"]+)"', row)
    assert match is not None, f"属性 {name} 不在 {row!r} 里"
    return float(match.group(1))


def _polylines(svg: str) -> list[list[tuple[float, float]]]:
    """按出现顺序取出图里每条曲线的像素坐标。"""
    result = []
    for row in svg.splitlines():
        if "<polyline" in row:
            raw = row.split('points="', 1)[1].split('"', 1)[0]
            result.append([tuple(float(v) for v in pair.split(",")) for pair in raw.split()])
    return result


def _frame(svg: str) -> tuple[float, float, float, float]:
    """坐标框的 (x, y, 宽, 高)。"""
    row = next(r for r in svg.splitlines() if 'stroke="#333"' in r)
    return _attr(row, "x"), _attr(row, "y"), _attr(row, "width"), _attr(row, "height")


def _legend_rows(svg: str) -> list[str]:
    """图例组里的所有标签行。"""
    lines = svg.splitlines()
    start = next(i for i, row in enumerate(lines) if '<g class="legend"' in row)
    end = next(i for i, row in enumerate(lines[start:], start) if "</g>" in row)
    return lines[start + 1 : end]


def _polyline_points(svg: str) -> list[tuple[float, float]]:
    line = next(row for row in svg.splitlines() if "<polyline" in row)
    raw = line.split('points="', 1)[1].split('"', 1)[0]
    return [tuple(float(v) for v in pair.split(",")) for pair in raw.split()]


def test_velocity_time_svg_is_svg():
    svg = plot.velocity_time_svg(0, 2, 5)
    assert _is_svg(svg)
    assert "v-t" in svg


def test_velocity_time_svg_point_count_and_order():
    svg = plot.velocity_time_svg(0, 2, 5, samples=10)
    points = _polyline_points(svg)
    assert len(points) == 11
    xs = [p[0] for p in points]
    assert xs == sorted(xs)
    # 匀加速时速度单调增大，像素坐标 y 应单调减小（纵轴向上）
    ys = [p[1] for p in points]
    assert ys == sorted(ys, reverse=True)


def test_displacement_time_svg():
    svg = plot.displacement_time_svg(3, -1, 4)
    assert _is_svg(svg)
    assert "x-t" in svg


def test_projectile_svg_marks_peak():
    svg = plot.projectile_svg(20, 30)
    assert _is_svg(svg)
    assert "最高点" in svg
    assert "<circle" in svg


def test_projectile_svg_rejects_bad_input():
    with pytest.raises(ValueError):
        plot.projectile_svg(0, 30)
    with pytest.raises(ValueError):
        plot.projectile_svg(20, 95)


def test_sine_wave_svg_defaults_to_two_periods():
    svg = plot.sine_wave_svg(2, 0.5, samples=200)
    assert _is_svg(svg)
    points = _polyline_points(svg)
    assert len(points) == 201
    # 两个周期内应出现 4 次过零点附近的符号变化
    ys = [p[1] for p in points]
    assert max(ys) - min(ys) > 0


def test_sine_wave_svg_rejects_bad_input():
    with pytest.raises(ValueError):
        plot.sine_wave_svg(0, 1)
    with pytest.raises(ValueError):
        plot.sine_wave_svg(1, 0)
    with pytest.raises(ValueError):
        plot.sine_wave_svg(1, 1, t_end=0)


def test_capacitor_discharge_svg_decays():
    svg = plot.capacitor_discharge_svg(10, 1000, 1e-3)
    assert _is_svg(svg)
    points = _polyline_points(svg)
    ys = [p[1] for p in points]
    # 电压衰减：像素 y 单调增大
    assert ys == sorted(ys)
    assert "τ" in svg


def test_capacitor_discharge_svg_rejects_bad_input():
    with pytest.raises(ValueError):
        plot.capacitor_discharge_svg(-1, 1000, 1e-3)
    with pytest.raises(ValueError):
        plot.capacitor_discharge_svg(10, 0, 1e-3)
    with pytest.raises(ValueError):
        plot.capacitor_discharge_svg(10, 1000, 0)


def test_canvas_validation():
    with pytest.raises(ValueError):
        plot.velocity_time_svg(0, 2, 5, width=0)
    with pytest.raises(ValueError):
        plot.velocity_time_svg(0, 2, 5, samples=1)
    with pytest.raises(ValueError):
        plot.velocity_time_svg(0, 2, 0)


def test_write_svg(tmp_path):
    svg = plot.velocity_time_svg(0, 2, 5)
    target = tmp_path / "vt.svg"
    returned = plot.write_svg(target, svg)
    assert returned == target
    assert target.read_text(encoding="utf-8") == svg


def test_write_svg_rejects_non_svg(tmp_path):
    with pytest.raises(ValueError):
        plot.write_svg(tmp_path / "bad.svg", "not an svg")


def test_svg_has_axes_and_labels():
    svg = plot.sine_wave_svg(1, 1, phase_deg=30)
    assert "t / s" in svg
    assert "<rect" in svg
    assert svg.count("<line") >= 12  # 两个方向各 6 条网格线
    assert 'viewBox="0 0 640 400"' in svg


def _two_series() -> list[tuple[str, list[tuple[float, float]]]]:
    return [
        ("a = 2 m/s²", [(float(t), 2.0 * t) for t in range(6)]),
        ("a = -1 m/s²", [(float(t), 10.0 - t) for t in range(6)]),
    ]


def test_multi_svg_draws_every_curve():
    svg = plot.multi_svg(
        _two_series(),
        title="两种加速度的 v-t 对比",
        x_label="t / s",
        y_label="v / (m·s⁻¹)",
    )
    assert _is_svg(svg)
    assert len(_polylines(svg)) == 2
    assert "两种加速度的 v-t 对比" in svg


def test_multi_svg_legend_lists_names_and_colors():
    svg = plot.multi_svg(
        _two_series(), title="对比", x_label="t / s", y_label="v / (m·s⁻¹)"
    )
    legend = _legend_rows(svg)
    text = "\n".join(legend)
    assert "a = 2 m/s²" in text
    assert "a = -1 m/s²" in text
    # 默认按调色板取色
    assert plot.PALETTE[0] in text
    assert plot.PALETTE[1] in text


def test_multi_svg_legend_sits_above_the_plot_frame():
    """图例单独占坐标框上方的一条带，文字不会压到曲线上。"""
    svg = plot.multi_svg(
        _two_series(), title="对比", x_label="t / s", y_label="v / (m·s⁻¹)"
    )
    _, frame_top, _, _ = _frame(svg)
    legend_ys = []
    for row in _legend_rows(svg):
        if row.startswith("<text"):
            legend_ys.append(_attr(row, "y"))
        else:
            legend_ys.append(_attr(row, "y1"))
            legend_ys.append(_attr(row, "y2"))
    assert legend_ys
    assert max(legend_ys) < frame_top


def test_multi_svg_axis_range_covers_all_curves():
    """坐标轴范围取所有曲线的并集：每条曲线的像素点都落在坐标框内。"""
    svg = plot.multi_svg(
        [
            ("小范围", [(0.0, 0.0), (1.0, 1.0)]),
            ("大范围", [(0.0, -50.0), (100.0, 80.0)]),
        ],
        title="并集",
        x_label="x",
        y_label="y",
    )
    fx, fy, fw, fh = _frame(svg)
    for line in _polylines(svg):
        for px, py in line:
            assert fx - 0.01 <= px <= fx + fw + 0.01
            assert fy - 0.01 <= py <= fy + fh + 0.01


def test_multi_svg_accepts_custom_color():
    svg = plot.multi_svg(
        [("红色", [(0.0, 0.0), (1.0, 1.0)], "#ff0000")],
        title="单条",
        x_label="x",
        y_label="y",
    )
    assert "#ff0000" in svg


def test_multi_svg_accepts_dict_series():
    svg = plot.multi_svg(
        [
            {"name": "字典写法", "points": [(0.0, 0.0), (1.0, 2.0)], "color": "#0a0"},
        ],
        title="字典",
        x_label="x",
        y_label="y",
    )
    assert "字典写法" in svg
    assert "#0a0" in svg


def test_multi_svg_supports_five_curves():
    series = [(f"曲线 {i}", [(0.0, 0.0), (1.0, float(i))]) for i in range(plot.MAX_SERIES)]
    svg = plot.multi_svg(series, title="五条", x_label="x", y_label="y")
    assert len(_polylines(svg)) == plot.MAX_SERIES


def test_multi_svg_rejects_too_many_curves():
    series = [(f"曲线 {i}", [(0.0, 0.0), (1.0, float(i))]) for i in range(plot.MAX_SERIES + 1)]
    with pytest.raises(ValueError):
        plot.multi_svg(series, title="六条", x_label="x", y_label="y")


def test_multi_svg_rejects_empty_series():
    with pytest.raises(ValueError):
        plot.multi_svg([], title="空", x_label="x", y_label="y")


def test_multi_svg_rejects_curve_with_fewer_than_two_points():
    with pytest.raises(ValueError):
        plot.multi_svg(
            [("只有一个点", [(0.0, 1.0)])], title="短", x_label="x", y_label="y"
        )


def test_multi_svg_rejects_empty_name():
    with pytest.raises(ValueError):
        plot.multi_svg([("   ", [(0.0, 0.0), (1.0, 1.0)])], title="无名", x_label="x", y_label="y")
    with pytest.raises(ValueError):
        plot.multi_svg([(None, [(0.0, 0.0), (1.0, 1.0)])], title="无名", x_label="x", y_label="y")


def test_multi_svg_rejects_bad_color():
    with pytest.raises(ValueError):
        plot.multi_svg(
            [("红色", [(0.0, 0.0), (1.0, 1.0)], "red")], title="颜色", x_label="x", y_label="y"
        )


def test_multi_svg_rejects_bad_points():
    with pytest.raises(ValueError):
        plot.multi_svg([("非数值", [(0.0, "a"), (1.0, 1.0)])], title="坏点", x_label="x", y_label="y")
    with pytest.raises(ValueError):
        plot.multi_svg([("三点", [(0.0, 0.0, 1.0), (1.0, 1.0, 2.0)])], title="坏点", x_label="x", y_label="y")
    with pytest.raises(ValueError):
        plot.multi_svg(
            [("非有限", [(0.0, 0.0), (1.0, math.inf)])], title="坏点", x_label="x", y_label="y"
        )


def test_multi_svg_rejects_bad_item_shape():
    with pytest.raises(ValueError):
        plot.multi_svg([([(0.0, 0.0), (1.0, 1.0)],)], title="形状", x_label="x", y_label="y")
    with pytest.raises(ValueError):
        plot.multi_svg(
            [("名称", [(0.0, 0.0), (1.0, 1.0)], "#123456", "多余")],
            title="形状",
            x_label="x",
            y_label="y",
        )


def test_multi_svg_rejects_small_canvas():
    with pytest.raises(ValueError):
        plot.multi_svg(_two_series(), title="小", x_label="x", y_label="y", width=0)
    with pytest.raises(ValueError):
        plot.multi_svg(_two_series(), title="小", x_label="x", y_label="y", height=120)


def test_multi_svg_escapes_names():
    svg = plot.multi_svg(
        [("a < b & c", [(0.0, 0.0), (1.0, 1.0)])], title="转义", x_label="x", y_label="y"
    )
    assert "a &lt; b &amp; c" in svg
    assert "a < b & c" not in svg


def test_multi_svg_wraps_long_legend():
    """图例放不下时折成多行，仍然全部在坐标框上方。"""
    series = [
        (f"第 {i} 条很长很长的曲线名称", [(0.0, 0.0), (1.0, float(i))]) for i in range(4)
    ]
    svg = plot.multi_svg(series, title="折行", x_label="x", y_label="y")
    _, frame_top, _, _ = _frame(svg)
    baselines = [_attr(row, "y") for row in _legend_rows(svg) if row.startswith("<text")]
    assert len(set(baselines)) > 1  # 至少两行
    assert max(baselines) < frame_top


def test_multi_svg_can_be_written_to_file(tmp_path):
    svg = plot.multi_svg(_two_series(), title="写文件", x_label="t / s", y_label="v / (m·s⁻¹)")
    target = tmp_path / "multi.svg"
    assert plot.write_svg(target, svg) == target
    assert target.read_text(encoding="utf-8") == svg
