# TTS 服务使用说明书

## 1. 运行前准备

- 已安装 `uv`
- 已安装并启动 `MySQL` 与 `Redis`
- MySQL 中已创建数据库：`tts`

## 2. 配置文件

复制配置模板：

```bash
copy .env.example .env
```

关键配置项：

- `DB_URL`：MySQL 连接串
- `REDIS_URL`：Redis 连接串
- `REDIS_TASK_QUEUE`：任务队列名称
- `AUDIO_DIR`：音频输出目录
- `TTS_ENGINE`：`qwen` 或 `mock`
- `QWEN_MODEL_NAME`：模型名（默认 `Qwen/Qwen3-TTS-1.7B`）
- `QWEN_DEVICE`：设备（如 `cpu`）
- `QWEN_FALLBACK_TO_MOCK`：Qwen 失败时是否回退

## 3. 依赖管理（仅 uv）

```bash
uv python install 3.11
uv sync
```

常用命令：

```bash
uv add <package>
uv add --dev <package>
uv remove <package>
uv lock
uv sync --frozen
```

## 4. 启动服务

### 启动 API

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 启动 Worker

```bash
uv run python -m app.worker
```

## 5. API 快速使用

### 5.1 健康检查

- `GET /health`

### 5.2 创建任务

- `POST /api/tts/text-to-speech`

请求示例：

```json
{
  "text": "你好，这是一个测试。",
  "style_code": "female_soft_01",
  "format": "wav",
  "batch_size": 1
}
```

### 5.3 任务管理

- `GET /api/tts/voice-tasks`
- `GET /api/tts/voice-tasks/{id}`
- `POST /api/tts/voice-tasks/{id}/cancel`
- `POST /api/tts/voice-tasks/{id}/retry`
- `POST /api/tts/voice-tasks/{id}/delete`

### 5.4 文件管理

- `GET /api/tts/voice-files`
- `GET /api/tts/voice-files/{id}`
- `GET /api/tts/voice-files/{id}/download`

## 6. 结果与状态说明

任务状态：

- `PENDING`：待处理
- `RUNNING`：处理中
- `SUCCESS`：处理成功
- `FAILED`：处理失败
- `CANCELED`：已取消

失败任务可通过重试接口重新入队。

## 7. 生产使用建议

- 将 API、Worker、MySQL、Redis 分离部署
- 给 Worker 配置并发与资源限制
- 定时清理历史音频文件与过期任务
- 增加日志聚合与指标监控
