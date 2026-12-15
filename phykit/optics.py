"""几何光学：光的折射、全反射与薄透镜成像。

约定：角度单位为「度」（与 :mod:`phykit.kinematics` 一致），折射率无量纲，
长度单位 m，屈光度单位 m^-1（D）。

透镜符号约定（中学常用）：凸透镜焦距 f > 0，凹透镜 f < 0；实物 u > 0；
像距 v > 0 表示倒立实像（物像异侧），v < 0 表示正立虚像（物像同侧）。
"""

from __future__ import annotations

import math

#: 真空中的光速 c，单位 m/s
C = 299_792_458.0


def _positive(name: str, value: float, unit: str) -> float:
    """校验物理量必须为正，否则抛 ``ValueError``。"""
    if value <= 0:
        raise ValueError(f"{name} 必须大于 0（单位 {unit}）")
    return value


def _nonzero(name: str, value: float, unit: str) -> float:
    """校验物理量不能为 0，否则抛 ``ValueError``。"""
    if value == 0:
        raise ValueError(f"{name} 不能为 0（单位 {unit}）")
    return value


def _angle(name: str, value: float) -> float:
    """校验角度满足 0 ≤ θ < 90（度），否则抛 ``ValueError``。"""
    if not 0 <= value < 90:
        raise ValueError(f"{name} 必须满足 0 ≤ θ < 90（单位 度）")
    return value


def speed_in_medium(n: float) -> float:
    """介质中的光速 v = c / n。

    :param n: 介质折射率（必须大于 0），无量纲
    :returns: 介质中的光速 v，单位 m/s
    """
    return C / _positive("折射率 n", n, "无量纲")


def snell_refraction_angle(n1: float, theta1_deg: float, n2: float) -> float:
    """折射定律 n1·sinθ1 = n2·sinθ2，求折射角 θ2。

    :param n1: 入射介质折射率（必须大于 0），无量纲
    :param theta1_deg: 入射角 θ1（0 ≤ θ1 < 90），单位 度
    :param n2: 折射介质折射率（必须大于 0），无量纲
    :returns: 折射角 θ2，单位 度
    :raises ValueError: 入射角越界，或发生全反射（没有折射光线）
    """
    _positive("入射介质折射率 n1", n1, "无量纲")
    _positive("折射介质折射率 n2", n2, "无量纲")
    _angle("入射角 θ1", theta1_deg)
    sin2 = n1 * math.sin(math.radians(theta1_deg)) / n2
    if sin2 > 1 + 1e-9:
        raise ValueError("发生全反射，没有折射光线（n1·sinθ1 > n2）")
    return math.degrees(math.asin(min(sin2, 1.0)))


def refractive_index(n1: float, theta1_deg: float, theta2_deg: float) -> float:
    """由折射定律反推折射介质折射率 n2 = n1·sinθ1 / sinθ2。

    :param n1: 入射介质折射率（必须大于 0），无量纲
    :param theta1_deg: 入射角 θ1（0 ≤ θ1 < 90），单位 度
    :param theta2_deg: 折射角 θ2（0 ≤ θ2 < 90，且不能为 0），单位 度
    :returns: 折射介质折射率 n2，无量纲
    :raises ValueError: 角度越界，或算出的折射率不大于 0
    """
    _positive("入射介质折射率 n1", n1, "无量纲")
    _angle("入射角 θ1", theta1_deg)
    _angle("折射角 θ2", theta2_deg)
    sin2 = math.sin(math.radians(theta2_deg))
    if sin2 == 0:
        raise ValueError("折射角 θ2 不能为 0（无法由折射定律反推折射率）")
    n2 = n1 * math.sin(math.radians(theta1_deg)) / sin2
    if n2 <= 0:
        raise ValueError("算出的折射率必须大于 0（入射角不能为 0）")
    return n2


