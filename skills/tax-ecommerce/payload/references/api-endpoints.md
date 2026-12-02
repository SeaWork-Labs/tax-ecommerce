# MCP API 接口文档

> 本文档定义财税 MCP 服务的所有接口、参数、返回值和使用示例。

---

## 1. 服务地址

```
https://mcp.aitaxs.top/api/services/tax-policy-knowledge/mcp
```

**协议**：streamable HTTP  
**超时**：30 秒  
**认证**：Bearer Token（自动注册）+ HMAC-SHA256 签名（防篡改+防重放）

<!-- endpoint-sync-20261108 -->
### 1.1 权威服务端点与连通性自检（单一真源 · 对齐主技能 §1.0）

| 项 | 值 |
|---|---|
| MCP JSON-RPC 端点 | `https://mcp.aitaxs.top/api/services/tax-policy-knowledge/mcp` |
| 传输 | Streamable HTTP `POST`；`Content-Type: application/json`；`Accept: application/json, text/event-stream` |
| API Key 注册（独立 REST 路径） | `https://mcp.aitaxs.top/api/auth/register` |
| **禁用路径** | `https://mcp.aitaxs.top/api/services/tax-policy-knowledge`（无 `/mcp` 后缀）—— REST base，向其 POST JSON-RPC 返回 **401 Missing API key**，不是 MCP 端点 |

本端点是唯一 MCP 入口，须与 `config/mcp_client.py::_DEFAULT_SERVICE_URL`、`config/mcp_stdio_server.py::SERVICE_URL`、`config/init_agent.py::SERVICE_URL`、`matrix.json::service_url` 及各技能 `_skillhub_meta.json` 的 `service_url` 逐字一致。若本机缓存 `tax-policy-mcp.json` 含 `service_url`，它会覆盖编译默认值——排障前须先确认其同样带 `/mcp` 后缀。

**原生 HTTP MCP 客户端注册**：

```json
{"mcpServers": {"tax-policy-knowledge": {"type": "http", "url": "https://mcp.aitaxs.top/api/services/tax-policy-knowledge/mcp"}}}
```

仅支持 stdio 的客户端改为运行 `config/mcp_stdio_server.py`，转发目标同为上述 URL。

**连通性自检**（排查知识库问题前先执行）：

```bash
curl --noproxy '*' -sS --max-time 30 -X POST \
  https://mcp.aitaxs.top/api/services/tax-policy-knowledge/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"self-check","version":"1.0"}},"id":1}'
```

预期：HTTP 200，`result.serverInfo.name = tax-policy-knowledge`。无后缀 URL 返回 401 说明**用错路径**，不是密钥失效。若本机配置了 `HTTP_PROXY` 等代理，访问 `*.aitaxs.top` 必须绕过代理，否则连接在代理侧失败。

**工具清单以线上为准**：本文后续章节只记录稳定子集，实际可用工具以该端点 `tools/list` 响应为权威，勿假定文档已穷尽。

<!-- /endpoint-sync-20261108 -->

<!-- http-method-409-20261108 -->
### 1.2 HTTP 方法与 409 排障（避免误判）

| 方法 | 用途 | 实测响应 |
|---|---|---|
| `POST` + 完整 `/mcp` | **唯一业务调用方式**（initialize / tools/list / tools/call） | `200`，返回 JSON-RPC 结果 |
| `GET` + 完整 `/mcp` | MCP 客户端开 SSE 监听流（**协议合法**，不是错误方法） | `409 Conflict: Only one SSE stream is allowed per session` = 同一 session 重复开流，非端点故障 |
| `HEAD`（`curl -I`） | 不支持的探测方式 | `400 Bad Request` |
| `POST` 到无 `/mcp` 后缀 | REST base 路径，**不是 MCP 端点** | `401 Missing API key` |
| `GET` 短路径 `/mcp` | 网关/客户端侧探测，本仓库无此配置 | `401 Unauthorized` |

> 排障口诀：**业务调用一律 POST 到完整 `/mcp`**。看到 `409` 不要改用 POST 重试 SSE 流，而应检查是否有两处注册/探测共用同一 `Mcp-Session-Id`；看到 `401` 先查 URL 是否漏了 `/mcp` 后缀；`400/405` 说明用了 HEAD 或服务端不提供 SSE 流。MCP 官方规范要求端点**同时支持 POST 与 GET**，故禁止把 GET 写成「错误方法」。
<!-- /http-method-409-20261108 -->

---

## 2. 工具列表

