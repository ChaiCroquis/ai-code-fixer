import pytest
import datetime
from unittest.mock import patch, MagicMock, call
from pathlib import Path
import os
import io # log_output で print が呼ばれることを確認するために使用

# テスト対象のモジュールをインポート（ファイル名は check_runner.py と仮定）
try:
    from framework.check_runner import (
        log_output, 
        _run_subprocess, 
        run_ruff, 
        run_mypy, 
        run_pytest, 
        run_black,
        LOG_DIR # LOG_DIR もテスト対象
    )
except ImportError:
    # 実行環境に応じてインポートパスを調整
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    from framework.check_runner import (
        log_output, 
        _run_subprocess, 
        run_ruff, 
        run_mypy, 
        run_pytest, 
        run_black,
        LOG_DIR
    )


# 一時ディレクトリをログディレクトリとして使用するフィクスチャ
@pytest.fixture(autouse=True)
def mock_log_dir(tmp_path):
    """LOG_DIR を一時ディレクトリに置き換え、テスト後にクリーンアップする"""
    # モジュールの LOG_DIR を一時ディレクトリに置き換える (パス修正)
    with patch('framework.check_runner.LOG_DIR', tmp_path / "logs"):
        # 置き換え先のディレクトリを作成
        (tmp_path / "logs").mkdir(exist_ok=True)
        yield tmp_path / "logs"

@pytest.fixture(autouse=True)
def mock_subprocess_run():
    """subprocess.run をグローバルにモック化するフィクスチャ"""
    # モックのターゲットパス修正
    with patch('framework.check_runner.subprocess.run') as mock_run:
        # デフォルトのモック動作を設定
        mock_run.return_value = MagicMock(
            returncode=0, 
            stdout="Mock stdout", 
            stderr=""
        )
        yield mock_run

# --- log_output 関数のテスト ---

def test_log_output_creates_file_and_logs(mock_log_dir, capsys):
    """log_outputが正しいファイルを作成し、内容を書き込み、コンソールに出力することをテスト"""
    tool_name = "test_tool"
    output_content = "This is a test log content."
    
    # datetime.datetime.now() をモック化してタイムスタンプを固定 (パス修正)
    fixed_time = datetime.datetime(2023, 10, 26, 10, 30, 0)
    expected_timestamp = "20231026_103000"
    
    with patch('framework.check_runner.datetime') as mock_dt:
        mock_dt.datetime.now.return_value = fixed_time
        mock_dt.datetime.strftime = datetime.datetime.strftime # strftimeはモックしない

        log_output(tool_name, output_content)

    expected_log_file = mock_log_dir / f"{tool_name}_{expected_timestamp}.log"
    
    # 1. ファイルの存在と内容の検証
    assert expected_log_file.exists()
    with expected_log_file.open("r", encoding="utf-8") as f:
        content = f.read()
        assert content == output_content

    # 2. コンソール出力の検証
    captured = capsys.readouterr()
    assert f"[LOG] {tool_name} 出力を {expected_log_file} に保存" in captured.out


# --- _run_subprocess 関数のテスト ---

def test_run_subprocess_success(mock_subprocess_run):
    """コマンドが成功した場合、終了コード0と結合された出力を返すことをテスト"""
    cmd = ["echo", "hello"]
    expected_stdout = "Test output line 1.\n"
    expected_stderr = "Error output line 2.\n"
    
    # subprocess.run のモックを設定
    mock_subprocess_run.return_value = MagicMock(
        returncode=0, 
        stdout=expected_stdout, 
        stderr=expected_stderr
    )

    returncode, output = _run_subprocess(cmd)

    # 1. subprocess.run の呼び出し引数の検証
    mock_subprocess_run.assert_called_once_with(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=os.environ # env=os.environ が渡されているか確認
    )
    
    # 2. 戻り値の検証
    assert returncode == 0
    assert output == expected_stdout + expected_stderr

def test_run_subprocess_failure_with_only_stderr(mock_subprocess_run):
    """エラーが発生し、stderrのみに出力がある場合をテスト"""
    cmd = ["some", "command"]
    expected_error = "Failure reason."
    
    mock_subprocess_run.return_value = MagicMock(
        returncode=1, 
        stdout="", 
        stderr=expected_error
    )

    returncode, output = _run_subprocess(cmd)
    
    assert returncode == 1
    assert output == expected_error # stderr のみが返される


# --- 外部ツール実行関数のテスト ---

