# Provider 审计

现场 @deepseek-ai 包 dsh、dsh-llm-deepseek-account、dsh-llm-deepseek、dsh-sdk-jsonrpc-server 均为 0.2.0-rc.2。历史会话的 25 个 replayState.response.kind 全为 deepseek-messages，两个 request/header 均符合实验锁。以下行号指现场各包 lib/index.js，现场文件不构成当日二进制逐字节证明。

|层|可复核路径|
|---|---|
|账号注册|dsh-llm-deepseek-account 11、39–45 将 deepseek-account 交给 registerDeepSeekProvider。文件 SHA-256 为 38f547e84c919df35a0f21aee99c188643c3ec95edf14b012fc19e55c4fa72cf|
|请求|dsh-llm-deepseek 1694–1712、2188–2196 使用 /messages 与 text/event-stream，stream 为真，max 对应启用 thinking 和 output_config.effort。文件 SHA-256 为 226e2047b843f954d8478207613f3e44448671c6f98f8edee77008d0fe005484|
|接收|1768–1785 解析 SSE，1834–1841 接收 thinking，1876–1886 映射 thinking_delta 到 reasoning-delta，signature_delta 累加至回放元数据。1948–1950 处理初始文本。宿主保存的增量、非空块及签名共同支持上游输出过思考内容，原线包逐字段核验 UNKNOWN|
|用量与终止|1808–1819 只接收 input_tokens、output_tokens、已读及新建缓存。1976–2001 处理 stop_reason、检查块闭合并求和生成 totalTokens。即使上游另给 reasoning_tokens，此映射也不会透传。不能断言上游没有该字段|
|回传|1486–1518 校验模型和块布局，1540–1550 将历史 reasoning 正文和可用签名编码回 thinking，1665–1677 连同 tool_result 组装历史。2255 有降级警告路径。连续 24 个工具后步骤均有可用前序回放记录，代码路径支持回传。实际发出的每个请求是否都完整回传 UNKNOWN|

[DeepSeek Thinking Mode 文档](https://api-docs.deepseek.com/guides/thinking_mode/) 对 Chat Completions 的工具续轮要求保留 reasoning_content。本次账号路线使用原生 Messages 块。Chat 的 message / delta、completion_tokens_details、finish_reason 和 Responses 的 reasoning output item、reasoning_text.delta/done、output_tokens_details、response.completed 均不适用。记录中使用的是适配后终态。
