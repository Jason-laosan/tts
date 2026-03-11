# TTS 服务设计文档（可开发版）

## 1. 技术栈
- `uv`：依赖与虚拟环境管理
- `FastAPI`：API 服务框架
- `Tortoise ORM`：数据库访问层
- `MySQL`：持久化存储
- `Redis`：任务队列与缓存
- `Qwen3-TTS-1.7B`：文本转语音模型

## 2. 需求范围
- 文本转语音（单条与批量）
- 多语音风格选择
- 并发处理任务
- 任务查询、取消、重试、删除
- 音频结果查询与下载
- 任务导入、导出
- 任务统计、分析、展示、编辑

## 3. 核心执行逻辑
1. 客户端调用 `POST /api/tts/text-to-speech` 提交文本与参数。
2. 服务端参数校验成功后，创建 `voice_task` 记录，初始状态为 `PENDING`。
3. 将任务写入 `Redis` 队列，返回任务 ID。
4. 后台 Worker 并发消费任务，状态更新为 `RUNNING`。
5. Worker 调用 `Qwen3-TTS-1.7B` 生成音频文件（支持批量切分）。
6. 生成成功后写入文件存储并创建 `voice_file` 记录，任务状态改为 `SUCCESS`。
7. 若失败则记录错误信息，任务状态改为 `FAILED`，可通过重试接口再次入队。
8. 客户端可按任务 ID 查询状态，完成后下载音频。

## 4. 任务状态机
- `PENDING`：已创建，等待调度
- `RUNNING`：正在执行
- `SUCCESS`：处理成功
- `FAILED`：处理失败，可重试
- `CANCELED`：用户取消

### 状态流转规则
- `PENDING -> RUNNING`
- `RUNNING -> SUCCESS | FAILED | CANCELED`
- `FAILED -> PENDING`（重试）
- `PENDING -> CANCELED`（尚未执行时取消）

## 5. 数据库设计
数据库名：`tts`

### 5.1 `user`（用户表）
- `id` bigint PK
- `username` varchar(64) unique
- `email` varchar(128) nullable
- `created_at` datetime
- `updated_at` datetime

### 5.2 `voice_style`（语音风格表）
- `id` bigint PK
- `code` varchar(64) unique（如：`female_soft_01`）
- `name` varchar(64)
- `description` varchar(255) nullable
- `is_enabled` tinyint(1)
- `created_at` datetime
- `updated_at` datetime

### 5.3 `voice_task`（语音任务表）
- `id` bigint PK
- `task_no` varchar(64) unique
- `user_id` bigint index
- `style_id` bigint index
- `input_text` text
- `batch_size` int default 1
- `status` varchar(16) index
- `priority` int default 5
- `error_message` varchar(500) nullable
- `retry_count` int default 0
- `started_at` datetime nullable
- `finished_at` datetime nullable
- `created_at` datetime
- `updated_at` datetime

### 5.4 `voice_file`（语音文件表）
- `id` bigint PK
- `task_id` bigint index
- `file_name` varchar(255)
- `file_url` varchar(500)
- `file_size` bigint
- `duration_ms` int
- `format` varchar(16)（如：`wav`、`mp3`）
- `created_at` datetime

## 6. API 设计

### 6.1 任务与文件
- `POST /api/tts/text-to-speech`：创建 TTS 任务
- `GET /api/tts/voice-tasks`：任务列表
- `GET /api/tts/voice-tasks/{id}`：任务详情
- `POST /api/tts/voice-tasks/{id}/cancel`：取消任务
- `POST /api/tts/voice-tasks/{id}/retry`：重试任务
- `POST /api/tts/voice-tasks/{id}/delete`：删除任务
- `GET /api/tts/voice-files`：文件列表
- `GET /api/tts/voice-files/{id}`：文件详情
- `GET /api/tts/voice-files/{id}/download`：文件下载

### 6.2 任务扩展能力
- `POST /api/tts/voice-tasks/{id}/export`：导出任务结果
- `POST /api/tts/voice-tasks/{id}/import`：导入任务结果
- `GET /api/tts/voice-tasks/{id}/statistic`：任务统计
- `GET /api/tts/voice-tasks/{id}/analysis`：任务分析
- `GET /api/tts/voice-tasks/{id}/show`：任务展示
- `POST /api/tts/voice-tasks/{id}/edit`：任务编辑
- `GET /api/tts/voice-styles`：语音风格列表

## 7. 请求与响应示例

### 7.1 创建任务
`POST /api/tts/text-to-speech`

请求体：
```json
{
  "text": "你好，这是一个文本转语音测试。",
  "style_code": "female_soft_01",
  "format": "mp3",
  "batch_size": 1
}
```

响应体：
```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "task_id": 10001,
    "status": "PENDING"
  }
}
```

### 7.2 查询任务详情
`GET /api/tts/voice-tasks/10001`

响应体：
```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "task_id": 10001,
    "status": "SUCCESS",
    "progress": 100,
    "files": [
      {
        "file_id": 9001,
        "file_url": "/api/tts/voice-files/9001/download",
        "format": "mp3"
      }
    ]
  }
}
```

## 8. 错误码建议
- `0`：成功
- `1001`：参数校验失败
- `1002`：语音风格不存在或不可用
- `1003`：任务不存在
- `1004`：任务状态不允许当前操作
- `1005`：模型调用失败
- `1006`：文件生成或存储失败
- `1007`：系统繁忙，请稍后重试