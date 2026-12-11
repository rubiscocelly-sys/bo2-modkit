import sys, math
sys.argv, args = ['x', 'a', 'b'], sys.argv[1:]
exec(open(__file__.replace('headtilt.py', 'delta_rt.py')).read().split('src, dst, addbone')[0])
src, dst = args
orig = open(src, 'rb').read()
a, o = split(orig)
h = math.radians(30) / 2
r = (math.sin(h), 0.0, 0.0, math.cos(h))
def qmul(p, q):
    x1, y1, z1, w1 = p; x2, y2, z2, w2 = q
    return (w1*x2 + x1*w2 + y1*z2 - z1*y2, w1*y2 - x1*z2 + y1*w2 + z1*x2,
            w1*z2 + x1*y2 - y1*x2 + z1*w2, w1*w2 - x1*x2 - y1*y2 - z1*z2)
a.quats['j_head'] = [qmul(q, r) for q in a.quats['j_head']]
out = splice(orig, a, o)
open(dst, 'wb').write(out)
b, _ = split(out)
print('ok', len(out), maxdiff(a, b))
