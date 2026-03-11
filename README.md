# tts-service

> 本项目仅使用 `uv` 进行 Python 版本、依赖和运行管理，不使用 `pip`。

## Setup

```bash
uv python install 3.11
uv sync
```

Copy `.env.example` to `.env` and update values.

## Dependency Management (uv only)

```bash
# 新增依赖
uv add <package>

# 新增开发依赖
uv add --dev <package>

# 删除依赖
uv remove <package>

# 重新生成锁文件
uv lock

# 按锁文件同步环境
uv sync --frozen
```

### Engine

- `TTS_ENGINE=qwen`：使用 `Qwen/Qwen3-TTS-1.7B`
- `TTS_ENGINE=mock`：仅用于本地联调
- `QWEN_FALLBACK_TO_MOCK=true`：Qwen 加载失败时自动降级为 mock
- 当前真实引擎仅保证 `wav` 输出，建议请求 `format=wav`

## Run API

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Run Worker

```bash
uv run python -m app.worker
```

## Environment
- MySQL：确保数据库 `tts` 已创建
- Redis：确保队列服务可用
