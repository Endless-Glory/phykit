# phykit

高中物理常用计算工具箱（零依赖 Python 库 + 命令行 + SVG 可视化）。

A tiny, dependency-free Python toolkit for the calculations that show up
again and again in high-school physics: kinematics, circuits and energy.

## 为什么做这个 / Why

教材里的公式只有符号，练习和备课却总要反复按计算器。
`phykit` 把最常查的一批公式做成**有单位、有校验、可测试**的函数，
既能直接在 Python 里 `import`，也能在命令行里一行算完。

- 零第三方依赖，纯标准库
- 每个函数都做了量纲/取值校验，非法输入直接报错而不是返回 `nan`
- 附带完整单元测试与 CI

## 安装 / Install

```bash
pip install -e .
```

需要 Python 3.10 及以上。

## 用作库 / Library

```python
from phykit import kinematics, circuits, energy, electromagnetism, magnetism, gas, optics, oscillation

kinematics.displacement(v0=0, a=2.0, t=3.0)        # 9.0 m
kinematics.projectile_range(v0=20, theta_deg=45)   # 40.82 m
circuits.parallel_resistance(6, 3)                  # 2.0 Ω
energy.kinetic_energy(2.0, 3.0)                    # 9.0 J
electromagnetism.coulomb_force(1e-6, 1e-6, 1.0)    # 8.99e-3 N
magnetism.ampere_force(0.5, 2.0, 0.3)              # 0.3 N
magnetism.faraday_emf(100, 0.02, 0.1)              # 20.0 V
gas.ideal_gas_moles(101325, 0.0224, 273.15)        # ≈ 1.0 mol（标准状况）
gas.boyle_pressure(1e5, 2.0, 1.0)                  # 2e5 Pa
optics.snell_refraction_angle(1.0, 30, 1.5)        # ≈ 19.47 °（空气→玻璃）
optics.critical_angle(1.5, 1.0)                    # ≈ 41.81 °（玻璃→空气）
optics.lens_image_distance(0.1, 0.3)               # 0.15 m（倒立缩小实像）
oscillation.spring_period(mass=0.5, k=8)           # ≈ 1.57 s
oscillation.shm_velocity(0.1, 4, 0, phase_deg=90)  # -0.4 m/s（角频率用 rad/s，初相位用度）
oscillation.wave_wavelength(340, 170)              # 2 m
```

## 命令行 / CLI

```bash
python -m phykit free-fall --height 45      # 自由落体：落地时间与末速度
python -m phykit projectile --v0 20 --angle 45
python -m phykit ohm --voltage 12 --resistance 4
python -m phykit power --voltage 220 --resistance 110
python -m phykit ke --mass 2 --velocity 3
python -m phykit collision --m1 2 --v1 3 --m2 1 --v2 0
python -m phykit coulomb --q1 1e-6 --q2 1e-6 --distance 1
python -m phykit efield --charge 2e-6 --distance 0.5
python -m phykit capacitor --area 0.01 --distance 0.001 --epsilon-r 4
python -m phykit ampere --b 0.5 --current 2 --length 0.3
python -m phykit lorentz --charge 1.6e-19 --velocity 1e6 --b 0.5
python -m phykit faraday --turns 100 --delta-flux 0.02 --delta-t 0.1
python -m phykit boyle --p1 1e5 --v1 2 --v2 1
python -m phykit ideal-gas --pressure 101325 --volume 0.0224 --temperature 273.15
python -m phykit snell --n1 1 --theta 30 --n2 1.5
python -m phykit lens --f 0.1 --u 0.3
python -m phykit pendulum --length 1 --json  # 小角度单摆，g = 9.8 m/s²，period_s 为周期（秒）
```

## 可视化 / Plots

`phykit.plot` 用纯标准库把物理过程画成 SVG 图，不需要 matplotlib，
生成的 `.svg` 文件双击就能在浏览器里打开。

```python
from phykit import plot

plot.velocity_time_svg(v0=0, a=2, t=5)          # v-t 图
plot.displacement_time_svg(v0=3, a=-1, t=4)     # x-t 图
plot.projectile_svg(v0=20, theta_deg=30)        # 斜抛轨迹（标出最高点）
plot.sine_wave_svg(amplitude=2, frequency=0.5)   # 简谐振动 / 正弦交流电
plot.capacitor_discharge_svg(u0=10, resistance=1000, capacitance=1e-3)  # 电容放电

plot.write_svg("vt.svg", plot.velocity_time_svg(0, 2, 5))
```