def critical_angle(n1: float, n2: float) -> float:
    """全反射临界角 sinθc = n2 / n1（光从光密介质射向光疏介质）。

    :param n1: 入射介质折射率（必须大于 n2），无量纲
    :param n2: 折射介质折射率（必须大于 0），无量纲
    :returns: 临界角 θc，单位 度
    :raises ValueError: n1 ≤ n2 时不存在全反射临界角
    """
    _positive("入射介质折射率 n1", n1, "无量纲")
    _positive("折射介质折射率 n2", n2, "无量纲")
    if n1 <= n2:
        raise ValueError("只有光从光密介质射向光疏介质（n1 > n2）才有全反射临界角")
    return math.degrees(math.asin(n2 / n1))


def is_total_reflection(n1: float, theta1_deg: float, n2: float) -> bool:
    """判断是否发生全反射：n1 > n2 且 n1·sinθ1 ≥ n2。

    :param n1: 入射介质折射率（必须大于 0），无量纲
    :param theta1_deg: 入射角 θ1（0 ≤ θ1 < 90），单位 度
    :param n2: 折射介质折射率（必须大于 0），无量纲
    :returns: 发生全反射返回 ``True``，否则 ``False``
    """
    _positive("入射介质折射率 n1", n1, "无量纲")
    _positive("折射介质折射率 n2", n2, "无量纲")
    _angle("入射角 θ1", theta1_deg)
    if n1 <= n2:
        return False
    return n1 * math.sin(math.radians(theta1_deg)) >= n2


def lens_image_distance(f: float, u: float) -> float:
    """薄透镜成像公式 1/f = 1/u + 1/v，求像距 v = f·u / (u - f)。

    :param f: 焦距（不能为 0；凸透镜为正，凹透镜为负），单位 m
    :param u: 物距（必须大于 0），单位 m
    :returns: 像距 v，单位 m（v > 0 为实像，v < 0 为虚像）
    :raises ValueError: 物距等于焦距时折射光平行，不成像
    """
    _nonzero("焦距 f", f, "m")
    _positive("物距 u", u, "m")
    if u == f:
        raise ValueError("物距等于焦距时不成像（折射光平行）")
    return f * u / (u - f)


def lens_magnification(f: float, u: float) -> float:
    """透镜成像放大率 m = |v / u| = |f / (u - f)|。

    :param f: 焦距（不能为 0），单位 m
    :param u: 物距（必须大于 0），单位 m
    :returns: 放大率 m（大于 1 为放大，小于 1 为缩小），无量纲
    :raises ValueError: 物距等于焦距时不成像，放大率无意义
    """
    _nonzero("焦距 f", f, "m")
    _positive("物距 u", u, "m")
    if u == f:
        raise ValueError("物距等于焦距时不成像，放大率无意义")
    return abs(f / (u - f))


def lens_focal_length(u: float, v: float) -> float:
    """由物距与像距求焦距 1/f = 1/u + 1/v，即 f = u·v / (u + v)。

    :param u: 物距（必须大于 0），单位 m
    :param v: 像距（不能为 0），单位 m
    :returns: 焦距 f，单位 m
    :raises ValueError: 物距与像距互为相反数时焦距无意义
    """
    _positive("物距 u", u, "m")
    _nonzero("像距 v", v, "m")
    if u + v == 0:
        raise ValueError("物距与像距互为相反数时焦距无意义（1/f = 0）")
    return u * v / (u + v)


def lens_object_distance(f: float, v: float) -> float:
    """由焦距与像距求物距 u = f·v / (v - f)。

    :param f: 焦距（不能为 0），单位 m
    :param v: 像距（不能为 0），单位 m
    :returns: 物距 u，单位 m
    :raises ValueError: 像距等于焦距时物距无穷远，或算出的物距不大于 0
    """
    _nonzero("焦距 f", f, "m")
    _nonzero("像距 v", v, "m")
    if v == f:
        raise ValueError("像距等于焦距时物距无穷远")
    u = f * v / (v - f)
    if u <= 0:
        raise ValueError("算出的物距必须大于 0（实物）")
    return u


def lens_power(f: float) -> float:
    """透镜屈光度（光焦度）D = 1 / f。

    :param f: 焦距（不能为 0），单位 m
    :returns: 屈光度 D，单位 m^-1（凸透镜为正，凹透镜为负）
    """
    return 1.0 / _nonzero("焦距 f", f, "m")