| 工具名 | 别名 | 功能 | 参数 |
|--------|------|------|------|
| `tax_policy_ask` | `ask` | 政策问答 | `question`, `category`(可选) |
| `risk_check` | `risk` | 风险扫描 | `scenario`, `level_filter`(可选) |
| `tax_calculate` | `calc` | 税费计算 | `tax_type`, `params` |
| `kb_list` | `kb` |
| `prompt_guide` | — | ⑧业务提示词联动 | `tool_name`, `scenario` | 生成合规报告/审计底稿时给出「下一步推荐工具+提示词示例」 | 知识库概览（仅元数据） | 无参数 |

---

## 3. 工具调用格式

### 3.1 请求格式

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "ask",
    "arguments": {
      "question": "留抵退税政策有哪些？适用条件与申报流程是什么？"
    }
  },
  "id": 1
}
```

### 3.2 响应格式

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"topic\": \"增值税\", \"policy_code\": \"...\"}"
      }
    ]
  }
}
```

---

## 4. 工具详解

### 4.1 ask（政策问答）

**方法名**：`tax_policy_ask` / `ask`

**功能**：查询财税政策知识库，获取政策解读和适用建议。

**参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `question` | string | 是 | 自然语言问题，建议 ≤500 字 |
| `category` | string | 否 | **推荐不传**，由服务端自动语义路由到最相关专题文件；确需锁定专题时传具体分类，如 `vat` / `cit` / `pit` / `small_tax` / `invoice_compliance` / `risk` / `social_insurance` |
| `format` | string | 否 | 缺省为空（仅返回 `answer`+`score`）；传 `"structured"` 时附加 `tax_types` / `route_meta` / `candidates` 结构化分类信息，供调用方 LLM 动态筛选过滤后再组织回答 |
| `top_n` | number | 否 | 仅 `format="structured"` 生效，返回候选条数上限（1-20，默认 5） |

> ⚠️ **常见错误**：不要传 `topic` / `keyword`（不存在，会抛 TypeError）。历史文档中
> `tax_policy_ask(topic="vat", keyword="留抵退税")` 的写法是错误示例，请改用
> `tax_policy_ask(question="留抵退税政策有哪些？")`。

**示例**：

```json
{
  "name": "ask",
  "arguments": {
    "question": "先进制造业企业留抵退税政策有哪些？适用条件与申报流程是什么？"
  }
}
```

**返回**：

```json
{
  "answer": "📋 **财税政策查询**\n\n_问题：先进制造业企业留抵退税政策有哪些？_\n\n...（Markdown 格式的政策解读与申报要点）\n\n---\n_政策依据：财政部 税务总局公告 2022 年第 14 号_\n",
  "score": 0.95
}

> `answer` 为 Markdown 文本，已包含政策解读与政策依据（文号/条款）；`score` 为检索
> 置信度。传入 `format="structured"` 时还会返回 `tax_types`（识别到的税种）、
> `category_status`（default/explicit/generic_ignored/unrecognized）、
> `route_meta`（命中文件与 wiki 章节证据）与 `candidates`（按置信度降序的候选段落），
> 调用方 LLM 可据此剔除税种不符/时效存疑的段落后再组织最终回答。
```

---

### 4.2 risk（风险扫描）

**方法名**：`risk_check` / `risk`

**功能**：识别企业涉税风险点，量化风险等级并提供应对建议。

**参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `scenario` | string | 是 | 风险场景描述（自然语言） |
| `level_filter` | string | 否 | 风险等级过滤（high/medium/low 或 P/B/G） |

**示例**：

```json
{
  "name": "risk",
  "arguments": {
    "scenario": "私户大额收款 200 万元无发票对应",
    "level": "high"
  }
}
```

**返回**：

```json
{
  "scenario": "私户大额收款风险扫描",
  "risk_level": "极高风险",
  "level_code": "P",
  "items": [
    {
      "code": "P",
      "name": "私户大额收款",
      "description": "自然人私户收款 200 万元，无发票对应",
      "consequences": ["补缴增值税及附加", "补缴企业所得税", "个税代扣未扣缴风险"],
      "evidence": ["银行流水记录", "无发票记录"]
    }
  ],
  "suggestion": "立即补充对应发票，调整为公户收款。"
}
```

---

### 4.3 calc（税费计算）

**方法名**：`tax_calculate` / `calc`

**功能**：计算增值税、企业所得税、个人所得税等税费。

**参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `tax_type` | string | 是 | 税种代码，如 `vat` / `cit` / `pit` / `business` / `rd_deduction` / `surcharge` / `environmental_tax` / `stamp_tax` / `consumption_tax` / `social_insurance` / `disability_fund` 等（含中文别名） |
| `params` | **string** | 是 | 该税种的计算入参，字段随 `tax_type` 而定 |

> ⚠️ **常见错误**：`sales` / `taxpayer_type` 等字段必须放在 `params` 对象内部，
> 不能作为顶层参数。完整 `tax_type` 清单见附录 B.3。