### 多条曲线叠加 / Multiple curves

讲题时常要把两个过程放进同一坐标系对比，用 `plot.multi_svg`（1–5 条曲线，
坐标轴范围取所有曲线的并集，图例单独占坐标框上方的一条带，不会压到曲线上）：

```python
from phykit import plot

series = [
    ("a = 2 m/s²", [(t / 10, 2 * t / 10) for t in range(51)]),
    ("a = 0", [(t / 10, 4.0) for t in range(51)]),
    ("a = -1.5 m/s²", [(t / 10, 8 - 1.5 * t / 10) for t in range(51)]),
]
plot.write_svg(
    "multi_vt.svg",
    plot.multi_svg(
        series,
        title="同一坐标系里的三种 v-t 图",
        x_label="t / s",
        y_label="v / (m·s⁻¹)",
    ),
)
```

每条曲线写成 `(名称, 数据点)` 或 `(名称, 数据点, 颜色)`，颜色用 `#rgb` / `#rrggbb`，
省略时按内置调色板依次取色。名称为空、数据点少于 2 个、曲线超过 5 条都会抛 `ValueError`。

命令行同样可以出图：

```bash
python -m phykit plot --kind vt --v0 0 --a 2 --t 5 --out vt.svg
python -m phykit plot --kind xt --v0 3 --a -1 --t 4 --out xt.svg
python -m phykit plot --kind projectile --v0 20 --angle 30 --out projectile.svg
python -m phykit plot --kind sine --amplitude 2 --frequency 0.5 --out sine.svg
python -m phykit plot --kind discharge --u0 10 --resistance 1000 --capacitance 0.001 --out rc.svg
```

不加 `--out` 时 SVG 文本直接打印到标准输出；`--width` / `--height` 可调画布尺寸。

`examples/` 目录里的图就是用上面这些函数生成的：

| v-t 图 | 斜抛轨迹 |
| --- | --- |
| ![v-t 图](examples/vt.svg) | ![斜抛轨迹](examples/projectile.svg) |
| ![正弦图像](examples/sine.svg) | ![电容放电](examples/rc_discharge.svg) |
| ![多曲线叠加](examples/multi_vt.svg) | |

每个子命令都支持 `--json`，输出一行合法 JSON，键名为英文并带单位后缀，数值保留原始浮点精度（文本输出仍按 4 位有效数字）：

```bash
python -m phykit ohm --voltage 12 --resistance 4 --json
# {"command": "ohm", "result": {"current_A": 3.0}}

python -m phykit collision --m1 2 --v1 3 --m2 1 --v2 0 --json
# {"command": "collision", "result": {"v1_after_mps": 1.0, "v2_after_mps": 4.0}}
```

## 模块 / Modules

| 模块 | 内容 |
| --- | --- |
| `phykit.kinematics` | 匀变速直线运动、自由落体、平抛/斜抛 |
| `phykit.circuits` | 欧姆定律、电功率、串并联等效电阻、焦耳定律 |
| `phykit.energy` | 动能、重力势能、弹性势能、动量、弹性/完全非弹性碰撞 |
| `phykit.electromagnetism` | 库仑定律、点电荷电场强度与电势、电场力做功、电容与电容器储能 |
| `phykit.magnetism` | 安培力、洛伦兹力、磁场中圆周运动半径与周期、磁通量、法拉第定律、切割磁感线电动势 |
| `phykit.gas` | 玻意耳定律、查理定律、盖-吕萨克定律、理想气体状态方程、克拉珀龙方程、摄氏/开尔文换算 |
| `phykit.optics` | 折射定律、全反射临界角与判定、介质中的光速、薄透镜成像（像距/物距/焦距/放大率）、屈光度 |
| `phykit.oscillation` | 弹簧振子周期与角频率、单摆周期、简谐运动的位移/速度/加速度、波速与波长 |
| `phykit.plot` | v-t 图、x-t 图、斜抛轨迹、正弦图像、电容放电曲线、多曲线叠加与图例（纯标准库 SVG） |

## 测试 / Tests

```bash
pip install pytest
pytest
```

## 贡献 / Contributing

欢迎提 issue 和 PR：新增公式请同时补上单元测试，并在文档字符串里写明
物理量含义与单位。

## 许可 / License

MIT，见 [LICENSE](LICENSE)。
