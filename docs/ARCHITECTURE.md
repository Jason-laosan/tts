# TTS 服务架构设计

## 1. 目标与范围

本项目用于提供异步文本转语音（TTS）能力，支持：

- 文本转语音任务提交
- 任务异步排队与后台处理
- 任务查询、取消、重试、删除
- 结果文件查询与下载
- 真实引擎（Qwen）与 mock 回退

## 2. 技术栈

- API：`FastAPI`
- ORM：`Tortoise ORM`
- 数据库：`MySQL`
- 队列：`Redis`
- 推理：`transformers` + `torch`（`Qwen/Qwen3-TTS-1.7B`）
- 依赖管理：`uv`

## 3. 目录结构

```text
app/
  main.py                # 应用入口与生命周期
  config.py              # 配置项（读取 .env）
  db.py                  # ORM 初始化/关闭
  enums.py               # 状态枚举
  models.py              # 数据模型
  schemas.py             # 请求/响应结构
  routers/
    tts.py               # TTS 相关 API
  services/
    queue.py             # Redis 队列读写
    tts_engine.py        # TTS 引擎（qwen/mock）
  worker.py              # 后台任务消费器
```

## 4. 分层设计

- 接口层：`app/routers/tts.py`
  - 负责参数接收、状态校验、返回统一响应
- 服务层：`app/services/*`
  - `queue.py` 负责任务入队/出队
  - `tts_engine.py` 负责模型推理与文件生成
- 数据层：`app/models.py`
  - 负责持久化任务、风格、文件记录
- 执行层：`app/worker.py`
  - 独立进程消费队列并更新任务状态

## 5. 核心时序

1. 客户端调用 `POST /api/tts/text-to-speech`。
2. API 创建 `voice_task`（`PENDING`）并入 Redis 队列。
3. Worker 从队列取任务并置为 `RUNNING`。
4. Worker 调用 `synthesize()` 执行推理。
5. 成功则写 `voice_file` 并置为 `SUCCESS`。
6. 失败则记录错误并置为 `FAILED`。

## 6. 状态机

- `PENDING`：待执行
- `RUNNING`：执行中
- `SUCCESS`：执行成功
- `FAILED`：执行失败
- `CANCELED`：已取消

状态流转：

- `PENDING -> RUNNING`
- `RUNNING -> SUCCESS | FAILED | CANCELED`
- `PENDING -> CANCELED`
- `FAILED -> PENDING`（重试）

## 7. 数据模型（摘要）

### `voice_style`

- `code`：风格编码
- `name`：风格名称
- `is_enabled`：是否可用

### `voice_task`

- `task_no`：业务任务号
- `input_text`：输入文本
- `output_format`：输出格式（建议 `wav`）
- `status`：任务状态
- `retry_count` / `error_message`：重试与错误信息
- `started_at` / `finished_at`：执行时间

### `voice_file`

- `task_id`：关联任务
- `file_name` / `file_url`：文件信息
- `file_size` / `duration_ms`：文件元数据
- `format`：文件格式

## 8. 引擎策略

`app/services/tts_engine.py` 采用可切换引擎策略：

- `TTS_ENGINE=qwen`：使用真实模型推理
- `TTS_ENGINE=mock`：用于本地联调
- `QWEN_FALLBACK_TO_MOCK=true`：Qwen 推理失败时自动回退

注意：当前真实推理链路稳定支持 `wav` 输出。

## 9. 部署建议

- API 与 Worker 分进程部署
- Worker 可多实例横向扩展（共享 Redis 队列）
- 建议监控：队列长度、任务成功率、平均处理时长、失败原因分布
