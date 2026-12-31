"""phykit —— 高中物理常用计算工具箱（零依赖）。

模块：

- :mod:`phykit.kinematics` 匀变速直线运动、自由落体、抛体
- :mod:`phykit.circuits`   欧姆定律、电功率、串并联、焦耳定律
- :mod:`phykit.energy`     动能、势能、动量、碰撞
- :mod:`phykit.electromagnetism` 库仑定律、电场强度、电势、电容
- :mod:`phykit.magnetism`  安培力、洛伦兹力、回旋半径与周期、磁通量、法拉第定律
- :mod:`phykit.gas`        气体实验定律、理想气体状态方程、克拉珀龙方程
- :mod:`phykit.optics`     折射定律、全反射临界角、薄透镜成像与屈光度
- :mod:`phykit.oscillation` 弹簧振子、单摆、简谐运动、机械波
- :mod:`phykit.plot`       把物理过程画成 SVG 图（v-t、x-t、抛体轨迹、正弦图像、电容放电、多曲线叠加）
"""

from . import circuits, electromagnetism, energy, gas, kinematics, magnetism, optics, oscillation, plot
from .kinematics import G

__all__ = [
    "kinematics",
    "circuits",
    "energy",
    "electromagnetism",
    "magnetism",
    "gas",
    "optics",
    "oscillation",
    "plot",
    "G",
]
__version__ = "0.8.0"
