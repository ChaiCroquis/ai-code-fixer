# run_repair.py
from framework.ai_client import GeminiClient
from framework.repair_loop import repair_loop
from framework.cleanup import archive_session_data

if __name__ == "__main__":
    # クリーンアップ
    archive_session_data()

    ai = GeminiClient()  # .envから自動読み込み
    repair_loop("sample/sample_target.py", ai)
