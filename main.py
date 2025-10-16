#!/usr/bin/env python3
# main.py
"""
サンプルCLIユーティリティ
- 標準入力から数値を受け取り、平方値を出力する
- 単純な純関数で構成
"""

from typing import Optional


def square_number(n: int) -> int:
    """整数 n の平方を返す"""
    return n * n


def parse_input(input_str: str) -> Optional[int]:
    """文字列を整数に変換。変換できない場合は None を返す"""
    try:
        return int(input_str)
    except ValueError:
        return None


def main() -> None:
    """CLIエントリーポイント"""
    user_input = input("整数を入力してください: ")
    number = parse_input(user_input)
    if number is None:
        print("整数を入力してください")
        return
    result = square_number(number)
    print(f"{number} の平方は {result} です")


if __name__ == "__main__":
    main()