@patch('framework.check_runner.log_output') # パス修正
@patch('framework.check_runner._run_subprocess') # パス修正
def test_run_ruff(mock_run_subprocess, mock_log_output):
    """run_ruffが正しいコマンドを実行し、ログを記録し、終了コードに応じて結果を返すことをテスト"""
    file_path = Path("test_file.py")
    mock_run_subprocess.return_value = (0, "Ruff success output") # 成功ケース: returncode 0
    
    success, output = run_ruff(file_path)
    
    # 1. _run_subprocess の呼び出し検証
    mock_run_subprocess.assert_called_once_with(["python", "-m", "ruff", "check", str(file_path)])
    
    # 2. log_output の呼び出し検証
    mock_log_output.assert_called_once_with("ruff", "Ruff success output")
    
    # 3. 戻り値の検証
    assert success is True
    assert output == "Ruff success output"

    # 失敗ケース (Ruffが0以外を返す場合も成功とみなす可能性があるため、returncode == 0 のみチェック)
    mock_run_subprocess.return_value = (1, "Ruff found errors") 
    success, _ = run_ruff(file_path)
    # Ruffのロジック: returncode == 0 のみ True
    assert success is False 


@patch('framework.check_runner.log_output') # パス修正
@patch('framework.check_runner._run_subprocess') # パス修正
def test_run_mypy(mock_run_subprocess, mock_log_output):
    """run_mypyが正しいコマンドを実行し、ログを記録し、終了コードに応じて結果を返すことをテスト"""
    file_path = Path("test_file.py")
    mock_run_subprocess.return_value = (0, "Mypy success output") # 成功ケース: returncode 0
    
    success, output = run_mypy(file_path)
    
    # 1. _run_subprocess の呼び出し検証
    expected_cmd = ["python", "-m", "mypy", str(file_path), "--strict"]
    mock_run_subprocess.assert_called_once_with(expected_cmd)
    
    # 2. log_output の呼び出し検証
    mock_log_output.assert_called_once_with("mypy", "Mypy success output")
    
    # 3. 戻り値の検証
    assert success is True
    assert output == "Mypy success output"
    
    # 失敗ケース
    mock_run_subprocess.return_value = (1, "Mypy type errors")
    success, _ = run_mypy(file_path)
    assert success is False


@patch('framework.check_runner.log_output') # パス修正
@patch('framework.check_runner._run_subprocess') # パス修正
def test_run_pytest(mock_run_subprocess, mock_log_output):
    """run_pytestが正しいコマンドを実行し、ログを記録し、終了コードに応じて結果を返すことをテスト"""
    mock_run_subprocess.return_value = (0, "Pytest success output") # 成功ケース: returncode 0
    
    success, output = run_pytest()
    
    # 1. _run_subprocess の呼び出し検証
    expected_cmd = ["python", "-m", "pytest", "-q", "--tb=short"]
    mock_run_subprocess.assert_called_once_with(expected_cmd)
    
    # 2. log_output の呼び出し検証
    mock_log_output.assert_called_once_with("pytest", "Pytest success output")
    
    # 3. 戻り値の検証
    assert success is True
    assert output == "Pytest success output"
    
    # 失敗ケース
    mock_run_subprocess.return_value = (1, "Pytest failed tests")
    success, _ = run_pytest()
    assert success is False


@patch('framework.check_runner.log_output') # パス修正
@patch('framework.check_runner._run_subprocess') # パス修正
def test_run_black(mock_run_subprocess, mock_log_output):
    """run_blackが正しいコマンドを実行し、ログを記録し、Black特有の戻り値ロジックをテスト"""
    file_path = Path("test_file.py")
    
    # 成功ケース 1: returncode 0 (変更なし)
    mock_run_subprocess.return_value = (0, "Black: 0 files reformatted") 
    success = run_black(file_path)
    
    # 1. _run_subprocess の呼び出し検証
    expected_cmd = ["python", "-m", "black", str(file_path)]
    mock_run_subprocess.assert_called_with(expected_cmd)
    
    # 2. log_output の呼び出し検証
    mock_log_output.assert_called_with("black", "Black: 0 files reformatted")
    
    # 3. 戻り値の検証
    assert success is True
    
    # 成功ケース 2: returncode 1 (変更あり)
    mock_run_subprocess.reset_mock()
    mock_log_output.reset_mock()
    mock_run_subprocess.return_value = (1, "Black: 1 file reformatted")
    
    success = run_black(file_path)
    
    # 呼び出し検証
    mock_run_subprocess.assert_called_once()
    mock_log_output.assert_called_once()
    
    # 戻り値の検証: returncode 1 でも True を返す
    assert success is True
    
    # 失敗ケース: returncode 1 以外 (例えばコマンド実行エラーなど)
    mock_run_subprocess.reset_mock()
    mock_log_output.reset_mock()
    mock_run_subprocess.return_value = (127, "Command not found")
    
    success = run_black(file_path)
    
    # 戻り値の検証: returncode 0, 1 以外は False
    assert success is False
