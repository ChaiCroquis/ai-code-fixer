import pytest
from main import square_number, parse_input, main


@pytest.mark.parametrize(
    "n, expected",
    [
        (2, 4),
        (0, 0),
        (-3, 9),
        (100, 10000),
    ],
)
def test_square_number(n, expected):
    """square_numberは整数の平方を正しく計算することをテストする。"""
    assert square_number(n) == expected


@pytest.mark.parametrize(
    "input_str, expected",
    [
        ("5", 5),
        ("0", 0),
        ("-10", -10),
        (" 123 ", 123),
        ("", None),
        ("abc", None),
        ("3.14", None),
        ("invalid", None),
    ],
)
def test_parse_input(input_str, expected):
    """parse_inputは文字列を正しく整数またはNoneに変換することをテストする。"""
    assert parse_input(input_str) == expected


@pytest.mark.parametrize(
    "user_input, expected_output",
    [
        ("5", "5 の平方は 25 です\n"),
        ("-3", "-3 の平方は 9 です\n"),
        ("0", "0 の平方は 0 です\n"),
        ("abc", "整数を入力してください\n"),
        ("", "整数を入力してください\n"),
        ("3.14", "整数を入力してください\n"),
    ],
)
def test_main_scenarios(monkeypatch, capsys, user_input, expected_output):
    """main関数がユーザーの様々な入力に対して正しく応答することをテストする。"""
    # builtins.input をモック化して、テストケースの入力を返すようにする
    monkeypatch.setattr("builtins.input", lambda _: user_input)

    main()

    # 標準出力をキャプチャ
    captured = capsys.readouterr()
    assert captured.out == expected_output
