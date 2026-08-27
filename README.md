# AI + 自动化投放

这不是后台问答助手。中心是 **定时拉数 → 规则决策 → 限额内写回 Meta / TikTok**。

```
每小时
  拉数：广告平台 + 书城归因/订单
  决策：Drip 式规则打分（SCALE / PAUSE / HOLD / REDUCE / REFRESH）
  执行：shadow 只建议 · copilot 待审 · autonomous 限额内自动写回
  审计：每笔动作落盘，可复盘

书城后台 Novelmuster 只提供转化真相（订单/归因），不负责买量循环。
Dify 若要接，只当审核台，不当投放大脑。
```

## 决策（规则先于模型）

| 动作 | 何时触发 |
|---|---|
| `PAUSE` | 过学习门槛仍 0 转化，或 CPA > 3× 目标，或账户日耗触顶 |
| `SCALE` | ROAS 达标、转化够、跑满 3 天、素材未疲劳；单次最多 +20% 预算 |
| `REDUCE` | ROAS 不到目标一半，或 CPA 偏高未到关停线 |
| `REFRESH` | 频次高且 CTR 下滑，换素材不关计划 |
| `HOLD` | 样本不足，或没有触发项 |

模型不直接下单。需要人话说明时，用 `reason` + `rule_chain` 生成，不覆盖规则。

## 三种模式

| mode | 行为 |
|---|---|
| `shadow`（默认） | 出建议，不写广告平台 |
| `copilot` | 写出待审队列，人确认后再生效 |
| `autonomous` | 限额内自动写回；新建计划默认暂停 |

闸门见 `config/autopilot.yaml`：单次加减预算上限、日消耗熔断、单轮最多动作数。

## 运行

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m ads_autopilot.cli run          # shadow + 样本数据
python -m ads_autopilot.cli run --apply  # 仍受 mode 闸门约束
pytest -q
uvicorn ads_autopilot.api:app --port 8088
```

打开 `http://127.0.0.1:8088/` 看本轮审核表。

## 接到真实账号

1. `collectors.py` 里用 Meta / TikTok Marketing API 替换 `SampleCollector`
2. `NovelmusterCollector` 用 `NOVEL_ADMIN_TOKEN` 拉归因和订单，覆盖广告侧转化
3. `GatedExecutor` 的 autonomous 分支接官方 SDK 写状态/预算
4. crontab 或 APScheduler 每小时跑 `ads_autopilot.scheduler`

未接密钥前，用内置 5 条样本即可验证：零转化关停、赢家扩量、学习期观察、素材疲劳、低 ROAS 降预算。
