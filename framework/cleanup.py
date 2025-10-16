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
