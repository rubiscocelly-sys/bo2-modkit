"""CharForge character packages: shared by charforge.py (stand-alone mod) and WeaponForge (merged mod).

A package is a finished build in CharForge/work/<name>/ with a manifest character.json:
  {"name", "label", "factions": ["seals", ...], "body", "parts": [...], "viewhands",
   "images": [...], "materials": [...], "xmodels": [...], "built": "..."}
Its raw/ folder holds the assets (images/*.iwi, materials/, xmodel/, model_export/).

Runtime: one generated script storage/t6/scripts/mp/charforge.gsc. For the loaded mod (fs_game) it
looks up which characters that mod contains and which factions they replace; registry installed.json
records mod -> characters and is rewritten by every install / uninstall, so the script never precaches a
model that the loaded mod.ff does not contain.
"""
import json, os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
GAME = paths.GAME
WORK = os.path.join(HERE, 'work')
REGISTRY = os.path.join(HERE, 'installed.json')
SCRIPTS = paths.SCRIPTS_MP
GSC_NAME = 'charforge.gsc'
HITBOX_ZONE, HITBOX_MODEL = 'faction_seals_mp.ff', 'c_usa_mp_seal6_assault_fb'  # same skeleton as templates
# game[team] values set by maps/mp/teams/_teamset_*.gsc (snow / wet / sand variants use the same name)
FACTIONS = {'seals': '海豹突击队', 'fbi': 'FBI', 'isa': 'ISA', 'pmc': '雇佣兵', 'pla': '解放军', 'cd': 'Cordis Die'}
FACTION_SIDE = {'seals': '盟军', 'fbi': '盟军', 'isa': '盟军', 'pmc': '敌军', 'pla': '敌军', 'cd': '敌军'}
# from patch_mp.ff mp/mapstable.csv (31 maps; weather variants use the same faction name)
FACTION_MAPS = {
    'seals': ['Cargo', 'Carrier', 'Drone', 'Hijacked', 'Standoff', 'Turbine', 'Nuketown 2025', 'Mirage', 'Encore',
              'Magma', 'Pod', 'Downhill（雪地）', 'Frost（雪地）', 'Uplink（雨天）'],
    'fbi': ['Aftermath', 'Express', 'Raid', 'Grind', 'Studio', 'Detour', 'Rush', 'Takeoff'],
    'isa': ['Meltdown', 'Overflow', 'Plaza', 'Slums', 'Yemen', 'Hydro', 'Vertigo', 'Dig', 'Cove（沙漠）'],
    'pmc': ['Aftermath', 'Express', 'Hijacked', 'Plaza', 'Raid', 'Slums', 'Standoff', 'Nuketown 2025', 'Grind',
            'Encore', 'Studio', 'Detour', 'Rush', 'Takeoff', 'Downhill（雪地）', 'Frost（雪地）'],
    'pla': ['Cargo', 'Carrier', 'Drone', 'Mirage', 'Magma', 'Pod', 'Uplink（雨天）'],
    'cd': ['Meltdown', 'Overflow', 'Turbine', 'Yemen', 'Hydro', 'Vertigo', 'Dig', 'Cove（沙漠）'],
}
# player classes = stock bodytypes picked by set_player_model from the primary weapon class
# (weapon_sniper -> rifle, weapon_cqb -> spread, weapon_lmg -> mg, weapon_smg -> smg, anything else -> default;
# multi-team modes always use default). Config "classes": [] = every class of the listed factions.
CLASSES = {'assault': ('default', '突击步枪兵'), 'smg': ('smg', '冲锋枪兵'), 'sniper': ('rifle', '狙击兵'),
           'shotgun': ('spread', '霰弹兵'), 'lmg': ('mg', '机枪兵')}
MODS = os.path.join(GAME, 'storage', 't6', 'mods')
MOD_FILES = ('mod.ff', 'mod.iwd', 'mod.json')  # the only files any tool here installs; player data stays


# ---------------------------------------------------------------- packages

