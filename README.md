# EdgeAI & Embedded Linux Daily 🚀

> 面向 **嵌入式 Linux 软件（内核/驱动全栈）** 与 **FPGA AI 加速（量化/脉动阵列/端侧 LLM/软硬协同）** 的每日技术情报、前沿论文精读与面试弹药库。
> 每天早上 `08:00 (Asia/Shanghai)` 自动更新落盘并提交 Git。

## 📊 积攒进度看板

- **累计打卡天数**：8 天
- **已精读 FPGA AI 论文**：8 篇
- **已攻克 Linux / 软硬协同专题**：8 个
- **最近更新日期**：2026-12-31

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
| [2026-12-31](./daily/2026-12/2026-12-31.md) | `arXiv:2510.15926` TeLLMe v2 端侧三值 LLM 查表加速器 (KV260 250MHz / 4.8W / 143 Prefill / 25 Decode tok/s / 能效 5.2 TK/J) | 用 Roofline 模型指导 FPGA AI 加速器设计：算力受限 vs 访存受限的定量计算与优化路径 | `TeLLMe v2`, `TLMM-FUSE`, `WBMU`, `Reversed Attention`, `Roofline Model`, `Ping-Pong` |
| [2026-12-28](./daily/2026-12/2026-12-28.md) | `arXiv:2611.27323` Cruella 统一 MXFP4/BF16 点积引擎 (U55C 185.4MHz 省 23% DSP/36% LUT / HBM 流率 93% / 提速 1.87×) | 控制 FPGA IP 核的架构权衡：用户态 UIO/VFIO 驱动 vs 标准内核态字符设备驱动 | `Cruella UDPU`, `MXFP4/BF16`, `DSP48E2 Packing`, `UIO / VFIO`, `pgprot_noncached` |
| [2026-12-26](./daily/2026-12/2026-12-26.md) | `arXiv:2511.06174` LUT-LLM 存内查表 1B+ LLM 加速 (V80 250MHz 联合 VQ + 2D-PSum / Qwen3-1.7B 提速 A100 `1.21×`、能效 `3.05×–6.60×`) | Linux 内核并发与同步原语深度对比：Spinlock、Mutex、RCU 与原子操作死锁排查 | `LUT-LLM`, `Co-VQ`, `2D-PSum`, `Spinlock irqsave`, `RCU / lockdep` |
| [2026-12-25](./daily/2026-12/2026-12-25.md) | `arXiv:2602.20515` FAST-Prefill 长上下文动态稀疏 LLM 加速 (U280 DSP+LUT 混合阵列 / 4K-128K TTFT 2.5× / 能效 4.5× vs A5000) | Linux 中断子系统：GIC 分发、上半部与下半部（Softirq / Tasklet / Workqueue / Threaded IRQ）选型 | `Long-Context Prefill`, `Hybrid MPU`, `Liveness Cache`, `ARM GIC`, `Threaded IRQ` |
| [2026-12-24](./daily/2026-12/2026-12-24.md) | `arXiv:2612.25365` RISC-V Rocket 原生三值 LLM SIMD 扩展 (+1.25% LUT/0 DSP, 核级 10.58×, 1B Linux 端到端 3.24×) | 设备树 (Device Tree) DTB 解析全流程与 `platform_driver` 匹配 `probe` 底层机制 | `Ternary LLM`, `RISC-V Rocket`, `Custom SIMD`, `Device Tree`, `platform_probe` |
| [2026-12-23](./daily/2026-12/2026-12-23.md) | `arXiv:2612.19859` BASIL 端侧 FPGA 并行投机推理 (Qwen3-4B `W4A12KV8`, ZCU102 40.1 tok/s, 突破 AR 带宽上限 4.33×) | SoC FPGA 下 AXI-DMA 散聚模式 (Scatter-Gather) Linux 驱动设计与吞吐优化 | `Speculative Decoding`, `DFlash`, `DSP Packing`, `AXI-DMA SG`, `Interrupt Coalescing` |
| [2026-12-22](./daily/2026-12/2026-12-22.md) | `arXiv:2612.33878` LUTRAM 分布式移位寄存器脉动阵列 (KV260 32×32 `II=1`, BRAM 压至 2%, 吞吐 1.5×–2.1×) | CMA 连续内存分配器与 DMA-BUF 跨子系统零拷贝机制全链路拆解 | `Systolic Array`, `LUTRAM/SRL`, `Vitis HLS`, `Linux CMA`, `DMA-BUF` |
| [2026-12-20](./daily/2026-12/2026-12-20.md) | `arXiv:2612.23092` BitVLA on an Edge FPGA (KV260 端到端 2.82B 三值模型 51× 加速) | Linux DMA 映射体系（一致性 vs 流式 DMA）与 ARM-FPGA Cache 一致性排障 | `1.58-bit 量化`, `Integer Attention`, `DMA`, `Cache Coherency`, `Zynq MPSoC` |

---

## 🔗 GitHub 远程同步仓库

- **远程仓库**：[https://github.com/dayu8483/ai-diary](https://github.com/dayu8483/ai-diary)
- **自动同步机制**：每日早上 `08:00 (Asia/Shanghai)` 定时任务生成完笔记后，自动执行 `git commit` 与 `git push origin HEAD` 同步至 GitHub。
