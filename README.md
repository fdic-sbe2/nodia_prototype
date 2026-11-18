# NODIA プロトタイプ

Djangoで動作する学生向け学習ツリーのプロトタイプです。5教科ごとに学習ノードを整理し、ノードの内容や機能を利用できます。

## 動かし方

### 1. uvのインストール

[uv公式サイト](https://docs.astral.sh/uv/getting-started/installation/)を参考に、uvをインストールします。

### 2. パッケージのインストールとデータベースのマイグレーション

```bash
uv sync
uv run python manage.py migrate --settings=config.settings
```

### 3. サーバーの起動

```bash
uv run python manage.py runserver --settings=config.settings
```

ブラウザーで `http://127.0.0.1:8000/` を開きます。

初回マイグレーションで5教科と、数学の計算機・図形ツールを含むサンプルノードが作成されます。

## 操作

- 教科画面で学習ツリーを選択し、ノード一覧またはキャンバス上のノードから内容・機能を開きます。
- キャンバス上では従来どおりノードの移動、サイズ変更、関連線の追加ができます。
- ピン留めはログイン機能がないため、利用中ブラウザーの `localStorage` に保存されます。
- 図形ツールは円・正方形・正三角形のプレビューと面積計算を提供します。