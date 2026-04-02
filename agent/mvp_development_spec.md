# BiliFighter 开发规范（MVP v0.2.1）

## 1. 项目目标

- 输入：B站视频链接
- 输出（当前迭代）：
  - 1 条候选弹幕（含建议发送时间）
  - 1 条候选评论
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

- v0.2.0 固定冷启动：仅使用视频元信息 + 视觉分析结果
- 热启动、混合模式暂不启用

## 5. 核心流程

1. 解析视频链接并抓取元信息
2. 抓取公开视频元信息（标题、简介、时长、封面、多帧图像）
3. 视觉模型分析视频内容倾向（冷启动，多帧输入）
4. 文本模型生成 1 条弹幕与 1 条评论
5. 计算并输出弹幕建议时间点
6. 质量评分与风险过滤
7. 人工审核（通过/拒绝/编辑）
8. 审核通过后进入发布队列并自动发布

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

- 输入：标题、简介、多帧图像、时长
- 输出：1 条弹幕主候选，附建议时间点
- 限制：口语自然、短句优先、观众视角、禁止攻击引战广告政治敏感

### 8.2 热启动评论生成

- v0.2.0 暂不启用

### 8.3 变体扩写

- v0.2.0 暂不启用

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
