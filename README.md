# Crypto Portfolio Tracker

クリプト資産のポートフォリオを管理するためのアプリケーションです。複数のブロックチェーン（Ethereum, Polygon, Avalanche, BSC）に対応し、トランザクション履歴の同期、表示、管理を行うことができます。

## 機能

- **トランザクション同期**: ブロックチェーンエクスプローラーからトランザクション履歴を取得し、Supabaseデータベースに同期します。
- **ウォレット管理**: ユーザーごとのウォレットアドレスを管理します。
- **履歴表示**: 同期されたトランザクション履歴を一覧表示します。
- **Webインターフェース**: Next.jsを使用したモダンなWeb UIでポートフォリオを確認できます。

## 技術スタック

- **Frontend**: Next.js, Tailwind CSS, TypeScript
- **Backend**: Python, Supabase Client
- **Database**: Supabase (PostgreSQL)

## セットアップ

### 前提条件

- Python 3.x
- Node.js (v18以上推奨)
- Supabaseプロジェクト

### バックエンド (Backend)

このプロジェクトはPythonのパッケージ管理に `uv` を使用しています。

### バックエンド (Backend)

このプロジェクトはPythonのパッケージ管理に `uv` を使用しています。

1. ディレクトリに移動します。
   ```bash
   cd backend
   ```

2. 依存関係をインストールします。
   ```bash
   uv sync
   ```

3. 環境変数を設定します。
   `sample.env` をコピーして `.env` を作成し、必要な値を入力してください。
   ```bash
   cp sample.env .env
   ```
   必要な変数:
   - `SUPABASE_URL`: SupabaseのプロジェクトURL
   - `SUPABASE_KEY`: SupabaseのService Role Key (管理者操作用) または Anon Key
   - `IMPORTER_USER_ID`: 同期対象のSupabase AuthユーザーID

### フロントエンド (Frontend)

1. ディレクトリに移動します。
   ```bash
   cd frontend
   ```

2. 依存関係をインストールします。
   ```bash
   npm install
   ```

3. 環境変数を設定します。
   `sample.env.local` をコピーして `.env.local` を作成し、必要な値を入力してください。
   ```bash
   cp sample.env.local .env.local
   ```
   必要な変数:
   - `NEXT_PUBLIC_SUPABASE_URL`: SupabaseのプロジェクトURL
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`: SupabaseのAnon Key

## 使用方法

### トランザクションの同期

バックエンドのスクリプトを使用して、オンチェーンデータを同期します。

```bash
cd backend

# 対話モードで実行（ウォレットを選択）
uv run sync_transactions.py

# 引数を指定して実行
uv run sync_transactions.py [chain] [address]
# 例: uv run sync_transactions.py polygon 0x123...
```

### 開発サーバーの起動 (Frontend)

```bash
cd frontend
npm run dev
```
ブラウザで `http://localhost:3000` にアクセスしてください。
