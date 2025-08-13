import tkinter as tk
from tkinter import ttk, messagebox
import json
from unit_converter import UnitConverter
import sv_ttk

class Debouncer:
    def __init__(self, ms, callback):
        self.ms = ms
        self.callback = callback
        self.after_id = None

    def trigger(self, widget):
        if self.after_id:
            widget.after_cancel(self.after_id)
        self.after_id = widget.after(self.ms, self.callback)

class UnitConverterApp:
    def __init__(self, root):
        with open('config.json', encoding='utf-8') as f:
            config = json.load(f)
        self.debounce_ms = int(config.get("debounce_ms", 300))
        self.converter = UnitConverter()
        self.root = root
        root.title("単位変換ツール")
        self._setup_ui()

    def _setup_ui(self):
        # 大きくて見やすいフォント（Entry専用）
        entry_font = ("Segoe UI", 14)
        # パディング値
        window_pad = 18
        inout_pad = 4

        # ------ 変数セット ------
        self.categories = self.converter.get_categories()
        self.cat_disp = [self.converter.get_category_name(k) for k in self.categories]
        self.cat_disp_to_key = dict(zip(self.cat_disp, self.categories))
        self.vars = {
            "cat": tk.StringVar(),
            "from_unit": tk.StringVar(),
            "from_val": tk.StringVar(),
            "to_unit": tk.StringVar(),
            "to_val": tk.StringVar(),
            "error": tk.StringVar()
        }

        # ------ 上段：カテゴリ＆設定 ------
        frame_top = tk.Frame(self.root)
        frame_top.grid(row=0, column=0, sticky="ew", padx=window_pad, pady=(window_pad, 8))
        self.cmb_category = ttk.Combobox(
            frame_top, values=self.cat_disp, textvariable=self.vars["cat"], state="readonly", width=18
        )
        self.cmb_category.grid(row=0, column=0, sticky="w")
        frame_top.grid_columnconfigure(1, weight=1)
        btn_setting = tk.Button(frame_top, text="設定", command=self._on_setting)
        btn_setting.grid(row=0, column=2, sticky="e")

        # ------ 中段：変換前・矢印・変換後 ------
        frame_mid = tk.Frame(self.root)
        frame_mid.grid(row=1, column=0, sticky="ew", padx=window_pad, pady=(0, window_pad))

        # 変換前Entry
        self.entry_from = tk.Entry(
            frame_mid,
            textvariable=self.vars["from_val"],
            width=12,
            font=entry_font,
            relief="solid"
        )
        self.entry_from.grid(row=0, column=0, padx=(0, inout_pad), ipady=6)
        # 変換前コンボボックス：フォントはsv_ttk標準・widthで高さ合わせ/ipadyで微調整
        self.cmb_from_unit = ttk.Combobox(
            frame_mid,
            textvariable=self.vars["from_unit"],
            width=8,  # 単位記号(3～4文字想定)＋パディングでピッタリめ
            state="readonly"
        )
        self.cmb_from_unit.grid(row=0, column=1, ipady=4)

        # 中央「→」
        lbl_arrow = tk.Label(frame_mid, text="→", font=("Arial", 16, "bold"))
        lbl_arrow.grid(row=0, column=2, padx=(18, 18))

        # 変換後Entry
        self.entry_to = tk.Entry(
            frame_mid,
            textvariable=self.vars["to_val"],
            width=12,
            font=entry_font,
            state="readonly",
            relief="solid"
        )
        self.entry_to.grid(row=0, column=3, padx=(0, inout_pad), ipady=6)
        # 変換後コンボボックス
        self.cmb_to_unit = ttk.Combobox(
            frame_mid,
            textvariable=self.vars["to_unit"],
            width=8,
            state="readonly"
        )
        self.cmb_to_unit.grid(row=0, column=4, ipady=4)

        # エラー表示：変換前Entryの下, ドロップダウン左揃え
        self.lbl_error = tk.Label(
            frame_mid,
            textvariable=self.vars["error"],
            fg="red",
            anchor="w",
            font=("Segoe UI", 10)
        )
        self.lbl_error.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 0))

        # ------ 初期値設定 ------
        if self.cat_disp:
            self.vars["cat"].set(self.cat_disp[0])
        self._populate_units()

        # ------ デバウンサ ------
        self.debouncer = Debouncer(self.debounce_ms, self._perform_conversion)

        # ------ 各種バインド ------
        self.cmb_category.bind("<<ComboboxSelected>>", lambda e: self._on_category_changed())
        self.cmb_from_unit.bind("<<ComboboxSelected>>", lambda e: self._trigger_conversion())
        self.cmb_to_unit.bind("<<ComboboxSelected>>", lambda e: self._trigger_conversion())
        self.entry_from.bind("<KeyRelease>", lambda e: self._trigger_conversion())

    def _on_category_changed(self):
        self._populate_units()
        self._trigger_conversion()

    def _populate_units(self):
        cat_disp = self.vars["cat"].get()
        cat_key = self.cat_disp_to_key.get(cat_disp)
        if not cat_key:
            self.cmb_from_unit['values'] = []
            self.cmb_to_unit['values'] = []
            self.vars["from_unit"].set("")
            self.vars["to_unit"].set("")
            return
        units_dict = self.converter.get_units(cat_key)
        unit_codes = list(units_dict.keys())
        self.cmb_from_unit['values'] = unit_codes
        self.cmb_to_unit['values'] = unit_codes
        if unit_codes:
            self.vars["from_unit"].set(unit_codes[0])
            self.vars["to_unit"].set(unit_codes[0])
        else:
            self.vars["from_unit"].set("")
            self.vars["to_unit"].set("")

    def _trigger_conversion(self):
        self.vars["error"].set("")
        self.vars["to_val"].set("")
        self.debouncer.trigger(self.root)

    def _perform_conversion(self):
        try:
            cat_disp = self.vars["cat"].get()
            cat_key = self.cat_disp_to_key.get(cat_disp, None)
            if not cat_key:
                self.vars["error"].set("カテゴリ未選択")
                return
            from_unit = self.vars["from_unit"].get()
            to_unit = self.vars["to_unit"].get()
            units = self.converter.get_units(cat_key)
            if from_unit not in units or to_unit not in units:
                self.vars["error"].set("単位未選択")
                return
            val_in = self.vars["from_val"].get()
            if not val_in.strip():
                self.vars["to_val"].set("")
                return
            try:
                val = float(val_in)
            except ValueError:
                self.vars["error"].set("数値を入力してください")
                self.vars["to_val"].set("")
                return
            if from_unit == to_unit:
                self.vars["to_val"].set("{:.6g}".format(val))
                self.vars["error"].set("")
                return
            result = self.converter.convert(cat_key, from_unit, to_unit, val)
            self.vars["to_val"].set("{:.6g}".format(result))
            self.vars["error"].set("")
        except Exception:
            self.vars["to_val"].set("")
            self.vars["error"].set("変換できません")

    def _on_setting(self):
        messagebox.showinfo("設定", "設定画面は今後実装予定です。")

if __name__ == '__main__':
    root = tk.Tk()
    sv_ttk.set_theme("light")
    app = UnitConverterApp(root)
    root.mainloop()