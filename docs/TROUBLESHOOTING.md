# 常见故障排查手册

## 1. 服务无法启动

### 现象

- API 或 Worker 启动失败

### 排查

1. 检查 Python 版本：`3.11`
2. 检查依赖是否同步：`uv sync`
3. 检查配置文件是否存在：`.env`

## 2. 数据库连接失败

### 现象

- 报错包含 `DB`、`MySQL` 或连接超时

### 排查

1. 检查 `DB_URL` 是否正确
2. 检查 MySQL 服务是否启动
3. 检查数据库 `tts` 是否已创建
4. 检查网络、防火墙与端口权限

## 3. Redis 队列不可用

### 现象

- 任务创建成功但长期停留在 `PENDING`

### 排查

1. 检查 `REDIS_URL` 与 `REDIS_TASK_QUEUE`
2. 检查 Redis 服务是否启动
3. 确认 Worker 进程正在运行

## 4. 任务一直 RUNNING 或频繁 FAILED

### 现象

- 任务长时间无结果
- 任务失败并记录错误信息

### 排查

1. 查看 Worker 日志
2. 检查 `AUDIO_DIR` 写入权限
3. 检查磁盘空间是否充足
4. 检查模型推理资源（CPU/GPU/内存）

## 5. Qwen 模型无法使用

### 现象

- 报错模型加载失败或推理失败

### 排查

1. 检查 `QWEN_MODEL_NAME` 是否正确
2. 检查运行环境是否可访问模型源
3. 检查 `QWEN_DEVICE` 设置是否与硬件匹配
4. 临时设置 `QWEN_FALLBACK_TO_MOCK=true` 保证链路可用

## 6. 下载音频 404

### 现象

- 文件记录存在，但下载接口返回 404

### 排查

1. 检查 `file_url` 对应物理文件是否仍在磁盘
2. 检查是否被清理任务删除
3. 检查存储目录挂载是否变化

## 7. 推荐诊断命令

```bash
uv run python -m compileall app
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
uv run python -m app.worker
```

> 如需快速验证接口链路，可先将 `TTS_ENGINE=mock`。
