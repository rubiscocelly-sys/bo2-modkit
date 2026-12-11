"""Loader for the MP5 / UMP45 drafts (drafted separately, kept in smg_drafts\).
Each tool calls add('<section>', GUNS) right after its own GUNS table."""
import importlib.util
import os

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'smg_drafts')
SECTIONS = {'build_mod': 'GUNS', 'make_scene': 'MAKE_SCENE', 'pack_anims': 'PACK_ANIMS',
            'bo2_only': 'BO2_ONLY', 'attach_anims': 'ATTACH_ANIMS'}


def _load(name):
    spec = importlib.util.spec_from_file_location('smgd_' + name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def add(section, guns, snd=None):
    """section: one of SECTIONS keys, or 'sounds'."""
    for g in ('mp5', 'ump45', 'pm9', 'p90', 'pp90m1', 'm4', 'ak47', 'g36c', 'cm901', 'fad', 'm16', 'scar', 'type95', 'mk14',
              'm60', 'mg36', 'mk46', 'pecheneg', 'sa80',
              'as50', 'barrett', 'dragunov', 'l96a1', 'msr', 'rsass',
              '1887', 'aa12', 'ksg', 'spas12', 'striker', 'usas12',
              'fmg9', 'g18', 'mp9', 'skorpion',
              '44magnum', 'deserteagle', 'fnfiveseven', 'mp412', 'p99', 'usp45',
              'javelin', 'stinger', 'xm25'):   # MW3 launchers (1125; sounds drafts optional until made)
        if section == 'sounds':
            if not os.path.isfile(os.path.join(HERE, g + '_sounds.py')):
                continue
            guns[g] = _load(g + '_sounds').GUNS[g]
            continue
        cfg = getattr(_load(g + '_build'), SECTIONS[section], {}).get(g)
        if cfg is None:          # section not drafted for this gun (launchers have no ATTACH_ANIMS)
            continue
        if section == 'pack_anims' and isinstance(cfg.get('notes'), str):
            cfg['notes'] = snd.GUNS[g]['notes'] if g in snd.GUNS else {}
        guns[g] = cfg