def manifest_path(name):
    return os.path.join(WORK, name, 'character.json')


def load(name):
    m = json.load(open(manifest_path(name), encoding='utf-8'))
    m['dir'] = os.path.join(WORK, name)
    return m


def list_packages():
    out = []
    if os.path.isdir(WORK):
        for n in sorted(os.listdir(WORK)):
            if os.path.isfile(manifest_path(n)):
                out.append(load(n))
    return out


def write_manifest(work, data):
    data = dict(data, built=time.strftime('%Y-%m-%d %H:%M'))
    json.dump(data, open(os.path.join(work, 'character.json'), 'w', encoding='utf-8'), ensure_ascii=False,
              indent=2)


def slots(m):
    """Runtime keys a character fills: '<faction>' (every class) or '<faction>:<bodytype>'."""
    cls = m.get('classes') or []
    for c in cls:
        if c not in CLASSES:
            raise ValueError('%s: unknown class %r (valid: %s)' % (m['name'], c, ', '.join(CLASSES)))
    return [f if not cls else '%s:%s' % (f, CLASSES[c][0]) for f in m['factions'] for c in (cls or [None])]


def slot_label(key):
    f, _, b = key.partition(':')
    name = FACTIONS.get(f, f)
    return name if not b else name + next((v[1] for v in CLASSES.values() if v[0] == b), b)


def check(manifests):
    """No two characters in one mod may fill the same faction (or faction + class). A character for a
    whole faction and a class-specific one for the same faction may coexist (the class one wins)."""
    seen = {}
    for m in manifests:
        for f in m['factions']:
            if f not in FACTIONS:
                raise ValueError('%s: unknown faction %r (valid: %s)' % (m['name'], f, ', '.join(FACTIONS)))
        for k in slots(m):
            if k in seen:
                raise ValueError('%s is replaced by both %s and %s' % (k, seen[k], m['name']))
            seen[k] = m['name']
    # physics chain bones get their tracks from one shared set of player anims: names must be unique
    bones = {}
    for m in manifests:
        for b in (m.get('phys') or {}).get('bones', []):
            if b in bones:
                raise ValueError('physics chain bone %s is used by both %s and %s (rename a chain)'
                                 % (b, bones[b], m['name']))
            bones[b] = m['name']


def phys_xanims(manifests):
    """Stock player anims overridden with baked chain tracks (union over the packages)."""
    return sorted({n for m in manifests for n in (m.get('phys') or {}).get('xanims', [])})


def zone_lines(manifests):
    """Images, then materials, then xmodels (each character: body, attachments, viewhands).
    hitbox.patch relies on a character's models being consecutive XModel assets in the zone.
    Baked physics anims (physbake) go first."""
    lines = ['xanim,%s' % n for n in phys_xanims(manifests)]
    for kind in ('images', 'materials'):
        if kind == 'materials' and any(n.endswith('_thermal') for m in manifests for n in m[kind]):
            # stock images the thermal materials use: references only, not packed into mod.iwd
            lines += ['image,,thermal_gradient2', 'image,,sw_radiant_default']
        for m in manifests:
            lines += [l for l in ['%s,%s' % (kind[:-1], n) for n in m[kind]] if l not in lines]  # shared refs once
    for m in manifests:
        lines += ['xmodel,%s' % n for n in [m['body']] + m['parts'] + [m['viewhands']]]
    xs, cs = face_assets(manifests)
    return lines + ['xanim,%s' % n for n in xs if 'xanim,%s' % n not in lines] + ['script,%s' % c for c in cs]


def asset_names(manifests):
    return {n for m in manifests for k in ('images', 'materials', 'xmodels') for n in m[k]} | set(phys_xanims(manifests)) | \
        set(face_assets(manifests)[0])


