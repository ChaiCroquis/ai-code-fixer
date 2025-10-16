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