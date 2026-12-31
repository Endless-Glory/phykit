"""弹簧振子、单摆、简谐运动与机械波。初相位用度，角频率用 rad/s。"""

from __future__ import annotations

import math

from .kinematics import G


def _positive(name: str, value: float, unit: str) -> None:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} 必须是大于 0 的有限数（单位 {unit}）")


def spring_omega(mass: float, k: float) -> float:
    """弹簧振子的角频率 ω = √(k/m)。

    :param mass: 振子质量，单位 kg
    :param k: 弹簧劲度系数，单位 N/m
    :returns: 角频率 ω，单位 rad/s
    """
    _positive("质量 m", mass, "kg")
    _positive("劲度系数 k", k, "N/m")
    return math.sqrt(k / mass)


def spring_period(mass: float, k: float) -> float:
    """弹簧振子的周期 T = 2π√(m/k)。

    :param mass: 振子质量，单位 kg
    :param k: 弹簧劲度系数，单位 N/m
    :returns: 周期 T，单位 s
    """
    return math.tau / spring_omega(mass, k)


def pendulum_period(length: float, g: float = G) -> float:
    """小角度近似下的单摆周期 T = 2π√(L/g)。

    :param length: 摆长 L，单位 m
    :param g: 重力加速度，单位 m/s²
    :returns: 周期 T，单位 s
    """
    _positive("摆长 L", length, "m")
    _positive("重力加速度 g", g, "m/s²")
    return math.tau * math.sqrt(length / g)


def _phase(amplitude: float, omega: float, t: float, phase_deg: float) -> float:
    _positive("振幅 A", amplitude, "m")
    _positive("角频率 ω", omega, "rad/s")
    if not math.isfinite(t) or not math.isfinite(phase_deg):
        raise ValueError("时刻 t（s）和初相位 φ（度）必须是有限数")
    return omega * t + math.radians(phase_deg)


def shm_displacement(amplitude: float, omega: float, t: float, phase_deg: float = 0.0) -> float:
    """简谐运动的位移 x = A cos(ωt + φ)。

    :param amplitude: 振幅 A，单位 m
    :param omega: 角频率 ω，单位 rad/s
    :param t: 时刻，单位 s
    :param phase_deg: 初相位 φ，单位度
    :returns: 相对平衡位置的位移，单位 m
    """
    return amplitude * math.cos(_phase(amplitude, omega, t, phase_deg))


def shm_velocity(amplitude: float, omega: float, t: float, phase_deg: float = 0.0) -> float:
    """简谐运动的速度 v = −Aω sin(ωt + φ)。

    :param amplitude: 振幅 A，单位 m
    :param omega: 角频率 ω，单位 rad/s
    :param t: 时刻，单位 s
    :param phase_deg: 初相位 φ，单位度
    :returns: 速度，单位 m/s
    """
    return -amplitude * omega * math.sin(_phase(amplitude, omega, t, phase_deg))


def shm_acceleration(amplitude: float, omega: float, t: float, phase_deg: float = 0.0) -> float:
    """简谐运动的加速度 a = −Aω² cos(ωt + φ) = −ω²x。

    :param amplitude: 振幅 A，单位 m
    :param omega: 角频率 ω，单位 rad/s
    :param t: 时刻，单位 s
    :param phase_deg: 初相位 φ，单位度
    :returns: 加速度，单位 m/s²
    """
    return -omega * omega * shm_displacement(amplitude, omega, t, phase_deg)


def wave_speed(wavelength: float, frequency: float) -> float:
    """机械波的传播速度 v = λf。

    :param wavelength: 波长 λ，单位 m
    :param frequency: 频率 f，单位 Hz
    :returns: 波速，单位 m/s
    """
    _positive("波长 λ", wavelength, "m")
    _positive("频率 f", frequency, "Hz")
    return wavelength * frequency


def wave_wavelength(speed: float, frequency: float) -> float:
    """机械波的波长 λ = v/f。

    :param speed: 波速 v，单位 m/s
    :param frequency: 频率 f，单位 Hz
    :returns: 波长，单位 m
    """
    _positive("波速 v", speed, "m/s")
    _positive("频率 f", frequency, "Hz")
    return speed / frequency
