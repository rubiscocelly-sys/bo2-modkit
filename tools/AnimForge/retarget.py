"""Retarget an IW9 (MWII) first-person animation (dumped by blender_dump.py) onto the BO2 viewhands + gun.

Idea (all BO2 math in tag_torso space, inches):
- Reference poses: MW idle frame <-> BO2 stock idle frame (viewmodel_<gun>_idle). Every MW motion is
  applied as a change relative to the MW idle, on top of the BO2 idle, so the BO2 hip position, ADS
  alignment and grip stay stock.
- Gun: delta of the MW gun (j_gun in MW tag_torso space, re-pivoted to the BO2 gun origin by GUN_SHIFT)
  -> BO2 tag_weapon.
- Hands: MW wrist in MW gun space -> BO2 wrist in BO2 gun space. Rotation gets a per-hand constant
  correction (makes the idle grip exact); position gets an offset from an anchor field (pistol grip,
  handguard, magwell, charging handle: each maps an MW gun feature onto the BO2 one). Arms are solved
  with 2-bone IK (pole from the MW elbow), shoulders follow the MW clavicle motion.
- Fingers: MW finger rotation relative to the wrist, as a delta from the MW idle, converted into the
  BO2 wrist frame and applied on the BO2 idle finger pose.
- Gun parts: bolt / charging handle displacement; magazine follows j_mag1 / j_mag2 (one BO2 mag model:
  switches between the MW mags where they are closest). Camera: rotation delta of tag_camera.
"""
import json
import math

from qmath import (T, qmul, qconj, qnorm, qrot, qfrom_basis, qfrom_to, qslerp, qpow, swing_twist, vadd, vsub, vscale,
                   vlen, vnorm, vcross, vdot, vlerp)
import xanim

CM = 1 / 2.54

# BO2 bone <- MW bone (rotation relative to the wrist is transferred)
FINGERS = {}
for side in ('le', 'ri'):
    for f in ('index', 'mid', 'ring', 'pinky', 'thumb'):
        for i in range(4):
            FINGERS['j_%s_%s_%d' % (f, side, i)] = 'j_%s_%s_%d' % (f, side, i + 1)
    FINGERS['j_ringpalm_' + side] = 'j_metaring_%s_1' % side
    FINGERS['j_pinkypalm_' + side] = 'j_metapinky_%s_1' % side

ARM = {'le': ('j_shoulder_le', 'j_elbow_le', 'j_wrist_le', 'j_wristtwist_le', 'j_clavicle_le'),
       'ri': ('j_shoulder_ri', 'j_elbow_ri', 'j_wrist_ri', 'j_wristtwist_ri', 'j_clavicle_ri')}
PALM = {'le': 'j_mid_le_1', 'ri': 'j_mid_ri_1'}      # MW middle-finger knuckle
PALM_B = {'le': 'j_mid_le_0', 'ri': 'j_mid_ri_0'}    # BO2 middle-finger knuckle


def _qangle_deg(a, b):
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return math.degrees(2 * math.acos(min(1.0, abs(sum(x * y for x, y in zip(a, b))) / (na * nb))))


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def resample(frames, n_out):
    """MW frames (list of {bone: T}) -> n_out frames spread over the same time span
    (60 fps -> 30 fps, or time compression of a transition)."""
    n = len(frames)
    if n_out == n:
        return frames
    out = []
    for k in range(n_out):
        x = k * (n - 1) / float(max(1, n_out - 1))
        i = min(int(x), n - 2)
        t = x - i
        a, b = frames[i], frames[i + 1]
        out.append({bn: T(qslerp(a[bn].q, b[bn].q, t), vlerp(a[bn].p, b[bn].p, t)) for bn in a})
    return out


def load_mw(path, actions):
    """-> {action: [ {bone: T(inches)} per frame ]}"""
    d = json.load(open(path))
    out = {}
    for a in actions:
        frames = []
        for fr in d['anims'][a]['frames']:
            frames.append({n: T(v[1], v[0]).scaled(CM) for n, v in fr.items()})
        out[a] = frames
    return out, d['parents']