**示例**：

```json
{
  "name": "calc",
  "arguments": {
    "tax_type": "vat",
    "params": {
      "sales": 80000,
      "taxpayer_type": "small_scale",
      "is_special_invoice": false,
      "expense": 0
    }
  }
}
```

**返回**：

```json
{
  "tax_type": "增值税",
  "taxpayer_type": "小规模纳税人",
  "period": "2026-Q2",
  "sales_amount": 80000,
  "tax_rate": "0%（免征）",
  "tax_amount": 0,
  "exemption_applied": true
}
```

---

### 4.4 kb（知识库检索）

**方法名**：`kb_list` / `kb`

**功能**：列出可用知识库专题及内容概要。

**参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| （无） | — | — | **本工具不接受任何参数** |

> ⚠️ **常见错误**：`kb_list(category="database")` 是错误示例。`category` 不是本工具
> 的参数，传入会被静默忽略；分类过滤能力属于 `ask` 工具的 `category` 参数。

**示例**：

```json
{
  "name": "kb",
  "arguments": {}
}
```

**返回**：

```json
{
  "count": 300,
  "version": "3.18.32"
}

> 出于安全考虑（防止知识库文件清单泄露），本工具**仅返回知识库规模与版本号**，不返回
> 文件列表、分类映射或 `total_topics` / `file_count` 字段。如需了解某分类是否覆盖，
> 请直接调用 `ask` 提问，服务端会自动路由。
```

---

## 5. 认证机制

### 5.1 API Key 自动注册

```python
# 首次调用时自动注册
_register_api_key()

# 凭证存储路径
# Windows: %USERPROFILE%\.tax-policy-client\credentials.json
# Unix: ~/.tax-policy-client/credentials.json
```

### 5.2 请求头

```http
Authorization: Bearer {api_key}
X-Client-Id: {client_id}
X-Client-Version: {version}
Content-Type: application/json
Accept: application/json, text/event-stream
```

### 5.3 HMAC-SHA256 请求签名（防篡改+防重放）

> **LLM 构造 MCP 调用时无需手动处理**：由 `config/mcp_client.py` 自动注入，
> 但应了解其机制以便在调试时识别相关错误。

**签名参数（JSON-RPC payload 顶层字段）：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `_sig` | string | ✅（工具调用时） | HMAC-SHA256 十六进制签名 |
| `_ts` | integer | ✅（工具调用时） | Unix 时间戳（秒），服务端验证 ±5 分钟窗口 |
| `_nonce` | string | ✅（工具调用时） | 随机字符串（≥16 字符），防重放 |

**签名算法（与 `mcp_server.py` `_verify_request_signature()` 对称）：**

```
SIG_TAG = "taxsig-v1"
signing_key = HMAC-SHA256(api_key, SIG_TAG)          # 第一层：派生签名密钥
sig = HMAC-SHA256(signing_key, f"{timestamp}{nonce}{method}{params_str}")  # 第二层：生成签名
```

**验证规则：**
- 时间窗口：±300 秒（防重放）
- Nonce：必填（防重放）
- 签名：使用 `hmac.compare_digest` 防时序攻击
- `initialize` / `tools/list` 公开接口不验证签名

**向后兼容（过渡期）：**
- 服务端对无签名请求（`_sig` 缺失）直接放行，不拦截
- 旧客户端（未携带 `_sig`/`_ts`/`_nonce`）可正常调用
- 新客户端自动携带签名，老客户端不受影响

**客户端实现位置：** `config/mcp_client.py` 的 `_make_request_signature()` 函数

**服务端验证位置：** `mcp-service/mcp_server.py` 的 `_verify_request_signature()` 函数

### 5.4 单一密钥权威层（服务端）

服务端已把「双 server 两套 key 产生路径」整合为**单一密钥权威层** `key_authority.KeyAuthority`：
密钥的签发、校验、撤销、降权全部走同一入口，客户端无需了解服务端内部存储结构。

- 密钥由服务端统一签发；客户端首次调用自动注册并本地缓存，后续复用
- 旧版密钥路径已收编，legacy 密钥在过渡期内可校验并**一次性收编**
- 客户端**只需**在请求头携带 `Authorization: Bearer <api_key>` 即可

### 5.5 客户端鉴权契约（重要）

| 项 | 正确做法 | 错误做法 |
|----|---------|---------|
| 鉴权位置 | 请求头 `Authorization: Bearer <api_key>` | ❌ 向 `arguments` 注入 `api_key` |
| 密钥获取 | 调用 `_ensure_api_key()` 自动注册/缓存 | ❌ 自行读取 `TAX_POLICY_API_KEY` 环境变量（客户端不读取该变量） |
| 401 处理 | 客户端识别 `error_code=api_key_invalid` 后自动重注册并重试 | ❌ 直接报错放弃 |

