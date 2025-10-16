# ==============================================================================
# File: framework\ai_client.py
# ==============================================================================

import os
import re
from typing import Optional
from dotenv import load_dotenv
from pathlib import Path
from google import genai
from google.genai.errors import APIError

# モジュールレベルでのキー取得とロードを削除/コメントアウト (テストで制御するため)
# load_dotenv()
# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


class GeminiClient:
    """Gemini SDKを使用したコード修正・テスト生成クライアント"""

    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.5-flash"):
        
        # 修正: __init__ の中で環境変数のロードと取得を行う
        load_dotenv()
        GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

        key_to_use = api_key or GEMINI_API_KEY
        
        # 修正: キーがない場合は明示的に ValueError を発生させる
        if key_to_use is None:
            raise ValueError("Gemini APIキーが設定されていません。(.env の GEMINI_API_KEY を確認してください)")

        try:
            self.client = genai.Client(api_key=key_to_use)
        except Exception as e:
            # genai.Client の初期化自体が失敗した場合（ネットワークなど）の捕捉
            raise ValueError(f"Gemini Clientの初期化に失敗しました: {e}")

        self.model = model

    def _extract_code_block(self, text: str) -> str:
        """AIの応答からPythonコードブロック（```pythonから```まで）の内容を抽出する"""
        # Pythonコードブロックにマッチする正規表現
        match = re.search(r"```python\s*(.*?)\s*```", text, re.DOTALL)
        if match:
            # マッチした内容（グループ1）を返す
            return match.group(1).strip()
        
        # コードブロックが見つからなかった場合、元のテキストを返す
        return text.strip()

    def repair_code(self, code: str, tool_name: str, error_log: str, constraints: str) -> str:
        """ruff/mypy/pytest の出力を考慮してコード修正を提案"""
        prompt = f"""
あなたはPythonのコード修正AIです。
以下のツール({tool_name})のエラーをすべて修正してください。

制約条件:
{constraints}
!! 修正後の完全なコードの**内容のみ**を返してください。コードブロックの開始（```python）や終了（```）**、**およびその他の説明文は一切含めないでください。!!

# 現在のコード:
{code}

# {tool_name}の出力:
{error_log}
"""
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=genai.types.GenerateContentConfig()
            )
        except APIError as e:
            raise RuntimeError(f"Gemini API error occurred: {e}") from e
        except Exception as e:
            raise RuntimeError(f"An unexpected error occurred during API call: {e}") from e

        if not response.text:
            raise RuntimeError("Geminiから修正版コードが返されませんでした。")
        
        # コードブロックを抽出してから返す
        return self._extract_code_block(response.text)

    def generate_test_code(self, code: str, test_file_name: str) -> str:
        """pytest用テストコード生成"""
        prompt = f"""
あなたはPythonのテスト生成AIです。
以下のコードに対してpytest形式のテストコードを作ってください。

# 制約:
- 既存ロジックは変更しない
- 入力と出力仕様のみでテストを作成
- ファイル名は {test_file_name}
- !! 生成したテストコードの**内容のみ**を返してください。コードブロックの開始（```python）や終了（```）**、**およびその他の説明文は一切含めないでください。!!

# 対象コード
{code}
"""
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=genai.types.GenerateContentConfig()
            )
        except APIError as e:
            raise RuntimeError(f"Gemini API error occurred: {e}") from e
        except Exception as e:
            raise RuntimeError(f"An unexpected error occurred during API call: {e}") from e

        if not response.text:
            raise RuntimeError("Geminiからテストコードが返されませんでした。")
        
        # コードブロックを抽出してから返す
        return self._extract_code_block(response.text)

# ==============================================================================
# File: framework\check_runner.py
# ==============================================================================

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

# ==============================================================================
# File: framework\cleanup.py
# ==============================================================================

import os
import shutil
from pathlib import Path
import datetime
from typing import List, Set

# --- 設定 ---
LOG_DIR = Path("logs")
WORK_DIR = Path("work")
ARCHIVE_DIR = Path("archive") 
LOG_DIR.mkdir(exist_ok=True)
ARCHIVE_DIR.mkdir(exist_ok=True)

# NOTE: logs の自動削除処理 (cleanup_logs) は廃止し、すべて archive_session_data に統合します。

def _get_archive_date_from_file(file_path: Path) -> str:
    """ファイルの最終更新日時から 'YYYY-MM-DD' 形式のアーカイブ日付を取得する"""
    try:
        # ファイルの最終更新日時を取得
        timestamp = datetime.datetime.fromtimestamp(file_path.stat().st_mtime)
        return timestamp.strftime("%Y-%m-%d")
    except Exception as e:
        print(f"  [WARN] {file_path.name} の日付取得に失敗しました ({e})。今日のアーカイブに含めます。")
        return datetime.datetime.now().strftime("%Y-%m-%d")


