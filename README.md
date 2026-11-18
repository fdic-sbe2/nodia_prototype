# nodia_prototype

## 動かし方

[uv](https://docs.astral.sh/uv/getting-started/installation/)をインストールします。

パッケージインストールとデータベースのマイグレーションをします。

```bash
uv sync
uv run python manage.py migrate --settings=config.settings
```

起動
```bash
uv run python manage.py runserver --settings=config.settings
```

ブラウザで http://127.0.0.1:8000/ を開きます。