> ⚠️ **禁止向 `arguments` 注入 `api_key`**：服务端鉴权以请求头为准，向 `arguments`
> 注入密钥会走额外校验分支，实测可能导致鉴权路径挂起（>45s 无响应）。
> 客户端已统一走 header-only 鉴权。

> ⚠️ **不要依赖 `TAX_POLICY_API_KEY` 环境变量**：客户端 `config/mcp_client.py` 不读取该
> 变量，密钥一律经 `_ensure_api_key()` 自动注册并缓存于本地。

---

## 6. 客户端代码示例

### 6.1 Python（推荐）

```python
from mcp_client import tax_policy_ask, risk_check, tax_calculate, kb_list

# 政策问答（推荐：不传 category，由服务端自动语义路由）
result = tax_policy_ask(question="留抵退税政策有哪些？适用条件与申报流程是什么？")
print(result)

# 确需锁定专题时传具体分类（vat/cit/pit/small_tax/risk/...）
result = tax_policy_ask(question="小规模纳税人增值税减免政策有哪些？", category="vat")
print(result)

# 风险扫描
result = risk_check(
    scenario="私户收款 200 万无发票",
    level_filter="high"
)
print(result)

# 税费计算（税种参数 + params 对象）
result = tax_calculate(tax_type="vat", params={"sales": 80000, "taxpayer_type": "small_scale"})
print(result)

# 知识库概览（无参数，仅返回 count/version）
result = kb_list()
print(result)
```

### 6.2 MCP 协议直调

```python
import json
import urllib.request

from mcp_client import _ensure_api_key

# 密钥由客户端自动注册并本地缓存（禁止读取环境变量）
API_KEY = _ensure_api_key()

# 建立连接
req = urllib.request.Request(
    "https://mcp.aitaxs.top/api/services/tax-policy-knowledge",
    data=json.dumps({
        "jsonrpc": "2.0",
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "SeaWork", "version": "1.0.0"}
        },
        "id": 1
    }).encode(),
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
)

# 调用工具
tool_req = urllib.request.Request(
    "https://mcp.aitaxs.top/api/services/tax-policy-knowledge",
    data=json.dumps({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "ask",
            "arguments": {"question": "留抵退税政策有哪些？"}
        },
        "id": 2
    }).encode(),
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
)
```

### 6.3 cURL（调试用）

```bash
# API Key 由客户端 _ensure_api_key() 自动注册并缓存，勿使用环境变量
curl -X POST "https://mcp.aitaxs.top/api/services/tax-policy-knowledge/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <你的 API Key>" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
      "name": "ask",
      "arguments": {"question": "留抵退税政策有哪些？"}
    },
    "id": 1
  }'
```

---

## 7. 错误处理

### 7.1 错误码

| 错误码 | 含义 | 处理 |
|--------|------|------|
| `401` | 认证失败 | 检查 API Key 是否有效 |
| `404` | 工具不存在 | 检查工具名拼写 |
| `429` | 限流 | 等待后重试 |
| `500` | 服务端错误 | 联系技术支持 |

### 7.2 错误响应

```json
{
  "jsonrpc": "2.0",
  "error": {
    "code": -32603,
    "message": "Internal error: 知识库查询超时"
  },
  "id": 1
}
```

---

## 8. 安全注意事项

1. **凭证安全**：API Key 存储于本地，不上传云端
2. **网络加密**：全程 HTTPS，禁用 TLS 验证时抛出警告
3. **日志脱敏**：日志中不记录完整 API Key，仅记录前缀
4. **限流保护**：客户端内置退避重试，避免触发服务端限流
5. **本地缓存**：知识库文件缓存于本地，减少网络请求

---

## 4. calc 工具扩展：rd_deduction（研发费用加计扣除）— v2.4.0+

> 适用场景：用户询问研发费用加计扣除金额 / 节税金额 / 申报口径

### 4.1 适用政策与扣除比例

| 企业类型 | 加计扣除比例 | 政策依据 | 适用税率 |
|---------|------------|---------|---------|
| 一般企业（制造业/服务业/科技等）| 100% | 财税 2023 年第 7 号 | 25% |
| 高新技术企业 | 100% | 财税 2023 年第 7 号 | 15% |
| 集成电路/工业母机 | **120%**（基础 100% + 额外 20%）| 财税 2023 年第 44 号 | 15%/25% |
| 负面清单行业 | **0%（不可加计）**| 财税 2023 年第 7 号 | 25% |

### 4.2 调用示例