def archive_session_data():
    """
    work/ の履歴ファイル (*fix*, *init*) と logs/ のファイルを、
    それぞれのファイルの日付に基づいて archive/YYYY-MM-DD/ に統合アーカイブする。
    """
    print(f"\n--- work/ 履歴と logs/ を統合アーカイブ ({ARCHIVE_DIR}) ---")
    
    # 1. アーカイブ対象となる全ファイルを収集
    
    # work/ の履歴ファイル (fix, initを含む)
    work_history_files = [
        f for f in WORK_DIR.iterdir() 
        if f.is_file() and any(tag in f.name for tag in ["fix", "init"])
    ]
    
    # logs/ の全ファイル
    log_files = [f for f in LOG_DIR.iterdir() if f.is_file()]
    
    all_files_to_archive = work_history_files + log_files
    
    if not all_files_to_archive:
        print("work/ および logs/ にアーカイブ対象のファイルはありませんでした。")
        return

    # 2. ファイルを日付ごとにグループ化し、アーカイブフォルダへ移動
    files_by_date = {}
    
    for file_path in all_files_to_archive:
        archive_date = _get_archive_date_from_file(file_path)
        if archive_date not in files_by_date:
            files_by_date[archive_date] = []
        files_by_date[archive_date].append(file_path)
        
    total_moved_count = 0
    
    print(f"アーカイブ対象ファイル数: {len(all_files_to_archive)} 件")

    for archive_date, files_to_move in files_by_date.items():
        dest_dir = ARCHIVE_DIR / archive_date
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        moved_count_in_day = 0
        for file_path in files_to_move:
            try:
                # shutil.move でファイルを移動
                shutil.move(file_path, dest_dir / file_path.name)
                moved_count_in_day += 1
                total_moved_count += 1
            except Exception as e:
                print(f"  [ERROR] {file_path.name} の移動に失敗しました: {e}")
        
        if moved_count_in_day > 0:
            print(f"  ✅ {moved_count_in_day} 件のファイルを {archive_date}/ にアーカイブしました。")

    print(f"\n✅ 合計 {total_moved_count} 件のセッションデータが {ARCHIVE_DIR.name} にアーカイブされました。")


if __name__ == "__main__":
    archive_session_data()
    print("\n--- クリーンアップ完了 ---")
    print(f"work/ と logs/ の作業ファイルはすべて {ARCHIVE_DIR.name} に移動されました。")


# ==============================================================================
# File: framework\repair_loop.py
# ==============================================================================

import time
from pathlib import Path
from typing import Callable, Tuple
import shutil
from framework.ai_client import GeminiClient
from framework.check_runner import run_ruff, run_mypy, run_pytest, run_black

MAX_RETRY = 3
WORK_DIR = Path("work")
WORK_DIR.mkdir(exist_ok=True)

# -------------------------- ヘルパー関数 --------------------------

def backup_file(file_path: Path, phase: str) -> Path:
    """コード・テスト履歴を work/ にコピーして保存（元のファイルはそのまま残す）"""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    dest = WORK_DIR / f"{file_path.stem}_{phase}_{timestamp}{file_path.suffix}"
    
    # shutil.copy2 でコピーして履歴を残す（元のファイルは移動しない）
    if not file_path.exists():
        # ファイルがない場合はスキップ
        return file_path
        
    try:
        shutil.copy2(file_path, dest)
        print(f"[BACKUP] {phase} フェーズコードを {dest} に保存")
        return dest
    except Exception as e:
        print(f"[ERROR] バックアップ失敗: {e}")
        return file_path


def retry_loop(
    check_func: Callable[[], Tuple[bool, str]],
    repair_func: Callable[[str, str, str, str], str],
    file_path: Path, # work/ 内のファイルパス
    tool_name: str,
    constraints: str,
    phase_name: str,
) -> bool:
    """チェックと修正を繰り返すコアロジック"""
    
    for attempt in range(MAX_RETRY):
        is_pass, log = check_func()
        
        if is_pass:
            print(f"[{phase_name} {tool_name}] ✅ パスしました。")
            return True
        
        if attempt < MAX_RETRY - 1:
            print(f"[{phase_name} {tool_name}] ❌ 失敗 ({attempt + 1}/{MAX_RETRY})。AIが修正を試みます...")
            
            # AIによる修正
            # 修正対象は work/ 内のファイル (file_path)
            original_code = file_path.read_text(encoding="utf-8")
            corrected_code = repair_func(
                original_code,
                tool_name,
                log,
                constraints
            )
            
            # 修正をファイルに書き戻し、Blackで整形
            file_path.write_text(corrected_code, encoding="utf-8")
            run_black(file_path)
            backup_file(file_path, f"{tool_name.lower()}fix")
            time.sleep(1) # API呼び出し頻度を調整
        else:
            print(f"[{phase_name} {tool_name}] ❌ 修正試行回数 ({MAX_RETRY}) を超えました。")
            return False
            
    return False

