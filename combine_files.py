import os
import sys
from pathlib import Path

def combine_files(output_path: Path, target_paths: list[str]):
    """
    指定されたパスパターンに一致するすべてのPythonファイルを検索し、
    その内容を一つのファイルに結合します。
    """
    
    # 出力ディレクトリの作成
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    all_combined_content = []
    processed_files = set()
    
    print(f"[INFO] 結合対象ファイルの検索を開始します。")

    for target_pattern in target_paths:
        # glob() を使用してパターンに一致するファイルを検索
        # Path() が * や ** のような glob パターンを解釈します
        base_dir = Path(target_pattern).parent
        if not base_dir.exists():
            print(f"[WARNING] ベースディレクトリ '{base_dir}' が見つかりませんでした。スキップします。")
            continue

        for file_path in Path('.').glob(target_pattern):
            if file_path.is_file() and file_path.suffix == '.py' and file_path not in processed_files:
                try:
                    content = file_path.read_text(encoding='utf-8')
                    
                    # ファイル名と区切り線を追加
                    header = f"# ==============================================================================\n"
                    header += f"# File: {file_path}\n"
                    header += f"# ==============================================================================\n\n"
                    
                    all_combined_content.append(header + content + "\n\n")
                    processed_files.add(file_path)
                    print(f"[FOUND] {file_path} を結合対象に追加しました。")
                    
                except Exception as e:
                    print(f"[ERROR] ファイル '{file_path}' の読み込み中にエラーが発生しました: {e}")

    if not processed_files:
        print("[WARNING] 結合対象のPythonファイルが見つかりませんでした。出力ファイルは作成されません。")
        return

    # 結合された内容を単一のファイルとして書き出す
    try:
        output_path.write_text("".join(all_combined_content), encoding='utf-8')
        print(f"\n[SUCCESS] {len(processed_files)}個のファイルを結合し、'{output_path}' に出力しました。")
    except Exception as e:
        print(f"[ERROR] 結合ファイルの書き込み中にエラーが発生しました: {e}")

if __name__ == "__main__":
    # 結合対象ファイルパターンを定義
    # ユーザーの要望に応じて、このリストを編集できます
    TARGET_PATTERNS = [
        "framework/*.py",
        "run_repair.py"
    ]
    
    OUTPUT_FILE = Path("tmp/combined_code.py")
    
    combine_files(OUTPUT_FILE, TARGET_PATTERNS)
