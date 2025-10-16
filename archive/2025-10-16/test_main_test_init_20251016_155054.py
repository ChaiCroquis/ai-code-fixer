import pytest
import main


# square_number 関数のテスト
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
    """square_numberが整数の平方を正しく計算することをテストする"""
    assert main.square_number(n) == expected


# parse_input 関数のテスト
@pytest.mark.parametrize(
    "input_str, expected",
    [
        ("123", 123),
        ("-45", -45),
        ("0", 0),
        ("  10  ", 10),
    ],
)
def test_parse_input_valid(input_str, expected):
    """parse_inputが有効な整数文字列を正しく変換することをテストする"""
    assert main.parse_input(input_str) == expected


@pytest.mark.parametrize(
    "input_str",
    [
        "abc",
        "3.14",
        "",
        "1 2 3",
        "one",
    ],
)
def test_parse_input_invalid(input_str):
    """parse_inputが無効な文字列に対してNoneを返すことをテストする"""
    assert main.parse_input(input_str) is None


# main 関数のテスト
def test_main_success(monkeypatch, capsys):
    """main関数が正常な入力に対して正しい平方値を出力することをテストする"""
    # builtins.input をモックして、常に '7' を返すようにする
    monkeypatch.setattr("builtins.input", lambda _: "7")
    main.main()
    captured = capsys.readouterr()
    # 期待される出力を検証
    assert captured.out.strip() == "7 の平方は 49 です"


def test_main_invalid_input(monkeypatch, capsys):
    """main関数が無効な入力に対してエラーメッセージを出力することをテストする"""
    # builtins.input をモックして、常に 'invalid' を返すようにする
    monkeypatch.setattr("builtins.input", lambda _: "invalid")
    main.main()
    captured = capsys.readouterr()
    # 期待される出力を検証
    assert captured.out.strip() == "整数を入力してください"
