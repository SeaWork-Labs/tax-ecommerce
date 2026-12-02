# 字段类型枚举与用法

> 本文档定义财税 MCP 服务的数据类型、枚举值和输入输出格式规范。

---

## 1. 基础数据类型

| 类型 | 说明 | 示例 |
|------|------|------|
| `string` | 文本字符串 | `"增值税", "一般纳税人"` |
| `number` | 数值（整数/浮点） | `100000`, `13.00` |
| `boolean` | 布尔值 | `true`, `false` |
| `array` | 数组 | `["增值税", "企业所得税"]` |
| `object` | 对象/JSON | `{"name": "张某", "taxpayer_type": "general"}` |

---

## 2. 纳税人类型枚举

### 2.1 增值税纳税人类型

```python
# 枚举值
TAXPAYER_TYPE = {
    "small": "小规模纳税人（季度≤30万免征）",
    "small_scale": "小规模纳税人（别名）",
    "general": "一般纳税人（13%/9%/6% 税率）",
}
```

**使用场景**：
- `calc` 工具（增值税计算）
- `ask` 工具（政策解读）

---

## 3. 风险等级枚举

### 3.1 风险类别码与风险等级（实测校正）

> **关键**：单条风险的 `level_code` 是**风险类别码，不是等级码**；真正的等级在 `severity`（单条）与 `overall_risk`（整体）。切勿按字母序误读——真源中 `A`=发票类（severity=高）、`B`=收入类（severity=中）、`P`=私人账户（severity=极高）。

```python
# level_code 风险类别码（节选，真源 risk_check.py::LEVEL_NAMES）
RISK_CATEGORY_CODES = {
    "A": "发票类", "B": "收入类", "C": "成本类", "D": "费用类",
    "F": "财务报表类", "G": "小税种类", "P": "私人账户",
    "S": "空壳公司", "O": "跨境离岸", "M": "高风险操作",
}
# severity 单条等级：极高 / 高 / 中 / 低
# overall_risk 整体等级：极高风险 / 高风险 / 中风险 / 低风险
```

### 3.2 用户友好格式

```python
# 中文等级名 → 单字母代码 映射
LEVEL_FILTER_MAP = {
    "high": "P",
    "高风险": "P",
    "极高风险": "P",
    "extreme": "P",
    "medium": "B",
    "中风险": "B",
    "low": "G",
    "低风险": "G",
}
```

**使用场景**：
- `risk_check` 工具（风险扫描）

---

## 4. 政策分类枚举

### 4.1 知识库分类（kb 工具）

```python
KB_CATEGORIES = {
    "database": "政策库（税收政策、法规公告）",
    "risk": "风险指标库（风险识别、预警模型）",
    "invoice": "发票合规库（发票清单、虚开特征）",
    "vat": "增值税专题",
    "cit": "企业所得税专题",
    "iit": "个人所得税专题",
    "stamp_tax": "印花税专题",
    "surtax": "附加税费专题",
    "social_security": "社保费专题",
    "tax_incentive": "税收优惠专题",
    "industry": "行业专题（制造业、建筑业、电商等）",
    "compliance": "合规管理专题",
}
```

### 4.2 别名映射（CATEGORY_ALIASES）

```python
CATEGORY_ALIASES = {
    "tax-policy": "database",
    "tax_policy": "database",
    "税务政策": "database",
    "policy": "database",
    "compliance": "risk",
    "风险": "risk",
    "vat": "vat",
    "增值税": "vat",
    "cit": "cit",
    "企业所得税": "cit",
    "invoice": "invoice_compliance",
    "发票": "invoice_compliance",
}
```

---

## 5. 发票类型枚举

```python
INVOICE_TYPES = {
    "special": "增值税专用发票（可抵扣）",
    "general": "增值税普通发票（不可抵扣）",
    "special_electric": "电子专用发票",
    "general_electric": "电子普通发票",
    "fully_digital": "数电发票（全电票）",
    "ordinary_rolled": "卷式普通发票",
    "customs": "海关进口增值税专用缴款书",
    "pass": "通行费电子票据",
}
```

---

## 6. 政策文件分类

```python
POLICY_TYPES = {
    "law": "法律（全国人大及其常委会制定）",
    "regulation": "行政法规（国务院制定）",
    "department_rule": "部门规章（税务总局、财政部制定）",
    "normative_doc": "规范性文件（公告、通知）",
    "judicial_interpretation": "司法解释（最高法、最高检）",
    "local_policy": "地方性政策（省市级）",
}
```

---

## 7. 计算场景枚举

### 7.1 增值税计算

```python
VAT_CALCULATION_SCENARIOS = {
    "normal": "一般计税方法（销项-进项）",
    "simplified": "简易计税方法（征收率3%/5%）",
    "small_scale_exempt": "小规模纳税人季度≤30万免征",
    "advance_payment": "预缴税款（建筑服务、不动产）",
}
```

### 7.2 企业所得税计算

```python
CIT_CALCULATION_SCENARIOS = {
    "normal": "一般企业（税率25%）",
    "small_micro": "小微企业（优惠税率5%/10%）",
    "hightech": "高新技术企业（税率15%）",
    "preliminary": "预缴（按季预缴、年度汇算）",
}
```

