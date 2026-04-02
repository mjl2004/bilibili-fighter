# BiliFighter

面向后续 Agent 开发的 CLI 优先项目骨架（当前版本 v0.2.1）。

## 当前特性

- 模块化分层：`domain / services / infra / cli`
- 已接入冷启动 GLM 生成链路（多帧图像理解 + 文本生成）
- `generate` 当前固定输出：1 条弹幕 + 1 条评论 + 建议弹幕投放时间
- 审核/发布仍为骨架流程，发布客户端默认 mock
- 内置 429 缓解：请求最小间隔、指数退避重试、同视频本地缓存

## 目录结构

```text
agent/
  mvp_development_spec.md
src/bilifighter/
  cli.py
  app.py
  config.py
  domain/
  services/
  infra/
```

## 快速开始

```bash
copy config/runtime_config.example.json config/runtime_config.json
# 编辑 config/runtime_config.json，填入 glm.api_key
python -m bilifighter.cli generate --video-url "https://www.bilibili.com/video/   BV1xx" --config "config/runtime_config.json"
python -m bilifighter.cli review --task-id <task_id> --approve-all
python -m bilifighter.cli publish --task-id <task_id>
python -m bilifighter.cli status --task-id <task_id>
```

## 冷启动说明（v0.2.1）

- 仅支持冷启动：不抓取公开弹幕/评论，不做热启动推断
- 输入视频链接后会调用：
  - B站公开接口获取标题/简介/时长/封面/视频截图图集
  - `glm-4.6v-flash` 分析多帧图像和元信息
  - `glm-4.7-flash` 生成 1 条弹幕 + 1 条评论 + 弹幕建议秒数（强调观众视角）
- API Key 由你在配置文件填写

## 0.2.1 配置新增

- `glm.max_retries`：429 最大重试次数
- `glm.retry_backoff_sec`：基础退避时间
- `glm.min_request_interval_sec`：两次 GLM 请求最小间隔
- `cold_start.max_frame_images`：多帧输入数量上限
- `cold_start.cache_enabled/cache_ttl_sec`：同视频缓存开关与有效期

## 开发原则

- 只做单账号
- 审核通过后自动发布
- 默认频控与去重
- 所有外部能力通过接口注入，不在业务层写死
