# EdgeAI & Embedded Linux Daily 🚀

> 面向 **嵌入式 Linux 软件（内核/驱动全栈）** 与 **FPGA AI 加速（量化/脉动阵列/端侧 LLM/软硬协同）** 的每日技术情报、前沿论文精读与面试弹药库。
> 每天早上 `08:00 (Asia/Shanghai)` 自动更新落盘并提交 Git。

## 📊 积攒进度看板

- **累计打卡天数**：1 天
- **已精读 FPGA AI 论文**：1 篇
- **已攻克 Linux / 软硬协同专题**：1 个
- **最近更新日期**：2026-12-20

---

## 🗂️ 快速导航

- 📅 **每日精读归档**：[`daily/`](./daily/)
- 🎯 **面试速记卡片（考前突击）**：
  - [FPGA AI 加速架构与量化 (`fpga_ai_acceleration.md`)](./interview_cards/fpga_ai_acceleration.md)
  - [嵌入式 Linux 内核与驱动全栈 (`embedded_linux_kernel_driver.md`)](./interview_cards/embedded_linux_kernel_driver.md)
  - [ARM + FPGA 异构软硬协同 (`hw_sw_codesign.md`)](./interview_cards/hw_sw_codesign.md)
- 🗺️ **求职考点路线图**：[`state/topic_roadmap.yaml`](./state/topic_roadmap.yaml)
- 🧠 **防重复历史索引**：[`state/history_index.json`](./state/history_index.json)

---

## 📅 每日更新索引（最新在前）

| 日期 | FPGA AI 加速论文精读 | 嵌入式 Linux / 软硬协同专题 | 核心关键词 |
| :--- | :--- | :--- | :--- |
| [2026-12-20](./daily/2026-12/2026-12-20.md) | `arXiv:2612.23092` BitVLA on an Edge FPGA (KV260 端到端 2.82B 三值模型 51× 加速) | Linux DMA 映射体系（一致性 vs 流式 DMA）与 ARM-FPGA Cache 一致性排障 | `1.58-bit 量化`, `Integer Attention`, `DMA`, `Cache Coherency`, `Zynq MPSoC` |

---

## 🔗 绑定 GitHub 远程仓库（只需配置一次）

本地已初始化 Git 仓库。在 GitHub 新建一个空仓库（公开仓库可放简历展示，私有仓库可自用）后，在当前目录执行：

```powershell
git -C "E:/海康威视/EdgeAI-Embedded-Daily" remote add origin https://github.com/<你的用户名>/EdgeAI-Embedded-Daily.git
git -C "E:/海康威视/EdgeAI-Embedded-Daily" push -u origin main
```

绑定完成后，每日 `08:00` 定时任务生成完笔记会自动执行 `git commit` 并 `git push` 同步到 GitHub。
