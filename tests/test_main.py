import pytest
from main import square_number, parse_input, main


@pytest.mark.parametrize(
    "n, expected",
    [
        (2, 4),
        (-3, 9),
        (0, 0),
        (100, 10000),
    ],
)
def test_square_number(n, expected):
    """square_number関数が整数の平方を正しく計算することをテストする"""
    assert square_number(n) == expected


@pytest.mark.parametrize(
    "input_str, expected",
    [
        ("123", 123),
        ("-45", -45),
        ("0", 0),
        ("abc", None),
        ("1.5", None),
        ("", None),
    ],
)
def test_parse_input(input_str, expected):
    """parse_input関数が文字列を正しく整数またはNoneに変換することをテストする"""
    assert parse_input(input_str) == expected


def test_main_with_valid_input(monkeypatch, capsys):
    """main関数が有効な整数入力に対して正しい平方値を出力することをテストする"""
    # builtins.input をモックして、常に "5" を返すようにする
    monkeypatch.setattr("builtins.input", lambda _: "5")
    main()
    # 標準出力をキャプチャ
    captured = capsys.readouterr()
    # 期待される出力と一致するか検証
    assert captured.out == "5 の平方は 25 です\n"


def test_main_with_invalid_input(monkeypatch, capsys):
    """main関数が無効な入力に対してエラーメッセージを出力することをテストする"""
    # builtins.input をモックして、常に "abc" を返すようにする
    monkeypatch.setattr("builtins.input", lambda _: "abc")
    main()
    # 標準出力をキャプチャ
    captured = capsys.readouterr()
    # 期待される出力と一致するか検証
    assert captured.out == "整数を入力してください\n"