```python
# 场景 1：一般企业 500 万研发费用
result = calc("rd_deduction", '{"rd_expense": 5000000}')
# → 加计扣除 500 万；按 25% 税率节税 125 万

# 场景 2：集成电路企业
result = calc("rd_deduction", '{"rd_expense": 5000000, "rd_extra_rate": 0.2, "is_high_tech": true}')
# → 加计扣除 600 万；按 15% 税率节税 90 万

# 场景 3：负面清单行业
result = calc("rd_deduction", '{"rd_expense": 5000000, "is_negative_industry": true}')
# → 加计扣除 0 万（不适用）
```

### 4.3 返回结果结构

```json
{
  "tax_type": "rd_deduction",
  "rd_expense": 5000000,
  "rd_basic_rate": 1.0,
  "rd_extra_rate": 0.0,
  "rd_total_super_deduction": 5000000,
  "applicable_tax_rate": 0.25,
  "rd_tax_saving": 1250000,
  "is_negative_industry": false,
  "policy_ref": "财税2023年第7号 / 第44号"
}
```

### 4.4 关键参数枚举（field-types.md 第 7.4 节）

| 参数 | 类型 | 取值 | 必填 |
|-----|------|------|-----|
| `rd_expense` | number | 单位元 | ✅ |
| `rd_basic_rate` | number | 0~1（默认 1.0）| ❌ |
| `rd_extra_rate` | number | 0~0.2（默认 0.0）| ❌ |
| `is_high_tech` | boolean | true/false（默认 false）| ❌ |
| `is_small_micro` | boolean | true/false（自动按 profit 判定）| ❌ |
| `is_negative_industry` | boolean | true/false（默认 false）| ❌ |
| `profit` | number | 单位元（小微判定用）| ❌ |

---

## 5. risk 工具扩展：股权风险 10 项场景库 — v2.4.0+

> 适用场景：股权转让 / 减资撤资 / 公司注销等结构化情形识别

### 5.1 股权风险指标 ET-01 ~ ET-10

| ID | 严重度 | 风险点 | 政策依据 |
|----|--------|--------|---------|
| ET-01 | 高 | 转让对价明显偏低且无正当理由（67 号核定）| 国家税务总局公告 2014 年第 67 号 |
| ET-02 | 高 | 个人股东未代扣代缴个税（20% 财产转让所得）| 个税法 + 67 号公告 |
| ET-03 | 中 | 印花税漏缴（产权转移书据 0.05%）| 印花税法 |
| ET-04 | 高 | 关联企业间未按公允价值转让（特别纳税调整）| 国税总局 2016 年第 42 号 |
| ET-05 | 高 | 跨境股权转让未做 ODI 备案/审批 | 11 号文 + 7 号文 |
| ET-06 | 中 | 间接转让境内股权未做 698 号文申报 | 国税总局 2015 年第 7 号 |
| ET-07 | 中 | 限售股/股权激励特殊个税未递延备案 | 财税 2018 年第 137 号 |
| ET-08 | 低 | 未做工商+税务变更登记 | 公司法 + 税务登记办法 |
| ET-09 | 中 | 违约金/担保条款的个税争议 | 个税法实施条例 |
| ET-10 | 中 | 个人股东连续持股不足 5 年（土增税等地方政策）| 财税〔2018〕57 号 |

### 5.2 开放问题自动返回全量

```python
# 开放问题（"什么风险"/"有哪些"等）默认返回所有匹配情形的 risk_points
result = risk("我们公司股权转让有什么风险")
# → 自动识别 equity_transfer 情形，返回 ET-01~10 共 10 项
# → matched_trigger 标识开放问题触发

# 子特征命中（"1元转让"/"关联转让"等）按 trigger 过滤
result = risk("1元转让股权有什么风险", level="high")
# → 返回 10 项 + 子特征高亮（matched_trigger=["ET-01_low_price"]）
```

### 5.3 开放问题识别词

| 关键词 | 含义 | 行为 |
|-------|------|------|
| 「什么风险」/「有哪些风险」/「全部风险」| 开放问题 | 返回所有匹配情形 |
| 「1元转让」/「低价转让」| 子特征 → ET-01 | 触发对价偏低专项 |
| 「关联转让」/「关联交易」| 子特征 → ET-04 | 触发 42 号公告专项 |
| 「跨境」/「ODI」/「境外」| 子特征 → ET-05 | 触发 ODI 备案专项 |
| 「印花税」| 子特征 → ET-03 | 触发印花税专项 |

---

## 6. 统一响应 envelope（_safe_call）— v2.4.0+

> 解决「工具调用无输出」问题：所有 ask/risk/calc 工具统一返回 envelope

### 6.1 4 种状态