# Gun / source description (defaults = MWII M16 -> BO2 hk416, the first pack). Other guns override these
# through animforge.GUNS[gun]['retarget'] (BO2 side) and the pack spec's "source" (source side):
#   src_bolt / src_handle      source bolt and charging-handle bones (src_bolt None: the source has no bolt bone)
#   dst_bolt / dst_handle      BO2 gun-model bones they drive (None: the BO2 gun has no such bone)
#   src_handle_pt / dst_handle_pt   charging-handle anchor points in gun space (default: the bone origins);
#                              use the knob centres when the bones sit elsewhere on the two models
#   src_mag_center / dst_mag_center  magazine centre in j_mag1-local / tag_clip-local space. Set: the BO2 mag
#                              follows the source mag about its centre (rotation = change since the idle) and
#                              the magwell anchor maps centre -> centre. Unset: tag_clip = j_mag1 + offset.
#   mag_hands                  hands that may carry the magazine (M16: left; DG-56 reloads with the right)
#   handle_scale / handle_max  scale the handle travel / clamp it (BO2 slot length)
#   handle_hold_open           the source holds the bolt open on empty (MWIII): only the pull beyond the
#                              hold-open position is kept, stretched to handle_max (BO2 has no hold-open)
#   handle_follow              the charging-handle anchor moves with the knobs every frame, so a hand on the
#                              handle stays on the BO2 knob when the two travels differ
#   src_mag_axis / dst_mag_axis   (top centre, bottom centre) of the magazine in j_mag1-local / tag_clip-local
#                              space. Set: the hand carrying the mag is placed relative to the mag shape (along the
#                              mag scaled by the length ratio, turned with the BO2 mag's lean, front-back distance
#                              scaled by mag_depth_scale) instead of keeping its offset from the mag centre
#                              (a longer / leaning BO2 mag: fingers pushing the mag bottom ended inside the mag)
#   src_mag_profile / dst_mag_profile   mid-plane mag profiles [[t, front w, back w], ...] in those axis frames
#                              (t along the mag from the top centre, w = y x axis): the hand keeps its distance to
#                              the nearer face (curved BO2 mag); unset: front-back offset * mag_depth_scale
DEFAULT_CFG = dict(src_bolt='j_bolt', src_handle='j_charginghandle', dst_bolt='j_bolt', dst_handle='j_handle',
                   src_handle_pt=None, dst_handle_pt=None, src_mag_center=None, dst_mag_center=None,
                   mag_hands=('le',), handle_scale=1.0, handle_max=None, handle_hold_open=False,
                   handle_follow=False, src_mag_axis=None, dst_mag_axis=None, mag_depth_scale=1.0)


