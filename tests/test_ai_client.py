import pytest
from unittest.mock import MagicMock, patch
from framework.ai_client import GeminiClient
from google.genai.errors import APIError

# --- Mock設定 ---
# 修正: load_dotenv のモックを MockGeminiClientClass の定義に含める
@pytest.fixture
def MockGeminiClientClass():
    """genai.Client クラス自体と dotenv のロードをモック化し、テスト関数に提供する"""
    with patch('framework.ai_client.load_dotenv'), \
         patch('framework.ai_client.genai.Client') as MockClient:
        yield MockClient

@pytest.fixture
def mock_gemini_client_instance(MockGeminiClientClass):
    """モック化された genai.Client クラスのインスタンス (self.client) を提供する"""
    yield MockGeminiClientClass.return_value

# --- テストケース ---

def test_gemini_client_init_success(MockGeminiClientClass, mock_gemini_client_instance):
    """APIキーがあればクライアントが正常に初期化されることをテスト"""
    client = GeminiClient(api_key="TEST_KEY")
    assert client.model == "gemini-2.5-pro"
    
    # 修正: api_key=None で初期化される場合、環境変数からキーを取得するため、
    # genai.Client の呼び出し時の引数はテストによって異なります。ここでは明示的なキーを使用。
    MockGeminiClientClass.assert_called_once_with(api_key="TEST_KEY")

def test_gemini_client_init_no_key_raises_error(MockGeminiClientClass):
    """APIキーがなく、環境変数にもない場合にValueErrorが発生することをテスト"""
    
    # os.getenv の結果を None にすることで、環境変数からもキーが取得できない状況を再現
    with patch('framework.ai_client.os.getenv', return_value=None):
        with pytest.raises(ValueError) as excinfo:
            # api_key=None, os.getenv("GEMINI_API_KEY")=None のため、キー取得失敗
            GeminiClient(api_key=None) 
        
        assert "Gemini APIキーが設定されていません" in str(excinfo.value)

# ----------------------------------------------------
#               repair_code のテスト
# ----------------------------------------------------

def test_repair_code_success(mock_gemini_client_instance):
    """コード修正が成功し、コードブロックから純粋なコードが抽出されることをテスト"""
    expected_code = "print('Hello, Fixed World!')"
    
    mock_gemini_client_instance.models.generate_content.return_value = MagicMock(
        text=f"承知いたしました。\n```python\n{expected_code}\n```\nこれで修正完了です。"
    )

    client = GeminiClient(api_key="TEST_KEY")
    
    repaired_code = client.repair_code(
        code="print('Hello World')", 
        tool_name="ruff", 
        error_log="E999 Error", 
        constraints="ロジック変更なし"
    )
    
    assert repaired_code == expected_code
    
def test_repair_code_no_text_raises_error(mock_gemini_client_instance):
    """Geminiが空の応答を返した場合にRuntimeErrorが発生することをテスト"""
    mock_gemini_client_instance.models.generate_content.return_value = MagicMock(text="")

    client = GeminiClient(api_key="TEST_KEY")
    
    with pytest.raises(RuntimeError) as excinfo:
        client.repair_code("code", "tool", "log", "constraints")
    
    assert "Geminiから修正版コードが返されませんでした" in str(excinfo.value)

def test_repair_code_api_error_raises_runtime_error(mock_gemini_client_instance):
    """APIErrorが発生した場合にRuntimeErrorに変換されることをテスト"""
    # response_json が必要であるため、ダミーのJSON（辞書）を渡して APIError をインスタンス化
    dummy_response_json = {"error": {"message": "Rate Limit Exceeded"}}
    
    # side_effect に APIError のインスタンスを設定
    mock_gemini_client_instance.models.generate_content.side_effect = APIError("Rate Limit Exceeded", dummy_response_json)

    client = GeminiClient(api_key="TEST_KEY")
    
    with pytest.raises(RuntimeError) as excinfo:
        client.repair_code("code", "tool", "log", "constraints")
        
    assert "Gemini API error occurred:" in str(excinfo.value)


# ----------------------------------------------------
#               generate_test_code のテスト
# ----------------------------------------------------

def test_generate_test_code_success(mock_gemini_client_instance):
    """テストコード生成が成功し、純粋なコードが抽出されることをテスト"""
    expected_test_code = "def test_square(): assert square(2) == 4"
    
    mock_gemini_client_instance.models.generate_content.return_value = MagicMock(
        text=f"はい、承知いたしました。\n```python\n{expected_test_code}\n```\nテストコードです。"
    )

    client = GeminiClient(api_key="TEST_KEY")
    
    generated_code = client.generate_test_code(
        code="def square(n): return n * n",
        test_file_name="test_main.py"
    )
    
    assert generated_code == expected_test_code

def test_generate_test_code_no_code_block_returns_raw_text(mock_gemini_client_instance):
    """コードブロックがない場合、_extract_code_block が元のテキストを返すことをテスト"""
    raw_response = "def test_raw(): pass\n# コメント\n"
    mock_gemini_client_instance.models.generate_content.return_value = MagicMock(text=raw_response)

    client = GeminiClient(api_key="TEST_KEY")
    
    generated_code = client.generate_test_code("code", "test.py")
    
    assert generated_code.strip() == raw_response.strip()