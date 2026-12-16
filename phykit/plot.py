"""可视化：把物理过程画成 SVG 图（纯标准库，零第三方依赖）。

所有绘图函数都返回一段完整的 SVG 文本（以 ``<svg`` 开头、``</svg`` 结尾），
用 :func:`write_svg` 存成 ``.svg`` 文件后，双击即可在浏览器里打开。

坐标系：横轴向右为正，纵轴向上为正，原点 (0, 0) 一定落在图内。
单条曲线用 :func:`velocity_time_svg` 等函数；需要把几个过程画进同一坐标系对比时用
:func:`multi_svg`，它支持 1–5 条曲线并在坐标框上方显示图例。
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from . import kinematics

#: 默认画布宽度（像素）
DEFAULT_WIDTH = 640
#: 默认画布高度（像素）
DEFAULT_HEIGHT = 400
#: 画布四周留白（像素）
MARGIN = 60
#: 单曲线图的曲线颜色
DEFAULT_COLOR = "#1f77b4"
#: 多曲线图依次使用的颜色
PALETTE = ("#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd")
#: 一张图最多叠加的曲线条数
MAX_SERIES = 5

_FONT = "system-ui, -apple-system, 'Segoe UI', 'Microsoft YaHei', sans-serif"
_HEX_COLOR = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})")


def _fmt(value: float) -> str:
    """把数值格式化成最多 3 位有效数字的短字符串。"""
    return f"{value:.3g}"


def _escape(text: str) -> str:
    """转义 XML 文本节点里的特殊字符。"""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _check_canvas(width: int, height: int, samples: int) -> None:
    if width <= 0 or height <= 0:
        raise ValueError("画布宽高必须大于 0")
    if samples < 2:
        raise ValueError("采样点数 samples 至少为 2")


def _range_with_zero(lo: float, hi: float) -> tuple[float, float]:
    """把数据范围扩展到包含 0，并留 5% 余量。"""
    lo = min(lo, 0.0)
    hi = max(hi, 0.0)
    if hi - lo < 1e-12:
        hi = lo + 1.0
    pad = (hi - lo) * 0.05
    return lo - pad, hi + pad


def _text_width(text: str) -> float:
    """估算文本像素宽度：中日韩字符按 12px，其余按 7px。"""
    return sum(12.0 if ord(ch) > 0x2E80 else 7.0 for ch in text)


def _legend_rows(
    legend: list[tuple[str, str]], plot_w: float
) -> list[list[tuple[str, str, float]]]:
    """把图例条目按估算宽度折行，返回每行的 (名称, 颜色, 行内 x 偏移)。"""
    rows: list[list[tuple[str, str, float]]] = []
    current: list[tuple[str, str, float]] = []
    x = 0.0
    for name, color in legend:
        item_w = 26.0 + _text_width(name)
        if current and x + item_w > plot_w:
            rows.append(current)
            current = []
            x = 0.0
        current.append((name, color, x))
        x += item_w + 14.0
    if current:
        rows.append(current)
    return rows


def _render(
    curves: list[tuple[str, list[tuple[float, float]]]],
    *,
    title: str,
    x_label: str,
    y_label: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    markers: list[tuple[float, float, str]] | None = None,
    legend: list[tuple[str, str]] | None = None,
) -> str:
    """把一组 (颜色, 数据点) 曲线渲染成 SVG 文本。

    :param curves: 每条曲线为 ``(颜色, [(x, y), ...])``
    :param legend: 图例条目 ``[(名称, 颜色), ...]``，给出时在坐标框上方留出图例带，
        图例文字因此不会压到曲线上
    """
    if not curves:
        raise ValueError("没有可绘制的数据点")

    xs = [p[0] for _, points in curves for p in points]
    ys = [p[1] for _, points in curves for p in points]
    x_lo, x_hi = _range_with_zero(min(xs), max(xs))
    y_lo, y_hi = _range_with_zero(min(ys), max(ys))

    plot_w = width - 2 * MARGIN
    if plot_w <= 0:
        raise ValueError("画布太小，放不下坐标轴")

    rows = _legend_rows(legend, plot_w) if legend else []
    top = MARGIN + (len(rows) * 20 + 4 if rows else 0)
    plot_h = height - top - MARGIN
    if plot_h <= 0:
        raise ValueError("画布太小，放不下坐标轴")

    def sx(x: float) -> float:
        return MARGIN + (x - x_lo) / (x_hi - x_lo) * plot_w

    def sy(y: float) -> float:
        return top + plot_h - (y - y_lo) / (y_hi - y_lo) * plot_h

    ticks = 5
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{_FONT}">',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="{width / 2:.1f}" y="30" text-anchor="middle" font-size="16" '
        f'fill="#222">{_escape(title)}</text>',
    ]

    if rows:
        parts.append('<g class="legend" font-size="12" fill="#222">')
        for row_index, row in enumerate(rows):
            baseline = 48 + row_index * 20
            for name, color, dx in row:
                lx = MARGIN + dx
                parts.append(
                    f'<line x1="{lx:.2f}" y1="{baseline - 4:.2f}" '
                    f'x2="{lx + 18:.2f}" y2="{baseline - 4:.2f}" '
                    f'stroke="{color}" stroke-width="2.5"/>'
                )
                parts.append(f'<text x="{lx + 24:.2f}" y="{baseline:.2f}">{_escape(name)}</text>')
        parts.append("</g>")

    for i in range(ticks + 1):
        xv = x_lo + (x_hi - x_lo) * i / ticks
        px = sx(xv)
        parts.append(
            f'<line x1="{px:.2f}" y1="{top}" x2="{px:.2f}" y2="{top + plot_h}" '
            f'stroke="#e6e6e6" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{px:.2f}" y="{top + plot_h + 20}" text-anchor="middle" '
            f'font-size="12" fill="#555">{_escape(_fmt(xv))}</text>'
        )

    for i in range(ticks + 1):
        yv = y_lo + (y_hi - y_lo) * i / ticks
        py = sy(yv)
        parts.append(
            f'<line x1="{MARGIN}" y1="{py:.2f}" x2="{MARGIN + plot_w}" y2="{py:.2f}" '
            f'stroke="#e6e6e6" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{MARGIN - 8}" y="{py + 4:.2f}" text-anchor="end" '
            f'font-size="12" fill="#555">{_escape(_fmt(yv))}</text>'
        )

    parts.append(
        f'<rect x="{MARGIN}" y="{top}" width="{plot_w}" height="{plot_h}" '
        f'fill="none" stroke="#333" stroke-width="1.5"/>'
    )
    parts.append(
        f'<text x="{MARGIN + plot_w / 2:.1f}" y="{height - 14}" text-anchor="middle" '
        f'font-size="13" fill="#222">{_escape(x_label)}</text>'
    )
    cy = top + plot_h / 2
    parts.append(
        f'<text x="20" y="{cy:.1f}" text-anchor="middle" font-size="13" fill="#222" '
        f'transform="rotate(-90 20 {cy:.1f})">{_escape(y_label)}</text>'
    )

    for color, points in curves:
        polyline = " ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in points)
        parts.append(
            f'<polyline points="{polyline}" fill="none" stroke="{color}" '
            f'stroke-width="2.5" stroke-linejoin="round"/>'
        )

    for mx, my, label in markers or []:
        px, py = sx(mx), sy(my)
        parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="4" fill="#d62728"/>')
        ly = py - 8
        if ly < top + 14:  # 贴近上边框时把标注挪到点的下方，避免压住标题
            ly = py + 18
        parts.append(
            f'<text x="{px + 8:.2f}" y="{ly:.2f}" font-size="12" '
            f'fill="#d62728">{_escape(label)}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)


def velocity_time_svg(
    v0: float,
    a: float,
    t: float,
    *,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    samples: int = 100,
) -> str:
    """匀变速直线运动的 v-t 图。

    :param v0: 初速度，单位 m/s
    :param a: 加速度，单位 m/s^2
    :param t: 时间范围（必须大于 0），单位 s
    :param width: 画布宽度，单位像素
    :param height: 画布高度，单位像素
    :param samples: 采样段数（至少 2），越大曲线越平滑
    :returns: SVG 文本
    """
    if t <= 0:
        raise ValueError("时间 t 必须大于 0")
    _check_canvas(width, height, samples)
    points = [
        (t * i / samples, kinematics.final_velocity(v0, a, t * i / samples))
        for i in range(samples + 1)
    ]
    return _render(
        [(DEFAULT_COLOR, points)],
        title=f"v-t 图：v0 = {_fmt(v0)} m/s，a = {_fmt(a)} m/s²",
        x_label="t / s",
        y_label="v / (m·s⁻¹)",
        width=width,
        height=height,
    )


def displacement_time_svg(
    v0: float,
    a: float,
    t: float,
    *,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    samples: int = 100,
) -> str:
    """匀变速直线运动的 x-t 图。

    :param v0: 初速度，单位 m/s
    :param a: 加速度，单位 m/s^2
    :param t: 时间范围（必须大于 0），单位 s
    :param width: 画布宽度，单位像素
    :param height: 画布高度，单位像素
    :param samples: 采样段数（至少 2）
    :returns: SVG 文本
    """
    if t <= 0:
        raise ValueError("时间 t 必须大于 0")
    _check_canvas(width, height, samples)
    points = [
        (t * i / samples, kinematics.displacement(v0, a, t * i / samples))
        for i in range(samples + 1)
    ]
    return _render(
        [(DEFAULT_COLOR, points)],
        title=f"x-t 图：v0 = {_fmt(v0)} m/s，a = {_fmt(a)} m/s²",
        x_label="t / s",
        y_label="x / m",
        width=width,
        height=height,
    )


def projectile_svg(
    v0: float,
    theta_deg: float,
    *,
    g: float = kinematics.G,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    samples: int = 120,
) -> str:
    """斜抛运动的轨迹图（落回同一高度），并标出最高点。

    :param v0: 初速度大小（必须大于 0），单位 m/s
    :param theta_deg: 抛射角，需在 (0, 90) 度之间
    :param g: 重力加速度，单位 m/s^2
    :param width: 画布宽度，单位像素
    :param height: 画布高度，单位像素
    :param samples: 采样段数（至少 2）
    :returns: SVG 文本
    """
    if v0 <= 0:
        raise ValueError("初速度大小必须大于 0")
    if not 0 < theta_deg < 90:
        raise ValueError("抛射角需在 (0, 90) 度之间")
    _check_canvas(width, height, samples)
    total = kinematics.projectile_flight_time(v0, theta_deg, g)
    points = [
        kinematics.projectile_position(v0, theta_deg, total * i / samples, g)
        for i in range(samples + 1)
    ]
    peak_t = total / 2
    peak_x, peak_y = kinematics.projectile_position(v0, theta_deg, peak_t, g)
    return _render(
        [(DEFAULT_COLOR, points)],
        title=f"斜抛轨迹：v0 = {_fmt(v0)} m/s，θ = {_fmt(theta_deg)}°",
        x_label="x / m",
        y_label="y / m",
        width=width,
        height=height,
        markers=[(peak_x, peak_y, f"最高点 H = {_fmt(peak_y)} m")],
    )


def sine_wave_svg(
    amplitude: float,
    frequency: float,
    *,
    phase_deg: float = 0.0,
    t_end: float | None = None,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    samples: int = 200,
) -> str:
    """简谐振动 / 正弦交流电的 y-t 图：y = A·sin(2π·f·t + φ)。

    :param amplitude: 振幅 A（必须大于 0），单位与纵轴相同
    :param frequency: 频率 f（必须大于 0），单位 Hz
    :param phase_deg: 初相位 φ，单位度
    :param t_end: 时间范围，缺省画两个周期，单位 s
    :param width: 画布宽度，单位像素
    :param height: 画布高度，单位像素
    :param samples: 采样段数（至少 2）
    :returns: SVG 文本
    """
    if amplitude <= 0:
        raise ValueError("振幅必须大于 0")
    if frequency <= 0:
        raise ValueError("频率必须大于 0")
    if t_end is None:
        t_end = 2 / frequency
    if t_end <= 0:
        raise ValueError("时间范围 t_end 必须大于 0")
    _check_canvas(width, height, samples)
    phase = math.radians(phase_deg)
    points = [
        (
            t_end * i / samples,
            amplitude * math.sin(2 * math.pi * frequency * (t_end * i / samples) + phase),
        )
        for i in range(samples + 1)
    ]
    return _render(
        [(DEFAULT_COLOR, points)],
        title=f"正弦图像：A = {_fmt(amplitude)}，f = {_fmt(frequency)} Hz，φ = {_fmt(phase_deg)}°",
        x_label="t / s",
        y_label="y",
        width=width,
        height=height,
    )


def capacitor_discharge_svg(
    u0: float,
    resistance: float,
    capacitance: float,
    *,
    t_end: float | None = None,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    samples: int = 200,
) -> str:
    """电容器经电阻放电的 u-t 图：u = U0·e^(-t/(R·C))。

    :param u0: 初始电压（不能为负），单位 V
    :param resistance: 放电电阻 R（必须大于 0），单位 Ω
    :param capacitance: 电容 C（必须大于 0），单位 F
    :param t_end: 时间范围，缺省画 5 个时间常数，单位 s
    :param width: 画布宽度，单位像素
    :param height: 画布高度，单位像素
    :param samples: 采样段数（至少 2）
    :returns: SVG 文本
    """
    if u0 < 0:
        raise ValueError("初始电压不能为负")
    if resistance <= 0:
        raise ValueError("电阻必须大于 0")
    if capacitance <= 0:
        raise ValueError("电容必须大于 0")
    tau = resistance * capacitance
    if t_end is None:
        t_end = 5 * tau
    if t_end <= 0:
        raise ValueError("时间范围 t_end 必须大于 0")
    _check_canvas(width, height, samples)
    points = [
        (t_end * i / samples, u0 * math.exp(-(t_end * i / samples) / tau))
        for i in range(samples + 1)
    ]
    return _render(
        [(DEFAULT_COLOR, points)],
        title=f"电容器放电：U0 = {_fmt(u0)} V，τ = R·C = {_fmt(tau)} s",
        x_label="t / s",
        y_label="u / V",
        width=width,
        height=height,
        markers=[(tau, u0 * math.exp(-1), f"t = τ 时 u ≈ {_fmt(u0 * math.exp(-1))} V")],
    )


def _normalize_series(series) -> list[tuple[str, str, list[tuple[float, float]]]]:
    """校验并整理 :func:`multi_svg` 的输入，返回 ``[(名称, 颜色, 数据点), ...]``。

    :raises ValueError: 曲线列表为空、超过 :data:`MAX_SERIES` 条、名称为空、
        数据点少于 2 个、数据点不是有限数值、颜色不是十六进制颜色时抛出
    """
    try:
        items = list(series)
    except TypeError:
        raise ValueError("series 必须是曲线列表") from None
    if not items:
        raise ValueError("至少需要 1 条曲线")
    if len(items) > MAX_SERIES:
        raise ValueError(f"最多支持 {MAX_SERIES} 条曲线，当前给了 {len(items)} 条")

    normalized: list[tuple[str, str, list[tuple[float, float]]]] = []
    for index, item in enumerate(items):
        order = f"第 {index + 1} 条曲线"
        if isinstance(item, dict):
            name = item.get("name", "")
            raw_points = item.get("points")
            color = item.get("color")
        else:
            try:
                fields = list(item)
            except TypeError:
                raise ValueError(
                    f"{order}格式不对：应为 (名称, 数据点) 或 (名称, 数据点, 颜色)"
                ) from None
            if len(fields) == 2:
                name, raw_points = fields
                color = None
            elif len(fields) == 3:
                name, raw_points, color = fields
            else:
                raise ValueError(
                    f"{order}格式不对：应为 (名称, 数据点) 或 (名称, 数据点, 颜色)"
                )

        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{order}的名称不能为空")
        name = name.strip()

        try:
            points = [(float(x), float(y)) for x, y in raw_points]
        except (TypeError, ValueError):
            raise ValueError(f"曲线「{name}」的数据点必须是 (x, y) 数值对") from None
        if len(points) < 2:
            raise ValueError(f"曲线「{name}」至少需要 2 个数据点")
        if not all(math.isfinite(x) and math.isfinite(y) for x, y in points):
            raise ValueError(f"曲线「{name}」的数据点必须是有限数值")

        if color is None:
            color = PALETTE[index % len(PALETTE)]
        elif not isinstance(color, str) or not _HEX_COLOR.fullmatch(color.strip()):
            raise ValueError(f"曲线「{name}」的颜色需写成 #rgb 或 #rrggbb 形式")
        else:
            color = color.strip()

        normalized.append((name, color, points))
    return normalized


def multi_svg(
    series,
    *,
    title: str,
    x_label: str,
    y_label: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    markers: list[tuple[float, float, str]] | None = None,
) -> str:
    """把 1–5 条曲线画进同一坐标系，坐标框上方带图例。

    讲题时常要对比两个过程（例如同一坐标系里两种加速度的 v-t 图、
    两个抛射角的轨迹），单曲线函数做不到，用这个函数。

    坐标轴范围取所有曲线数据的并集；图例单独占坐标框上方的一条带，
    所以图例文字不会压到曲线上。

    :param series: 曲线列表，每条写成 ``(名称, 数据点)`` 或 ``(名称, 数据点, 颜色)``，
        也可以写成 ``{"name": ..., "points": ..., "color": ...}``。
        名称不能为空，数据点至少 2 个 ``(x, y)`` 且必须是有限数值；
        颜色省略时按 :data:`PALETTE` 依次取，否则需为 ``#rgb`` / ``#rrggbb``
    :param title: 图标题
    :param x_label: 横轴标签（含单位，例如 ``"t / s"``）
    :param y_label: 纵轴标签（含单位，例如 ``"v / (m·s⁻¹)"``）
    :param width: 画布宽度，单位像素
    :param height: 画布高度，单位像素
    :param markers: 需要标出的点 ``[(x, y, 文字), ...]``
    :returns: SVG 文本
    :raises ValueError: 曲线列表为空、超过 5 条、名称为空、数据点少于 2 个或格式不对时抛出

    示例::

        multi_svg(
            series=[
                ("a = 2 m/s²", [(t, 2 * t) for t in range(6)]),
                ("a = -1 m/s²", [(t, 10 - t) for t in range(6)]),
            ],
            title="两种加速度的 v-t 对比",
            x_label="t / s",
            y_label="v / (m·s⁻¹)",
        )
    """
    _check_canvas(width, height, 2)
    normalized = _normalize_series(series)
    return _render(
        [(color, points) for _, color, points in normalized],
        title=title,
        x_label=x_label,
        y_label=y_label,
        width=width,
        height=height,
        markers=markers,
        legend=[(name, color) for name, color, _ in normalized],
    )


def write_svg(path: str | Path, svg: str) -> Path:
    """把 SVG 文本写入文件，返回写入的路径。

    :param path: 目标文件路径
    :param svg: :mod:`phykit.plot` 中任一绘图函数返回的 SVG 文本
    :raises ValueError: 传入的文本不是 SVG
    """
    if not svg.lstrip().startswith("<svg"):
        raise ValueError("传入的文本不是合法的 SVG")
    target = Path(path)
    target.write_text(svg, encoding="utf-8")
    return target
