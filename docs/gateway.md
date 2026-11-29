# LLM 网关:token / 限流 / 用量

← 返回 [README](../README.zh-CN.md)

- 入口:`/api/llm/v1/chat/completions`(OpenAI 兼容,非流式 JSON + 流式 SSE);demo 内部调用一律走 `llm_gateway.client.stream_chat_completions`。
- Token:`sk-anth-` 前缀,DB 只存 SHA-256 hash;支持 RPM 限额、有效期、吊销。
- 限流:每 token × 每分钟计数窗,超限 429(OpenAI 错误格式),不触上游。
- 用量:每次调用落一条记录,admin → Usage records 可查,`/admin/llm_gateway/usagerecord/by-project/` 按项目聚合。
- 上游 provider:env 配 `LLM_<NAME>_API_KEY` 即启用;项目 ↔ provider/model 绑定在 admin 的 Project LLM configs 中配置。上游 key 永不出现在响应里。