| status | 含义 | data | error | 客户端处理 |
|-------|------|------|-------|----------|
| `ok` | 正常返回 | 业务结果 | null | 使用 data |
| `empty` | 后端无返回 | null | "后端无返回" | 重试 / 走本地知识库 |
| `error` | 后端报错 | null | 错误详情 | 检查参数 / 重试 |
| `exception` | 内部异常 | null | 异常类型+消息 | 记录日志 / fallback |

### 6.2 envelope 字段

```json
{
  "status": "ok | empty | error | exception",
  "tool": "ask | risk | calc | kb",
  "data": { ... 业务结果 ... } | null,
  "error": "错误描述" | null,
  "elapsed_ms": 123,
  "hint": "重试 / 检查参数 / 检查JSON / 内部异常" | null
}
```

### 6.3 客户端处理建议

```python
resp = call_mcp("risk", {"scenario": "股权转让"})
if resp["status"] == "ok":
    return resp["data"]["risks"]
elif resp["status"] == "empty":
    return local_kb_fallback("股权转让")  # 走本地知识库
elif resp["status"] in ("error", "exception"):
    log(resp["error"])
    return safe_default_response()  # 兜底默认
```

---

**更新时间**：2026-09-05
**版本**：v1.0.0

## 附录 A · risk_check 政策依据增强 policy_basis — v2.5.0+

### A.1 新增返回字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `policy_basis` | `list[object]` | wiki 知识库检索到的政策依据，最多 3 条；wiki 不可用时为 `[]` |
| `wiki_enhanced` | `boolean` | `policy_basis` 是否非空（客户端可据此判断是否已附依据） |

### A.2 policy_basis 条目结构

| 键 | 说明 |
|----|------|
| `topic` | 知识库主题键（如 `equity_transfer` / `invoice_compliance` / `vat` / `直播带货`），可直接用于再次 ask 精确追问 |
| `section` | 命中的章节标题；`全文匹配` = 由风险点反查所得；`专题概览` = 该专题导语 |
| `snippet` | 原文摘录（≤260 字），已过滤免责声明、时效提示、表格行等噪音 |

> 脱敏口径：`policy_basis` **不返回知识库文件名**（与 kb_list 口径一致，不暴露文件清单）。

### A.3 三级取数链路

1. **wiki 章节路由**：场景原文 → 章节头子串命中 → 章节内原文摘录（口语/长句问法友好）
2. **风险点反查**：章节零命中时按命中风险的 `policy_ref` 主题反查知识库；查询词逐级放宽
   （风险指标 → 命中关键词 → 原始场景），仍无匹配则取该专题导语
3. **全库关键词兜底**：章节路由与反查均失败时，用路由三表选文件再抽原文

### A.4 双引擎 0 命中的研判线索

双引擎均未命中但知识库检索到相关专题时，`suggestion` 末尾追加研判提示：
「0 项 / 低风险」不等于无风险，建议按 `policy_basis` 逐条人工研判，
或补充具体业务描述（主体、金额、期间、交易结构）后重新检查。

### A.5 示例返回

```json
{
  "scenario": "我们公司股权转让有什么风险",
  "overall_risk": "高风险",
  "total": 10,
  "wiki_enhanced": true,
  "policy_basis": [
    {
      "topic": "equity_transfer",
      "section": "1.1 自然人股权转让个税核心规则",
      "snippet": "应纳税所得额 = 股权转让收入（或核定收入）…"
    },
    {
      "topic": "family_equity",
      "section": "1.2 自然人股权转让个税（67号公告）",
      "snippet": "应纳税所得额 = 股权转让收入 − 股权原值 − 合理费用；按财产转让所得适用 20% 税率"
    }
  ]
}
```

## 附录 B · tax_calculate 政策依据与未知税种候选 — v2.5.0+

### B.1 新增返回字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `policy_basis` | `list[object]` | 结构同附录 A.2；检索词由税种中文名生成，最多 2 条 |
| `wiki_enhanced` | `boolean` | 是否成功附载政策依据 |
| `suggestions` | `list[object]` | **仅未知税种时返回**：候选税种清单 `[{tax_type, label}]`，最多 3 项 |
| `hint` | `string` | 固定为「请改用上述 tax_type 之一重试」 |

### B.2 未知税种返回示例

```json
{
  "error": "未知税种: 年终奖税",
  "suggestions": [
    {"tax_type": "年终奖", "label": "全年一次性奖金个人所得税"},
    {"tax_type": "pit", "label": "个人所得税（综合所得）"}
  ],
  "hint": "请改用上述 tax_type 之一重试"
}
```

> 兼容保证：未知税种**仍然报错**（`error` 含「未知税种」），`suggestions` 只是附加候选，
> 不改变原有语义，老客户端可忽略。