class Retargeter:
    def __init__(self, rig, bo2_idle, mw_idle_frame, gun_shift, bo2_template, opts=None, cfg=None):
        self.rig = rig
        self.cfg = dict(DEFAULT_CFG)
        self.cfg.update(cfg or {})
        self.opts = dict(field_eps=1.5, mag_hidden=30.0, bolt_ramp=3, cam_scale=1.0, mag_switch_out=3.0,
                         handle_blend=True)
        self.opts.update(opts or {})
        self.template = bo2_template
        self.ref_b = rig.pose(bo2_idle, 0)
        self.bo2_idle = bo2_idle
        self.gun_shift = gun_shift
        torso_b = self.ref_b['tag_torso']
        self.tb = {n: torso_b.inv() * t for n, t in self.ref_b.items()}      # BO2 idle, torso space
        self.ref_m = self._mw_torso(mw_idle_frame)
        self.raw_ref_m = mw_idle_frame
        rb, rm = self.tb, self.ref_m
        self.Gb_ref = rb['j_gun']
        self.Gm_ref = rm['j_gun']
        self.Gm_ref_s = self.Gm_ref * T(p=vscale(gun_shift, -1))
        gi_b, gi_m = self.Gb_ref.inv(), self.Gm_ref.inv()
        # hands in gun space
        self.Hb_ref = {s: gi_b * rb[ARM[s][2]] for s in ARM}
        self.Hm_ref = {s: gi_m * rm[ARM[s][2]] for s in ARM}
        self.Crot = {s: qnorm(qmul(qconj(self.Hm_ref[s].q), self.Hb_ref[s].q)) for s in ARM}
        # anatomical hand frames (wrist-local): forward = middle knuckle, lateral = index - pinky knuckle.
        # Away from the stock grip the hand orientation follows MW anatomically (Crot would carry the
        # BO2-handguard-vs-MW grip difference onto e.g. the magazine: hand ended beside the mag in game).
        self.Canat = {}
        for s, (sh, el, wr, tw, cl) in ARM.items():
            def anat(world, wrist, mid, idx, pinky):
                wi = world[wrist].inv()
                pm, pi, pp = (wi * world[mid]).p, (wi * world[idx]).p, (wi * world[pinky]).p
                return qfrom_basis(pm, vsub(pi, pp))
            Am = anat(rm, wr, 'j_mid_%s_1' % s, 'j_index_%s_1' % s, 'j_pinky_%s_1' % s)
            Ab = anat(rb, wr, 'j_mid_%s_0' % s, 'j_index_%s_0' % s, 'j_pinky_%s_0' % s)
            self.Canat[s] = qnorm(qmul(Am, qconj(Ab)))
        # finger chains for direction matching: BO2 bone -> (BO2 child, its local offset, MW bone, MW child)
        self.fchain = {}
        for b, mbone in FINGERS.items():
            for c, mc in FINGERS.items():
                if rig.parent.get(c) == b and mc in rm and mbone in rm:
                    self.fchain[b] = (c, rig.rest[c].p, mbone, mc)
        # hands are placed by their knuckle point (not the wrist): BO2 and MW hands differ in shape
        self.palm_b_local = {s: (rb[ARM[s][2]].inv() * rb[PALM_B[s]]).p for s in ARM}
        # BO2 hand frames (wrist-local): forward = middle knuckle, palm normal (towards the curled fingers),
        # palm contact point (between wrist and knuckles, on the palm surface)
        self.hand_local = {}
        for s in ARM:
            wi = rb[ARM[s][2]].inv()
            fwd = vnorm(self.palm_b_local[s])
            lat = vsub((wi * rb['j_index_%s_0' % s]).p, (wi * rb['j_pinky_%s_0' % s]).p)
            n = vnorm(vcross(fwd, lat))
            tip = vsub((wi * rb['j_mid_%s_2' % s]).p, self.palm_b_local[s])
            if vdot(n, tip) < 0:
                n = vscale(n, -1.0)
            self.hand_local[s] = dict(fwd=fwd, n=n, contact=vadd(vscale(self.palm_b_local[s], 0.55), vscale(n, 0.45)))
        self.Pb_ref = {s: (gi_b * rb[PALM_B[s]]).p for s in ARM}
        self.Pm_ref = {s: (gi_m * rm[PALM[s]]).p for s in ARM}
        # elbow pole: MW change relative to the MW idle, applied to the BO2 idle pole
        self.pole_ref = {}
        for s, (sh, el, wr, tw, cl) in ARM.items():
            self.pole_ref[s] = (self._arm_frame(rm[sh].p, rm[el].p, rm[wr].p),
                                self._pole(rb[sh].p, rb[el].p, rb[wr].p))
        # anchors: (MW point in MW gun space, offset to add)
        cfg = self.cfg
        mag_m = (gi_m * rm['j_mag1']).p
        self.mag_base_p = rig.mag_base.p
        self.mag_ref_q = (gi_m * rm['j_mag1']).q
        if cfg['src_mag_center'] is not None:
            # magazine centres (the hands hold the mag body; the mags' root bones sit at different places)
            self.mag_c_m = tuple(cfg['src_mag_center'])
            self.mag_c_b = tuple(cfg['dst_mag_center'])
            mag_pt_m = ((gi_m * rm['j_mag1']) * T(p=self.mag_c_m)).p
            mag_pt_b = vadd(self.mag_base_p, self.mag_c_b)
        else:
            self.mag_c_m = None
            mag_pt_m, mag_pt_b = mag_m, self.mag_base_p
        hdl_m = (gi_m * rm[cfg['src_handle']]).p
        hdl_pt_m = tuple(cfg['src_handle_pt']) if cfg['src_handle_pt'] is not None else hdl_m
        hdl_pt_b = (tuple(cfg['dst_handle_pt']) if cfg['dst_handle_pt'] is not None
                    else rig.rest[cfg['dst_handle']].p)
        self.anchors = {
            'grip_ri': (self.Pm_ref['ri'], vsub(self.Pb_ref['ri'], self.Pm_ref['ri'])),
            'guard_le': (self.Pm_ref['le'], vsub(self.Pb_ref['le'], self.Pm_ref['le'])),
            'magwell': (mag_pt_m, vsub(mag_pt_b, mag_pt_m)),
            'handle': (hdl_pt_m, vsub(hdl_pt_b, hdl_pt_m)),
        }
        self.handle_pt_m, self.handle_pt_b = hdl_pt_m, hdl_pt_b
        self.mag_axis = None
        if cfg['src_mag_axis'] is not None and cfg['dst_mag_axis'] is not None:
            tm, bm = (tuple(v) for v in cfg['src_mag_axis'])
            tb, bb = (tuple(v) for v in cfg['dst_mag_axis'])
            am, ab = vsub(bm, tm), vsub(bb, tb)
            um, ub = vnorm(am), vnorm(ab)
            y = (0.0, 1.0, 0.0)
            self.mag_axis = dict(tm=tm, tb=tb, um=um, ub=ub, wm=vnorm(vcross(y, um)), wb=vnorm(vcross(y, ub)),
                                 Lm=vlen(am),
                                 k=vlen(ab) / vlen(am), tilt=qfrom_to(um, ub))
        self.mag_ref_m = mag_m
        self.mag_pt_ref_m = mag_pt_m
        self.bolt_ref_m = (gi_m * rm[cfg['src_bolt']]).p if cfg['src_bolt'] else None
        self.handle_ref_m = hdl_m
        # finger reference rotations relative to the wrist
        self.Fm_ref = {}
        self.Fb_ref = {}
        for b, m in FINGERS.items():
            side = 'le' if '_le' in b else 'ri'
            if m in rm and b in rb:
                self.Fm_ref[b] = qmul(qconj(rm[ARM[side][2]].q), rm[m].q)
                self.Fb_ref[b] = qmul(qconj(rb[ARM[side][2]].q), rb[b].q)
        cam_m = mw_idle_frame['tag_view'].inv() * mw_idle_frame['tag_camera']
        self.cam_ref_q = cam_m.q
        self.report = {}

    @staticmethod
    def _pole(S, E, W):
        ax = vnorm(vsub(W, S))
        v = vsub(E, S)
        return vnorm(vsub(v, vscale(ax, vdot(v, ax))))

    @classmethod
    def _arm_frame(cls, S, E, W):
        return qfrom_basis(vsub(W, S), cls._pole(S, E, W))

    @staticmethod
    def _mw_torso(frame):
        ti = frame['tag_torso'].inv()
        return {n: ti * t for n, t in frame.items()}

    def field(self, p):
        eps2 = self.opts['field_eps'] ** 2
        wsum = 0.0
        acc = (0.0, 0.0, 0.0)
        for pt, off in self.anchors.values():
            d2 = sum((a - b) ** 2 for a, b in zip(p, pt))
            w = 1.0 / (d2 + eps2) ** 2
            wsum += w
            acc = vadd(acc, vscale(off, w))
        return vscale(acc, 1.0 / wsum)

    # ------------------------------------------------------------ magazine choice
    def choose_mags(self, frames):
        """per frame: which MW mag bone the single BO2 mag follows."""
        lim = self.opts['mag_hidden']
        info = []
        for fr in frames:
            m = self._mw_torso(fr)
            gi = m['j_gun'].inv()
            row = {}
            for mb in ('j_mag1', 'j_mag2'):
                if mb in m:
                    p = (gi * m[mb]).p
                    row[mb] = (p, vlen(vsub(p, self.mag_ref_m)))
            info.append(row)
        vis = [{mb for mb, (p, d) in row.items() if d < lim} for row in info]
        choice = []
        cur = 'j_mag1'
        n = len(frames)
        f = 0
        while f < n:
            v = vis[f]
            if cur in v or not v:
                if cur not in v and not v:
                    pass  # both hidden: keep following the hidden one (off screen)
                if len(v) == 2 and cur == 'j_mag1' and info[f]['j_mag1'][1] > 0.3:
                    # both visible and the shown mag is out of the well: find the best switch frame
                    # switch as soon as the old mag is clear of the well (so the new mag's insertion
                    # is visible); fall back to the frame where both mags are closest
                    g = f
                    best, bf = None, f
                    out_at = None
                    while g < n and len(vis[g]) == 2:
                        dd = vlen(vsub(info[g]['j_mag1'][0], info[g]['j_mag2'][0]))
                        if best is None or dd < best:
                            best, bf = dd, g
                        if out_at is None and info[g]['j_mag1'][1] >= self.opts['mag_switch_out']:
                            out_at = g
                        if info[g]['j_mag2'][1] < 0.05:
                            break
                        g += 1
                    if out_at is not None:
                        bf = out_at
                        best = vlen(vsub(info[bf]['j_mag1'][0], info[bf]['j_mag2'][0]))
                    for k in range(f, bf):
                        choice.append('j_mag1')
                    cur = 'j_mag2'
                    self.report.setdefault('mag_switch', []).append((bf, round(best or 0, 2)))
                    f = bf
                    continue
                choice.append(cur)
            else:
                cur = next(iter(v))
                choice.append(cur)
            f += 1
        return choice, info

    def mag_map(self, p):
        """point in source-mag local space -> BO2-mag (tag_clip) local space, relative to the mag shape"""
        a = self.mag_axis
        d = vsub(p, a['tm'])
        t, ly, dw = vdot(d, a['um']), d[1], vdot(d, a['wm'])
        tb = t * a['k']
        pm, pb = self.cfg.get('src_mag_profile'), self.cfg.get('dst_mag_profile')
        if pm and pb:
            # keep the distance to the nearer mag face (mid-plane profiles: [t, front w, back w])
            def at(prof, tt):
                if tt <= prof[0][0]:
                    return prof[0][1], prof[0][2]
                for (t0, a0, b0), (t1, a1, b1) in zip(prof, prof[1:]):
                    if tt <= t1:
                        x = (tt - t0) / (t1 - t0)
                        return a0 + (a1 - a0) * x, b0 + (b1 - b0) * x
                return prof[-1][1], prof[-1][2]
            f0, b0 = at(pm, t)
            f1, b1 = at(pb, tb)
            if dw < f0:
                wb = f1 + (dw - f0)
            elif dw > b0:
                wb = b1 + (dw - b0)
            else:
                wb = f1 + (dw - f0) / max(1e-6, b0 - f0) * (b1 - f1)
        else:
            wb = dw * self.cfg['mag_depth_scale']
        return vadd(vadd(vadd(a['tb'], vscale(a['ub'], tb)), (0.0, ly, 0.0)), vscale(a['wb'], wb))

    # ------------------------------------------------------------ charging handle
    def handle_track(self, frames):
        """per frame: BO2 handle offset from rest (gun space) from the source charging handle."""
        cfg = self.cfg
        raw = []
        for fr in frames:
            m = self._mw_torso(fr)
            raw.append(vsub((m['j_gun'].inv() * m[cfg['src_handle']]).p, self.handle_ref_m))
        self.handle_raw = raw
        if cfg['handle_hold_open'] and raw and vlen(raw[0]) > 0.5:
            # source starts held open (empty): keep only the pull beyond the hold-open position, stretched
            # to the BO2 travel; the hold-open stretch and the release stay at rest (BO2 has no hold-open)
            h0 = vlen(raw[0])
            axis = vnorm(raw[0])
            dmax = max(vlen(d) for d in raw)
            travel = cfg['handle_max'] or dmax * cfg['handle_scale']
            if dmax - h0 < 0.3:
                self.report['handle'] = 'held open, no pull: kept at rest'
                return [(0.0, 0.0, 0.0)] * len(raw)
            self.report['handle'] = 'held open %.2f, pull to %.2f -> 0..%.2f' % (h0, dmax, travel)
            return [vscale(axis, max(0.0, vlen(d) - h0) / (dmax - h0) * travel) for d in raw]
        out = []
        for d in raw:
            d = vscale(d, cfg['handle_scale']) if cfg['handle_scale'] != 1.0 else d
            if cfg['handle_max'] and vlen(d) > cfg['handle_max']:
                d = vscale(vnorm(d), cfg['handle_max'])
            out.append(d)
        return out

    # ------------------------------------------------------------ main
    def run(self, frames, name='anim', looped=False, blend_start=True, blend_end=True):
        """blend_start / blend_end: ease that end onto the exact BO2 idle pose (only for ends that are
        the idle pose in MW too; raise starts / drop ends are off screen)."""
        rig, rb = self.rig, self.tb
        tmpl = self.template
        self.report = {}
        nfr = len(frames)
        out = xanim.XAnim()
        out.frames = nfr - 1
        out.fps = 30
        out.looped = looped
        out.bones = list(tmpl.bones)
        for b in out.bones:
            out.quats[b] = []
            out.trans[b] = []
        # bones of attachment models the rig does not know (e.g. the fast-mag clamp's tag_fast_mag):
        # keep the template's first-frame value (its rest offset)
        unknown = [b for b in out.bones if b not in rig.rest]
        idle_loc = {}
        for b in out.bones:
            if b in unknown:
                q0 = tmpl.quats.get(b)
                t0 = tmpl.trans.get(b)
                idle_loc[b] = T(q0[0] if q0 else (0.0, 0.0, 0.0, 1.0), t0[0] if t0 else (0.0, 0.0, 0.0))
            else:
                idle_loc[b] = rig.local(self.bo2_idle, b, 0)
        for b in out.bones:   # gun / mag model bones: track values are offsets from rest
            if b in rig.relative:
                idle_loc[b] = T(rig.rest[b].q, (0.0, 0.0, 0.0))
        mags, maginfo = self.choose_mags(frames)
        dual = self.opts.get('dual_mag')
        if dual:
            if dual['bone'] not in out.bones:
                out.bones.append(dual['bone'])
                out.quats[dual['bone']] = []
                out.trans[dual['bone']] = []
            idle_loc[dual['bone']] = T((0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0))
        cfg = self.cfg
        dst_bolt, dst_handle = cfg['dst_bolt'], cfg['dst_handle']
        hdl_d = self.handle_track(frames)
        worst_reach = 0.0
        bolt_d = []
        self.pob_w = {}
        handle_anchor0 = self.anchors['handle']
        for fi, fr in enumerate(frames):
            m = self._mw_torso(fr)
            loc = {}
            if cfg['handle_follow']:
                # the handle anchor rides with the knobs: a hand on the handle follows the BO2 knob even
                # when the BO2 travel differs from the source one (hold-open removed / stretched pull)
                pm = vadd(self.handle_pt_m, self.handle_raw[fi])
                pb = vadd(self.handle_pt_b, hdl_d[fi])
                self.anchors['handle'] = (pm, vsub(pb, pm))
            # gun
            Gm = m['j_gun']
            Gm_s = Gm * T(p=vscale(self.gun_shift, -1))
            delta = self.Gm_ref_s.inv() * Gm_s
            Gb = self.Gb_ref * delta
            gs = self.opts.get('gun_move_scale', 1.0)
            if gs != 1.0:   # MW holds the gun farther from the camera: big moves leave the BO2 view
                Gb = T(Gb.q, vadd(self.Gb_ref.p, vscale(vsub(Gb.p, self.Gb_ref.p), gs)))
            loc['tag_weapon'] = Gb  # tag_torso is the parent of tag_weapon; j_gun stays at rest
            gi_m = Gm.inv()
            # magazine
            def place_mag(mb):
                Mm = gi_m * m[mb]
                Rq = None
                mag_off_well = self.anchors['magwell'][1]
                if self.mag_c_m is not None:
                    mag_pt = (Mm * T(p=self.mag_c_m)).p
                    dwell = vlen(vsub(mag_pt, self.mag_pt_ref_m))
                else:
                    mag_pt = Mm.p
                    dwell = vlen(vsub(Mm.p, self.mag_ref_m))
                carry_side, best = None, None
                for sd in cfg['mag_hands']:
                    pp = (gi_m * m[PALM[sd]]).p
                    dd = vlen(vsub(pp, mag_pt))
                    if best is None or dd < best[0]:
                        best = (dd, sd, pp)
                hand_off = self.field(best[2])
                carried = best[0] < 6.0 and dwell > 0.05
                if carried:
                    carry_side = best[1]
                s = smoothstep(dwell / 3.0) if carried else 0.0
                mag_off = vlerp(mag_off_well, hand_off, s)
                if self.mag_c_m is not None:
                    # rotate about the mag centre: change since the idle, BO2 mag seated with identity rotation
                    Rq = qnorm(qmul(Mm.q, qconj(self.mag_ref_q)))
                    cb = vadd(mag_pt, mag_off)
                    cp = self.opts.get('carry_push')
                    if cp and carried:
                        # push the carried mag + hand further off screen while the mag is away from the well
                        kp = smoothstep((dwell - cp.get('from', 1.5)) / cp.get('ramp', 3.0))
                        cb = vadd(cb, qrot(qconj(Gb.q), vscale(tuple(cp['torso']), kp)))
                    Mb = T(Rq, vsub(cb, qrot(Rq, self.mag_c_b)))
                else:
                    Mb = T(Mm.q, vadd(Mm.p, mag_off))
                return Mm, Mb, Rq, s, carry_side, best, mag_off_well, dwell
            mb = mags[fi]
            Mm, Mb, Rq, s, carry_side, best, mag_off_well, dwell = place_mag(mb)
            loc['tag_clip'] = rig.mag_base.inv() * Mb
            dual = self.opts.get('dual_mag')
            if dual:
                # two BO2 mags (stock SWAT-556 style): the mag in the well rides tag_clip, any other visible
                # MW mag rides dual['bone'] (a gun-model bone whose rest is behind the camera); both meshes are
                # identical, so swapping which bone carries which mag is invisible
                row = maginfo[fi]
                main = next((b for b in ('j_mag1', 'j_mag2') if b in row and row[b][1] < 0.05), mags[fi])
                other = next((b for b in ('j_mag1', 'j_mag2') if b != main and b in row
                              and 0.05 <= row[b][1] < self.opts['mag_hidden']), None)
                if main != mb:
                    loc['tag_clip'] = rig.mag_base.inv() * place_mag(main)[1]
                if other:
                    M2 = place_mag(other)[1]
                    loc[dual['bone']] = T(M2.q, vsub(M2.p, tuple(dual['rest'])))
                    self.report['dual_frames'] = self.report.get('dual_frames', 0) + 1
                else:
                    loc[dual['bone']] = T((0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0))
            # bolt / charging handle
            if cfg['src_bolt']:
                bolt_disp = vsub((gi_m * m[cfg['src_bolt']]).p, self.bolt_ref_m)
            else:
                bolt_disp = (0.0, 0.0, 0.0)
            bolt_d.append(bolt_disp)
            hdl_disp = hdl_d[fi]
            # gun-model bones: the track is an offset from the rest position
            if dst_bolt:
                loc[dst_bolt] = T(rig.rest[dst_bolt].q, bolt_disp)
            loc[dst_handle] = T(rig.rest[dst_handle].q, hdl_disp)
            # camera
            cam = fr['tag_view'].inv() * fr['tag_camera']
            dq = qnorm(qmul(cam.q, qconj(self.cam_ref_q)))
            dq = qpow(dq, self.opts['cam_scale'])
            loc['tag_camera'] = T(dq, rig.rest['tag_camera'].p)
            # arms
            wrist_world = {}
            for side, (sh, el, wr, tw, cl) in ARM.items():
                Hm = gi_m * m[wr]
                palm = (gi_m * m[PALM[side]]).p
                off = self.field(palm)
                if side == carry_side:
                    off = vlerp(mag_off_well, off, s)
                # 0 at the stock grip (exact idle), 1 once the knuckles are 3 in away from it
                wgrip = smoothstep((vlen(vsub(palm, self.Pm_ref[side])) - 0.5) / 2.5)
                from qmath import qslerp
                Cq = qslerp(self.Crot[side], self.Canat[side], wgrip)
                Rg = qnorm(qmul(Hm.q, Cq))
                Pb = vadd(palm, off)
                if side == carry_side and self.mag_axis is not None and self.mag_c_m is not None:
                    # carried mag: place the hand relative to the mag shape (BO2 mag longer / leaning)
                    pl = (Mm.inv() * T(p=palm)).p
                    Pb = vlerp(Pb, (Mb * T(p=self.mag_map(pl))).p, s)
                    Rx = qnorm(qmul(qmul(Rq, self.mag_axis['tilt']), qconj(Rq)))
                    Rg = qslerp(Rg, qnorm(qmul(Rx, Rg)), s)
                pob = self.opts.get('palm_on_base')
                if pob and side == best[1] and self.mag_axis is not None and self.cfg.get('dst_mag_base'):
                    # pushing the mag home with the hand under its base (source palm near the source mag
                    # bottom and close to the mag): put the BO2 palm flat on the BO2 base plate, palm up,
                    # fingers towards the mag front (the source pose only touched it with the fingertips)
                    am = self.mag_axis
                    t_src = vdot(vsub((Mm.inv() * T(p=palm)).p, am['tm']), am['um'])
                    far = pob.get('far', 5.0)
                    wt = (smoothstep((t_src - pob.get('t_from', 5.0)) / pob.get('t_ramp', 1.0)) *
                          smoothstep((far - best[0]) / (far - pob.get('near', 4.0))))
                    if wt > 0:
                        bp, bn = (tuple(v) for v in self.cfg['dst_mag_base'])
                        n_t = vscale(vnorm(bn), -1.0)                      # palm faces the mag top
                        yaw = math.radians(pob.get('yaw', 30.0))
                        f_t = vadd(vscale(am['wb'], -math.cos(yaw)), (0.0, math.sin(yaw), 0.0))
                        f_t = vnorm(vsub(f_t, vscale(n_t, vdot(f_t, n_t))))
                        hl = self.hand_local[side]
                        Rl = qmul(qfrom_basis(f_t, n_t), qconj(qfrom_basis(hl['fwd'], hl['n'])))
                        Rt = qnorm(qmul(Mb.q, Rl))
                        contact = (Mb * T(p=vadd(bp, vscale(bn, pob.get('gap', 0.05))))).p
                        Wp = vsub(contact, qrot(Rt, hl['contact']))
                        Pt = vadd(Wp, qrot(Rt, self.palm_b_local[side]))
                        Pb = vlerp(Pb, Pt, wt)
                        Rg = qslerp(Rg, Rt, wt)
                        self.report['palm_on_base'] = round(max(self.report.get('palm_on_base', 0), wt), 2)
                    self.pob_w[fi] = (round(t_src, 2), round(best[0], 2), round(wt, 2))
                hs = self.opts.get('carry_hand_shift')
                if hs and side == best[1]:
                    # hand on the magazine (carrying it or pushing it home): extra shift in tag_clip-local
                    # space (the BO2 hand is bigger and the Type 25 mag thicker: the fingers sank into the mag).
                    # Weight from the source palm-to-mag-centre distance: 1 within hs_near, 0 beyond hs_far
                    # (the idle grip is ~5.4 in from the DG-56 mag centre)
                    hw = smoothstep((self.opts.get('hs_far', 5.0) - best[0]) /
                                    (self.opts.get('hs_far', 5.0) - self.opts.get('hs_near', 4.0)))
                    if hw > 0:
                        Pb = vadd(Pb, vscale(qrot(Mb.q, tuple(hs)), hw))
                Hb = T(Rg, vsub(Pb, qrot(Rg, self.palm_b_local[side])))
                Wt = Gb * Hb
                wrist_world[side] = Wt
                # shoulder position: BO2 idle + MW shoulder displacement
                S = vadd(rb[sh].p, vsub(m[sh].p, self.ref_m[sh].p))
                l1 = vlen(rig.local(self.bo2_idle, el, 0).p)
                l2 = vlen(rig.local(self.bo2_idle, wr, 0).p)
                W = Wt.p
                dvec = vsub(W, S)
                dist = vlen(dvec)
                reach = l1 + l2 - 0.01
                if dist > reach:
                    # reach: let the shoulder follow the hand (up to max_shoulder_reach), then clamp
                    over = dist - reach
                    move = min(over, self.opts.get('max_shoulder_reach', 1.5))
                    S = vadd(S, vscale(vnorm(dvec), move))
                    over -= move
                    worst_reach = max(worst_reach, over)
                    self.report['shoulder_reach'] = round(max(self.report.get('shoulder_reach', 0), move), 3)
                    dvec = vsub(W, S)
                    dist = vlen(dvec)
                    if dist > reach:
                        W = vadd(S, vscale(vnorm(dvec), reach))
                        dvec = vsub(W, S)
                        dist = reach
                dist = max(dist, abs(l1 - l2) + 0.01)
                dn = vnorm(dvec)
                # pole: BO2 idle pole turned by the MW pole's change since the MW idle
                fr_ref, pole_b_ref = self.pole_ref[side]
                Dp = qmul(self._arm_frame(m[sh].p, m[el].p, m[wr].p), qconj(fr_ref))
                pv = qrot(Dp, pole_b_ref)
                pole = vsub(pv, vscale(dn, vdot(pv, dn)))
                if vlen(pole) < 1e-4:
                    pole = vsub(rb[el].p, rb[sh].p)
                    pole = vsub(pole, vscale(dn, vdot(pole, dn)))
                pole = vnorm(pole)
                a = (l1 * l1 + dist * dist - l2 * l2) / (2 * dist)
                h = math.sqrt(max(0.0, l1 * l1 - a * a))
                E = vadd(vadd(S, vscale(dn, a)), vscale(pole, h))
                # rotations from the reference arm frames
                Sr, Er, Wr = rb[sh].p, rb[el].p, rb[wr].p
                n_ref = vnorm(vcross(vsub(Er, Sr), vsub(Wr, Er)))
                n_new = vnorm(vcross(vsub(E, S), vsub(W, E)))
                A = qmul(qfrom_basis(vsub(E, S), n_new), qconj(qfrom_basis(vsub(Er, Sr), n_ref)))
                Rs = qnorm(qmul(A, rb[sh].q))
                B = qmul(qfrom_basis(vsub(W, E), n_new), qconj(qfrom_basis(vsub(Wr, Er), n_ref)))
                Re = qnorm(qmul(B, rb[el].q))
                Rw = Wt.q
                loc[sh] = T(Rs, S)
                loc[el] = T(qnorm(qmul(qconj(Rs), Re)), idle_loc[el].p)
                wl = qnorm(qmul(qconj(Re), Rw))
                loc[wr] = T(wl, idle_loc[wr].p)
                # forearm twist share
                dlt = qmul(wl, qconj(idle_loc[wr].q))
                _, twq = swing_twist(dlt, (1.0, 0.0, 0.0))
                loc[tw] = T(qnorm(qmul(qpow(twq, 0.5), idle_loc[tw].q)), idle_loc[tw].p)
                # fingers
                C0 = self.Crot[side]
                Rwm = m[wr].q
                Wmi = m[wr].inv()
                fworld = {}
                for b, mbone in FINGERS.items():
                    if ('_%s' % side) not in b or b not in self.Fb_ref:
                        continue
                    Fm = qmul(qconj(Rwm), m[mbone].q)
                    D = qmul(Fm, qconj(self.Fm_ref[b]))
                    D2 = qmul(qmul(qconj(C0), D), C0)
                    fworld[b] = qnorm(qmul(D2, self.Fb_ref[b]))   # relative to the BO2 wrist
                if wgrip > 0:
                    # away from the grip: point each finger segment like the MW one (in the BO2 wrist frame)
                    for b, (c, coff, mbone, mc) in self.fchain.items():
                        if ('_%s' % side) not in b or b not in fworld:
                            continue
                        dm = vsub((Wmi * m[mc]).p, (Wmi * m[mbone]).p)
                        dt = qrot(qconj(Cq), dm)
                        cur = qrot(fworld[b], coff)
                        target = qnorm(qmul(qfrom_to(cur, dt), fworld[b]))
                        fworld[b] = qslerp(fworld[b], target, wgrip)
                for b, fq in fworld.items():
                    p = rig.parent[b]
                    pq = (0.0, 0.0, 0.0, 1.0) if p == wr else fworld.get(p)
                    if pq is None:
                        continue
                    loc[b] = T(qnorm(qmul(qconj(pq), fq)), idle_loc[b].p)
            # write all template bones
            for b in out.bones:
                t = loc.get(b, idle_loc[b])
                out.quats[b].append(t.q)
                out.trans[b].append(t.p)
        self.anchors['handle'] = handle_anchor0
        # first / last frame vs the BO2 idle pose (track values); ease the ends onto it so the
        # animation starts and ends exactly in the idle pose (else the arms pop when idle resumes)
        def idle_track(b):
            if b in rig.relative or b == 'tag_clip' or (dual and b == dual['bone']):
                return (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0)
            return idle_loc[b].q, idle_loc[b].p
        resid = {}
        for end, fi in (('start', 0), ('end', nfr - 1)):
            qe = te = 0.0
            for b in out.bones:
                iq, ip = idle_track(b)
                qe = max(qe, _qangle_deg(out.quats[b][fi], iq))
                te = max(te, vlen(vsub(out.trans[b][fi], ip)))
            resid[end] = (round(qe, 3), round(te, 4))
        K = min(self.opts.get('end_blend', 6), max(0, (nfr - 1) // 2))
        ends = []
        if blend_start and not looped:
            ends.append(lambda i: i)
        if blend_end and not looped:
            ends.append(lambda i: nfr - 1 - i)
        if K:
            for b in out.bones:
                if b == dst_handle and not self.opts['handle_blend']:
                    continue   # fire: the handle is kicked back on frame 0 (stock Type 25 fire does the same)
                iq, ip = idle_track(b)
                for i in range(K):
                    w = 1.0 - smoothstep(i / float(K))          # 1 at the very first / last frame
                    for pick in ends:
                        fi = pick(i)
                        out.quats[b][fi] = qslerp(out.quats[b][fi], iq, w)
                        out.trans[b][fi] = vlerp(out.trans[b][fi], ip, w)
        self.report['idle_residual_before_blend'] = resid
        # tracks the template leaves empty stay empty unless we drive them
        driven = {'tag_weapon', 'tag_clip', 'tag_camera', dst_handle} | ({dst_bolt} if dst_bolt else set())
        if dual:
            driven.add(dual['bone'])
        for b in out.bones:
            if b in driven:
                continue
            if tmpl.quats.get(b) is None and self.bo2_idle.quats.get(b) is None:
                out.quats[b] = None
            if tmpl.trans.get(b) is None and self.bo2_idle.trans.get(b) is None:
                out.trans[b] = None
        # rotation-free parts
        for b in (dst_bolt, dst_handle):
            if b in out.quats:
                out.quats[b] = None
        # bolt: no instant jump at the start (BO2 has no bolt hold-open in idle)
        ramp = self.opts['bolt_ramp']
        if ramp and dst_bolt and vlen(bolt_d[0]) > 0.2:
            for fi in range(min(ramp, nfr)):
                k = fi / float(ramp)
                cur = out.trans['j_bolt'][fi]
                out.trans['j_bolt'][fi] = vlerp((0.0, 0.0, 0.0), cur, k)
        self.report.update(name=name, frames=nfr, reach_overshoot=round(worst_reach, 3),
                           mags=''.join('1' if x == 'j_mag1' else '2' for x in mags))
        self.mag_info = maginfo
        self.mag_choice = mags
        self.bolt_disp = bolt_d
        self.handle_disp = hdl_d
        return out


def events(rt, anim):
    """frame numbers of reload events from the retargeted magazine / bolt tracks"""
    ev = {}
    base = rt.rig.mag_base
    d = []
    for p in anim.trans['tag_clip']:
        d.append(vlen(p))  # local translation relative to the seated position
    out_f = next((i for i, v in enumerate(d) if v > 0.3), None)
    if out_f is not None:
        ev['mag_out'] = out_f
        in_f = next((i for i in range(out_f + 1, len(d)) if d[i] < 0.05 and d[i - 1] >= 0.05), None)
        if in_f is not None:
            ev['mag_in'] = in_f
    bd = [vlen(v) for v in rt.bolt_disp]
    if bd and bd[0] > 1.0:
        rel = next((i for i, v in enumerate(bd) if v < 0.5), None)
        if rel is not None:
            ev['bolt_release'] = rel
    else:
        back = next((i for i, v in enumerate(bd) if v > 1.0), None)
        if back is not None:
            ev['bolt_back'] = back
            rel = next((i for i in range(back, len(bd)) if bd[i] < 0.5), None)
            if rel is not None:
                ev['bolt_release'] = rel
    hd = [vlen(v) for v in getattr(rt, 'handle_disp', [])]
    pull = next((i for i, v in enumerate(hd) if v > 0.5), None)
    if pull is not None:
        ev['handle_back'] = pull
        rel = next((i for i in range(pull, len(hd)) if hd[i] < 0.3), None)
        if rel is not None:
            ev['handle_release'] = rel
    return ev
