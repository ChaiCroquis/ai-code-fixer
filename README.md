# 🛠️ AI-CodeFixer: 自動修正・テスト生成パイプライン

`AI-CodeFixer`は、Google Gemini APIとモダンなPython品質チェックツール（Ruff, Mypy, Pytest）を統合し、コードの静的エラーとロジックエラーを自動で修正する開発フレームワークです。

## ✨ 特徴

  * **多段階自動修正**: Ruff、Mypy、Pytestの順にチェックを行い、失敗するたびにGemini AIが修正を提案し、合格するまで最大3回試行します。
  * **堅牢な品質スタック**: コードスタイル（Ruff）、型安全性（Mypy）、ロジック（Pytest）の観点からコード品質を自動で保証します。
  * **テスト自動生成**: 対象のPythonファイルから、即座に実行可能なpytest形式のテストコードをAIが生成します。
  * **クリーンな履歴管理**: 実行ログ（`logs/`）と修正履歴（`work/`）は、日付ごとに自動で`archive/`ディレクトリに整理されます。
  * **LLM切り替え容易性**: AIクライアント層が独立しており、容易に他のLLM（例: GPT-4o, Claude 3.5）に差し替えることが可能です。

## 🚀 セットアップ

### 1\. 環境構築

Python 3.10以降が必要です。

```bash
# 仮想環境の作成とアクティベート
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate

# 依存パッケージのインストール
pip install -r requirements.txt
# （想定される requirements.txt の内容: google-genai, python-dotenv, ruff, mypy, pytest, black）
```

### 2\. APIキーの設定

プロジェクトのルートディレクトリに\*\*.env\*\*ファイルを作成し、Gemini APIキーを設定します。

```dotenv
# .env
GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

### 3\. ターゲットファイルの配置

修正対象のファイルを、`run_repair.py`に指定されたパスに配置します。（デフォルトでは`sample/sample_target.py`を想定）

```
.
├── sample/
│   └── sample_target.py  # 修正対象のコード
├── framework/
└── run_repair.py
```

## 💻 使い方

フレームワークの実行は、メインのエントリーポイントである`run_repair.py`を実行するだけです。

```bash
python run_repair.py
```

### 実行の流れ

1.  **アーカイブ**: 前回の`logs/`と`work/`の履歴が`archive/`へ移動され、環境がクリーンになります。
2.  **初期化**: ターゲットコードが`work/`にコピーされ、AIがテストコードを生成します。
3.  **フェーズ 1 (Ruff)**: スタイルや構文の修正が試みられます。
4.  **フェーズ 2 (Mypy)**: 型アノテーションや型エラーの修正が試みられます。
5.  **フェーズ 3 (Pytest)**: テスト失敗に基づき、ロジックエラーの修正が試みられます。
6.  **完了**: 全てのチェックに合格した場合、`work/`の**最終修正版コード**が元のファイル（例: `sample/sample_target.py`）に上書き保存されます。

## 📂 プロジェクト構造

主要なコンポーネントとその役割は以下の通りです。

```
.
├── framework/
│   ├── ai_client.py       # Gemini APIとの通信、プロンプト生成、コード抽出
│   ├── check_runner.py    # Ruff/Mypy/Pytest/Blackの実行（subprocess制御）
│   ├── cleanup.py         # 履歴のアーカイブとディレクトリの管理
│   └── repair_loop.py     # 修正・チェックの反復ロジック（メイン処理）
├── logs/                  # 実行時のログファイル (自動生成/アーカイブ対象)
├── work/                  # 一時ファイル、修正途中のコード (自動生成/アーカイブ対象)
├── archive/               # 過去の実行履歴 (logs, work) が日付ごとに保存される
└── run_repair.py          # エントリーポイント
```

## ⚙️ 設定のカスタマイズ

### `framework/repair_loop.py`

  * `MAX_RETRY = 3`: AIによる修正試行の最大回数を変更できます。

### `framework/ai_client.py`

  * `model: str = "gemini-2.5-flash"`: 使用するGeminiモデルを変更できます。
  * `repair_code` / `generate_test_code`: AIへのプロンプト（制約条件など）をカスタマイズすることで、修正の品質や形式を調整できます。