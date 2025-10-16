def calculate_discounted_price(price: float, discount_rate: float) -> float:
    # Ruff: F821 undefined name 'x' (意図的に存在しない変数を使用)
    # Mypy: 引数に型ヒントがない
    # Pytest: 浮動小数点の比較誤差が出る可能性、また負の値の扱いに問題がある

    if price < 0 or discount_rate < 0 or discount_rate > 1:
        raise ValueError("Invalid input for price or discount_rate")

    # Black: 関数定義後、不適切な空行

    final_price = price * (1 - discount_rate)

    # 未使用変数 (Ruff: F841) -> 修正によりこの行は削除される

    return final_price


def format_name(first_name: str, last_name: str) -> str:
    # Mypy: 戻り値に型ヒントがない
    # Black: 複数行にわたる文字列連結でインデントが不適切

    full_name = first_name + " " + last_name

    # (ここは lambda ではなく、f-string の推奨を期待)

    def format_string(text: str) -> str:
        return f"Formatted: {text}"

    return format_string(full_name)


# グローバル変数の定義 (Ruff: N806 - variable name 'GLOBAL_COUNTER' should be lowercase)
GLOBAL_COUNTER = 0


def increment_counter() -> int:
    global GLOBAL_COUNTER
    GLOBAL_COUNTER += 1
    return GLOBAL_COUNTER
