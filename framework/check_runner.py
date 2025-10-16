import subprocess
from pathlib import Path
import datetime
from typing import Tuple, List
import os 
import sys 

# ログ保存ディレクトリ
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

def log_output(tool_name: str, output: str):
    """各ツールの出力を logs/ に保存"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = LOG_DIR / f"{tool_name}_{timestamp}.log"
    with log_file.open("w", encoding="utf-8") as f:
        f.write(output)
    print(f"[LOG] {tool_name} 出力を {log_file} に保存")

def _run_subprocess(cmd: List[str], additional_env: dict = None) -> Tuple[int, str]:
    """コマンドを実行し、終了コードと結合された出力を返す"""
    
    # コマンドの先頭が 'python' の場合、現在のインタープリタの絶対パスに置き換える
    if cmd and cmd[0] == "python":
        cmd[0] = sys.executable
        
    print(f"[DEBUG] 実行中のインタープリタ: {sys.executable}")
    print(f"[DEBUG] 実行コマンド: {' '.join(cmd)}")
    
    # 環境変数を設定
    env = os.environ.copy()
    if additional_env:
        env.update(additional_env)

    proc = subprocess.run(
        cmd, 
        capture_output=True, 
        text=True, 
        encoding="utf-8",
        env=env # 更新された環境変数を使用
    )
    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    return proc.returncode, stdout + stderr

def run_ruff(file_path: Path) -> Tuple[bool, str]:
    """Ruffチェック実行 (python -m ruffを使用)"""
    # NOTE: Ruffはファイル自体を修正しないため、work/ のファイルパスでチェックすればOK
    cmd = ["python", "-m", "ruff", "check", str(file_path)]
    returncode, output = _run_subprocess(cmd)
    
    log_output("ruff", output)
    return returncode == 0, output

def run_mypy(file_path: Path) -> Tuple[bool, str]:
    """Mypy型チェック実行 (python -m mypyを使用)"""
    # NOTE: Mypyは work/ のファイルパスでチェックすればOK
    cmd = ["python", "-m", "mypy", str(file_path), "--strict"]
    returncode, output = _run_subprocess(cmd)
    
    log_output("mypy", output)
    return returncode == 0, output

def run_pytest(test_dir: Path) -> Tuple[bool, str]:
    """pytest 実行 (python -m pytestを使用)"""
    # 修正: PYTHONPATH にプロジェクトルート (カレントディレクトリ) を追加
    # これにより、テストファイルが 'sample_target' のようなモジュールをインポートできるようになる
    current_path = os.getcwd()
    
    env_with_path = {
        "PYTHONPATH": current_path + os.pathsep + os.environ.get("PYTHONPATH", "")
    }

    cmd = ["python", "-m", "pytest", 
           str(test_dir), 
           "--ignore-glob=*testfix*.py", # バックアップファイルを無視
           "-q", 
           "--tb=short"]
    
    # env_with_path を _run_subprocess に渡す
    returncode, output = _run_subprocess(cmd, additional_env=env_with_path)
    
    log_output("pytest", output)
    return returncode == 0, output

def run_black(file_path: Path) -> bool:
    """Black整形 (python -m blackを使用)"""
    cmd = ["python", "-m", "black", str(file_path)]
    returncode, output = _run_subprocess(cmd)
    
    log_output("black", output)
    
    # Black はフォーマット変更なしで 0、変更ありで 1 を返す。
    return returncode in [0, 1]