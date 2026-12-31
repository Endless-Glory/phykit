from __future__ import annotations

import math

import pytest

from phykit import oscillation as osc


def test_spring_omega():
    assert osc.spring_omega(mass=0.5, k=8) == pytest.approx(4)


def test_spring_period():
    assert osc.spring_period(mass=0.5, k=8) == pytest.approx(math.pi / 2)


def test_pendulum_period():
    assert osc.pendulum_period(1) == pytest.approx(2.00709, abs=1e-5)
    assert osc.pendulum_period(0.4, g=10) == pytest.approx(0.4 * math.pi)


def test_shm_at_positive_extreme():
    assert osc.shm_displacement(0.1, 4, 0) == pytest.approx(0.1)
    assert osc.shm_velocity(0.1, 4, 0) == pytest.approx(0)
    assert osc.shm_acceleration(0.1, 4, 0) == pytest.approx(-1.6)


def test_shm_combines_angular_frequency_and_phase_in_degrees():
    t = math.pi / 12
    assert osc.shm_displacement(2, 4, t, phase_deg=60) == pytest.approx(-1)
    assert osc.shm_velocity(2, 4, t, phase_deg=60) == pytest.approx(-4 * math.sqrt(3))
    assert osc.shm_acceleration(2, 4, t, phase_deg=60) == pytest.approx(16)


def test_wave_speed():
    assert osc.wave_speed(wavelength=0.5, frequency=680) == pytest.approx(340)


def test_wave_wavelength():
    assert osc.wave_wavelength(speed=340, frequency=680) == pytest.approx(0.5)


@pytest.mark.parametrize(
    "calculate",
    [osc.spring_period, osc.spring_omega, osc.pendulum_period, osc.wave_speed, osc.wave_wavelength],
)
@pytest.mark.parametrize("invalid", [0, -1, math.inf, math.nan])
def test_positive_inputs_required(calculate, invalid):
    with pytest.raises(ValueError):
        calculate(invalid, 1)
    with pytest.raises(ValueError):
        calculate(1, invalid)


@pytest.mark.parametrize("calculate", [osc.shm_displacement, osc.shm_velocity, osc.shm_acceleration])
@pytest.mark.parametrize(
    "args",
    [(0, 1, 0), (-1, 1, 0), (1, 0, 0), (1, -1, 0), (1, 1, math.inf), (1, 1, 0, math.nan)],
)
def test_shm_invalid_inputs(calculate, args):
    with pytest.raises(ValueError):
        calculate(*args)
