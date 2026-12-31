"""命令行入口：``python -m phykit <子命令>`` 或 ``phykit <子命令>``。"""

from __future__ import annotations

import argparse
import json
import sys

from . import circuits, electromagnetism, energy, gas, kinematics, magnetism, optics, oscillation, plot


def _fmt(value: float, unit: str = "") -> str:
    return f"{value:.4g}{(' ' + unit) if unit else ''}"


def _require(args: argparse.Namespace, names: list[str]) -> None:
    """检查当前子命令所需的参数是否都已给出，缺失则抛 ``ValueError``。"""
    for name in names:
        if getattr(args, name, None) is None:
            raise ValueError(f"缺少参数 --{name}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="phykit",
        description="高中物理常用计算工具箱（运动学 / 电路 / 能量与动量 / 静电场 / 磁场 / 气体 / 光学 / 可视化）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("free-fall", help="自由落体：落地时间与末速度")
    p.add_argument("--height", type=float, required=True, help="下落高度 h (m)")

    p = sub.add_parser("uniform", help="匀变速直线运动：末速度与位移")
    p.add_argument("--v0", type=float, required=True, help="初速度 v0 (m/s)")
    p.add_argument("--a", type=float, required=True, help="加速度 a (m/s^2)")
    p.add_argument("--t", type=float, required=True, help="时间 t (s)")

    p = sub.add_parser("projectile", help="斜抛：射程、最大高度、飞行时间")
    p.add_argument("--v0", type=float, required=True, help="初速度 v0 (m/s)")
    p.add_argument("--angle", type=float, required=True, help="抛射角 θ (度)")

    p = sub.add_parser("ohm", help="欧姆定律：I = U / R")
    p.add_argument("--voltage", type=float, required=True, help="电压 U (V)")
    p.add_argument("--resistance", type=float, required=True, help="电阻 R (Ω)")

    p = sub.add_parser("power", help="电功率 P = U² / R")
    p.add_argument("--voltage", type=float, required=True, help="电压 U (V)")
    p.add_argument("--resistance", type=float, required=True, help="电阻 R (Ω)")

    p = sub.add_parser("resistors", help="串/并联等效电阻")
    p.add_argument("--mode", choices=["series", "parallel"], default="series")
    p.add_argument("values", type=float, nargs="+", help="各电阻阻值 (Ω)")

    p = sub.add_parser("coulomb", help="库仑定律 F = k·|q1·q2|/r²")
    p.add_argument("--q1", type=float, required=True, help="电荷 1 电荷量 q1 (C)")
    p.add_argument("--q2", type=float, required=True, help="电荷 2 电荷量 q2 (C)")
    p.add_argument("--distance", type=float, required=True, help="两电荷间距 r (m)")

    p = sub.add_parser("efield", help="点电荷电场强度 E = k·q/r²")
    p.add_argument("--charge", type=float, required=True, help="电荷量 q (C)")
    p.add_argument("--distance", type=float, required=True, help="到电荷的距离 r (m)")

    p = sub.add_parser("capacitor", help="平行板电容器电容 C = ε0·εr·S/d")
    p.add_argument("--area", type=float, required=True, help="极板面积 S (m^2)")
    p.add_argument("--distance", type=float, required=True, help="板间距 d (m)")
    p.add_argument("--epsilon-r", type=float, default=1.0, help="相对介电常数 εr（默认 1）")

    p = sub.add_parser("ke", help="动能 Ek = ½mv²")
    p.add_argument("--mass", type=float, required=True, help="质量 m (kg)")
    p.add_argument("--velocity", type=float, required=True, help="速度 v (m/s)")

    p = sub.add_parser("pe", help="重力势能 Ep = mgh")
    p.add_argument("--mass", type=float, required=True, help="质量 m (kg)")
    p.add_argument("--height", type=float, required=True, help="高度 h (m)")

    p = sub.add_parser("collision", help="一维碰撞后的速度")
    p.add_argument("--m1", type=float, required=True, help="物体 1 质量 (kg)")
    p.add_argument("--v1", type=float, required=True, help="物体 1 初速度 (m/s)")
    p.add_argument("--m2", type=float, required=True, help="物体 2 质量 (kg)")
    p.add_argument("--v2", type=float, required=True, help="物体 2 初速度 (m/s)")
    p.add_argument(
        "--type",
        choices=["elastic", "inelastic"],
        default="elastic",
        help="弹性碰撞 / 完全非弹性碰撞",
    )

    p = sub.add_parser("ampere", help="安培力 F = B·I·L·sinθ")
    p.add_argument("--b", type=float, required=True, help="磁感应强度 B (T)")
    p.add_argument("--current", type=float, required=True, help="电流 I (A)")
    p.add_argument("--length", type=float, required=True, help="导线有效长度 L (m)")
    p.add_argument("--theta", type=float, default=90.0, help="电流与磁场夹角 θ (度，默认 90)")

    p = sub.add_parser("lorentz", help="洛伦兹力 F = |q|·v·B·sinθ")
    p.add_argument("--charge", type=float, required=True, help="电荷量 q (C)")
    p.add_argument("--velocity", type=float, required=True, help="速度 v (m/s)")
    p.add_argument("--b", type=float, required=True, help="磁感应强度 B (T)")
    p.add_argument("--theta", type=float, default=90.0, help="速度与磁场夹角 θ (度，默认 90)")

    p = sub.add_parser("faraday", help="法拉第电磁感应定律 E = n·|ΔΦ|/Δt")
    p.add_argument("--turns", type=int, required=True, help="线圈匝数 n")
    p.add_argument("--delta-flux", type=float, required=True, help="磁通量变化量 ΔΦ (Wb)")
    p.add_argument("--delta-t", type=float, required=True, help="变化所用时间 Δt (s)")

    p = sub.add_parser("boyle", help="玻意耳定律（等温）：p1·V1 = p2·V2")
    p.add_argument("--p1", type=float, required=True, help="初态压强 p1 (Pa)")
    p.add_argument("--v1", type=float, required=True, help="初态体积 V1 (m^3)")
    p.add_argument("--v2", type=float, required=True, help="末态体积 V2 (m^3)")

    p = sub.add_parser("ideal-gas", help="理想气体状态方程：求物质的量 n = pV/(RT)")
    p.add_argument("--pressure", type=float, required=True, help="压强 p (Pa)")
    p.add_argument("--volume", type=float, required=True, help="体积 V (m^3)")
    p.add_argument("--temperature", type=float, required=True, help="温度 T (K，开尔文)")

    p = sub.add_parser("snell", help="折射定律 n1·sinθ1 = n2·sinθ2，求折射角")
    p.add_argument("--n1", type=float, required=True, help="入射介质折射率 n1（无量纲）")
    p.add_argument("--theta", type=float, required=True, help="入射角 θ1 (度)")
    p.add_argument("--n2", type=float, required=True, help="折射介质折射率 n2（无量纲）")

    p = sub.add_parser("lens", help="薄透镜成像：像距与放大率")
    p.add_argument("--f", type=float, required=True, help="焦距 f (m)，凸透镜为正、凹透镜为负")
    p.add_argument("--u", type=float, required=True, help="物距 u (m)")

    p = sub.add_parser("pendulum", help="单摆：小角度近似下的周期")
    p.add_argument("--length", type=float, required=True, help="摆长 L (m)")

    p = sub.add_parser("plot", help="把物理过程画成 SVG 图")
    p.add_argument(
        "--kind",
        choices=["vt", "xt", "projectile", "sine", "discharge"],
        required=True,
        help="图类型：vt 速度-时间，xt 位移-时间，projectile 斜抛轨迹，sine 正弦图像，discharge 电容放电",
    )
    p.add_argument("--v0", type=float, help="初速度 v0 (m/s)，vt/xt/projectile 用")
    p.add_argument("--a", type=float, help="加速度 a (m/s^2)，vt/xt 用")
    p.add_argument("--t", type=float, help="时间范围 t (s)，vt/xt 用")
    p.add_argument("--angle", type=float, help="抛射角 θ (度)，projectile 用")
    p.add_argument("--amplitude", type=float, help="振幅 A，sine 用")
    p.add_argument("--frequency", type=float, help="频率 f (Hz)，sine 用")
    p.add_argument("--phase", type=float, default=0.0, help="初相位 φ (度)，sine 用")
    p.add_argument("--u0", type=float, help="初始电压 U0 (V)，discharge 用")
    p.add_argument("--resistance", type=float, help="放电电阻 R (Ω)，discharge 用")
    p.add_argument("--capacitance", type=float, help="电容 C (F)，discharge 用")
    p.add_argument("--width", type=int, default=plot.DEFAULT_WIDTH, help="画布宽度（像素）")
    p.add_argument("--height", type=int, default=plot.DEFAULT_HEIGHT, help="画布高度（像素）")
    p.add_argument("--out", help="输出 SVG 文件路径，省略则打印到标准输出")

    # 每个子命令都支持 --json：只输出一行 JSON，键名为英文并带单位后缀
    for action in sub.choices.values():
        action.add_argument(
            "--json",
            action="store_true",
            help="只输出一行 JSON（英文键名，带单位后缀，保留原始精度）",
        )

    return parser


def _plot_svg(args: argparse.Namespace) -> str:
    """按 ``--kind`` 画出对应的 SVG 文本。"""
    if args.kind == "vt":
        _require(args, ["v0", "a", "t"])
        return plot.velocity_time_svg(
            args.v0, args.a, args.t, width=args.width, height=args.height
        )
    if args.kind == "xt":
        _require(args, ["v0", "a", "t"])
        return plot.displacement_time_svg(
            args.v0, args.a, args.t, width=args.width, height=args.height
        )
    if args.kind == "projectile":
        _require(args, ["v0", "angle"])
        return plot.projectile_svg(
            args.v0, args.angle, width=args.width, height=args.height
        )
    if args.kind == "sine":
        _require(args, ["amplitude", "frequency"])
        return plot.sine_wave_svg(
            args.amplitude,
            args.frequency,
            phase_deg=args.phase,
            width=args.width,
            height=args.height,
        )
    _require(args, ["u0", "resistance", "capacitance"])
    return plot.capacitor_discharge_svg(
        args.u0,
        args.resistance,
        args.capacitance,
        width=args.width,
        height=args.height,
    )


def _results(cmd: str, args: argparse.Namespace) -> dict[str, float]:
    """子命令算出的数值，键名为英文并带单位后缀。"""
    if cmd == "free-fall":
        return {
            "time_s": kinematics.free_fall_time(args.height),
            "speed_mps": kinematics.free_fall_speed(args.height),
        }
    if cmd == "uniform":
        return {
            "velocity_mps": kinematics.final_velocity(args.v0, args.a, args.t),
            "displacement_m": kinematics.displacement(args.v0, args.a, args.t),
        }
    if cmd == "projectile":
        return {
            "range_m": kinematics.projectile_range(args.v0, args.angle),
            "height_m": kinematics.projectile_max_height(args.v0, args.angle),
            "flight_time_s": kinematics.projectile_flight_time(args.v0, args.angle),
        }
    if cmd == "ohm":
        return {"current_A": circuits.current(args.voltage, args.resistance)}
    if cmd == "power":
        return {"power_W": circuits.power(voltage=args.voltage, resistance_=args.resistance)}
    if cmd == "resistors":
        if args.mode == "series":
            return {"resistance_ohm": circuits.series_resistance(*args.values)}
        return {"resistance_ohm": circuits.parallel_resistance(*args.values)}
    if cmd == "coulomb":
        return {
            "force_N": electromagnetism.coulomb_force(args.q1, args.q2, args.distance)
        }
    if cmd == "efield":
        return {
            "field_N_per_C": electromagnetism.electric_field_point_charge(
                args.charge, args.distance
            )
        }
    if cmd == "capacitor":
        return {
            "capacitance_F": electromagnetism.parallel_plate_capacitance(
                args.area, args.distance, args.epsilon_r
            )
        }
    if cmd == "ke":
        return {"energy_J": energy.kinetic_energy(args.mass, args.velocity)}
    if cmd == "pe":
        return {
            "energy_J": energy.gravitational_potential_energy(args.mass, args.height)
        }
    if cmd == "ampere":
        return {
            "force_N": magnetism.ampere_force(args.b, args.current, args.length, args.theta)
        }
    if cmd == "lorentz":
        return {
            "force_N": magnetism.lorentz_force(args.charge, args.velocity, args.b, args.theta)
        }
    if cmd == "faraday":
        return {
            "emf_V": magnetism.faraday_emf(args.turns, args.delta_flux, args.delta_t)
        }
    if cmd == "boyle":
        return {"pressure_Pa": gas.boyle_pressure(args.p1, args.v1, args.v2)}
    if cmd == "ideal-gas":
        return {
            "amount_mol": gas.ideal_gas_moles(args.pressure, args.volume, args.temperature)
        }
    if cmd == "snell":
        return {"angle2_deg": optics.snell_refraction_angle(args.n1, args.theta, args.n2)}
    if cmd == "lens":
        return {
            "image_distance_m": optics.lens_image_distance(args.f, args.u),
            "magnification": optics.lens_magnification(args.f, args.u),
        }
    if cmd == "pendulum":
        return {"period_s": oscillation.pendulum_period(args.length)}
    if cmd == "collision":
        if args.type == "elastic":
            v1, v2 = energy.elastic_collision_1d(args.m1, args.v1, args.m2, args.v2)
            return {"v1_after_mps": v1, "v2_after_mps": v2}
        return {
            "velocity_mps": energy.inelastic_collision_1d(args.m1, args.v1, args.m2, args.v2),
            "energy_lost_J": energy.energy_lost_in_inelastic_collision(
                args.m1, args.v1, args.m2, args.v2
            ),
        }
    raise ValueError(f"未知子命令：{cmd}")  # pragma: no cover - argparse 已保证子命令有效


def _print_text(cmd: str, args: argparse.Namespace, values: dict[str, float]) -> None:
    """按原来的中文格式打印结果（4 位有效数字）。"""
    if cmd == "free-fall":
        print("落地时间 t =", _fmt(values["time_s"], "s"))
        print("落地速度 v =", _fmt(values["speed_mps"], "m/s"))
    elif cmd == "uniform":
        print("末速度 v =", _fmt(values["velocity_mps"], "m/s"))
        print("位移   x =", _fmt(values["displacement_m"], "m"))
    elif cmd == "projectile":
        print("射程   x =", _fmt(values["range_m"], "m"))
        print("最大高度 H =", _fmt(values["height_m"], "m"))
        print("飞行时间 T =", _fmt(values["flight_time_s"], "s"))
    elif cmd == "ohm":
        print("电流 I =", _fmt(values["current_A"], "A"))
    elif cmd == "power":
        print("功率 P =", _fmt(values["power_W"], "W"))
    elif cmd == "resistors":
        label = "串联等效电阻" if args.mode == "series" else "并联等效电阻"
        print(label, "R =", _fmt(values["resistance_ohm"], "Ω"))
    elif cmd == "coulomb":
        print("库仑力 F =", _fmt(values["force_N"], "N"))
    elif cmd == "efield":
        print("电场强度 E =", _fmt(values["field_N_per_C"], "N/C"))
    elif cmd == "capacitor":
        print("电容 C =", _fmt(values["capacitance_F"], "F"))
    elif cmd == "ke":
        print("动能 Ek =", _fmt(values["energy_J"], "J"))
    elif cmd == "pe":
        print("重力势能 Ep =", _fmt(values["energy_J"], "J"))
    elif cmd == "ampere":
        print("安培力 F =", _fmt(values["force_N"], "N"))
    elif cmd == "lorentz":
        print("洛伦兹力 F =", _fmt(values["force_N"], "N"))
    elif cmd == "faraday":
        print("感应电动势 E =", _fmt(values["emf_V"], "V"))
    elif cmd == "boyle":
        print("末态压强 p2 =", _fmt(values["pressure_Pa"], "Pa"))
    elif cmd == "ideal-gas":
        print("物质的量 n =", _fmt(values["amount_mol"], "mol"))
    elif cmd == "snell":
        print("折射角 θ2 =", _fmt(values["angle2_deg"], "°"))
    elif cmd == "lens":
        print("像距 v =", _fmt(values["image_distance_m"], "m"))
        print("放大率 m =", _fmt(values["magnification"]))
    elif cmd == "pendulum":
        print("单摆周期 T =", _fmt(values["period_s"], "s"))
    elif args.type == "elastic":
        print("碰后 v1' =", _fmt(values["v1_after_mps"], "m/s"))
        print("碰后 v2' =", _fmt(values["v2_after_mps"], "m/s"))
    else:
        print("共同速度 v =", _fmt(values["velocity_mps"], "m/s"))
        print("损失机械能 ΔE =", _fmt(values["energy_lost_J"], "J"))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cmd = args.command

    if cmd == "plot":
        try:
            svg = _plot_svg(args)
        except ValueError as exc:
            print(f"参数错误：{exc}", file=sys.stderr)
            return 2
        if args.json:
            # 图形本身就是结果，SVG 文本照样放进 JSON
            print(json.dumps({"command": cmd, "result": {"svg": svg}}, ensure_ascii=False))
            return 0
        if args.out:
            print("已写入", plot.write_svg(args.out, svg))
        else:
            print(svg)
        return 0

    try:
        values = _results(cmd, args)
    except ValueError as exc:
        print(f"参数错误：{exc}", file=sys.stderr)
        return 2
    if args.json:
        # 一行 JSON，浮点数原样保留，供脚本直接解析
        print(json.dumps({"command": cmd, "result": values}, ensure_ascii=False))
    else:
        _print_text(cmd, args, values)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
