# A generic 68-point face template (dlib order) in a frame where the eyes sit at (-0.5,0) and (0.5,0)
# and the mouth centre at (0,1). Three keys per shot place it; optical flow then follows the face.
import math
import numpy as np

KEYS = np.float32([(-0.5, 0), (0.5, 0), (0, 1.0)])


def face68():
    P = []
    for i in range(17):                                    # jaw 0-16
        a = math.pi + 0.25 - (math.pi + 0.5) * i / 16
        P.append((0.97 * math.cos(a), 0.25 + 1.2 * math.sin(a)))
    for sx in (-1, 1):                                     # brows 17-26
        for j in range(5):
            u = j / 4
            x = -0.88 + 0.72 * u if sx < 0 else 0.16 + 0.72 * u
            P.append((x, -0.27 - 0.09 * math.sin(math.pi * u)))
    for j in range(4):                                     # nose bridge 27-30
        P.append((0, -0.05 + 0.15 * j))
    for j in range(5):                                     # nostrils 31-35
        P.append((-0.2 + 0.1 * j, 0.6 + 0.04 * (1 - abs(j - 2) / 2)))
    for cx in (-0.5, 0.5):                                 # eyes 36-47
        for j in range(6):
            a = math.pi - 2 * math.pi * j / 6
            P.append((cx + 0.21 * math.cos(a), -0.075 * math.sin(a) if j < 3 else -0.06 * math.sin(a)))
    for j in range(12):                                    # outer lips 48-59
        a = math.pi - 2 * math.pi * j / 12
        P.append((0.38 * math.cos(a), 1.0 - (0.11 if math.sin(a) > 0 else 0.13) * math.sin(a)))
    for j in range(8):                                     # inner lips 60-67
        a = math.pi - 2 * math.pi * j / 8
        P.append((0.25 * math.cos(a), 1.0 - 0.03 * math.sin(a)))
    return np.float32(P)


def depth(T):
    """rough head depth per point, for the 3D mesh panel"""
    z = 0.42 * (1 - np.clip(np.abs(T[:, 0]) / 1.0, 0, 1) ** 2) - 0.1
    z[27:36] += 0.22 * np.linspace(0.3, 1, 9)   # nose forward
    z[36:48] -= 0.06                            # eyes back
    return z
