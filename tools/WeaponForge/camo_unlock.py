"""Unlock the normal (challenge) camos for every weapon, MW3 ports included (2026-11-26).

Why: BO2 gates camos by mp/statsmilestones1.csv rows (col 3 = weapon group, col 9 = camo name, col 2 = target,
col 13 = include list, col 8 = exclude list).  BG_UnlockablesItemOptionLockedByChallenge reads the per-itemIndex
stat from mpStats and locks while stat < target; a target of 0 skips the check (hydrogen RE report
_modtools/_hydrogen_drafts/camo_lock_1126).  The MW3 ports sit in the stock weapon groups, so they inherit
these rows with empty stats -> locked.

Fix: ship a mod copy of statsmilestones1.csv with col 2 = 0 on every camo row except the entitlement rows
(col 4 'digital_unlock': elite / collectors / ghost / roxann, already 0 and gated by DLC masks).
This also unlocks gold / diamond for every weapon (stock guns too).

Per-item groups (1126 user: MW3 launchers showed only diamond): weapon_launcher rows are not per group but
per weapon -- col 13 include list = 'usrpg' / 'smaw' / 'fhj18' (one 15-camo ladder each).  A new weapon in
such a group matches no row, and the CAC camo page only lists camos that have a challenge for the item ->
only the group-wide diamond shows.  Fix: new statstable refs of a group whose camo rows all carry an include
list are appended to the include list of one stock template weapon's ladder (TEMPLATE_REF, else the first
ref seen).
"""
import csv
import io
import os

REL = "mp/statsmilestones1.csv"
TEMPLATE_REF = {"weapon_launcher": "usrpg"}


def _camo_rows(text):
    return [r for r in csv.reader(text.splitlines()) if len(r) > 13 and r[9].startswith("camo_")]


def plan_includes(text, new_refs):
    """new_refs: {group: [ref, ...]} of weapons the stock table does not know.
    -> {template_ref: [new refs]} for groups whose camo rows all use an include list (col 13)."""
    rows = _camo_rows(text)
    plan = {}
    for grp, refs in sorted(new_refs.items()):
        g = [r for r in rows if r[3] == grp]
        if not g or any(not r[13].strip() for r in g):
            continue  # group-wide rows exist -> new weapons are already covered
        seen = [t for r in g for t in r[13].split()]
        tpl = TEMPLATE_REF.get(grp) if TEMPLATE_REF.get(grp) in seen else seen[0]
        plan.setdefault(tpl, []).extend(x for x in refs if x not in seen)
    return {k: v for k, v in plan.items() if v}


def unlock_rows(text, includes=None):
    """-> (new text, number of rows changed). Only touched lines are re-serialised.
    includes: {template_ref: [refs]} -> refs appended to col 13 of every camo row that lists template_ref."""
    includes = includes or {}
    nl = "\r\n" if "\r\n" in text else "\n"
    out, n = [], 0
    for line in text.split(nl):
        row = next(csv.reader([line]), None) if line else None
        if row and len(row) > 9 and row[9].startswith("camo_") and row[4] != "digital_unlock":
            changed = False
            if row[2] not in ("", "0"):
                row[2] = "0"
                changed = True
            if len(row) > 13:
                toks = row[13].split()
                add = [x for tpl, extra in includes.items() if tpl in toks for x in extra if x not in toks]
                if add:
                    row[13] = " ".join(toks + add)
                    changed = True
            if changed:
                buf = io.StringIO()
                csv.writer(buf, lineterminator="").writerow(row)
                line = buf.getvalue()
                n += 1
        out.append(line)
    return nl.join(out), n


def _weapon_refs(path):
    with open(path, "r", encoding="latin-1", newline="") as f:
        return {(r[2], r[4]) for r in csv.reader(f) if len(r) > 4 and r[2].startswith("weapon_") and r[4]}


def add(paths, raw, zone, log=print):
    """Write raw/mp/statsmilestones1.csv (stock copy, camo targets 0, new launchers on the usrpg ladder)
    and append its zone line.  Call after the mod's mp/statstable.csv has been written into raw."""
    import modpack
    src = modpack.stock_table(paths, REL)
    if not src:
        raise SystemExit("camo_unlock: stock %s not found in patch_mp.ff" % REL)
    with open(src, "r", encoding="latin-1", newline="") as f:
        stock_text = f.read()
    new_refs = {}
    mod_st = os.path.join(raw, "mp", "statstable.csv")
    stock_st = modpack.stock_table(paths, "mp/statstable.csv")
    if os.path.isfile(mod_st) and stock_st:
        for grp, ref in sorted(_weapon_refs(mod_st) - _weapon_refs(stock_st)):
            new_refs.setdefault(grp, []).append(ref)
    else:
        log("camo_unlock: WARNING no mod/stock statstable -> include lists unchanged")
    includes = plan_includes(stock_text, new_refs)
    text, n = unlock_rows(stock_text, includes)
    for tpl, extra in includes.items():
        log("camo_unlock: camo ladder of %s also covers %s" % (tpl, " ".join(extra)))
    dst = os.path.join(raw, *REL.split("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="latin-1", newline="") as f:
        f.write(text)
    line = "stringtable," + REL
    if line not in zone:
        zone.append(line)
    log("camo_unlock: %s, %d camo challenge rows changed" % (REL, n))
    return n


def merge_file(dst, src):
    """Merge two camo_unlock copies of statsmilestones1.csv into dst (modpack): rows by position,
    col 2 = smaller number, col 13 = token union (dst order first).  -> number of rows changed in dst."""
    def read(p):
        with open(p, "r", encoding="latin-1", newline="") as f:
            t = f.read()
        return t, ("\r\n" if "\r\n" in t else "\n")
    ta, nl = read(dst)
    tb, _ = read(src)
    la, lb = ta.split(nl), tb.split(nl if nl in tb else "\n")
    if len(la) != len(lb):
        raise RuntimeError("row count differs (%d vs %d)" % (len(la), len(lb)))
    n = 0
    for i, (x, y) in enumerate(zip(la, lb)):
        if x == y or not x or not y:
            continue
        ra, rb = next(csv.reader([x])), next(csv.reader([y]))
        if ra[0] != rb[0]:
            raise RuntimeError("row %d key differs (%s vs %s)" % (i, ra[0], rb[0]))
        if len(ra) > 2 and len(rb) > 2 and ra[2] != rb[2]:
            try:
                ra[2] = str(min(int(ra[2] or 0), int(rb[2] or 0)))
            except ValueError:
                ra[2] = rb[2]
        if len(ra) > 13 and len(rb) > 13:
            toks = ra[13].split()
            toks += [t for t in rb[13].split() if t not in toks]
            if toks:
                ra[13] = " ".join(toks)
        buf = io.StringIO()
        csv.writer(buf, lineterminator="").writerow(ra)
        if buf.getvalue() != x:
            la[i] = buf.getvalue()
            n += 1
    with open(dst, "w", encoding="latin-1", newline="") as f:
        f.write(nl.join(la))
    return n