def copy_raw(manifests, dst_raw):
    for m in manifests:
        src = os.path.join(m['dir'], 'raw')
        for sub in ('images', 'materials', 'xmodel', 'model_export'):
            s = os.path.join(src, sub)
            if os.path.isdir(s):
                shutil.copytree(s, os.path.join(dst_raw, sub), dirs_exist_ok=True)
    if phys_xanims(manifests):
        import physbake
        physbake.merge(manifests, os.path.join(dst_raw, 'xanim'))
    # face anims (face_anims, 2026-12-03): pf_* and the patched clientscripts are the same for every package
    for m in manifests:
        f = m.get('face') or {}
        for n in f.get('xanims', []):
            os.makedirs(os.path.join(dst_raw, 'xanim'), exist_ok=True)
            dst = os.path.join(dst_raw, 'xanim', n)
            if n.startswith('pb_') and os.path.isfile(dst):
                # stripped stock death anim vs a physics-merged one: keep the physics bake, drop its face tracks
                import facetune
                out = facetune.strip_face(open(dst, 'rb').read(), facetune.face_bones())
                if out is not None:
                    open(dst, 'wb').write(out)
                continue
            shutil.copyfile(os.path.join(m['dir'], 'raw', 'xanim', n), dst)
        for c in f.get('scripts', []):
            os.makedirs(os.path.dirname(os.path.join(dst_raw, c)), exist_ok=True)
            shutil.copyfile(os.path.join(m['dir'], 'raw', c), os.path.join(dst_raw, c))


def face_assets(manifests):
    """(pf_* xanims, csc scripts) carried by any package with face_anims."""
    xs = sorted({n for m in manifests for n in (m.get('face') or {}).get('xanims', [])})
    cs = sorted({n for m in manifests for n in (m.get('face') or {}).get('scripts', [])})
    return xs, cs


def post_link(ff, manifests, log=print, zone_name='mod'):
    """Stock hitboxes for every character's main model (see hitbox.py)."""
    import hitbox
    # one unpack / repack of the ff for all characters (it used to be one per character: ~1.5 min each)
    chars = [(m['body'], m['parts']) for m in manifests]
    viewhands = [m['viewhands'] for m in manifests if m['viewhands'] not in
                 {n for body, parts in chars for n in [body] + list(parts)}]
    for line in hitbox.patch_many(ff, os.path.join(GAME, 'zone', 'all', HITBOX_ZONE), HITBOX_MODEL,
                                  chars, list(dict.fromkeys(viewhands)), zone_name=zone_name):
        log('判定框：' + line)


def package_size(m):
    """(mod.ff bytes, mod.iwd bytes) of the package's stand-alone build, 0 when missing."""
    out = os.path.join(m['dir'], 'zone_out', m['name'])
    return tuple(os.path.getsize(os.path.join(out, f)) if os.path.isfile(os.path.join(out, f)) else 0
                 for f in ('mod.ff', 'mod.iwd'))


def preview_path(m, make=False):
    """work/<name>/preview_blender.png (Blender EEVEE front view), falling back to preview.png (PIL).
    make=True renders preview.png if missing."""
    pb = os.path.join(m['dir'], 'preview_blender.png')
    if os.path.isfile(pb):
        return pb
    p = os.path.join(m['dir'], 'preview.png')
    if make and not os.path.isfile(p):
        import subprocess, sys
        exp = os.path.join(m['dir'], 'raw', 'model_export')
        models = '+'.join(os.path.join(exp, n + '_lod0.gltf') for n in [m['body']] + m['parts'])
        flags = 0x08000000 if os.name == 'nt' else 0
        subprocess.run([sys.executable, '-I', os.path.join(HERE, 'preview.py'), p, 'front', models,
                        '--tex', m['dir']], capture_output=True, creationflags=flags)
    return p if os.path.isfile(p) else None


# ---------------------------------------------------------------- installed mods

def standalone_mod(name):
    return 'mp_' + name