### 7.3 个人所得税计算

```python
IIT_CALCULATION_SCENARIOS = {
    "salary": "工资薪金所得（累计预扣法）",
    "bonus": "全年一次性奖金（单独计税）",
    "equity": "股权激励所得",
    "labor": "劳务报酬所得",
    "royalty": "稿酬所得",
    "property_rent": "财产租赁所得",
    "property_transfer": "财产转让所得",
}
```

---

## 8. 返回结果结构

### 8.1 ask 工具返回

```json
{
  "topic": "政策分类名称",
  "policy_code": "政策文号",
  "content": "政策摘要",
  "answer": ["要点1", "要点2"],
  "source": "来源机构",
  "effective_date": "生效日期",
  "risk_notes": ["风险提醒1"]
}
```

### 8.2 risk 工具返回

```json
{
  "scenario": "场景名称",
  "overall_risk": "高风险",
  "level_code": "P",
  "items": [
    {
      "code": "P",
      "name": "风险类型名称",
      "description": "风险描述",
      "consequences": ["后果1", "后果2"],
      "evidence": ["证据1"]
    }
  ],
  "suggestion": "整改建议"
}
```

### 8.3 calc 工具返回

```json
{
  "tax_type": "增值税",
  "taxpayer_type": "一般纳税人",
  "period": "2026-Q2",
  "sales_amount": 100000,
  "output_tax": 13000,
  "input_tax": 8000,
  "tax_amount": 5000,
  "exemption_applied": false,
  "verification": {
    "expected_output": 13000,
    "actual_output": 13000,
    "match": true
  }
}
```

---

## 9. 输入参数规范

### 9.1 通用参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `topic` | string | 否 | 政策分类 |
| `keyword` | string | 是 | 搜索关键词 |
| `level_filter` | string | 否 | 风险等级过滤 |
| `sales` | number | 否 | 销售额 |
| `taxpayer_type` | string | 否 | 纳税人类型 |

### 9.2 风险扫描参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `scenario` | string | 是 | 风险场景描述 |
| `level_filter` | string | 否 | 风险类别过滤（high→P 私人账户 / medium→B 收入类 / low→G 小税种；等级请读 `severity`） |
| `industry` | string | 否 | 行业代码 |
| `amount` | number | 否 | 涉及金额 |

---

## 10. 枚举值使用示例

```python
# Python 示例
from mcp_client import tax_policy_ask, risk_check, tax_calculate

# ask 工具 - 自然语言提问（推荐不传 category，服务端自动语义路由）
result = tax_policy_ask(question="留抵退税的适用条件与申报流程是什么？")

# risk 工具 - 按类别过滤（等级读 severity）
result = risk_check(
    scenario="私户大额收款200万无发票",
    level_filter="high"  # 只返回 level_code=P 私人账户类（severity=极高）
)

# calc 工具 - 小规模纳税人（入参必须放在 params 对象内）
result = tax_calculate(
    tax_type="vat",
    params={"sales": 80000, "taxpayer_type": "small_scale"}
)
```

---

**更新时间**：2026-09-05
**版本**：v1.0.0

## 7.4 研发费用加计扣除（rd_deduction）参数枚举 — v2.4.0+

| 参数 | 类型 | 取值 | 默认 | 必填 |
|-----|------|------|------|-----|
| `rd_expense` | number | 单位元（> 0）| — | ✅ |
| `rd_basic_rate` | number | 0 ~ 1.0 | 1.0 | ❌ |
| `rd_extra_rate` | number | 0 ~ 0.2 | 0.0 | ❌ |
| `is_high_tech` | boolean | true / false | false | ❌ |
| `is_small_micro` | boolean | true / false | 按 profit 判定 | ❌ |
| `is_negative_industry` | boolean | true / false | false | ❌ |
| `profit` | number | 单位元 | — | ❌ |

### 行业类型与适用税率

| 行业 | is_negative_industry | 适用税率 |
|-----|---------------------|---------|
| 制造业 | false | 25% / 15%（高新）|
| 服务业 | false | 25% |
| 科技/集成电路 | false（rd_extra_rate=0.2）| 15% / 25% |
| 烟草制品 | **true** | — |
| 住宿餐饮 | **true** | — |
| 批发零售 | **true** | — |
| 房地产 | **true** | — |
| 租赁商务 | **true** | — |
| 娱乐业 | **true** | — |

### 返回结果字段

| 字段 | 类型 | 说明 |
|-----|------|------|
| `rd_expense` | number | 原始研发费用 |
| `rd_basic_rate` | number | 基础加计比例 |
| `rd_extra_rate` | number | 额外加计比例 |
| `rd_total_super_deduction` | number | 总加计扣除金额 |
| `applicable_tax_rate` | number | 适用税率 |
| `rd_tax_saving` | number | 实际节税金额 |
| `is_negative_industry` | boolean | 是否负面清单 |
| `policy_ref` | string | 政策依据 |

---

## 11. 风险场景代码枚举 — v2.4.0+

