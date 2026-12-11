"""Tiny pure-Python quaternion / rigid transform math. Quaternions are (x, y, z, w)."""
import math


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def qnorm(q):
    n = math.sqrt(sum(v * v for v in q)) or 1.0
    return tuple(v / n for v in q)


def qrot(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    # t = 2 * cross(q.xyz, v)
    tx = 2 * (y * vz - z * vy)
    ty = 2 * (z * vx - x * vz)
    tz = 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty),
            vy + w * ty + (z * tx - x * tz),
            vz + w * tz + (x * ty - y * tx))


def qdot(a, b):
    return sum(i * j for i, j in zip(a, b))


def qangle(a, b):
    """angle in degrees between two rotations"""
    d = min(1.0, abs(qdot(a, b)))
    return math.degrees(2 * math.acos(d))


def qaxis(axis, deg):
    a = math.radians(deg) / 2
    n = vlen(axis) or 1.0
    s = math.sin(a) / n
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(a))


def qslerp(a, b, t):
    d = qdot(a, b)
    if d < 0:
        b = tuple(-v for v in b); d = -d
    if d > 0.9995:
        return qnorm(tuple(x + (y - x) * t for x, y in zip(a, b)))
    th = math.acos(d)
    s = math.sin(th)
    wa, wb = math.sin((1 - t) * th) / s, math.sin(t * th) / s
    return tuple(wa * x + wb * y for x, y in zip(a, b))


def qfrom_to(u, v):
    """shortest rotation taking direction u to direction v"""
    u = vnorm(u); v = vnorm(v)
    d = vdot(u, v)
    if d < -0.999999:
        ax = vcross((1, 0, 0), u)
        if vlen(ax) < 1e-6:
            ax = vcross((0, 1, 0), u)
        return qaxis(ax, 180)
    c = vcross(u, v)
    return qnorm((c[0], c[1], c[2], 1 + d))


def qfrom_basis(x, y):
    """rotation whose local X axis is x and local Y axis is (orthogonalised) y"""
    x = vnorm(x)
    z = vnorm(vcross(x, y))
    y = vcross(z, x)
    m = ((x[0], y[0], z[0]), (x[1], y[1], z[1]), (x[2], y[2], z[2]))
    return qfrom_mat(m)


def qfrom_mat(m):
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        return qnorm(((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, 0.25 * s))
    if m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        return qnorm((0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s))
    if m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        return qnorm(((m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s))
    s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
    return qnorm(((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s, (m[1][0] - m[0][1]) / s))


def swing_twist(q, axis):
    """split q = swing * twist, twist about unit axis (in q's frame). returns (swing, twist)"""
    p = vdot((q[0], q[1], q[2]), axis)
    tw = (axis[0] * p, axis[1] * p, axis[2] * p, q[3])
    if vlen(tw) < 1e-9:
        tw = (0.0, 0.0, 0.0, 1.0)
    tw = qnorm(tw)
    sw = qmul(q, qconj(tw))
    return sw, tw


def qpow(q, t):
    """fraction t of rotation q"""
    return qslerp((0.0, 0.0, 0.0, 1.0), q, t)


def vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vscale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def vlen(a):
    return math.sqrt(vdot(a, a))


def vnorm(a):
    n = vlen(a) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def vlerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


class T:
    """rigid transform: x' = q * x + p"""
    __slots__ = ('q', 'p')

    def __init__(self, q=(0.0, 0.0, 0.0, 1.0), p=(0.0, 0.0, 0.0)):
        self.q = tuple(q)
        self.p = tuple(p)

    def __mul__(self, o):
        return T(qnorm(qmul(self.q, o.q)), vadd(qrot(self.q, o.p), self.p))

    def inv(self):
        qi = qconj(self.q)
        return T(qi, vscale(qrot(qi, self.p), -1))

    def apply(self, v):
        return vadd(qrot(self.q, v), self.p)

    def scaled(self, s):
        return T(self.q, vscale(self.p, s))

    def __repr__(self):
        return 'T(q=%s, p=%s)' % (tuple(round(v, 4) for v in self.q), tuple(round(v, 3) for v in self.p))