def install_standalone(name, log=print):
    """Install package <name> as its own mod storage/t6/mods/mp_<name> (mod.ff + mod.iwd + mod.json)."""
    if game_running():
        raise RuntimeError('游戏（Plutonium）正在运行：先完全关闭再安装')
    m = load(name)
    out = os.path.join(m['dir'], 'zone_out', name)
    ff, iwd = os.path.join(out, 'mod.ff'), os.path.join(out, 'mod.iwd')
    if not (os.path.isfile(ff) and os.path.isfile(iwd)):
        raise RuntimeError('%s 的构建产物不完整（缺 mod.ff 或 mod.iwd），先用 charforge.py build 重新构建' % name)
    dst = os.path.join(MODS, standalone_mod(name))
    os.makedirs(dst, exist_ok=True)
    shutil.copyfile(ff, os.path.join(dst, 'mod.ff'))
    shutil.copyfile(iwd, os.path.join(dst, 'mod.iwd'))
    json.dump({'name': standalone_mod(name), 'author': 'CharForge',
               'description': 'Player model %s -> %s' % (name, '/'.join(m['factions'])), 'version': '0.2'},
              open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'))
    log('已安装 %s → %s' % (name, dst))
    register(standalone_mod(name), [m], log=log)


def game_running():
    """True while a Plutonium / T6 process exists (replacing a loaded mod.ff crashes the game on reload)."""
    import subprocess
    try:
        out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True,
                             errors='replace').stdout.lower()
    except Exception:
        return False
    names = [l.split('","')[0].strip('"') for l in out.splitlines() if l]
    return any(n.startswith(('plutonium', 't6mp', 't6r', 't6zm')) for n in names)