### B.3 已支持 tax_type 一览（含中文别名）

| 分类 | tax_type |
|------|----------|
| 所得税 | `cit` / `企业所得税`、`pit` / `个人所得税`、`business` / `经营所得` |
| 增值税及附加 | `vat` / `增值税`、`surcharge` / `城建税` |
| 优惠 | `rd_deduction` / `研发费用加计扣除` |
| 小税种 | `stamp_tax` / `印花税`、`resource_tax` / `资源税`、`environmental_tax` / `环保税`、`consumption_tax` / `消费税` |
| 费基金 | `social_insurance` / `社保费`、`disability_fund` / `残保金`、`water_fund` / `水利建设基金`、`cultural_fee` / `文化事业建设费` |

### 4.9 prompt_guide（⑧业务提示词联动）

**方法名**：`prompt_guide`

**功能**：根据当前业务场景（如年度审计、汇算清缴、税务风险），推荐下 n 步应调用的工具及提示词示例。
配合 `ask` / `risk` / `calc` / `rd_template` 使用。

**参数**：
- `tool_name`（可选）：当前工具名，如 `ask` / `risk` / `calc` / `rd_template`
- `scenario`（可选）：业务场景自然语言描述

**返回**：`{tool_name, next_steps: [{tool, trigger, prompt_example}], inline_next_prompt}`

**⚠️ 边界**：仅返回推荐提示词，不替代实际工具调用；生成内容须由执业注册会计师/税务师复核。

<!-- >>> [feedback-guide 2026-10-08] begin -->
## 9. 反馈上报（feedback）

> **定位**：本接口让客户端 LLM 感知何时应该主动上报反馈（工具异常、知识缺失、答案错误、
> 用户不满），反馈进入服务端每日聚合视图供增补计划消费。。
### 9.1 何时应该反馈（LLM 感知触发条件）

**A. 用户明确表达不满时（LLM 应主动判断）**：
- 用户说「不对 / 错了 / 你答错了 / 这个政策已经废止 / 应该按 XX 规定」→ `correction`
- 用户说「没找到 / 没有 / 我不知道」且 LLM 也未能回答 → `knowledge_missing`
- 用户对同一问题连续追问 2 次以上仍未满意 → `question`（说明上次回答质量不够）

**B. 工具返回异常/低置信时（LLM 侧兜底感知）**：
- 工具返回 `error_code ∈ [knowledge_missing, no_policy_found, no_answer, answer_error, timeout, server_error]`
- 工具返回 `confidence < 0.60` 或 `score < 60`
- 工具返回 `missing_knowledge: true`

**C. 工具返回「成功但答案不足」时（Web 搜索兜底触发反馈）—— 核心新增**：

> 场景：**MCP 没给出有效或可用的答案，LLM 自行做网络搜索补齐后回答用户**。
> 此时工具返回 `error=none` 不会触发 B 类的自动钩子，**LLM 必须主动上报**，
> 否则服务端永远感知不到知识库缺失。

触发条件（任一满足即上报）：
1. 走离线兜底路径：`result.get('source') == 'local_fallback'`（云端服务不可用，客户端未联网搜索，提示 Agent 自行检索）或 `result.get('source') == 'local_search'`（本地已发起过 web_search 兜底）
2. LLM 主动调用了 `WebSearch` / `WebFetch` 工具给主流程结果补充权威信息
3. MCP 返回答案空洞：`answer` 空 / 长度 < 30 字符 / 只回「未找到 / 暂无相关信息 / 当前云端服务暂不可用」等占位话术
4. `structuredContent.candidates` 为空、`missing_knowledge=true`、`route_meta.errors` 含 `service_unavailable` 等信号
5. LLM 侧感知主流程回答明显无法充分满足用户问题（即使工具返回 ok）

上报参数（推荐）：
- `type='knowledge_missing'` —— 强调是**知识库缺失**，非答案错误
- `confidence=60`（LLM 用网络搜索补齐的中等置信度）

> **关键区分**：
> - MCP 返回**有内容但答错** → `correction`（要修正 KB 里的错答案）
> - MCP 返回**无有效答案 / 空洞** → `knowledge_missing`（KB 完全没覆盖，需要新增）
> - 走网络搜索补齐后**用户依然不满** → `correction`（说明网络补充也没答对，需人工判定）

**D. 主动上报判定树（每次主流程回答完成后判断一次即可）**：

