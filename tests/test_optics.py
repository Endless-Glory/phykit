from __future__ import annotations

import math

import pytest

from phykit import optics


def test_speed_in_medium():
    assert optics.speed_in_medium(1.0) == pytest.approx(optics.C)
    assert optics.speed_in_medium(1.5) == pytest.approx(199_861_638.67, rel=1e-6)


@pytest.mark.parametrize("n", [0, -1.5])
def test_speed_in_medium_invalid(n):
    with pytest.raises(ValueError):
        optics.speed_in_medium(n)


def test_snell_air_to_glass():
    # 空气 → 玻璃：折射角小于入射角
    assert optics.snell_refraction_angle(1.0, 30, 1.5) == pytest.approx(19.4712, rel=1e-4)


def test_snell_glass_to_air():
    # 玻璃 → 空气：折射角大于入射角
    assert optics.snell_refraction_angle(1.5, 30, 1.0) == pytest.approx(48.5904, rel=1e-4)


def test_snell_normal_incidence():
    assert optics.snell_refraction_angle(1.0, 0, 1.5) == 0


def test_snell_total_reflection_raises():
    # n1·sin60° = 1.299 > n2 = 1.0
    with pytest.raises(ValueError):
        optics.snell_refraction_angle(1.5, 60, 1.0)


def test_snell_at_critical_angle():
    theta_c = optics.critical_angle(1.5, 1.0)
    assert optics.snell_refraction_angle(1.5, theta_c, 1.0) == pytest.approx(90.0, abs=1e-6)


@pytest.mark.parametrize(
    "args",
    [
        (0.0, 30, 1.5),      # n1 不为正
        (1.0, 30, -1.5),     # n2 不为正
        (1.0, 90, 1.5),      # 入射角不能等于 90°
        (1.0, -5, 1.5),      # 入射角不能为负
    ],
)
def test_snell_invalid_inputs(args):
    with pytest.raises(ValueError):
        optics.snell_refraction_angle(*args)


def test_refractive_index_round_trip():
    theta2 = optics.snell_refraction_angle(1.0, 30, 1.5)
    assert optics.refractive_index(1.0, 30, theta2) == pytest.approx(1.5, rel=1e-9)


def test_refractive_index_invalid():
    with pytest.raises(ValueError):  # 折射角为 0，无法反推
        optics.refractive_index(1.0, 30, 0)
    with pytest.raises(ValueError):  # 入射角为 0，算出的折射率为 0
        optics.refractive_index(1.0, 0, 20)


def test_critical_angle_glass_to_air():
    assert optics.critical_angle(1.5, 1.0) == pytest.approx(41.8103, rel=1e-4)


def test_critical_angle_water_to_air():
    assert optics.critical_angle(1.33, 1.0) == pytest.approx(48.75, rel=1e-3)


@pytest.mark.parametrize("pair", [(1.0, 1.5), (1.5, 1.5), (1.0, 1.0)])
def test_critical_angle_invalid(pair):
    # 只有光密 → 光疏（n1 > n2）才有临界角
    with pytest.raises(ValueError):
        optics.critical_angle(*pair)


def test_is_total_reflection():
    assert optics.is_total_reflection(1.5, 60, 1.0) is True
    assert optics.is_total_reflection(1.5, 30, 1.0) is False
    # 光疏 → 光密永远不会全反射
    assert optics.is_total_reflection(1.0, 80, 1.5) is False
    # 恰好等于临界角
    theta_c = optics.critical_angle(1.5, 1.0)
    assert optics.is_total_reflection(1.5, theta_c, 1.0) is True


def test_lens_image_distance_real_image():
    # u = 3f：成倒立缩小实像，f < v < 2f
    assert optics.lens_image_distance(0.1, 0.3) == pytest.approx(0.15)


def test_lens_image_distance_virtual_image():
    # u < f：成正立放大虚像，像距为负
    assert optics.lens_image_distance(0.1, 0.05) == pytest.approx(-0.1)


@pytest.mark.parametrize("args", [(0.1, 0.1), (0.0, 0.3), (0.1, 0.0), (0.1, -0.3)])
def test_lens_image_distance_invalid(args):
    with pytest.raises(ValueError):
        optics.lens_image_distance(*args)


def test_lens_magnification():
    assert optics.lens_magnification(0.1, 0.3) == pytest.approx(0.5)
    assert optics.lens_magnification(0.1, 0.05) == pytest.approx(2.0)


def test_lens_magnification_matches_image_distance():
    f, u = 0.2, 0.5
    v = optics.lens_image_distance(f, u)
    assert optics.lens_magnification(f, u) == pytest.approx(abs(v / u))


def test_lens_magnification_invalid():
    with pytest.raises(ValueError):
        optics.lens_magnification(0.1, 0.1)


def test_lens_focal_length():
    assert optics.lens_focal_length(0.3, 0.15) == pytest.approx(0.1)
    assert optics.lens_focal_length(0.2, 0.2) == pytest.approx(0.1)


def test_lens_focal_length_invalid():
    with pytest.raises(ValueError):  # 物距与像距互为相反数
        optics.lens_focal_length(0.3, -0.3)
    with pytest.raises(ValueError):  # 像距不能为 0
        optics.lens_focal_length(0.3, 0.0)


def test_lens_object_distance():
    assert optics.lens_object_distance(0.1, 0.15) == pytest.approx(0.3)


def test_lens_object_distance_invalid():
    with pytest.raises(ValueError):  # 像距等于焦距
        optics.lens_object_distance(0.1, 0.1)
    with pytest.raises(ValueError):  # 算出的物距不大于 0
        optics.lens_object_distance(0.1, 0.05)


def test_lens_power():
    assert optics.lens_power(0.5) == pytest.approx(2.0)
    assert optics.lens_power(-0.5) == pytest.approx(-2.0)
    with pytest.raises(ValueError):
        optics.lens_power(0.0)


def test_lens_imaging_laws():
    f = 0.1
    # u > 2f：倒立、缩小、实像
    v = optics.lens_image_distance(f, 0.3)
    assert f < v < 2 * f
    assert optics.lens_magnification(f, 0.3) < 1
    # f < u < 2f：倒立、放大、实像
    v = optics.lens_image_distance(f, 0.15)
    assert v > 2 * f
    assert optics.lens_magnification(f, 0.15) > 1
    # u < f：正立、放大、虚像
    v = optics.lens_image_distance(f, 0.05)
    assert v < 0
    assert optics.lens_magnification(f, 0.05) > 1


def test_concave_lens_always_virtual():
    # 凹透镜 f < 0：对实物成正立缩小虚像
    v = optics.lens_image_distance(-0.1, 0.3)
    assert v < 0
    assert optics.lens_magnification(-0.1, 0.3) < 1
    assert math.isclose(optics.lens_power(-0.1), -10.0)