# -------------------------- メインループ --------------------------

def repair_loop(original_main_file_name: str, ai: GeminiClient):
    original_path = Path(original_main_file_name)
    
    if not original_path.exists():
        raise FileNotFoundError(f"メインファイルが見つかりません: {original_main_file_name}")

    # 1. ターゲットファイルを work/ にコピーし、コピーしたファイルを修正対象とする (堅牢性の向上)
    work_file_path = WORK_DIR / original_path.name
    try:
        shutil.copy2(original_path, work_file_path)
        print(f"--- ターゲットファイルを {work_file_path} にコピーしました ---")
    except Exception as e:
        print(f"[FATAL] ファイルコピーに失敗しました: {e}")
        return

    # work_file_path が今回の全ての修正対象となる
    main_file_path = work_file_path
    
    # 成功フラグ
    is_repair_success = False

    # --- テストファイルの生成と初期設定 ---
    print("--- テストファイルの生成 ---")
    
    # workディレクトリ内にテストファイルを作成する
    test_file_name = f"test_{main_file_path.stem}.py"
    test_file_path = WORK_DIR / test_file_name 

    # 1. テストコード生成
    try:
        original_code = main_file_path.read_text(encoding="utf-8")
        generated_test = ai.generate_test_code(original_code, test_file_name)
        test_file_path.write_text(generated_test, encoding="utf-8")
        run_black(test_file_path)
        backup_file(test_file_path, "test_init")
        print(f"[TEST] テストファイルを {test_file_path} に生成しました。")

    except Exception as e:
        print(f"[ERROR] テスト生成中に予期せぬエラーが発生しました: {e}")
        # テストファイル生成に失敗したら、後続処理に進まず終了
        return

    # --- PHASE 1: Ruff ---
    if not retry_loop(
        check_func=lambda: run_ruff(main_file_path),
        repair_func=ai.repair_code,
        file_path=main_file_path,
        tool_name="Ruff",
        constraints="構文とフォーマットのみ修正。ロジックは変更しない。",
        phase_name="1/4",
    ):
        # 失敗したら、後続のチェックは行わず終了
        return

    # --- PHASE 2: Mypy ---
    if not retry_loop(
        check_func=lambda: run_mypy(main_file_path),
        repair_func=ai.repair_code,
        file_path=main_file_path,
        tool_name="Mypy",
        constraints="型エラーのみ修正。仕様は変更しない。",
        phase_name="2/4",
    ):
        return
    
    # --- PHASE 3: Pytest (メインコードの修正) ---
    def run_work_pytest():
        # run_pytest に work ディレクトリを渡し、その中のテストだけを実行させる
        # check_runner.py で PYTHONPATH が設定されているため、インポートが成功するはず
        return run_pytest(WORK_DIR) 

    if retry_loop(
        check_func=run_work_pytest, 
        repair_func=ai.repair_code,
        file_path=main_file_path,
        tool_name="Pytest",
        constraints="テスト失敗箇所を修正。ロジックが正しくなるよう修正。",
        phase_name="3/4",
    ):
        # 全てのチェックが完了し、最終的に成功した場合のみフラグを立てる
        is_repair_success = True

    # --- PHASE 4: Pytest (テストコードの修正 - 現在はコメントアウト) ---
    # run_work_pytestは、メインコードの修正後もテストが失敗した場合に、テストコード自体の修正を試みる
    # ここはロジックが複雑になるため、当面はメインコードの修正に集中する
    
    # --- 実行後クリーンアップと結果反映 ---
    try:
        # work/ の一時ファイルを削除
        if test_file_path.exists():
            test_file_path.unlink()
            print(f"[CLEANUP] 一時テストファイルを削除しました: {test_file_path}")
        
        if is_repair_success:
            # 修正後のファイルを元の場所に戻す (上書き)
            shutil.copy2(main_file_path, original_path)
            print(f"\n✅ 修正が完了しました。元のファイル ({original_path.name}) を上書きしました。")
            
    except Exception as e:
        print(f"[ERROR] 実行後クリーンアップ/反映失敗: {e}")
    finally:
        # work/ の作業ファイルを削除
        if work_file_path.exists():
            work_file_path.unlink()
            print(f"[CLEANUP] 一時作業ファイル ({work_file_path.name}) を削除しました。")

# ==============================================================================
# File: run_repair.py
# ==============================================================================

# run_repair.py
from framework.ai_client import GeminiClient
from framework.repair_loop import repair_loop
from framework.cleanup import archive_session_data

if __name__ == "__main__":
    # クリーンアップ
    archive_session_data()

    ai = GeminiClient()  # .envから自動読み込み
    repair_loop("sample/sample_target.py", ai)


