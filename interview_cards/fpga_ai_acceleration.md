# FPGA AI 加速面试速记卡片

> 本文件由每日定时任务自动提炼追加，聚焦：**脉动阵列、模型量化（INT8/FP8/W4A8）、端侧 LLM/Transformer 加速、片上缓存与 DDR 带宽优化、HLS/RTL 时序收敛**。

---

## [2026-12-20] 边缘 FPGA 端到端部署 2.82B 三值大模型（`arXiv:2612.23092` - BitVLA on KV260）

- **核心指标**：AMD Kria KV260（4GB DDR）上运行 2.82B 参数 VLA（26 层 SigLIP ViT + 30 层 BitNet），8-action 延迟 **15.24 s / 96 J**，相比板上 4×Cortex-A53 纯软推理**提速 51 倍**。
- **面试速记 3 要点**：
  1. **紧凑三值打包**：$\{-1,0,+1\}$ 按 **5 权重 = 1 Byte**（$3^5=243 \le 256$）无损编码，2.82B 模型仅占 **499 MB**。
  2. **打破 DDR 访存墙**：单次从 DDR 读出的权重分片在 2 周期内横向复用于 **6 个 Token**；Attention 片上驻留 **4 个 Query + 整层 Value**，让流式 Key 的重读带宽削减 75%。
  3. **Bit-Exact 纯整数 Attention**：`INT8` QKV + 第一遍精确求行最大值 $m$ + 第二遍 20-bit 查表指数与 DSP48 40-bit 累加，仅把最后标量除法留给 ARM 核，消除浮点累加顺序漂移，实现 C 模型与上板 RTL 逐字节一致。

---


## [2026-12-22] LUTRAM 分布式移位寄存器脉动阵列（`arXiv:2612.33878` - Vitis HLS on KV260）

- **核心指标**：AMD Kria KV260（300 MHz，16-bit `ap_int`）上实现 **32×32** 脉动阵列，延迟 **6.900–9.712 μs（2,091–2,943 cycles）**，资源占用 **83% DSP / 33% LUT / 17% FF / 2% BRAM**，归一化吞吐（2.04–2.87 cycles/output）相比参考基准提升 **1.5×–2.1×**。
- **面试速记 3 要点**：
  1. **为什么不用集中式 BRAM 喂脉动阵列？** BRAM 虽密但有**多周期读延迟**与端口限制，极易导致后端 PE 阵列出现流水线停顿气泡；改用 `#pragma HLS BIND_STORAGE` 映射至 **SRL / 分布式 LUTRAM**，单周期移位直供数据，将 BRAM 压低至 **2%**（从 36% 降下）。
  2. **LUT/FF 与 BRAM 怎么平衡？** 先以 `TILE_SIZE` 分块 + PE 边界 `UNROLL`，再用 `#pragma HLS ARRAY_PARTITION`（如 `factor=8`）把非同时活跃的数据切片下沉到 BRAM，避免全寄存器展开撑爆 LUT（70% → 45% → 33%）。
  3. **怎么逼出 `II=1`？** 消除传输循环的数据相关分支（配合 `#pragma HLS PIPELINE II=1`）挽回 ~3,072 cycles；拆掉累加中间缓冲改为部分和直写输出数组，再砍 ~2,048 cycles init/drain 开销。

---