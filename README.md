# BiliFighter

面向后续 Agent 开发的 CLI 优先项目骨架。

## 当前特性

- 模块化分层：`domain / services / infra / cli`
- 支持生成任务、人工审核、审核后自动发布的基础流程骨架
- 默认使用内存仓储与 mock 生成器，便于本地快速联调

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
python -m bilifighter.cli generate --video-url "https://www.bilibili.com/video/BV1xx"
python -m bilifighter.cli review --task-id <task_id> --approve-all
python -m bilifighter.cli publish --task-id <task_id>
python -m bilifighter.cli status --task-id <task_id>
```

## 开发原则

- 只做单账号
- 审核通过后自动发布
- 默认频控与去重
- 所有外部能力通过接口注入，不在业务层写死
