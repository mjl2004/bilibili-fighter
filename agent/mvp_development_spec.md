# BiliFighter 开发规范（MVP v0.2）

## 1. 项目目标

- 输入：B站视频链接
- 输出：
  - 3-5 条候选弹幕（每条 3-8 条同义/同风格变体 + 建议发送时间）
  - 3-5 条候选评论（每条 3-8 条同义/同风格变体）
- 机制：人工审核通过后，由程序自动发布
- 范围：仅单账号，不做批量账号管理

## 2. 合规与风控边界

- 严禁无人审核自动发布
- 所有发布内容必须经过人工审核状态 `approved`
- 默认启用频率限制、文本去重、失败熔断、人工急停
- 保留审计日志（生成依据、审核决策、发布结果）

## 3. 架构分层

### 3.1 分层原则

- `domain`：纯业务对象与规则，不依赖外部框架
- `services`：编排用例与业务流程，依赖抽象接口
- `infra`：模型 API、数据存储、外部平台集成
- `cli`：命令行入口与参数解析

### 3.2 模块职责

- `collector`：视频元数据、弹幕/评论抓取
- `router`：冷启动/热启动/混合路由判定
- `generator`：主候选和变体生成
- `scorer`：相关性、多样性、风险过滤
- `review`：人工审核与状态流转
- `publisher`：审核通过后自动发布（节流、幂等、重试、熔断）

## 4. 路由策略

- 冷启动：`valid_danmaku < 50 && valid_comments < 20`
- 热启动：`valid_danmaku >= 200 || valid_comments >= 50`
- 混合模式：其余情况，或明确指定

## 5. 核心流程

1. 解析视频链接并抓取元信息
2. 抓取公开弹幕与评论（可用则取）
3. 路由判定（冷/热/混合）
4. 生成主候选（弹幕、评论）
5. 生成每条候选的同义变体
6. 弹幕补充建议时间点
7. 质量评分与风险过滤
8. 人工审核（通过/拒绝/编辑）
9. 审核通过后进入发布队列并自动发布

## 6. 数据结构规范

### 6.1 Candidate（统一）

- `id: str`
- `type: danmaku | comment`
- `text: str`
- `variants: list[str]`
- `suggested_time_sec: int | null`
- `confidence: float`
- `risk_flags: list[str]`

### 6.2 ReviewDecision

- `candidate_id: str`
- `decision: approve | reject | edit`
- `final_text: str | null`
- `publish_time_sec: int | null`

### 6.3 PublishQueueItem

- `id: str`
- `candidate_id: str`
- `status: pending | sent | failed | paused`
- `dedupe_key: str`
- `scheduled_at: datetime`
- `fail_reason: str | null`

## 7. 接口契约（内部服务）

- 生成任务：`create_generation_task(video_url, targets, mode)`
- 审核提交：`submit_review(task_id, actions)`
- 启动发布：`start_publish(task_id, rate_limit)`
- 暂停发布：`pause_publish(task_id, reason)`
- 状态查询：`get_publish_status(task_id)`

## 8. Prompt 规范（首版）

### 8.1 冷启动弹幕生成

- 输入：标题、简介、关键帧描述、时长
- 输出：3-5 条弹幕主候选，每条 3-8 变体，附建议时间点与简短理由
- 限制：口语自然、短句优先、禁止攻击引战广告政治敏感

### 8.2 热启动评论生成

- 输入：标题、简介、已有弹幕样本、已有评论样本
- 输出：3-5 条评论主候选，每条 3-8 变体
- 限制：每条至少一个具体点，避免复读和模板化

### 8.3 变体扩写

- 保持核心语义不变
- 降低词汇重合率
- 长度接近原句
- 输出 JSON 数组

## 9. 编码要求

- 类型标注完整
- 重复逻辑抽取公共模块
- I/O、模型调用、业务规则分离
- 先定义接口再写实现
- 默认实现可用 mock，便于离线开发

## 10. 里程碑

### Sprint 1

- 建立生成链路（采集、路由、生成、评分）
- CLI 命令：`generate`

### Sprint 2

- 审核链路与状态流转
- CLI 命令：`review`

### Sprint 3

- 发布队列与自动发布
- CLI 命令：`publish`

### Sprint 4

- 审计日志、参数配置化、稳定性优化
