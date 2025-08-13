import math
import json

class UnitConverter:
    def __init__(self, units_file='units.json'):
        with open(units_file, encoding='utf-8') as f:
            self.units_data = json.load(f)
    
    def get_categories(self):
        return list(self.units_data.keys())
    
    def get_category_name(self, catkey):
        return self.units_data[catkey]["display_name"]

    def get_units(self, category):
        return self.units_data[category]["units"]

    def get_unit_name(self, category, unit):
        return self.units_data[category]["units"][unit]["name"]

    def convert(self, category, from_unit, to_unit, value):
        units = self.get_units(category)
        
        # (1) 変換元→ベース単位
        base_expr = units[from_unit]["to_base"]
        try:
            base_val = self._eval_expr(base_expr, value)
        except Exception:
            raise ValueError("変換元単位の計算エラー")
        # (2) ベース単位→変換先単位
        to_expr = units[to_unit]["from_base"]
        try:
            result = self._eval_expr(to_expr, base_val)
        except Exception:
            raise ValueError("変換先単位の計算エラー")
        return result

    def _eval_expr(self, expr, x):
        # xを変数として数式文字列を安全に評価
        # 電波強度の場合はmathを利用
        local_vars = {"x": x, "math": math}
        return eval(expr, {"__builtins__": {}}, local_vars)