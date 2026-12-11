# -*- coding: utf-8 -*-
"""WeaponForge GUI - BO2 (Plutonium T6) weapon stat editor."""
import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import forge_core as core  # noqa: E402
import collection  # noqa: E402
from forge_data import (CATEGORIES, FIELD_GROUPS, FIELD_INDEX, INCH_PER_METER,  # noqa: E402
                        PLUTONIUM_PREPATCHED, weapon_info)

APP_TITLE = "BO2 武器修改器 WeaponForge"
SCOPES = [("当前武器", "weapon"), ("当前分类", "category"), ("全部枪械", "guns"), ("全部武器资源", "all")]
OPS = [("乘以", "mul"), ("设为", "set"), ("加上", "add")]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1280x800")
        self.minsize(1000, 640)
        self.paths = core.Paths()
        self.profile = core.load_profile()
        self.vanilla = None
        self.current = None
        self.rows = {}           # key -> dict(widgets)
        self.busy = False
        self.msgs = queue.Queue()
        self._build_ui()
        self.after(100, self._poll)
        self.after(200, self._startup)

    # ------------------------------------------------------------- layout
    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass
        style.configure("Edited.TLabel", foreground="#c0392b")
        style.configure("Dim.TLabel", foreground="#777777")
        style.configure("Head.TLabel", font=("Microsoft YaHei UI", 13, "bold"))
        style.configure("Sub.TLabel", font=("Microsoft YaHei UI", 10, "bold"))
        # row height from the font (the default clips CJK text on high-DPI screens)
        from tkinter import font as tkfont
        style.configure("Treeview", rowheight=tkfont.nametofont("TkDefaultFont").metrics("linespace") + 8)

        # global bar: what gets built into mp_weaponforge and installed
        bar = ttk.Frame(self, padding=(8, 6))
        bar.pack(side="top", fill="x")
        ttk.Label(bar, text=core.MOD_NAME, style="Sub.TLabel").pack(side="left")
        ttk.Label(bar, text="  武器数值 + 模组管理页里勾选的内容，一起打包成这一个 mod",
                  style="Dim.TLabel").pack(side="left")
        ttk.Button(bar, text="从游戏移除", command=self.do_uninstall).pack(side="right")
        self.install_btn = ttk.Button(bar, text="安装到游戏", command=self.do_install)
        self.install_btn.pack(side="right", padx=(0, 6))
        self.pack_var = tk.StringVar(value=self.profile.get("pack_mode", "full"))
        ttk.Radiobutton(bar, text="精简", value="slim", variable=self.pack_var,
                        command=self._opts_changed).pack(side="right", padx=(0, 14))
        ttk.Radiobutton(bar, text="完整", value="full", variable=self.pack_var,
                        command=self._opts_changed).pack(side="right")
        ttk.Label(bar, text="打包方式：").pack(side="right")

        # bottom: log + status (packed before the pages so it keeps its height)
        bottom = ttk.Frame(self, padding=(8, 4))
        bottom.pack(side="bottom", fill="x")
        self.status = ttk.Label(bottom, text="")
        self.status.pack(anchor="w")
        self.log_box = ScrolledText(bottom, height=4, font=("Consolas", 9), state="disabled")
        self.log_box.pack(fill="x")

        self.pages = ttk.Notebook(self)
        self.pages.pack(fill="both", expand=True, padx=8)
        wpage = ttk.Frame(self.pages, padding=(0, 6, 0, 0))
        mpage = ttk.Frame(self.pages, padding=8)
        self.pages.add(wpage, text="  武器数值  ")
        self.pages.add(mpage, text="  模组管理  ")

        # ---- page 1: weapon numbers
        wbar = ttk.Frame(wpage)
        wbar.pack(side="top", fill="x", pady=(0, 6))
        ttk.Button(wbar, text="批量调整…", command=self.open_batch).pack(side="left")
        ttk.Button(wbar, text="载入预设…", command=self.open_presets).pack(side="left", padx=(6, 0))
        ttk.Button(wbar, text="另存为预设…", command=self.save_preset).pack(side="left", padx=(6, 0))
        ttk.Button(wbar, text="还原本武器", command=self.reset_weapon).pack(side="left", padx=(18, 0))
        ttk.Button(wbar, text="清除全部修改", command=self.reset_all).pack(side="left", padx=(6, 0))
        self.sync_var = tk.BooleanVar(value=bool(self.profile.get("sync_locations")))
        ttk.Checkbutton(wbar, text="部位倍率同步到配件组合（实验性）", variable=self.sync_var,
                        command=self._opts_changed).pack(side="right")
        self.dual_var = tk.BooleanVar(value=bool(self.profile.get("dual_sync", True)))
        ttk.Checkbutton(wbar, text="双持改动同步到左手枪", variable=self.dual_var,
                        command=self._opts_changed).pack(side="right", padx=(0, 10))

        body = ttk.PanedWindow(wpage, orient="horizontal")
        body.pack(fill="both", expand=True)

        # left: weapon tree
        left = ttk.Frame(body)
        body.add(left, weight=1)
        sf = ttk.Frame(left)
        sf.pack(fill="x", pady=(0, 4))
        ttk.Label(sf, text="搜索").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.fill_tree())
        ttk.Entry(sf, textvariable=self.search_var).pack(side="left", fill="x", expand=True, padx=4)
        self.show_all_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(left, text="显示全部武器资源（含投掷物、载具武器等）", variable=self.show_all_var,
                        command=self.fill_tree).pack(anchor="w")
        tf = ttk.Frame(left)
        tf.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tf, show="tree", selectmode="browse")
        ys = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        self.tree.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # right: editor
        right = ttk.Frame(body)
        body.add(right, weight=4)
        self.head = ttk.Label(right, text="正在加载…", style="Head.TLabel")
        self.head.pack(anchor="w")
        self.subhead = ttk.Label(right, text="", style="Dim.TLabel")
        self.subhead.pack(anchor="w", pady=(0, 4))
        self.nb = ttk.Notebook(right)
        self.nb.pack(fill="both", expand=True)
        for gname, fields in FIELD_GROUPS:
            self._build_group_tab(gname, fields)
        self._build_raw_tab()

        # ---- page 2: mod manager
        self._build_mod_page(mpage)

    def _build_mod_page(self, page):
        # script features (fixed options of mp_weaponforge)
        sbar = ttk.Frame(page)
        sbar.pack(side="top", fill="x", pady=(0, 6))
        ttk.Label(sbar, text="生活质量：", style="Sub.TLabel").pack(side="left")
        self.sprint_var = tk.BooleanVar(value=bool(self.profile.get("unlimited_sprint")))
        ttk.Checkbutton(sbar, text="无限耐力（无限冲刺）", variable=self.sprint_var,
                        command=self._opts_changed).pack(side="left")
        self.sprint_bots_var = tk.BooleanVar(value=bool(self.profile.get("unlimited_sprint_bots")))
        self.sprint_bots_cb = ttk.Checkbutton(sbar, text="人机也生效", variable=self.sprint_bots_var,
                                              command=self._opts_changed)
        self.sprint_bots_cb.pack(side="left", padx=(10, 0))
        if not self.sprint_var.get():
            self.sprint_bots_cb.state(["disabled"])
        # sniper scope: stock black mask -> big thin ring (needs a reinstall; rebuilt into mod.ff + mod.iwd)
        self.scope_var = tk.BooleanVar(value=core.scopepack.active(self.profile))
        ttk.Checkbutton(sbar, text="狙击镜 / Zoom 镜细圆框（视野更大）", variable=self.scope_var,
                        command=self._opts_changed).pack(side="left", padx=(14, 0))
        self.grip_10x_var = tk.BooleanVar(value=bool(self.profile.get("grip_buff_10x")))
        ttk.Checkbutton(sbar, text="握把效果 ×10", variable=self.grip_10x_var,
                        command=self._opts_changed).pack(side="left", padx=(14, 0))
        ttk.Label(sbar, text="（只在游戏加载 %s 时生效）" % core.MOD_NAME, style="Dim.TLabel").pack(
            side="left", padx=(10, 0))

        # attachment compatibility table overrides (attachmenttable.csv)
        sbar_compat = ttk.Frame(page)
        sbar_compat.pack(side="top", fill="x", pady=(0, 6))
        ttk.Label(sbar_compat, text="配件兼容：", style="Sub.TLabel").pack(side="left")
        # fast mag + extended clip may be combined (attachment table override)
        self.fastmag_var = tk.BooleanVar(value=core.dualmag.enabled(self.profile))
        ttk.Checkbutton(sbar_compat, text="扩容+快速弹匣可同装", variable=self.fastmag_var,
                        command=self._opts_changed).pack(side="left")
        # dual wield + 6 attachments (table + dw/lh attachments + giveloadout rewrite; tested 1127).
        # The table-only switch dw_attach_compat is not shown: alone it breaks the sidearm slot.
        self.dwvariant_var = tk.BooleanVar(value=core.dwvariant.enabled(self.profile))
        ttk.Checkbutton(sbar_compat, text="双持可与穿甲/镭射/长枪管/消音/快速/扩容弹匣同装（需副武器枪手）",
                        variable=self.dwvariant_var,
                        command=self._opts_changed).pack(side="left", padx=(14, 0))

        # scavenger QoL: (a) bags refill the underbarrel launcher, (b) explosive kills drop bags
        sbar2 = ttk.Frame(page)
        sbar2.pack(side="top", fill="x", pady=(0, 6))
        ttk.Label(sbar2, text="食腐鸟：", style="Sub.TLabel").pack(side="left")
        self.scav_gl_var = tk.BooleanVar(value=bool(self.profile.get("scav_gl_ammo")))
        ttk.Checkbutton(sbar2, text="弹药包补下挂榴弹（每包 %d 发，最大 1+%s，出生 1+%s）"
                        % (core.SCAV_GL_AMOUNT, core.SCAV_GL_MAXAMMO, core.scav_spawn_reserve()),
                        variable=self.scav_gl_var,
                        command=self._opts_changed).pack(side="left")
        self.scav_expl_var = tk.BooleanVar(value=bool(self.profile.get("scav_drop_explosive")))
        ttk.Checkbutton(sbar2, text="爆炸击杀也掉弹药包", variable=self.scav_expl_var,
                        command=self._opts_changed).pack(side="left", padx=(14, 0))

        split = ttk.PanedWindow(page, orient="horizontal")  # drag the divider to resize list / sidebar
        split.pack(fill="both", expand=True)
        left = ttk.Frame(split)
        side = ttk.LabelFrame(split, text=" 说明 ", padding=8)
        split.add(left, weight=3)
        split.add(side, weight=1)

        # ---- left: one list of everything
        hdr = ttk.Frame(left)
        hdr.pack(side="top", fill="x", pady=(0, 4))
        ttk.Label(hdr, text="全部模组", style="Sub.TLabel").pack(side="left")
        ttk.Label(hdr, text="  单击「开关」列切换；点名称前的 + 展开合集",
                  style="Dim.TLabel").pack(side="left")
        ttk.Button(hdr, text="刷新", command=self.refresh_mods).pack(side="right")
        ttk.Button(hdr, text="全部收起", command=lambda: self._open_all_groups(False)).pack(side="right", padx=(0, 6))
        ttk.Button(hdr, text="全部展开", command=lambda: self._open_all_groups(True)).pack(side="right", padx=(0, 6))

        self.mod_hint = ttk.Label(left, text="", style="Dim.TLabel")
        self.mod_hint.pack(side="bottom", anchor="w", pady=(4, 0))
        ttk.Label(left, text="☑ 开 = 合并进 %s　☐ 关 = 不合并　⬓ 部分 = 合集里只开了一部分　"
                  "— = 游戏里已安装的独立 mod（游戏一次只能加载一个 mod，在游戏的 MODS 菜单里选，这里没有开关）"
                  % core.MOD_NAME, style="Dim.TLabel", wraplength=900, justify="left").pack(
            side="bottom", anchor="w", pady=(4, 0))

        tf = ttk.Frame(left)
        tf.pack(fill="both", expand=True)
        cols = (("switch", "开关", 118), ("kind", "类型", 96), ("target", "替换 / 内容", 250),
                ("merged", "合并状态", 96), ("game", "游戏里", 170))
        self.mod_list = ttk.Treeview(tf, columns=[c[0] for c in cols], show="tree headings", selectmode="browse")
        self.mod_list.heading("#0", text="名称")
        self.mod_list.column("#0", width=330, stretch=True)
        for c, t, w in cols:
            self.mod_list.heading(c, text=t)
            self.mod_list.column(c, width=w, anchor="center" if c == "switch" else "w", stretch=c == "target")
        ys = ttk.Scrollbar(tf, orient="vertical", command=self.mod_list.yview)
        self.mod_list.configure(yscrollcommand=ys.set)
        self.mod_list.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")
        from tkinter import font as tkfont
        bold = tkfont.nametofont("TkDefaultFont").copy()
        bold.configure(weight="bold")
        self._bold_font = bold
        self.mod_list.tag_configure("on", background="#e3f4e8")
        self.mod_list.tag_configure("part", background="#fff1cc")
        self.mod_list.tag_configure("group", font=bold)
        self.mod_list.tag_configure("dim", foreground="#888888")
        self.mod_list.bind("<<TreeviewSelect>>", lambda e: self._show_item())
        self.mod_list.bind("<ButtonRelease-1>", self._list_click)
        self.mod_list.bind("<space>", lambda e: self._toggle_selected())
        self.mod_items = {}
        for ev in ("<<TreeviewOpen>>", "<<TreeviewClose>>"):
            self.mod_list.bind(ev, lambda e: self.after_idle(self._show_item))

        # ---- right: sidebar with the selected entry's description and actions
        self.side_img_label = ttk.Label(side)
        self.side_img_label.pack(anchor="n")
        self.side_img_label.bind("<Button-1>", lambda e: self._open_preview_zoom())
        self.side_title = ttk.Label(side, text="", style="Sub.TLabel", justify="left", wraplength=320)
        self.side_title.pack(anchor="w", pady=(6, 2))
        self.side_btns = ttk.Frame(side)
        self.side_btns.pack(side="bottom", fill="x", pady=(8, 0))
        stf = ttk.Frame(side)
        stf.pack(fill="both", expand=True)
        self.side_text = tk.Text(stf, wrap="char", relief="flat", height=10, width=40,
                                 font=("Microsoft YaHei UI", 9), background=self.cget("background"),
                                 cursor="arrow", takefocus=0)
        sys_ = ttk.Scrollbar(stf, orient="vertical", command=self.side_text.yview)
        self.side_text.configure(yscrollcommand=sys_.set, state="disabled")
        self.side_text.pack(side="left", fill="both", expand=True)
        sys_.pack(side="right", fill="y")
        self._side_img = None
        self._side_img_path = None
        self._side_title_text = ""
        self._preview_win = None
        side.bind("<Configure>", lambda e: self.side_title.configure(wraplength=max(120, e.width - 24)))
        self.refresh_mods()

    def _build_group_tab(self, gname, fields):
        outer = ttk.Frame(self.nb)
        self.nb.add(outer, text=gname)
        canvas = tk.Canvas(outer, highlightthickness=0)
        ys = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        frame = ttk.Frame(canvas, padding=8)
        frame.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        canvas.create_window((0, 0), window=frame, anchor="nw")
        canvas.configure(yscrollcommand=ys.set)
        canvas.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")
        canvas.bind("<Enter>", lambda e, c=canvas: c.bind_all(
            "<MouseWheel>", lambda ev: c.yview_scroll(int(-ev.delta / 120), "units")))
        canvas.bind("<Leave>", lambda e, c=canvas: c.unbind_all("<MouseWheel>"))

        for col, txt in enumerate(("属性", "原版", "当前值", "换算", "")):
            ttk.Label(frame, text=txt, style="Dim.TLabel").grid(row=0, column=col, sticky="w", padx=4)
        for r, (key, label, kind, hint) in enumerate(fields, start=1):
            lab = ttk.Label(frame, text=label)
            lab.grid(row=r, column=0, sticky="w", padx=4, pady=2)
            orig = ttk.Label(frame, text="", style="Dim.TLabel", width=12)
            orig.grid(row=r, column=1, sticky="w", padx=4)
            var = tk.StringVar()
            if kind == "enum":
                w = ttk.Combobox(frame, textvariable=var, width=16, state="readonly")
                w.bind("<<ComboboxSelected>>", lambda e, k=key: self._commit(k))
            elif kind == "bool":
                w = ttk.Combobox(frame, textvariable=var, width=16, state="readonly", values=("0", "1"))
                w.bind("<<ComboboxSelected>>", lambda e, k=key: self._commit(k))
            else:
                w = ttk.Entry(frame, textvariable=var, width=18)
                w.bind("<Return>", lambda e, k=key: self._commit(k))
                w.bind("<FocusOut>", lambda e, k=key: self._commit(k))
            w.grid(row=r, column=2, sticky="w", padx=4)
            conv = ttk.Label(frame, text="", style="Dim.TLabel", width=26)
            conv.grid(row=r, column=3, sticky="w", padx=4)
            btn = ttk.Button(frame, text="还原", width=6, command=lambda k=key: self._reset_field(k))
            btn.grid(row=r, column=4, sticky="w", padx=4)
            self.rows[key] = {"label": lab, "orig": orig, "var": var, "widget": w,
                              "conv": conv, "btn": btn, "kind": kind, "hint": hint, "text": label}

    def _build_raw_tab(self):
        outer = ttk.Frame(self.nb, padding=6)
        self.nb.add(outer, text="全部字段（高级）")
        top = ttk.Frame(outer)
        top.pack(fill="x")
        ttk.Label(top, text="筛选").pack(side="left")
        self.raw_filter = tk.StringVar()
        self.raw_filter.trace_add("write", lambda *_: self.fill_raw())
        ttk.Entry(top, textvariable=self.raw_filter, width=30).pack(side="left", padx=4)
        self.raw_only_num = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="只看数值字段", variable=self.raw_only_num,
                        command=self.fill_raw).pack(side="left", padx=8)
        ttk.Label(top, text="双击一行修改。动画、模型、音效等名称字段请勿乱改。",
                  style="Dim.TLabel").pack(side="left", padx=8)
        tf = ttk.Frame(outer)
        tf.pack(fill="both", expand=True, pady=(4, 0))
        self.raw = ttk.Treeview(tf, columns=("key", "orig", "cur"), show="headings")
        for c, t, wdt in (("key", "字段", 300), ("orig", "原版", 220), ("cur", "当前", 220)):
            self.raw.heading(c, text=t)
            self.raw.column(c, width=wdt, anchor="w")
        ys = ttk.Scrollbar(tf, orient="vertical", command=self.raw.yview)
        self.raw.configure(yscrollcommand=ys.set)
        self.raw.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")
        self.raw.tag_configure("edited", foreground="#c0392b")
        self.raw.bind("<Double-1>", self._raw_edit)

    # ------------------------------------------------------------- startup / threads
    def _startup(self):
        missing = self.paths.check()
        if missing:
            messagebox.showerror(APP_TITLE, "找不到以下文件，请确认修改器放在游戏目录的 _modtools\\WeaponForge 下：\n\n"
                                 + "\n".join(missing))
        if core.vanilla_ready():
            self._load_vanilla()
        else:
            self.head.configure(text="首次运行：正在导出原版武器数据…")
            self._run_bg(lambda: core.dump_vanilla(self.paths, self.log), self._load_vanilla)

    def _load_vanilla(self):
        self.vanilla = core.Vanilla()
        for key, row in self.rows.items():
            if row["kind"] == "enum":
                row["widget"].configure(values=self.vanilla.enum_values.get(key, []))
        self.fill_tree()
        self._update_status()
        first = next((n for n in self.vanilla.weapons if weapon_info(n)[0] == CATEGORIES[0]), None)
        if first:
            self.tree.selection_set(first)
            self.tree.see(first)

    def _run_bg(self, work, done=None):
        if self.busy:
            return
        self.busy = True
        self.install_btn.state(["disabled"])

        def target():
            try:
                res = work()
                self.msgs.put(("done", done, res))
            except Exception as e:  # noqa: BLE001
                self.msgs.put(("error", None, e))
        threading.Thread(target=target, daemon=True).start()

    def _poll(self):
        try:
            while True:
                kind, cb, payload = self.msgs.get_nowait()
                if kind == "log":
                    self._append_log(payload)
                    continue
                self.busy = False
                self.install_btn.state(["!disabled"])
                if kind == "error":
                    self._append_log("错误：" + str(payload))
                    messagebox.showerror(APP_TITLE, str(payload))
                elif cb:
                    cb(payload) if payload is not None else cb()
                self._update_status()
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def log(self, text):
        self.msgs.put(("log", None, text))

    def _append_log(self, text):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    # ------------------------------------------------------------- tree
    def fill_tree(self):
        if not self.vanilla:
            return
        sel = self.current
        self.tree.delete(*self.tree.get_children())
        q = self.search_var.get().strip().lower()
        show_all = self.show_all_var.get()
        groups = {c: [] for c in CATEGORIES}
        for n in self.vanilla.weapons:
            cat, disp = weapon_info(n)
            if cat == "其他" and not show_all:
                continue
            if q and q not in n.lower() and q not in disp.lower():
                continue
            groups[cat].append((disp, n))
        for cat in CATEGORIES:
            items = sorted(groups[cat])
            if not items:
                continue
            ncount = sum(1 for _, n in items if n in self.profile["weapons"])
            cid = "cat:" + cat
            self.tree.insert("", "end", iid=cid, text="%s（%d）%s" % (cat, len(items),
                             "  ● %d 已改" % ncount if ncount else ""), open=bool(q) or cat != "赌局模式变体")
            for disp, n in items:
                mark = "  ●" if n in self.profile["weapons"] else ""
                self.tree.insert(cid, "end", iid=n, text="%s   %s%s" % (disp, n, mark))
        if sel and self.tree.exists(sel):
            self.tree.selection_set(sel)

    def _refresh_tree_marks(self):
        if not self.current:
            return
        n = self.current
        cat, disp = weapon_info(n)
        if self.tree.exists(n):
            mark = "  ●" if n in self.profile["weapons"] else ""
            self.tree.item(n, text="%s   %s%s" % (disp, n, mark))
        cid = "cat:" + cat
        if self.tree.exists(cid):
            kids = self.tree.get_children(cid)
            ncount = sum(1 for k in kids if k in self.profile["weapons"])
            self.tree.item(cid, text="%s（%d）%s" % (cat, len(kids), "  ● %d 已改" % ncount if ncount else ""))

    def _on_select(self, _e=None):
        sel = self.tree.selection()
        if not sel or sel[0].startswith("cat:"):
            return
        self._commit_all()  # commit pending typing for the previous weapon first
        self.current = sel[0]
        self.show_weapon()

    def _commit_all(self):
        if not self.current or not self.vanilla:
            return
        for key, row in self.rows.items():
            if row["kind"] not in ("enum", "bool"):
                self._commit(key)

    # ------------------------------------------------------------- editor
    def show_weapon(self):
        n = self.current
        w = self.vanilla.weapons[n]
        cat, disp = weapon_info(n)
        self.head.configure(text="%s    %s" % (disp, n))
        extra = []
        if n in PLUTONIUM_PREPATCHED:
            extra.append("注意：Plutonium 加载时会自行修补这把武器，部分改动可能被覆盖")
        lh = core.dual_wield_partner(self.vanilla, n)
        if lh:
            extra.append("左手枪 %s：%s" % (lh, "安装时自动同步改动" if self.profile.get("dual_sync", True)
                                          else "未同步（左手保持原版）"))
        if n.endswith("_lh_mp"):
            extra.append("这是双持的左手枪；在这里的修改优先于右手同步过来的值")
        self.subhead.configure(text="分类：%s ｜ 类型：%s ｜ 射击模式：%s%s" % (
            cat, w.get("weaponClass", "?"), w.get("fireType", "?"),
            ("    " + "；".join(extra)) if extra else ""))
        for key, row in self.rows.items():
            if not w.has(key):
                row["var"].set("")
                row["orig"].configure(text="（无此字段）")
                row["widget"].state(["disabled"])
                row["btn"].state(["disabled"])
                row["conv"].configure(text="")
                row["label"].configure(style="TLabel")
                continue
            row["widget"].state(["!disabled"])
            if row["kind"] in ("enum", "bool"):
                row["widget"].state(["readonly"])
            row["orig"].configure(text=w.get(key))
            self._show_row(key)
        self.fill_raw()

    def _show_row(self, key):
        row = self.rows[key]
        n = self.current
        cur = core.current_value(self.profile, self.vanilla, n, key)
        edited = key in self.profile["weapons"].get(n, {})
        row["var"].set(cur if cur is not None else "")
        row["label"].configure(style="Edited.TLabel" if edited else "TLabel")
        row["btn"].state(["!disabled"] if edited else ["disabled"])
        row["conv"].configure(text=self._hint(key, cur))

    def _hint(self, key, value):
        hint = FIELD_INDEX[key][3]
        try:
            v = float(value)
        except (TypeError, ValueError):
            return ""
        if hint == "dist":
            return "≈ %.1f 米" % (v / INCH_PER_METER) if v < 900000 else "无限"
        if hint == "rpm":
            return "≈ %d 发/分钟" % round(60.0 / v) if v > 0 else ""
        if hint == "clips":
            w = self.vanilla.weapons[self.current]
            if w.get("ammoCountClipRelative") == "1":
                clip = core.current_value(self.profile, self.vanilla, self.current, "clipSize")
                try:
                    return "%s 个弹匣 = %d 发" % (core.fmt_num(v), round(v * float(clip)))
                except (TypeError, ValueError):
                    return ""
            return "%s 发" % core.fmt_num(v)
        if hint == "mult":
            return "×%s" % core.fmt_num(v)
        return ""

    def _commit(self, key):
        if not self.current or not self.vanilla:
            return
        row = self.rows[key]
        w = self.vanilla.weapons[self.current]
        if not w.has(key):
            return
        text = row["var"].get()
        cur = core.current_value(self.profile, self.vanilla, self.current, key)
        if text == cur:
            return
        try:
            core.set_value(self.profile, self.vanilla, self.current, key, text)
        except ValueError as e:
            messagebox.showwarning(APP_TITLE, "「%s」的值无效：%s" % (row["text"], e))
            row["var"].set(cur)
            return
        self._after_edit([key])

    def _reset_field(self, key):
        if not self.current:
            return
        edits = self.profile["weapons"].get(self.current, {})
        edits.pop(key, None)
        if not edits:
            self.profile["weapons"].pop(self.current, None)
        self._after_edit([key])

    def _after_edit(self, keys=None):
        core.save_profile(self.profile)
        if keys:
            for k in keys:
                if k in self.rows and self.vanilla.weapons[self.current].has(k):
                    self._show_row(k)
            # clip-based hints depend on clipSize
            for k in ("maxAmmo", "startAmmo"):
                if k in self.rows and self.vanilla.weapons[self.current].has(k):
                    self._show_row(k)
        self.fill_raw()
        self._refresh_tree_marks()
        self._update_status()

    # ------------------------------------------------------------- raw tab
    def fill_raw(self):
        if not self.current:
            return
        self.raw.delete(*self.raw.get_children())
        w = self.vanilla.weapons[self.current]
        edits = self.profile["weapons"].get(self.current, {})
        q = self.raw_filter.get().strip().lower()
        only_num = self.raw_only_num.get()
        for k, v in zip(w.keys, w.values):
            if q and q not in k.lower():
                continue
            if only_num:
                try:
                    float(v)
                except ValueError:
                    continue
            cur = edits.get(k, v)
            self.raw.insert("", "end", iid="raw:" + k, values=(k, v, cur),
                            tags=("edited",) if k in edits else ())

    def _raw_edit(self, _e=None):
        sel = self.raw.selection()
        if not sel or not self.current:
            return
        key = sel[0][4:]
        cur = core.current_value(self.profile, self.vanilla, self.current, key)
        orig = self.vanilla.weapons[self.current].get(key)
        val = simpledialog.askstring(APP_TITLE, "%s\n原版：%s\n\n新值（留空 = 还原）：" % (key, orig),
                                     initialvalue=cur, parent=self)
        if val is None:
            return
        if val.strip() == "":
            val = orig
        try:
            float(orig)
            core.set_value(self.profile, self.vanilla, self.current, key, val)
        except ValueError:
            # non-numeric field: store verbatim
            edits = self.profile["weapons"].setdefault(self.current, {})
            if val == orig:
                edits.pop(key, None)
            else:
                edits[key] = val
            if not edits:
                self.profile["weapons"].pop(self.current, None)
        self._after_edit([key])

    # ------------------------------------------------------------- toolbar actions
    def _opts_changed(self):
        self.profile["pack_mode"] = self.pack_var.get()
        self.profile["sync_locations"] = bool(self.sync_var.get())
        self.profile["dual_sync"] = bool(self.dual_var.get())
        self.profile["unlimited_sprint"] = bool(self.sprint_var.get())
        self.profile["unlimited_sprint_bots"] = bool(self.sprint_bots_var.get())
        self.profile["scav_gl_ammo"] = bool(self.scav_gl_var.get())
        self.profile["scav_drop_explosive"] = bool(self.scav_expl_var.get())
        sc = dict(self.profile.get("scope_ring") or {})
        sc["on"] = bool(self.scope_var.get())
        self.profile["scope_ring"] = sc
        self.profile["fast_mag_ext_clip"] = bool(self.fastmag_var.get())
        self.profile["dw_attach_variant"] = bool(self.dwvariant_var.get())
        self.profile["grip_buff_10x"] = bool(self.grip_10x_var.get())
        self.sprint_bots_cb.state(["!disabled"] if self.sprint_var.get() else ["disabled"])
        if self.current:
            self.show_weapon()
        core.save_profile(self.profile)
        self._update_status()

    def _update_status(self):
        if hasattr(self, "mod_list"):
            self.refresh_mods()
        nw = len(self.profile["weapons"])
        nf = sum(len(e) for e in self.profile["weapons"].values())
        inst = "已安装" if core.is_installed(self.paths) else "未安装"
        nc = len(self.profile.get("characters") or [])
        na = len(self.profile.get("animpacks") or [])
        nm = len(self.profile.get("merge_mods") or [])
        card_on, emb_on = core.cardpack.active(self.profile)
        self.status.configure(text="当前修改：%d 把武器，%d 项属性%s%s%s%s%s%s%s%s%s%s%s%s%s ｜ 游戏中的 %s：%s ｜ 打包方式：%s" % (
            nw, nf, "，无限冲刺" if self.profile.get("unlimited_sprint") else "",
            "，%d 个人物模型" % nc if nc else "", "，%d 个动作包" % na if na else "",
            "，合并 %d 个外部 mod" % nm if nm else "",
            "，名片" if card_on else "", "，徽章" if emb_on else "",
            "，狙击镜圆框" if core.scopepack.active(self.profile) else "",
            "，扩容+快速弹匣" if core.dualmag.enabled(self.profile) else "",
            "，双持+6配件" if self.profile.get(core.dwcompat.KEY, False) else "",
            "，双持+配件(实验)" if core.dwvariant.enabled(self.profile) else "",
            "，握把×10" if self.profile.get("grip_buff_10x") else "",
            "，食腐鸟补榴弹" if self.profile.get("scav_gl_ammo") else "",
            "，爆炸击杀掉包" if self.profile.get("scav_drop_explosive") else "",
            core.MOD_NAME, inst, "精简" if self.profile.get("pack_mode") == "slim" else "完整"))

    def reset_weapon(self):
        if self.current and self.current in self.profile["weapons"]:
            if messagebox.askyesno(APP_TITLE, "还原 %s 的全部修改？" % weapon_info(self.current)[1]):
                self.profile["weapons"].pop(self.current, None)
                core.save_profile(self.profile)
                self.show_weapon()
                self._refresh_tree_marks()
                self._update_status()

    def reset_all(self):
        if not self.profile["weapons"]:
            return
        if messagebox.askyesno(APP_TITLE, "清除全部 %d 把武器的修改？\n（只清除修改器里的方案，不会动游戏里已安装的 mod）"
                               % len(self.profile["weapons"])):
            self.profile["weapons"] = {}
            core.save_profile(self.profile)
            self.fill_tree()
            if self.current:
                self.show_weapon()
            self._update_status()

    def do_install(self):
        if not self.vanilla:
            return
        self._commit_all()
        if (not self.profile["weapons"] and not self.profile.get("unlimited_sprint")
                and not self.profile.get("scav_gl_ammo") and not self.profile.get("scav_drop_explosive")
                and not self.profile.get("characters") and not self.profile.get("animpacks")
                and not self.profile.get("merge_mods")
                and not any(core.cardpack.active(self.profile))
                and not core.scopepack.active(self.profile)
                and not core.dualmag.enabled(self.profile)
                and not core.dwcompat.enabled(self.profile)
                and not core.dwvariant.enabled(self.profile)
                and not self.profile.get("grip_buff_10x")):
            messagebox.showinfo(APP_TITLE, "当前没有任何修改。")
            return
        self._append_log("—— 开始构建 ——")
        prof = {k: (dict(v) if isinstance(v, dict) else v) for k, v in self.profile.items()}
        prof["weapons"] = {w: dict(e) for w, e in self.profile["weapons"].items()}

        def work():
            ff, summary = core.build(prof, self.vanilla, self.paths, self.log)
            core.install(ff, self.paths, summary, self.log)
            core.install_scripts(prof, self.paths, self.log)
            if prof.get("unlimited_sprint"):
                summary += "，无限冲刺已开启"
            return summary

        def done(summary):
            messagebox.showinfo(APP_TITLE, "安装完成：%s\n\n进游戏后在主菜单 → MODS 里选择 %s 加载。\n"
                                "修改后需重新安装，并在游戏里重新加载 mod 才会生效。" % (summary, core.MOD_NAME))
        self._run_bg(work, done)

    def do_uninstall(self):
        if not core.is_installed(self.paths):
            messagebox.showinfo(APP_TITLE, "游戏里没有安装 %s。" % core.MOD_NAME)
            return
        if messagebox.askyesno(APP_TITLE, "从游戏中删除 %s？\n（修改器里的方案会保留）\n\n如果游戏正开着并加载了这个 mod，请先在 MODS 菜单里卸载（按 U）。"
                               % core.MOD_NAME):
            core.uninstall(self.paths, self._append_log)
            self._update_status()

    # ------------------------------------------------------------- mod manager page
    # One list: mp_weaponforge itself, character collections ("mother" mods such as mp_SnowQipao, whose
    # characters are rows below them), single character packages, animation packs, and the other mods
    # installed in storage/t6/mods. The on/off switch means the same as the old checkboxes: whether the
    # character / animation pack is merged into mp_weaponforge on the next "安装到游戏"
    # (profile["characters"] / profile["animpacks"]). Installed mods themselves have no switch.
    def _merge_state(self, on, merged):
        if on:
            return "已合并" if merged else "安装后加入"
        return "安装后移除" if merged else ""

    @staticmethod
    def _mb(n):
        return "%.1f MB" % (n / 1048576.0) if n >= 1048576 else "%.0f KB" % (n / 1024.0)

    def _files_text(self, info):
        f = (info or {}).get("files", {})
        if "mod.ff" not in f:
            return "未安装" if not f else "只有玩家数据"
        return "已安装 " + self._mb(f["mod.ff"] + f.get("mod.iwd", 0))

    def refresh_mods(self):
        """Re-read packages, the registry and storage/t6/mods; keep selection, open groups and scroll."""
        cp = core.charpack
        self.packages = {c["name"]: c for c in core.available_characters()}
        self.animpacks = {p["name"]: p for p in core.available_animpacks()}
        chosen_c = [n for n in (self.profile.get("characters") or []) if n in self.packages]
        chosen_a = [n for n in (self.profile.get("animpacks") or []) if n in self.animpacks]
        chosen_m = [n for n in (self.profile.get("merge_mods") or [])]
        mods = cp.scan_mods()
        seen_mods = {m["mod"] for m in mods}
        for wm in core.modpack.scan_weapon_mods():
            if wm["mod"] not in seen_mods:
                mods.append(wm)
                seen_mods.add(wm["mod"])
        self.mods_by_name = by_mod = {m["mod"]: m for m in mods}
        areg = core.animpack.read_registry()
        self._areg = areg
        wf = by_mod.get(core.MOD_NAME, {})
        in_wf_c = {c["name"] for c in wf.get("characters", [])}
        in_wf_a = set(areg.get(core.MOD_NAME, [])) if "mod.ff" in wf.get("files", {}) else set()
        # which installed mods carry each character (besides mp_weaponforge)
        carriers = {}
        for m in mods:
            if m["mod"] != core.MOD_NAME and "mod.ff" in m["files"]:
                for c in m["characters"]:
                    carriers.setdefault(c["name"], []).append(m["mod"])

        # collections: an installed mod with 2+ characters; each character is listed under the first one
        groups, placed = [], set()
        for m in mods:
            if m["mod"] == core.MOD_NAME or len(m["characters"]) < 2:
                continue
            names = [c["name"] for c in m["characters"] if c["name"] in self.packages and c["name"] not in placed]
            if names:
                groups.append((m["mod"], names))
                placed.update(names)
        group_mods = {g for g, _ in groups}

        tv = self.mod_list
        sel = tv.selection()
        was_open = {i for i in self.mod_items if self.mod_items[i]["kind"] in ("group", "cardgrp", "wgroup") and tv.exists(i)
                    and tv.item(i, "open")}
        first_fill = not self.mod_items
        top = tv.yview()[0]
        tv.delete(*tv.get_children())
        self.mod_items = {}

        def add(parent, iid, text, values, tags, **item):
            self.mod_items[iid] = item
            tv.insert(parent, "end", iid=iid, text=text, values=values, tags=tags, open=iid in was_open)

        def switch(on):
            return "☑ 开" if on else "☐ 关"

        def char_row(parent, n):
            c = self.packages[n]
            on = n in chosen_c
            mods_ = carriers.get(n, [])
            alone = cp.standalone_mod(n)
            game = "单独安装 " + alone if alone in mods_ else ""
            others = [x for x in mods_ if x != alone and x != parent[4:]]
            if others:
                game = "；".join(x for x in (game, "也在 " + "、".join(others)) if x)
            add(parent, "char:" + n, c.get("label") or n,
                (switch(on), "人物", self._replaces_text(c), self._merge_state(on, n in in_wf_c), game),
                ("on",) if on else (), kind="char", name=n)

        # 1. the merge target itself
        wf_desc = []
        if in_wf_c:
            wf_desc.append("%d 个人物" % len(in_wf_c))
        if in_wf_a:
            wf_desc.append("%d 个动作包" % len(in_wf_a))
        inst_k = core.cardpack.read_installed() if "mod.ff" in wf.get("files", {}) else {}
        wf_desc += [t for k, t in (("card", "名片"), ("emblem", "徽章")) if inst_k.get(k)]
        add("", "wf", "%s（合并包）" % core.MOD_NAME,
            ("—", "合并包", "、".join(wf_desc) or wf.get("description", ""), "", self._files_text(wf)),
            ("group",), kind="wf", mod=core.MOD_NAME)
        # 2. collections
        for mod, names in groups:
            n_on = sum(1 for n in names if n in chosen_c)
            if n_on == len(names):
                sw, tags = "☑ 全开 %d/%d" % (n_on, len(names)), ("group", "on")
            elif n_on:
                sw, tags = "⬓ 部分 %d/%d" % (n_on, len(names)), ("group", "part")
            else:
                sw, tags = "☐ 关 0/%d" % len(names), ("group",)
            pend = sum(1 for n in names if (n in chosen_c) != (n in in_wf_c))
            facs = []
            for n in names:
                for f in self.packages[n]["factions"]:
                    if cp.FACTIONS.get(f, f) not in facs:
                        facs.append(cp.FACTIONS.get(f, f))
            add("", "grp:" + mod, "%s（%d 个人物）" % (mod, len(names)),
                (sw, "人物合集", "、".join(facs) + "，按兵种" if all(self.packages[n].get("classes") for n in names)
                 else "、".join(facs), "%d 个待安装" % pend if pend else "", self._files_text(by_mod.get(mod))),
                tags, kind="group", mod=mod, names=names)
            for n in names:
                char_row("grp:" + mod, n)
        # 3. single character packages
        for n in self.packages:
            if n not in placed:
                char_row("", n)
        # 4. animation packs
        for n, p in self.animpacks.items():
            on = n in chosen_a
            add("", "anim:" + n, p.get("label") or n,
                (switch(on), "武器动作", "%s，%d 个动作" % (p.get("gun", ""), len(p["xanims"])),
                 self._merge_state(on, n in in_wf_a), ""),
                ("on",) if on else (), kind="anim", name=n)
        # 5. calling card / emblem (images chosen here; merged into mp_weaponforge)
        cpk = core.cardpack
        inst_cards = cpk.read_installed() if "mod.ff" in wf.get("files", {}) else {}
        card, emb = cpk.card_cfg(self.profile), cpk.emblem_cfg(self.profile)
        card_on, emb_on = cpk.active(self.profile)
        n_on = int(card_on) + int(emb_on)
        if n_on == 2:
            sw, tags = "☑ 全开 2/2", ("group", "on")
        elif n_on:
            sw, tags = "⬓ 部分 1/2", ("group", "part")
        else:
            sw, tags = "☐ 关 0/2", ("group",)
        pend = sum(1 for on, k in ((card_on, "card"), (emb_on, "emblem")) if on != bool(inst_cards.get(k)))
        ct = by_mod.get(cpk.CARDTEST_MOD)
        add("", "grp:cards", "%s（名片 + 徽章）" % cpk.CARDTEST_MOD,
            (sw, "名片徽章", "替换默认名片 %s + 徽章图标" % cpk.CARD_NAME, "%d 个待安装" % pend if pend else "",
             self._files_text(ct)), tags, kind="cardgrp", mod=cpk.CARDTEST_MOD)
        add("grp:cards", "card", "名片（替换默认名片 %s）" % cpk.CARD_NAME,
            (switch(card_on), "名片", ("512×128" + ("，左右镜像" if card["mirror"] else ""))
             if cpk.has_image(card) else "未选图片",
             self._merge_state(card_on, inst_cards.get("card")), ""),
            ("on",) if card_on else (), kind="card")
        add("grp:cards", "emblem", "徽章图标（%d 色拆层）" % emb["colors"],
            (switch(emb_on), "徽章", "%d 个图层，%s 分类：%s" % (
                emb["colors"], cpk.SLOT_TABS[emb["slots"]].split("（")[0], "、".join(
                    en for _, en in cpk.slots_for(emb)[:min(emb["colors"], 3)]) + ("…" if emb["colors"] > 3 else ""))
             if cpk.has_image(emb) else "未选图片",
             self._merge_state(emb_on, inst_cards.get("emblem")), ""),
            ("on",) if emb_on else (), kind="emblem")
        # 5b. external mods merged as assets. The game loads one mod at a time, so a skin mod such as
        # mp_qxsq_dm (which overrides t6_wpn_minigun_view/world) can only take effect next to the weapon
        # edits by being packed into mp_weaponforge. Character / animation mods keep their own rows:
        # merging their raw ff here would bypass the faction / animation-track conflict checks.
        merged_now = set(core.merged_modpacks()) if "mod.ff" in wf.get("files", {}) else set()
        self.merge_candidates = {}
        self.mod_preview = {}
        # weapon-mod collections (collections.json): the collection mod itself (mp_mw3_rifles) is a parent row,
        # its single-weapon mods are merge rows below it; switching some on merges only those
        colls = collection.load()
        self.colls = colls
        active_colls = set()
        child_parent = {}
        for cname, cdef in colls.items():
            kids = [c for c in cdef.get("children", []) if "mod.ff" in by_mod.get(c, {}).get("files", {})
                    and not by_mod[c]["characters"]]
            if not kids:
                continue
            active_colls.add(cname)
            n_on = sum(1 for c in kids if c in chosen_m)
            if n_on == len(kids):
                sw, tags = "☑ 全开 %d/%d" % (n_on, len(kids)), ("group", "on")
            elif n_on:
                sw, tags = "⬓ 部分 %d/%d" % (n_on, len(kids)), ("group", "part")
            else:
                sw, tags = "☐ 关 0/%d" % len(kids), ("group",)
            pend_w = sum(1 for c in kids if (c in chosen_m) != (c in merged_now))
            add("", "wgrp:" + cname, "%s（%d 把枪）" % (cname, len(kids)),
                (sw, "武器合集", cdef.get("label", cname), "%d 个待安装" % pend_w if pend_w else "",
                 self._files_text(by_mod.get(cname))), tags, kind="wgroup", mod=cname, names=kids)
            for c in kids:
                child_parent[c] = "wgrp:" + cname
        for m in mods:
            mod = m["mod"]
            if mod == core.MOD_NAME or mod == core.cardpack.CARDTEST_MOD or "mod.ff" not in m["files"]:
                continue
            if mod in active_colls:
                continue
            if m["characters"] or areg.get(mod) or mod in group_mods:
                continue
            self.merge_candidates[mod] = m
            pv = {}
            try:
                pv = core.modpreview.info(self.paths, mod)
            except Exception:
                pv = {}
            self.mod_preview[mod] = pv
            on = mod in chosen_m
            kind = pv.get("kind_label") or "外部 mod"
            desc = (m.get("description") or "").strip() or "把它的模型 / 贴图 / 材质并进 %s" % core.MOD_NAME
            if pv.get("kind") == "weapon":
                ws = pv.get("weapons") or []
                desc = ("新增武器 " + "、".join(ws) + "；" + desc) if ws else desc
            elif pv.get("kind") == "camo":
                n = pv.get("camos") or 0
                desc = ("替换迷彩%s；%s" % ("（%d 个迷彩资产）" % n if n else "", desc))
            add(child_parent.get(mod, ""), "merge:" + mod, "%s（资产合并）" % mod,
                (switch(on), kind, desc,
                 self._merge_state(on, mod in merged_now), self._files_text(m)),
                ("on",) if on else (), kind="modmerge", mod=mod)
        # 6. other installed mods (a single character's own mp_<name> is shown on that character's row)
        for m in mods:
            mod = m["mod"]
            if mod == core.MOD_NAME or mod in group_mods or mod == core.cardpack.CARDTEST_MOD or mod in active_colls:
                continue
            if mod in self.merge_candidates:
                continue  # listed above as an asset-merge row
            chars = [c["name"] for c in m["characters"]]
            if len(chars) == 1 and chars[0] in self.packages and mod == cp.standalone_mod(chars[0]) \
                    and "mod.ff" in m["files"]:
                continue
            if chars:
                what = "、".join("%s → %s" % (c["name"], "/".join(cp.FACTIONS.get(x, x) for x in c["factions"]))
                                for c in m["characters"])
            else:
                what = m["description"]
            if "mod.ff" in m["files"] and areg.get(mod):
                what = "；".join(x for x in (what, "动作包 " + "、".join(areg[mod])) if x)
            add("", "mod:" + mod, mod, ("—", "独立 mod", what, "", self._files_text(m)),
                () if "mod.ff" in m["files"] else ("dim",), kind="mod", mod=mod)

        if first_fill:
            for i, it in self.mod_items.items():
                if it["kind"] in ("group", "cardgrp", "wgroup"):
                    tv.item(i, open=False)
        if sel and tv.exists(sel[0]):
            tv.selection_set(sel[0])
        else:
            first = next((i for i, it in self.mod_items.items() if it["kind"] != "wf"), None)
            if first:
                tv.selection_set(first)
        tv.yview_moveto(top)

        pend_c = set(chosen_c) ^ in_wf_c
        pend_a = set(chosen_a) ^ in_wf_a
        pend_m = ({n for n in chosen_m if n in self.merge_candidates}
                  ^ {n for n in merged_now if n in self.merge_candidates})
        pend_k = sum(1 for on, k in ((card_on, "card"), (emb_on, "emblem")) if on != bool(inst_cards.get(k)))
        if pend_c or pend_a or pend_k or pend_m:
            self.mod_hint.configure(text="开关状态和游戏里的 %s 不一致（%d 项待变更），点「安装到游戏」后生效。"
                                    % (core.MOD_NAME, len(pend_c) + len(pend_a) + pend_k + len(pend_m)))
        elif not self.packages and not self.animpacks:
            self.mod_hint.configure(text="没有可用的人物包 / 动作包：先用 CharForge / AnimForge 构建。")
        else:
            self.mod_hint.configure(text="开关状态和游戏里的 %s 一致。" % core.MOD_NAME)
        self._show_item()

    def _open_all_groups(self, opened):
        for i, it in self.mod_items.items():
            if it["kind"] in ("group", "cardgrp", "wgroup"):
                self.mod_list.item(i, open=opened)

    def _list_click(self, e):
        tv = self.mod_list
        if tv.identify_region(e.x, e.y) != "cell" or tv.identify_column(e.x) != "#1":
            return
        iid = tv.identify_row(e.y)
        if iid:
            self._toggle_item(iid)

    def _toggle_selected(self):
        sel = self.mod_list.selection()
        if sel:
            self._toggle_item(sel[0])
        return "break"

    def _toggle_item(self, iid):
        it = self.mod_items.get(iid)
        if not it:
            return
        k = it["kind"]
        if k == "char":
            self._set_chars([it["name"]], it["name"] not in (self.profile.get("characters") or []))
        elif k == "group":
            chosen = self.profile.get("characters") or []
            self._set_chars(it["names"], not all(n in chosen for n in it["names"]))
        elif k == "anim":
            self._toggle_anim(it["name"])
        elif k in ("card", "emblem"):
            self._toggle_card(k)
        elif k == "cardgrp":
            self._toggle_cardgrp()
        elif k == "modmerge":
            self._toggle_modmerge(it["mod"])
        elif k == "wgroup":
            chosen = self.profile.get("merge_mods") or []
            self._set_modmerges(it["names"], not all(n in chosen for n in it["names"]))
        else:
            self.bell()
            self.mod_hint.configure(text="%s 是游戏里已安装的独立 mod，没有开关：在游戏主菜单 → MODS 里加载。"
                                    % it["mod"] if k == "mod" else
                                    "%s 由「安装到游戏」/「从游戏移除」管理。" % core.MOD_NAME)

    def _set_chars(self, names, enable):
        """Merge (enable=True) or un-merge a set of characters into mp_weaponforge. One faction + class slot
        holds one character (same rule as charpack.check); clashes with characters already on are asked once."""
        cp = core.charpack
        chosen = [n for n in (self.profile.get("characters") or []) if n in self.packages]
        if not enable:
            chosen = [n for n in chosen if n not in names]
        else:
            add = [n for n in names if n not in chosen]
            try:
                cp.check([self.packages[n] for n in add])
            except ValueError as e:
                messagebox.showerror(APP_TITLE, "这些人物之间互相冲突，不能同时开：\n%s" % e)
                return
            clash = {}
            for n in add:
                mine = set(cp.slots(self.packages[n]))
                for o in chosen:
                    both = set(cp.slots(self.packages[o])) & mine
                    if both:
                        clash.setdefault(o, set()).update(both)
            if clash:
                lines = ["%s：已由「%s」替换" % ("、".join(sorted(cp.slot_label(s) for s in slots_)),
                                              self.packages[o].get("label") or o) for o, slots_ in clash.items()]
                new = "、".join(self.packages[n].get("label") or n for n in add) if len(add) <= 2 else \
                    "这 %d 个人物" % len(add)
                if not messagebox.askyesno(APP_TITLE, "%s\n\n改为「%s」吗？（原来的会被关掉）" % ("\n".join(lines), new)):
                    return
                chosen = [o for o in chosen if o not in clash]
            chosen += add
        self.profile["characters"] = chosen
        core.save_profile(self.profile)
        self._update_status()

    def _set_modmerges(self, names, enable):
        """Switch a set of installed mods (a weapon collection's children) on/off for the merge into mp_weaponforge."""
        chosen = [n for n in (self.profile.get("merge_mods") or [])]
        if enable:
            chosen += [n for n in names if n not in chosen and n in getattr(self, "merge_candidates", {})]
        else:
            chosen = [n for n in chosen if n not in names]
        self.profile["merge_mods"] = chosen
        core.save_profile(self.profile)
        self._update_status()

    def _toggle_modmerge(self, mod):
        """Merge / un-merge an installed mod's assets into mp_weaponforge (profile["merge_mods"])."""
        chosen = [n for n in (self.profile.get("merge_mods") or [])]
        if mod in chosen:
            chosen.remove(mod)
        else:
            if mod not in getattr(self, "merge_candidates", {}):
                return
            chosen.append(mod)
        self.profile["merge_mods"] = chosen
        core.save_profile(self.profile)
        self._update_status()

    def _toggle_anim(self, name):
        p = self.animpacks.get(name)
        if not p:
            return
        chosen = [n for n in (self.profile.get("animpacks") or []) if n in self.animpacks]
        if name in chosen:
            chosen.remove(name)
        else:
            try:
                core.animpack.check([self.animpacks[n] for n in chosen] + [p])
            except ValueError as e:
                messagebox.showerror(APP_TITLE, "和已启用的动作包冲突：\n%s" % e)
                return
            chosen.append(name)
        self.profile["animpacks"] = chosen
        core.save_profile(self.profile)
        self._update_status()

    # ---- calling card / emblem
    def _card_cfg(self, kind):
        cpk = core.cardpack
        return cpk.card_cfg(self.profile) if kind == "card" else cpk.emblem_cfg(self.profile)

    def _save_card(self, kind, cfg):
        self.profile[kind] = cfg
        core.save_profile(self.profile)
        self._update_status()

    def _toggle_card(self, kind):
        cfg = self._card_cfg(kind)
        if not cfg["on"] and not core.cardpack.has_image(cfg):
            if core.cardpack.cardtest_source(kind):  # no picture yet: start from mp_cardtest's
                self._use_cardtest([kind])
                return
            if not self._pick_card_image(kind):
                return
            cfg = self._card_cfg(kind)
        cfg["on"] = not cfg["on"]
        self._save_card(kind, cfg)

    def _toggle_cardgrp(self):
        """Parent switch of mp_cardtest: both on (missing pictures come from CardTest) or both off."""
        cpk = core.cardpack
        enable = not all(cpk.active(self.profile))
        for kind in ("card", "emblem"):
            cfg = self._card_cfg(kind)
            if enable and not cpk.has_image(cfg):
                if cpk.cardtest_source(kind):
                    cfg = cpk.cardtest_cfg(kind)
                elif not self._pick_card_image(kind):
                    continue
                else:
                    cfg = self._card_cfg(kind)
            cfg["on"] = enable
            self.profile[kind] = cfg
        core.save_profile(self.profile)
        self._update_status()

    def _use_cardtest(self, kinds):
        """Replace the chosen pictures / settings with exactly what mp_cardtest was built from."""
        for kind in kinds:
            self.profile[kind] = core.cardpack.cardtest_cfg(kind)
        core.save_profile(self.profile)
        self._update_status()

    def _pick_card_image(self, kind):
        from tkinter import filedialog
        p = filedialog.askopenfilename(
            parent=self, title="选择%s图片" % ("名片" if kind == "card" else "徽章"),
            filetypes=[("图片", "*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tga"), ("全部文件", "*.*")])
        if not p:
            return False
        try:
            name = core.cardpack.import_image(kind, p)
        except Exception as e:  # noqa: BLE001  (PIL raises many kinds)
            messagebox.showerror(APP_TITLE, "读不了这张图片：\n%s" % e)
            return False
        cfg = self._card_cfg(kind)
        cfg["image"] = name
        cfg["on"] = True
        cfg.pop("layer_colors", None)
        cfg.pop("source", None)
        cfg["slots"] = core.cardpack.DEFAULT_SLOTS  # a new picture / colour count -> GEAR icons
        self._save_card(kind, cfg)
        return True

    def _card_set(self, kind, **kv):
        cfg = self._card_cfg(kind)
        cfg.update(kv)
        self._save_card(kind, cfg)

    def _ask_colors(self):
        cpk = core.cardpack
        cfg = self._card_cfg("emblem")
        hi = cpk.max_colors({})  # changing the count switches to the default (GEAR) icons
        n = simpledialog.askinteger(APP_TITLE, "徽章拆成几种颜色？（%d~%d，每种颜色占一个图层；游戏最多 %d 层）\n"
                                    "颜色多了游戏里要拼的图层也多，拆分时间也长（32 色约几秒）。"
                                    % (cpk.MIN_COLORS, hi, cpk.MAX_LAYERS), parent=self,
                                    initialvalue=min(cfg["colors"], hi), minvalue=cpk.MIN_COLORS, maxvalue=hi)
        if n:
            cfg = self._card_cfg("emblem")
            cfg.pop("layer_colors", None)
            cfg.pop("source", None)
            cfg["slots"] = cpk.DEFAULT_SLOTS
            cfg["colors"] = n
            self._save_card("emblem", cfg)

    def _show_card(self, kind):
        cpk = core.cardpack
        cfg = self._card_cfg(kind)
        on = cfg["on"] and cpk.has_image(cfg)
        img, extra = None, []
        if cpk.has_image(cfg):
            try:
                img, extra = cpk.make_preview(kind, cfg)
            except Exception as e:  # noqa: BLE001
                extra = ["预览失败：%s" % e]
        if kind == "card":
            pos = {0.0: "上", 0.5: "中", 1.0: "下"}.get(float(cfg.get("valign", 0.5)), "中")
            lines = ["状态：%s（合并进 %s）" % ("开" if on else "关", core.MOD_NAME),
                     "图片：%s" % (cfg["image"] if cpk.has_image(cfg) else "未选"),
                     "替换游戏默认名片「%s」（%s）：图片按 4:1 铺满后裁剪（竖直位置：%s），存成 512×128 DXT1。"
                     % (cpk.CARD_NAME, cpk.CARD_ASSET, pos),
                     "",
                     "进游戏后在 兵营 → 名片 里选「%s」。人多时局内播报、击杀回放里的名片会退回 %s，"
                     "所以这些地方也会显示这张图。" % (cpk.CARD_NAME, cpk.CARD_NAME)]
            btns = [("关（不合并）" if on else "开（合并进 %s）" % core.MOD_NAME, lambda: self._toggle_item("card")),
                    ("选择图片…", lambda: self._pick_card_image("card")),
                    ("取消左右镜像" if cfg["mirror"] else "左右镜像", lambda: self._card_set("card", mirror=not cfg["mirror"])),
                    ("裁剪位置：%s → %s" % (pos, {"上": "中", "中": "下", "下": "上"}[pos]),
                     lambda: self._card_set("card", valign={"上": 0.5, "中": 1.0, "下": 0.0}[pos]))]
            title = "名片（替换 %s）" % cpk.CARD_NAME
            h = 80
        else:
            lines = ["状态：%s（合并进 %s）" % ("开" if on else "关", core.MOD_NAME),
                     "图片：%s，拆成 %d 种颜色" % (cfg["image"] if cpk.has_image(cfg) else "未选", cfg["colors"]),
                     "",
                     "游戏的徽章图标一个图层只能是一种颜色（图层颜色 × 形状遮罩），所以多色图拆成多个单色遮罩，"
                     "分别替换下面这些原版图标（图标选择器的 %s 页，不用解锁）。原版这几个图标会变成遮罩。"
                     "游戏最多 %d 层。" % (cpk.SLOT_TABS[cfg["slots"]], cpk.MAX_LAYERS),
                     "",
                     "进游戏 → 兵营 → 徽章编辑器，按顺序加图层（第一层在最下面）："]
            lines += extra or ["（选了图片后显示每层的颜色）"]
            lines += ["",
                      "加完第一层后用「复制图层」得到后面几层（位置、大小、旋转保持一致），再换图标、换颜色。"
                      "颜色要在编辑器的颜色里尽量调到上面的 RGB。"]
            btns = [("关（不合并）" if on else "开（合并进 %s）" % core.MOD_NAME, lambda: self._toggle_item("emblem")),
                    ("选择图片…（最好是透明背景 PNG）", lambda: self._pick_card_image("emblem")),
                    ("颜色数：%d …" % cfg["colors"], self._ask_colors)]
            title = "徽章图标"
            h = 200
        if cfg.get("source") == "cardtest":
            lines.insert(1, "来源：mp_cardtest 的原图（_modtools\CardTest）" + (
                "，图层颜色和顺序与 mp_cardtest 一致" if kind == "emblem" else ""))
        elif cpk.cardtest_source(kind):
            btns.append(("改用 mp_cardtest 的原图", lambda: self._use_cardtest([kind])))
        if cpk.has_image(cfg):
            btns.append(("打开图片文件夹", lambda: self._open_dir(cpk.DATA_DIR)))
        self._side(title, lines, img, h, btns)

    def _show_cardgrp(self, iid):
        cpk = core.cardpack
        mod = cpk.CARDTEST_MOD
        card_on, emb_on = cpk.active(self.profile)
        f = self.mods_by_name.get(mod, {}).get("files", {})
        lines = ["名片 + 徽章，%d 个开着（合并进 %s）" % (int(card_on) + int(emb_on), core.MOD_NAME), "",
                 "%s 名片：替换默认名片 %s" % ("☑" if card_on else "☐", cpk.CARD_NAME),
                 "%s 徽章图标：%d 色拆层" % ("☑" if emb_on else "☐", cpk.emblem_cfg(self.profile)["colors"]), "",
                 "开关打开时，还没选图片的项会自动用 mp_cardtest 的原图（_modtools\CardTest）："
                 "名片和 mp_cardtest 逐像素相同，徽章按 mp_cardtest 的 3 层（Square 米白轮廓、Full Circle 橙、"
                 "Heart 黑）重建，游戏里已经拼好的徽章不用改。mp_cardtest 里的「Circle 02 全彩实验」不合并（实测无效）。",
                 "",
                 "游戏里的 %s：%s" % (mod, "、".join("%s %s" % (n, self._mb(v)) for n, v in f.items()) if f else "未安装"),
                 "这里的开关只决定是否合并进 %s，不会动 %s 本身。合并后 %s 就用不着了，可以用下面的按钮移除它的文件；"
                 "两个 mod 游戏一次只加载一个，所以不会冲突。" % (core.MOD_NAME, mod, mod)]
        opened = self.mod_list.item(iid, "open")
        both = card_on and emb_on
        btns = [("全部关" if both else "全部开（合并进 %s）" % core.MOD_NAME, lambda: self._toggle_item(iid)),
                ("收起" if opened else "展开", lambda: (self.mod_list.item(iid, open=not opened), self._show_item()))]
        if all(cpk.cardtest_source(k) for k in ("card", "emblem")):
            btns.append(("两项都改用 mp_cardtest 的原图", lambda: self._use_cardtest(["card", "emblem"])))
        if f:
            btns.append(("移除 %s 的文件" % mod, lambda: self._remove_mod(mod)))
        self._side("%s（名片 + 徽章）" % mod, lines, None, 0, btns)

    # ---- sidebar
    def _selected_item(self):
        sel = self.mod_list.selection()
        return (sel[0], self.mod_items.get(sel[0])) if sel else (None, None)

    def _side(self, title, lines, img=None, img_h=170, buttons=()):
        self._side_img = None
        self._side_img_path = None
        self._side_title_text = title
        if img:
            try:
                ph = tk.PhotoImage(file=img)
                k = max(1, -(-ph.height() // img_h))
                self._side_img = ph.subsample(k, k)
                self._side_img_path = img
            except tk.TclError:
                self._side_img = None
        self.side_img_label.configure(image=self._side_img or "",
                                      cursor="hand2" if self._side_img else "")
        self.side_title.configure(text=title)
        self.side_text.configure(state="normal")
        self.side_text.delete("1.0", "end")
        self.side_text.insert("end", "\n".join(lines))
        self.side_text.configure(state="disabled")
        for w in self.side_btns.winfo_children():
            w.destroy()
        for text, cmd in buttons:
            ttk.Button(self.side_btns, text=text, command=cmd).pack(fill="x", pady=(0, 4))

    def _open_preview_zoom(self):
        """Show the current sidebar preview image in a Toplevel window (scaled to <=85% of screen)."""
        p = self._side_img_path
        if not p or not os.path.isfile(p):
            return
        from PIL import Image, ImageTk
        if self._preview_win and self._preview_win.winfo_exists():
            self._preview_win.destroy()
        im = Image.open(p)
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA")
        max_w = int(self.winfo_screenwidth() * 0.85)
        max_h = int(self.winfo_screenheight() * 0.85)
        w, h = im.size
        scale = min(1.0, max_w / max(w, 1), max_h / max(h, 1))
        if scale < 1.0:
            im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
        win = tk.Toplevel(self)
        self._preview_win = win
        win.title("%s（%dx%d，点击或按 Esc 关闭）" % (self._side_title_text or os.path.basename(p), w, h))
        win.transient(self)
        win.resizable(False, False)
        photo = ImageTk.PhotoImage(im)
        win._photo = photo
        lbl = tk.Label(win, image=photo, bg="#24242c", cursor="hand2", bd=0)
        lbl.pack()
        lbl.bind("<Button-1>", lambda e: win.destroy())
        win.bind("<Escape>", lambda e: win.destroy())
        win.update_idletasks()
        ww, wh = win.winfo_reqwidth(), win.winfo_reqheight()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry("+%d+%d" % (max(0, (sw - ww) // 2), max(0, (sh - wh) // 2)))
        win.focus_set()

    def _maps_lines(self, factions):
        cp = core.charpack
        return ["%s出现在 %d 张地图：%s" % (cp.FACTIONS.get(f, f), len(cp.FACTION_MAPS.get(f, [])),
                                         "、".join(cp.FACTION_MAPS.get(f, []))) for f in factions]

    def _show_item(self):
        iid, it = self._selected_item()
        if not it:
            self._side("", [])
            return
        cp = core.charpack
        k = it["kind"]
        if k == "char":
            c = self.packages[it["name"]]
            on = c["name"] in (self.profile.get("characters") or [])
            ff, iwd = cp.package_size(c)
            parent = self.mod_list.parent(iid)
            alone = cp.standalone_mod(c["name"])
            alone_on = "mod.ff" in self.mods_by_name.get(alone, {}).get("files", {})
            lines = [
                "状态：%s（合并进 %s）" % ("开" if on else "关", core.MOD_NAME),
                "替换：" + "、".join("%s（%s）" % (cp.FACTIONS.get(f, f), cp.FACTION_SIDE.get(f, ""))
                                    for f in c["factions"])
                + ("，只换 " + "、".join(cp.CLASSES[x][1] for x in c.get("classes") or [] if x in cp.CLASSES)
                   if c.get("classes") else "，全部兵种"),
                "模型：%s，附件 %d 个 + 第一人称手臂" % (c["body"], len(c["parts"])),
                "大小：mod.ff %s，贴图 %s" % (self._mb(ff), self._mb(iwd)),
                "构建：%s" % c.get("built", ""),
                "内部名：%s" % c["name"]]
            if parent:
                lines.append("所属合集：%s" % self.mod_items[parent]["mod"])
            lines.append("单独安装：%s" % (alone if alone_on else "未安装"))
            lines += [""] + self._maps_lines(c["factions"])
            btns = [("关（不合并）" if on else "开（合并进 %s）" % core.MOD_NAME, lambda: self._toggle_item(iid)),
                    ("单独安装为 %s" % alone, lambda: self._install_char_alone(c["name"]))]
            if alone_on:
                btns.append(("移除单独安装的 %s" % alone, lambda: self._remove_mod(alone)))
            btns.append(("打开人物文件夹", lambda: self._open_dir(c["dir"])))
            self._side(c.get("label") or c["name"], lines, cp.preview_path(c), 220, btns)
        elif k == "group":
            mod, names = it["mod"], it["names"]
            info = self.mods_by_name.get(mod, {})
            chosen = self.profile.get("characters") or []
            n_on = sum(1 for n in names if n in chosen)
            f = info.get("files", {})
            lines = ["人物合集，%d 个人物，%d 个开着（合并进 %s）" % (len(names), n_on, core.MOD_NAME), ""]
            for n in names:
                c = self.packages[n]
                lines.append("%s %s\n    → %s" % ("☑" if n in chosen else "☐", c.get("label") or n,
                                                 self._replaces_text(c)))
            lines += ["",
                      "游戏里的 %s：%s" % (mod, "mod.ff %s + mod.iwd %s" % (self._mb(f["mod.ff"]),
                                                                       self._mb(f.get("mod.iwd", 0)))
                                          if "mod.ff" in f else "未安装"),
                      "这里的开关只决定这些人物是否合并进 %s；%s 本身是独立 mod，在游戏的 MODS 菜单里单独加载，"
                      "不受开关影响。" % (core.MOD_NAME, mod)]
            facs = []
            for n in names:
                facs += [x for x in self.packages[n]["factions"] if x not in facs]
            lines += [""] + self._maps_lines(facs)
            opened = self.mod_list.item(iid, "open")
            btns = [("全部关" if n_on == len(names) else "全部开（合并进 %s）" % core.MOD_NAME,
                     lambda: self._toggle_item(iid)),
                    ("收起" if opened else "展开", lambda: (self.mod_list.item(iid, open=not opened),
                                                        self._show_item()))]
            if f:
                btns.append(("移除 %s 的文件" % mod, lambda: self._remove_mod(mod)))
            btns.append(("打开 mods 文件夹", lambda: self._open_dir(core.charpack.MODS)))
            img = next((cp.preview_path(self.packages[n]) for n in names if cp.preview_path(self.packages[n])), None)
            self._side(mod, lines, img, 160, btns)
        elif k == "anim":
            p = self.animpacks[it["name"]]
            on = p["name"] in (self.profile.get("animpacks") or [])
            names = [x.split("_%s_" % p["gun"])[-1] for x in p["xanims"]]
            lines = ["状态：%s（合并进 %s）" % ("开" if on else "关", core.MOD_NAME),
                     "改动：%d 个武器资源、%d 个配件组合" % (len(p["weapons"]), len(p["attachmentunique"])),
                     "动作：" + "、".join(names),
                     "握把、榴弹、开镜、匍匐、鱼跃、待机保持原版；换弹时间按新动作长度设置。",
                     "构建：%s" % p.get("built", "")]
            btns = [("关（不合并）" if on else "开（合并进 %s）" % core.MOD_NAME, lambda: self._toggle_item(iid))]
            if core.animpack.sheet_path(p):
                btns.append(("查看全部动作预览", lambda: os.startfile(core.animpack.sheet_path(p))))
            btns.append(("打开动作包文件夹", lambda: self._open_dir(p["dir"])))
            self._side(p.get("label") or p["name"], lines, core.animpack.preview_path(p), 150, btns)
        elif k in ("card", "emblem"):
            self._show_card(k)
        elif k == "cardgrp":
            self._show_cardgrp(iid)
        elif k == "wgroup":
            mod, names = it["mod"], it["names"]
            info = self.mods_by_name.get(mod, {})
            f = info.get("files", {})
            chosen = self.profile.get("merge_mods") or []
            n_on = sum(1 for n in names if n in chosen)
            lines = ["武器合集，%d 把枪，%d 把开着（合并进 %s）" % (len(names), n_on, core.MOD_NAME), ""]
            for n in names:
                pv = self.mod_preview.get(n) or {}
                ws = "、".join(pv.get("weapons") or [])
                lines.append("%s %s%s" % ("☑" if n in chosen else "☐", n, "  → " + ws if ws else ""))
            lines += ["",
                      "游戏里的 %s：%s" % (mod, "mod.ff %s + mod.iwd %s" % (self._mb(f["mod.ff"]),
                                                                       self._mb(f.get("mod.iwd", 0)))
                                          if "mod.ff" in f else "未安装"),
                      "%s 是这几个单枪 mod 全部合并后的独立 mod，在游戏 MODS 菜单里单独加载；这里的开关只决定哪几把枪"
                      "合并进 %s（可以只开一部分）。" % (mod, core.MOD_NAME),
                      "改了单枪 mod（重新构建）后，点「重新构建并安装」把 %s 同步。" % mod]
            opened = self.mod_list.item(iid, "open")
            btns = [("全部关" if n_on == len(names) else "全部开（合并进 %s）" % core.MOD_NAME,
                     lambda: self._toggle_item(iid)),
                    ("收起" if opened else "展开", lambda: (self.mod_list.item(iid, open=not opened),
                                                        self._show_item())),
                    ("重新构建并安装 %s" % mod, lambda: self._rebuild_collection(mod))]
            if f:
                btns.append(("移除 %s 的文件" % mod, lambda: self._remove_mod(mod)))
            btns.append(("打开 mods 文件夹", lambda: self._open_dir(core.charpack.MODS)))
            self._side(mod, lines, None, 0, btns)
        elif k == "modmerge":
            mod = it["mod"]
            info = self.mods_by_name.get(mod, {})
            f = info.get("files", {})
            on = mod in (self.profile.get("merge_mods") or [])
            pv = dict(self.mod_preview.get(mod) or {})
            try:
                pv.update(core.modpreview.info(self.paths, mod, detail=True))
            except Exception as e:
                pv.setdefault("detail_error", str(e))
            lines = [
                "状态：%s（资产合并进 %s）" % ("开" if on else "关", core.MOD_NAME),
                "类型：%s" % pv.get("kind_label", "外部 mod"),
            ]
            if pv.get("kind") == "weapon":
                ws = pv.get("weapons") or []
                lines.append("新增武器：" + ("、".join(ws) if ws else "（未能读取资产清单）"))
            elif pv.get("kind") == "camo":
                lines.append("迷彩资产：%d 个" % (pv.get("camos") or 0))
            if pv.get("soundbanks"):
                lines.append("音效 bank：%s（安装时连同 .sabl 一起复制）" % "、".join(pv["soundbanks"]))
            if pv.get("detail_error"):
                lines.append("资产清单读取失败：" + pv["detail_error"])
            lines += [
                "做法：构建时用 OAT Unlinker 解包 %s 的 mod.ff + mod.iwd，模型 / 材质 / 贴图 / 动画 / "
                "techniqueset 并进 %s；迷彩槽、statstable 行、localize 条按内容合并，音效 bank 编译成 .sabl 随 mod 一起装。"
                % (mod, core.MOD_NAME),
                "游戏一次只能加载一个 mod，所以合并后进游戏只加载 %s；这个 mod 本身原样保留，随时可以单独加载。" % core.MOD_NAME,
                "同名资产以 WeaponForge 自己的改动为准。",
                "大小：mod.ff %s，mod.iwd %s" % (self._mb(f.get("mod.ff", 0)), self._mb(f.get("mod.iwd", 0))),
                "说明：" + (info.get("description") or "—"),
                "预览：" + core.modpreview.preview_caption(pv),
            ]
            btns = [("关（不合并）" if on else "开（合并进 %s）" % core.MOD_NAME, lambda: self._toggle_item(iid)),
                    ("移除 %s 的文件" % mod, lambda: self._remove_mod(mod)),
                    ("打开 mods 文件夹", lambda: self._open_dir(core.charpack.MODS))]
            self._side(mod, lines, pv.get("preview_png"), 128, btns)
        else:
            mod = it["mod"]
            info = self.mods_by_name.get(mod, {})
            f = info.get("files", {})
            lines = ["文件：" + ("、".join("%s %s" % (n, self._mb(s)) for n, s in f.items()) if f else "无"),
                     "说明：" + (info.get("description") or "—")]
            if info.get("characters"):
                lines.append("人物：")
                lines += ["  %s → %s" % ((self.packages.get(c["name"]) or {}).get("label") or c["name"],
                                         self._replaces_text(c)) for c in info["characters"]]
            if "mod.ff" in f and self._areg.get(mod):
                lines.append("动作包：" + "、".join(self._areg[mod]))
            if k == "wf":
                lines.insert(0, "武器数值 + 「开」着的人物、动作包、名片、徽章 + 脚本功能，点顶部「安装到游戏」打包成这一个 mod。")
                btns = [("从游戏移除 %s" % mod, self.do_uninstall)]
            else:
                lines.insert(0, "游戏里已安装的独立 mod：在游戏主菜单 → MODS 里加载（游戏一次只能加载一个 mod）。")
                if "mod.ff" not in f:
                    lines.append("（只有游戏写入的玩家数据，没有 mod.ff）")
                btns = [("移除 %s 的文件" % mod, lambda: self._remove_mod(mod))] if f else []
            lines.append("移除只删 mod.ff / mod.iwd / mod.json，游戏写入的玩家数据（mpStats 等）保留。")
            btns.append(("打开 mods 文件夹", lambda: self._open_dir(core.charpack.MODS)))
            self._side(mod, lines, None, 0, btns)

    def _rebuild_collection(self, mod):
        if not messagebox.askyesno(APP_TITLE, "用所有已安装的单枪 mod 重新构建并安装 %s？\n\n游戏开着时不要做（替换正在用的 mod.ff 会崩溃）。" % mod):
            return
        self._run_bg(lambda: collection.build(mod, None, True, self.log),
                     lambda: (self.refresh_mods(), messagebox.showinfo(APP_TITLE, "已安装 %s。" % mod)))

    def _replaces_text(self, c):
        cp = core.charpack
        fs = "、".join(cp.FACTIONS.get(f, f) for f in c["factions"])
        cls = [cp.CLASSES[k][1] for k in c.get("classes") or [] if k in cp.CLASSES]
        return fs + ("·" + "/".join(cls) if cls else "")

    def _install_char_alone(self, name):
        c = self.packages.get(name)
        if not c:
            return
        mod = core.charpack.standalone_mod(name)
        if not messagebox.askyesno(APP_TITLE, "把「%s」单独安装为 %s？\n\n进游戏后在 MODS 里加载 %s 即可（不含武器改动）。"
                                   % (c.get("label") or name, mod, mod)):
            return
        self._run_bg(lambda: core.charpack.install_standalone(name, self.log),
                     lambda: messagebox.showinfo(APP_TITLE, "已安装 %s。" % mod))

    def _remove_mod(self, mod):
        if mod == core.MOD_NAME:
            self.do_uninstall()
            return
        info = next((m for m in core.charpack.scan_mods() if m["mod"] == mod), None)
        if not info or not info["files"]:
            messagebox.showinfo(APP_TITLE, "%s 没有可移除的文件。" % mod)
            return
        managed = bool(info["characters"]) or mod[3:] in self.packages
        warn = "" if managed else "\n\n注意：这个 mod 不是本工具装的，只会删它的 mod.ff / mod.iwd / mod.json。"
        if not messagebox.askyesno(APP_TITLE, "从游戏中移除 %s？\n将删除：%s\n玩家数据会保留。%s\n\n如果游戏正开着并加载了这个 mod，请先在 MODS 菜单里卸载。"
                                   % (mod, "、".join(info["files"]), warn)):
            return
        self._run_bg(lambda: core.charpack.remove_mod_files(mod, self.log))

    def _open_dir(self, path):
        if os.path.isdir(path):
            os.startfile(path)

    # ------------------------------------------------------------- batch dialog
    def open_batch(self):
        if not self.vanilla:
            return
        self._commit_all()
        dlg = tk.Toplevel(self)
        dlg.title("批量调整")
        dlg.transient(self)
        dlg.resizable(False, False)
        frm = ttk.Frame(dlg, padding=12)
        frm.pack()
        fields = [(k, "%s ｜ %s" % (g, lab)) for g, fs in FIELD_GROUPS for k, lab, kind, _ in fs
                  if kind != "enum"]
        scope_var = tk.StringVar(value=SCOPES[2][0])
        field_var = tk.StringVar(value=fields[0][1])
        op_var = tk.StringVar(value=OPS[0][0])
        val_var = tk.StringVar(value="1.5")
        ttk.Label(frm, text="范围").grid(row=0, column=0, sticky="w", pady=3)
        ttk.Combobox(frm, textvariable=scope_var, state="readonly", width=40,
                     values=[s[0] for s in SCOPES]).grid(row=0, column=1, sticky="w")
        ttk.Label(frm, text="属性").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Combobox(frm, textvariable=field_var, state="readonly", width=40, height=25,
                     values=[f[1] for f in fields]).grid(row=1, column=1, sticky="w")
        ttk.Label(frm, text="操作").grid(row=2, column=0, sticky="w", pady=3)
        opf = ttk.Frame(frm)
        opf.grid(row=2, column=1, sticky="w")
        ttk.Combobox(opf, textvariable=op_var, state="readonly", width=6,
                     values=[o[0] for o in OPS]).pack(side="left")
        ttk.Entry(opf, textvariable=val_var, width=12).pack(side="left", padx=6)
        ttk.Label(frm, text="「乘以」「加上」基于当前值（含已有修改）计算；原值为 0 的不受「乘以」影响。",
                  style="Dim.TLabel").grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))

        def apply():
            scope = dict(SCOPES)[scope_var.get()]
            if scope in ("weapon", "category") and not self.current:
                messagebox.showwarning(APP_TITLE, "请先在左侧选择一把武器。", parent=dlg)
                return
            key = next(k for k, t in fields if t == field_var.get())
            op = dict(OPS)[op_var.get()]
            try:
                float(val_var.get())
            except ValueError:
                messagebox.showwarning(APP_TITLE, "请输入数字。", parent=dlg)
                return
            names = self.vanilla.names_in(scope, self.current)
            n = core.apply_rule(self.profile, self.vanilla, names, key, op, val_var.get())
            core.save_profile(self.profile)
            self.fill_tree()
            if self.current:
                self.show_weapon()
            self._update_status()
            self._append_log("批量调整：%s %s %s %s → %d 把武器有变化" % (
                scope_var.get(), field_var.get(), op_var.get(), val_var.get(), n))

        bf = ttk.Frame(frm)
        bf.grid(row=4, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(bf, text="应用", command=apply).pack(side="left")
        ttk.Button(bf, text="关闭", command=dlg.destroy).pack(side="left", padx=(6, 0))

    # ------------------------------------------------------------- presets
    def open_presets(self):
        if not self.vanilla:
            return
        presets = core.list_presets()
        if not presets:
            messagebox.showinfo(APP_TITLE, "presets 文件夹里没有预设。")
            return
        dlg = tk.Toplevel(self)
        dlg.title("载入预设")
        dlg.transient(self)
        frm = ttk.Frame(dlg, padding=12)
        frm.pack(fill="both", expand=True)
        lb = tk.Listbox(frm, width=40, height=12, exportselection=False)
        lb.grid(row=0, column=0, sticky="ns")
        desc = tk.Text(frm, width=50, height=12, wrap="word", state="disabled")
        desc.grid(row=0, column=1, padx=(8, 0))
        for p in presets:
            lb.insert("end", p.get("name", os.path.basename(p["_path"])))

        def on_sel(_e=None):
            i = lb.curselection()
            if not i:
                return
            p = presets[i[0]]
            lines = [p.get("description", "")]
            for r in p.get("rules", []):
                f = FIELD_INDEX.get(r["key"])
                lines.append("• %s：%s %s %s" % (dict((v, k) for k, v in SCOPES).get(r.get("scope", "guns"), ""),
                                                 f[1] if f else r["key"],
                                                 dict((v, k) for k, v in OPS).get(r.get("op", "set"), ""), r["value"]))
            if p.get("weapons"):
                lines.append("• 单独修改 %d 把武器" % len(p["weapons"]))
            desc.configure(state="normal")
            desc.delete("1.0", "end")
            desc.insert("end", "\n".join(lines))
            desc.configure(state="disabled")
        lb.bind("<<ListboxSelect>>", on_sel)

        def apply(replace):
            i = lb.curselection()
            if not i:
                return
            if replace:
                self.profile["weapons"] = {}
            n = core.apply_preset(self.profile, self.vanilla, presets[i[0]])
            core.save_profile(self.profile)
            self.fill_tree()
            if self.current:
                self.show_weapon()
            self._update_status()
            self._append_log("载入预设「%s」（%s）：%d 处变化" % (
                presets[i[0]].get("name"), "替换" if replace else "叠加", n))
            dlg.destroy()

        bf = ttk.Frame(frm)
        bf.grid(row=1, column=0, columnspan=2, sticky="e", pady=(8, 0))
        ttk.Button(bf, text="叠加到当前方案", command=lambda: apply(False)).pack(side="left")
        ttk.Button(bf, text="替换当前方案", command=lambda: apply(True)).pack(side="left", padx=6)
        ttk.Button(bf, text="取消", command=dlg.destroy).pack(side="left")
        lb.selection_set(0)
        on_sel()

    def save_preset(self):
        if not self.profile["weapons"]:
            messagebox.showinfo(APP_TITLE, "当前没有任何修改可以保存。")
            return
        name = simpledialog.askstring(APP_TITLE, "预设名称：", parent=self)
        if not name:
            return
        desc = simpledialog.askstring(APP_TITLE, "说明（可留空）：", parent=self) or ""
        path = core.save_preset(self.profile, name, desc)
        self._append_log("已保存预设：" + path)


if __name__ == "__main__":
    App().mainloop()
