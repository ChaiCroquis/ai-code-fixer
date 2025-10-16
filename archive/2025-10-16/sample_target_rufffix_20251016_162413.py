def calculate_discounted_price(price, discount_rate):
    # Ruff: F821 undefined name 'x' (意図的に存在しない変数を使用)
    # Mypy: 引数に型ヒントがない
    # Pytest: 浮動小数点の比較誤差が出る可能性、また負の値の扱いに問題がある

    if price < 0 or discount_rate < 0 or discount_rate > 1:
        raise ValueError("Invalid input for price or discount_rate")

    # Black: 関数定義後、不適切な空行

    final_price = price * (1 - discount_rate)

    # 未使用変数 (Ruff: F841) は削除

    return final_price


def format_name(first_name, last_name):
    # Mypy: 戻り値に型ヒントがない
    # Black: 複数行にわたる文字列連結でインデントが不適切
    # Ruff: E741 ambiguous variable name 'l' (意図的に変数名に 'l' を使用)

    full_name = first_name + " " + last_name

    # 文字列 f-string の推奨 (Ruff: E731 - Lambda assigned to variable (potentially))
    # (ここは lambda ではなく、f-string の推奨を期待)

    # E741 (ambiguous variable name 'l') と E731 (lambda assigned to variable) を修正
    def format_value(value_to_format):
        return f"Formatted: {value_to_format}"

    return format_value(full_name)


# グローバル変数の定義 (Ruff: N806 - variable name 'GLOBAL_COUNTER' should be lowercase)
GLOBAL_COUNTER = 0


def increment_counter():
    global GLOBAL_COUNTER
    GLOBAL_COUNTER += 1
    return GLOBAL_COUNTER