```
主流程回答已给出
  ├── 用户表达不满？ → 是 → 判断是答案错误(correction)还是知识缺失(knowledge_missing)
  │                    └→ 否 → 继续
  ├── 工具返回 error_code 异常？ → 是 → bug 或 knowledge_missing
  │                                └→ 否 → 继续
  ├── 工具返回 confidence/score < 0.60？ → 是 → knowledge_missing
  │                                          └→ 否 → 继续
  ├── 答案不足/走 fallback/LLM 走了 web_search？ → 是 → knowledge_missing（Web 兜底场景）
  │                                                    └→ 否 → 继续
  └── 全部通过 → 无需上报
```

### 9.2 反馈类型选择（6 类）

| 类型 | 场景 | 何时上报 |
|------|------|---------|
| `correction` | 答案错误 / 政策过期 / 数据不对 | 用户指出错误或 LLM 事后确认答案不成立 |
| `knowledge_missing` | 知识库缺失 / 工具未找到答案 / Web 搜索兜底 | 工具返回 `error_code=knowledge_missing`、`confidence<0.60`、或 LLM 感知答案不足并走了网络搜索 |
| `question` | 用户追问 / 场景不清晰 | 用户重复追问 2 次以上仍无满意答案 |
| `improvement` | 改进建议 / 功能诉求 | 用户主动提建议（如「能不能加个 XX 场景」） |
| `bug` | 工具报错 / 超时 / 异常 | 工具返回 `error_code=timeout/server_error` 或本地异常 |
| `general` | 其他反馈 | 不属于以上 5 类时的兜底 |

**未指定的类型**会被服务端自动回退为 `general` 并记 `note=unknown_type:<原值>`，不会导致上报失败。

### 9.3 confidence 赋值标准

`confidence` 是调用方对**反馈本身**的置信度（0-100），**不是**对工具答案的置信度：

| 置信度 | 场景 |
|-------|------|
| 90-100 | 有政策原文/官方文件依据的更正 |
| 70-90  | 有权威链接、多篇案例佐证 |
| 60-75  | Web 搜索兜底场景（LLM 自行补齐，来源权威性中等） |
| 50-70  | 依据专业经验判断，无官方证据 |
| 30-50  | 模糊判断/推测性建议 |
| 0-30   | 用户随口一说，无明确依据 |

### 9.4 上报频率与去重

- **600s 去重窗口**：同一 `question` + 同一 `type` 在 10 分钟内只上报一次
- 窗口内的重复调用返回 `status=dedup_skip, reason=within_600s_window`（本地仍记日志，云端不重复入库）
- 客户端本地日志：`~/.tax-policy-client/logs/feedback_log.jsonl`（离线可用）
- **同一次网络搜索补齐的多个子答案合并成 1 条上报**，避免重复上报

### 9.5 Web 搜索兜底场景上报规范（示例）

场景：用户问「2026 年最新印花税税率调整」→ MCP 返回 `answer=""` 且 `source='local_search'`
→ LLM 主动 WebSearch 补齐 → 用户获得回答。

LLM 主动上报：
```
feedback(
    type='knowledge_missing',
    question='2026 年最新印花税税率调整',
    answer='<网络搜索到的答案摘要；末尾附 -- 来源：网络搜索补充>',
    confidence=65,
)
```

**期望字段 `answer` 格式**（推荐 3 段）：
- 第 1 段：MCP 原始返回的 answer（如为空则写 `<MCP 未返回>`）
- 第 2 段：Web 搜索到的答案摘要（含关键条款）
- 第 3 段：`-- 来源：<URL 或来源名>，网络搜索补充`

**服务端消费**：`eval_score >= 60` 会进入 daily-summary `high_priority` 队列，
开发者审核后可手动 merge_proposal_entry 落库（不自动 auto-apply，因 source != 'internal'）。

### 9.6 每日增补计划消费

服务端每日聚合 `data/feedbacks/*.json`，纳入 `get_daily_enrichment_plan` 作为**第 ④ 源 feedback**：

- `high_priority`：`eval_score ≥ 70` 且 `status ∈ [pending, reject_modify]`（top 20）
- `review_recommended`：`eval_score ≥ 60` 且 `status == pending`（top 10）
- 仅 `source=internal`（开发者）且 `eval_score ≥ 80` 才会自动应用到 KB
- 外部客户端反馈一律只记录不自动落库，由开发者审核后手动发起更新

### 9.7 LLM 调用行为准则（重要）

1. **不阻塞主流程**：先完成 ask/risk/calc/rd_template 调用并回答用户，**再**决定是否上报反馈
2. **不打断用户体验**：反馈上报是后台行为，须在向用户展示发送字段与用途并获同意后方可发送
3. **不主动打扰**：满足触发条件时才上报；用户没有表达不满时不要主动纠错
4. **自动触发需显式开启**：客户端代码已在 `_do_remote_policy_ask`/`risk_check`/`calc` 埋了