def install_merged(mod, names, log=print):
    """Link several built packages into ONE mod storage/t6/mods/<mod> (mod.ff + mod.iwd + mod.json).
    Work folder: work/_merged_<mod>/ (raw copied from the packages, zone, Linker output)."""
    import subprocess
    if not mod.lower().startswith('mp_'):
        raise ValueError('mod name must start with mp_: %r' % mod)
    if game_running():
        raise RuntimeError('游戏（Plutonium）正在运行：先完全关闭再安装')
    manifests = [load(n) for n in names]
    check(manifests)
    work = os.path.join(WORK, '_merged_' + mod.lower())
    if os.path.isdir(work):
        shutil.rmtree(work)
    raw = os.path.join(work, 'raw')
    copy_raw(manifests, raw)
    proj = mod.lower()
    zs = os.path.join(work, 'zone_source')
    os.makedirs(zs)
    lines = ['>game,T6', '>name,mod', '>iwd,mod', ''] + zone_lines(manifests)
    open(os.path.join(zs, proj + '.zone'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    oat = paths.LINKER
    r = subprocess.run([oat, '--base-folder', work, '--load', os.path.join(GAME, 'zone', 'all', 'patch_mp.ff'),
                        '--load', os.path.join(GAME, 'zone', 'all', 'common_mp.ff'), proj],
                       capture_output=True, text=True, errors='replace')
    tail = [l for l in (r.stdout + r.stderr).splitlines() if not l.startswith(('Loaded ', 'Unloaded '))]
    log('\n'.join(tail[-8:]))
    out = os.path.join(work, 'zone_out', proj)
    ff, iwd = os.path.join(out, 'mod.ff'), os.path.join(out, 'mod.iwd')
    if r.returncode != 0 or not (os.path.isfile(ff) and os.path.isfile(iwd)):
        raise RuntimeError('Linker failed for %s' % mod)
    post_link(ff, manifests, log)
    dst = os.path.join(MODS, mod)
    os.makedirs(dst, exist_ok=True)
    shutil.copyfile(ff, os.path.join(dst, 'mod.ff'))
    shutil.copyfile(iwd, os.path.join(dst, 'mod.iwd'))
    json.dump({'name': mod, 'author': 'CharForge', 'version': '0.3',
               'description': 'Player models: ' + '; '.join(
                   '%s -> %s' % (m['name'], '/'.join(slots(m))) for m in manifests)},
              open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'))
    log('已安装 %s（%s）→ %s（mod.ff %.1f MB + mod.iwd %.1f MB）' % (
        mod, '、'.join(names), dst, os.path.getsize(ff) / 1048576, os.path.getsize(iwd) / 1048576))
    register(mod, manifests, log=log)


def remove_mod_files(mod, log=print):
    """Delete only mod.ff / mod.iwd / mod.json of a mod folder (the game keeps player data in it) and
    drop the mod from the registry. Returns the removed file names."""
    dst = os.path.join(MODS, mod)
    removed = []
    for fn in MOD_FILES:
        q = os.path.join(dst, fn)
        if os.path.isfile(q):
            os.remove(q)
            removed.append(fn)
    if removed:
        left = os.listdir(dst) if os.path.isdir(dst) else []
        log('已从 %s 删除 %s%s' % (mod, '、'.join(removed), '（保留游戏写入的玩家数据：%s）' % '、'.join(left) if left
                                    else ''))
        if os.path.isdir(dst) and not left:
            os.rmdir(dst)
    register(mod, [], log=log)
    return removed


def uninstall_standalone(name, log=print):
    return remove_mod_files(standalone_mod(name), log)


def scan_mods():
    """Every folder in storage/t6/mods: files, description and the characters it carries (registry)."""
    reg = _read_registry()
    out = []
    if not os.path.isdir(MODS):
        return out
    for mod in sorted(os.listdir(MODS)):
        d = os.path.join(MODS, mod)
        if not os.path.isdir(d):
            continue
        info = {'mod': mod, 'dir': d, 'files': {}, 'description': '', 'characters': reg.get(mod, [])}
        for fn in MOD_FILES:
            q = os.path.join(d, fn)
            if os.path.isfile(q):
                info['files'][fn] = os.path.getsize(q)
        try:
            info['description'] = json.load(open(os.path.join(d, 'mod.json'), encoding='utf-8')).get('description', '')
        except Exception:
            pass
        out.append(info)
    return out


# ---------------------------------------------------------------- registry + runtime script

def _read_registry():
    if os.path.isfile(REGISTRY):
        return json.load(open(REGISTRY, encoding='utf-8'))
    return {}


def register(mod_name, manifests, log=print):
    """Record which characters mod_name now contains (empty list = none) and rewrite charforge.gsc."""
    check(manifests)
    reg = _read_registry()
    if manifests:
        reg[mod_name] = [dict({k: m[k] for k in ('name', 'factions', 'body', 'parts', 'viewhands')},
                              classes=list(m.get('classes') or [])) for m in manifests]
    else:
        reg.pop(mod_name, None)
    # forget mods whose mod.ff is gone (removed by hand)
    for mod in list(reg):
        if not os.path.isfile(os.path.join(GAME, 'storage', 't6', 'mods', mod, 'mod.ff')):
            reg.pop(mod)
    json.dump(reg, open(REGISTRY, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    write_gsc(reg, log)
    return reg


def write_gsc(reg, log=print):
    # older per-character scripts (charforge_<name>.gsc) are replaced by the single generated one
    for fn in os.listdir(SCRIPTS):
        if fn.startswith('charforge_') and fn.endswith('.gsc'):
            os.remove(os.path.join(SCRIPTS, fn))
            log('删除旧脚本 ' + fn)
    path = os.path.join(SCRIPTS, GSC_NAME)
    if not reg:
        if os.path.isfile(path):
            os.remove(path)
            log('没有任何 mod 带人物模型，删除 ' + GSC_NAME)
        return None
    blocks = []
    for mod in sorted(reg):
        calls = []
        for c in reg[mod]:
            for key in slots(c):
                calls.append('\t\tcharforge_add( "%s", "%s", "%s", "%s" );'
                             % (key, c['body'], ' '.join(c['parts']), c['viewhands']))
        lm = mod.lower()  # fs_game is lowered too: folder names may carry capitals (mp_FennyGordon)
        blocks.append('\tif ( fs == "mods/%s" || fs == "%s" )\n\t{\n%s\n\t}' % (lm, lm, '\n'.join(calls)))
    src = GSC_TEMPLATE.replace('%BLOCKS%', '\n\n'.join(blocks))
    open(path, 'w', encoding='ascii', newline='\r\n').write(src)
    log('已生成 %s（%s）' % (GSC_NAME, '；'.join('%s: %s' % (mod, ', '.join(
        '%s→%s' % (c['name'], '/'.join(slots(c))) for c in reg[mod])) for mod in sorted(reg))))
    return path


GSC_TEMPLATE = r'''// Generated by _modtools\CharForge (charforge.py install / WeaponForge install). Do not edit.
// For the loaded mod (fs_game) it replaces the player models of the listed factions with CharForge
// characters: body + skinned attachments + first-person arms, humans and bots alike. Players of the
// other factions keep their stock models. Mods that are not listed are left untouched.

main()
{
	fs = tolower( getdvar( "fs_game" ) );
	level.charforge_count = 0;
	level.charforge_body = [];
	level.charforge_parts = [];
	level.charforge_viewhands = [];

%BLOCKS%

	if ( level.charforge_count == 0 )
	{
		return;
	}

	func = getfunction( "maps/mp/teams/_teams", "set_player_model" );

	if ( !isdefined( func ) )
	{
		println( "charforge: set_player_model not found, model swap disabled" );
		return;
	}

	replacefunc( func, ::charforge_set_player_model );
	println( "charforge: " + level.charforge_count + " faction(s) replaced for " + fs );
}

charforge_add( faction, body, parts, viewhands )
{
	level.charforge_body[ faction ] = body;
	level.charforge_parts[ faction ] = [];

	// a character without attachments passes "" -> no parts (never rely on strtok of an empty string)
	if ( parts != "" )
	{
		level.charforge_parts[ faction ] = strtok( parts, " " );
	}

	level.charforge_viewhands[ faction ] = viewhands;
	level.charforge_count++;
	precachemodel( body );

	for ( i = 0; i < level.charforge_parts[ faction ].size; i++ )
	{
		precachemodel( level.charforge_parts[ faction ][ i ] );
	}

	precachemodel( viewhands );
}

// stock maps\mp\teams\_teams::set_player_model, plus the faction check
charforge_set_player_model( team, weapon )
{
	weaponclass = maps\mp\_utility::getweaponclass( weapon );
	bodytype = "default";

	switch ( weaponclass )
	{
		case "weapon_sniper":
			bodytype = "rifle";
			break;
		case "weapon_cqb":
			bodytype = "spread";
			break;
		case "weapon_lmg":
			bodytype = "mg";
			break;
		case "weapon_smg":
			bodytype = "smg";
			break;
	}

	self detachall();
	self setmovespeedscale( 1 );
	self setsprintduration( 4 );
	self setsprintcooldown( 0 );

	if ( level.multiteam )
	{
		bodytype = "default";

		switch ( team )
		{
			case "team7":
			case "team8":
				team = "allies";
				break;
		}
	}

	// slot = "<faction>:<bodytype>" (class-specific character) or "<faction>" (whole faction)
	slot = undefined;

	if ( isdefined( game[ team ] ) )
	{
		faction = game[ team ];

		if ( isdefined( level.charforge_body[ faction + ":" + bodytype ] ) )
		{
			slot = faction + ":" + bodytype;
		}
		else if ( isdefined( level.charforge_body[ faction ] ) )
		{
			slot = faction;
		}
	}

	if ( isdefined( slot ) )
	{
		self setmodel( level.charforge_body[ slot ] );
		parts = level.charforge_parts[ slot ];

		for ( i = 0; i < parts.size; i++ )
		{
			// "" = skinned to the body skeleton, 1 = no collision (hits use the main body only)
			self attach( parts[ i ], "", 1 );
		}

		self setviewmodel( level.charforge_viewhands[ slot ] );
		return;
	}

	self [[ game["set_player_model"][team][bodytype] ]]();
}
'''
