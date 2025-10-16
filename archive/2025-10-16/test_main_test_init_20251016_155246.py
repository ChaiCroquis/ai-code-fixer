import pytest
from main import square_number, parse_input, main


@pytest.mark.parametrize(
    "n, expected",
    [
        (2, 4),
        (-3, 9),
        (0, 0),
        (10, 100),
        (-1, 1),
    ],
)
def test_square_number(n, expected):
    """square_numberが整数の平方を正しく返すことをテストする"""
    assert square_number(n) == expected


@pytest.mark.parametrize(
    "input_str, expected",
    [
        ("123", 123),
        ("-45", -45),
        ("0", 0),
        (" 10 ", 10),
        ("abc", None),
        ("3.14", None),
        ("", None),
    ],
)
def test_parse_input(input_str, expected):
    """parse_inputが文字列を正しく整数またはNoneに変換することをテストする"""
    assert parse_input(input_str) == expected


def test_main_valid_input(monkeypatch, capsys):
    """main関数が有効な整数入力を受け取った場合に正しい平方を出力することをテストする"""
    # builtins.input をモックし、"5" を返すようにする
    monkeypatch.setattr("builtins.input", lambda _: "5")

    main()

    # 標準出力をキャプチャして検証
    captured = capsys.readouterr()
    assert captured.out == "5 の平方は 25 です\n"


def test_main_invalid_input(monkeypatch, capsys):
    """main関数が無効な入力を受け取った場合にエラーメッセージを出力することをテストする"""
    # builtins.input をモックし、"abc" を返すようにする
    monkeypatch.setattr("builtins.input", lambda _: "abc")

    main()

    # 標準出力をキャプチャして検証
    captured = capsys.readouterr()
    assert captured.out == "整数を入力してください\n"
