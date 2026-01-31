# Todo リスト Web アプリケーション

FlaskとGoogle Sheetsを使用したシンプルなTodoリスト管理アプリケーションです。

## 機能

- ✅ Todoの登録・編集・削除
- ✅ タイトル・内容・期日の設定
- ✅ Google スプレッドシートでのデータ保存
- ✅ 一覧表示
- ✅ レスポンシブデザイン

## セットアップ手順

### 1. 必要なパッケージのインストール

```bash
pip install -r requirements.txt
```

### 2. Google Cloud プロジェクトの設定

1. [Google Cloud Console](https://console.cloud.google.com/) にアクセス
2. 新しいプロジェクトを作成（または既存のプロジェクトを選択）
3. 「APIとサービス」→「ライブラリ」から以下のAPIを有効化：
   - Google Sheets API
   - Google Drive API

### 3. サービスアカウントの作成

1. 「APIとサービス」→「認証情報」に移動
2. 「認証情報を作成」→「サービスアカウント」を選択
3. サービスアカウント名を入力して作成
4. 作成したサービスアカウントの詳細ページに移動
5. 「キー」タブ→「鍵を追加」→「新しい鍵を作成」
6. JSON形式を選択してダウンロード
7. ダウンロードしたファイルを `credentials.json` としてプロジェクトフォルダに配置

### 4. スプレッドシートの準備

1. [Google スプレッドシート](https://sheets.google.com/) で新しいスプレッドシートを作成
2. スプレッドシート名を「**TodoApp**」に設定（または `.env` で別名を指定）
3. サービスアカウントのメールアドレス（`credentials.json` 内の `client_email`）をスプレッドシートの共有設定で「**編集者**」として追加

### 5. 環境変数の設定（オプション）

`.env` ファイルを作成して設定をカスタマイズできます：

```bash
# .env ファイルの例
SECRET_KEY=your-secret-key-here
GOOGLE_CREDENTIALS_FILE=credentials.json
SPREADSHEET_NAME=TodoApp
```

### 6. アプリケーションの起動

```bash
python app.py
```

ブラウザで http://localhost:5000 にアクセスしてください。

## ファイル構成

```
Todo/
├── app.py                 # メインアプリケーション
├── sheets_handler.py      # Google Sheets連携モジュール
├── requirements.txt       # 依存パッケージ
├── credentials.json       # Google API認証情報（要作成）
├── .env                   # 環境変数（オプション）
├── templates/
│   ├── base.html         # ベーステンプレート
│   ├── index.html        # 一覧ページ
│   ├── add.html          # 追加ページ
│   └── edit.html         # 編集ページ
└── static/
    └── style.css         # スタイルシート
```

## スプレッドシートの構造

| ID | タイトル | 内容 | 期日 | 作成日時 | 更新日時 |
|----|----------|------|------|----------|----------|
| 1  | サンプル | 内容 | 2026-01-20 | 2026-01-19 10:00:00 | 2026-01-19 10:00:00 |

## トラブルシューティング

### APIが有効化されていない場合
- Google Cloud Console で Google Sheets API と Google Drive API が有効になっているか確認してください

### 認証エラーが発生する場合
- `credentials.json` のパスが正しいか確認
- サービスアカウントにスプレッドシートへのアクセス権限があるか確認

### スプレッドシートが見つからない場合
- スプレッドシート名が正しいか確認
- サービスアカウントがスプレッドシートの共有設定に追加されているか確認

## 注意事項

- `credentials.json` には機密情報が含まれています。Gitなどのバージョン管理システムにコミットしないでください
- 本番環境では `SECRET_KEY` を安全な値に変更してください

