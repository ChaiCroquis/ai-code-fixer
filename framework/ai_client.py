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