| 代码 | 情形 | 风险点数 |
|------|------|---------|
| `equity_transfer` | 股权转让 | 10（ET-01~10）|
| `capital_reduction` | 减资撤资 | 6（CR-01~06）|
| `liquidation` | 公司注销/清算 | 5（LQ-01~05）|
| `rd_deduction` | 研发加计扣除 | 3（RD-01~03）|
| `invoice_anomaly` | 发票异常 | 8 |
| `private_account` | 个人账户经营 | 5 |
| `related_party` | 关联交易转让定价 | 6 |

### 触发词表（client trigger 识别）

| 情形 | 触发词 |
|------|--------|
| equity_transfer | 股权转让 / 股权变更 / 股权交易 / 股份转让 / equity |
| capital_reduction | 减资 / 撤资 / 退股 / 抽回出资 |
| liquidation | 注销 / 清算 / 吊销 |
| rd_deduction | 研发 / 加计扣除 / R&D / 研发费用 |
| invoice_anomaly | 发票 / 滞留票 / 虚开 / 进销倒挂 |
| private_account | 私户 / 个人账户 / 老板卡 |
| related_party | 关联 / 转让定价 / 同期资料 |

### 开放问题识别词

| 关键词 | 行为 |
|-------|------|
| 什么风险 / 哪些风险 / 全部风险 | 返回所有匹配情形 + 所有 risk_points |
| 有哪些 / 全部 / 所有 / 罗列 | 同上 |
| 1元 / 1 元 / 低价 / 明显偏低 | 子特征 → ET-01 触发 |
| 关联 / 关联交易 / 关联方 | 子特征 → ET-04 触发 |
| 跨境 / ODI / 境外 / 7号文 | 子特征 → ET-05 触发 |
| 印花税 | 子特征 → ET-03 触发 |
| 个税 / 代扣代缴 | 子特征 → ET-02 触发 |

---

## 12. MCP 工具调用响应 envelope — v2.4.0+

```typescript
interface McpResponse<T> {
  status: "ok" | "empty" | "error" | "exception";
  tool: "ask" | "risk" | "calc" | "kb";
  data: T | null;
  error: string | null;
  elapsed_ms: number;
  hint: "重试" | "检查参数" | "检查JSON" | "内部异常" | null;
}
```

### 客户端处理矩阵

| status | 客户端处理 |
|--------|----------|
| `ok` | 使用 `data` 字段 |
| `empty` | 重试 1 次，仍空则走本地知识库 |
| `error` | 检查参数，记录日志，返回 safe_default |
| `exception` | 记录异常堆栈，返回 safe_default |

### safe_default 兜底返回

```python
def safe_default(tool, args):
    if tool == "risk":
        return {"risks": [], "overall_risk": "未知", "suggestion": "工具调用异常，请稍后重试"}
    if tool == "calc":
        return {"error": "工具调用异常，无法计算"}
    if tool == "ask":
        return {"answer": "工具调用异常，请稍后重试或换其他问法", "score": 0}
    return {}
```

## 附录 D · policy_basis / wiki_enhanced / suggestions 字段结构 — v2.5.0+

```typescript
/** 政策依据条目：wiki 知识库检索所得 */
interface PolicyBasisItem {
  topic: string;    // 知识库主题键，可再次 ask 追问，如 "equity_transfer"
  section: string;  // 章节标题；"全文匹配" | "专题概览" 为降级标记
  snippet: string;  // 原文摘录，≤260 字
}

/** 候选税种（仅未知税种时返回） */
interface TaxTypeSuggestion {
  tax_type: string; // 可重试的税种标识
  label: string;    // 中文名，如 "研发费用加计扣除"
}

/** 风险初筛结果新增字段 */
interface RiskCheckResult extends BaseEnvelope {
  policy_basis?: PolicyBasisItem[];   // 最多 3 条
  wiki_enhanced?: boolean;
  matched_trigger?: boolean;          // v2.4.0
  scenario_names?: string[];          // v2.4.0
  open_question?: boolean;            // v2.4.0
}

/** 税费测算结果新增字段 */
interface CalcResult extends BaseEnvelope {
  policy_basis?: PolicyBasisItem[];   // 最多 2 条
  wiki_enhanced?: boolean;
  suggestions?: TaxTypeSuggestion[];  // 仅未知税种
  hint?: string;                      // 仅未知税种
}
```

### D.1 降级判定表

| 场景 | policy_basis | wiki_enhanced | 主结果 |
|------|-------------|---------------|--------|
| wiki 命中章节 | 非空 | `true` | 正常 |
| 章节零命中 → 风险点反查 | 非空（section=`全文匹配`）| `true` | 正常 |
| 反查亦无 → 专题导语 | 非空（section=`专题概览`）| `true` | 正常 |
| wiki 引擎缺失/解析失败 | `[]` | `false` | **不受影响** |
| 未知税种 | 不返回 | 不返回 | 仅 `error` + `suggestions` |

### D.2 与 v2.4.0 字段的搭配

`policy_basis`（v2.5.0）与 `matched_trigger` / `open_question`（v2.4.0）可组合判断
「是否命中结构化情形 + 是否已有政策依据」，用于决定下一步是追问 `ask` 还是直接出结论。
