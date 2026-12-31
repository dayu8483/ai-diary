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


## [2026-12-23] 边缘 FPGA 投机推理打破自回归带宽墙（`arXiv:2612.19859` - BASIL on KV260/ZCU102）

- **核心指标**：在 19.2 GB/s PS DDR4 带宽（300 MHz）下部署 **Qwen3-4B（`W4A12KV8`）**，KV260（8 TPE，5.192 W）实现 **29.4 tokens/s** 解码（5.66 tokens/J，**3.18×** AR 带宽上限）；ZCU102（16 TPE，9.135 W）实现 **40.1 tokens/s** 解码（4.39 tokens/J，**4.33×** AR 带宽上限）；以 Orin Nano 18.8% 带宽取得 1.72×/1.33× 解码能效。
- **面试速记 3 要点**：
  1. **如何让投机解码在草稿阶段也共享权重？** 用基于块扩散的 **DFlash** 替代自回归草稿，将 Prefill、Parallel Drafting、Target Verification 统一到 $N$ 个共享 TPE 上，且令投机块大小 $B = \min(N, 16)$，使草稿与验证每轮仅从 DDR 读一次权重与历史 KV（4×128-bit 交织 AXI 转 512-bit 广播）。
  2. **DSP48E2 `W4A12` 双通道打包技巧**：利用预加器与乘法器在 27×18 物理台阶上 `INT4~INT12` 同占 68 DSP 的特性选 `W4A12KV8`；将 $w_1, w_0$ 隔 19-bit 放入 `A[22:19]`/`D[3:0]` 乘以 `B[11:0]`，末级加 `RND=2^18` 偏置，零组合逻辑损耗直接拆出高低两路累加和；同一套 DSP 链复用 **DOT**（`PCIN` 级联）与 **AXPY**（本地 `P` 反馈算 $PV$）。
  3. **FFN 与 Attention 计算重叠**：FFN 重排 Gate/Up 通道对齐，使 MAC 算 tile $k+1$ 与 SFU 算 tile $k$ SwiGLU 重叠；Attention 采用双行缓冲，使 SFU 算 `Softmax(h+1)` 与 MAC 串行算 `PV(h)` + `QK(h+2)` 重叠，消除算子间气泡。

---


## [2026-12-24] RISC-V 原生三值 LLM SIMD 扩展（`arXiv:2612.25365` - Rocket FPGA 原型）

- **核心指标**：在 Chisel 中为 64-bit 顺序 RISC-V 核（Rocket）新增单周期三值 SIMD 点积指令，Digilent Nexys Video 上仅增加 **+1.25% LUT（625 个）/+0.22% FF/+0 BRAM/+0 DSP**；`ggml_vec_dot_i2_i8_s` 核级周期加速 **10.58×**（超越最大 Saturn 向量单元 `VLEN=256, DLEN=128` 3.17×，面积不到其 1/3）；Genesys 2 4 核跑原生 Debian Linux `llama-cli`（1B BitNet 模型）端到端加速 **3.24×（1 线程）/ 2.70×（4 线程）**，单核反超 4 个基线核。
- **面试速记 3 要点**：
  1. **为什么通用 CPU/RVV 跑 1.58-bit LLM 依然慢？** 最小原生整数位宽是 INT8，计算前必须先做 2-bit 权重软件解包；自定义 `custom-0` R4-type 指令用 `rs1`+`rs2` 装 16 个 `int8` 激活、`rs3` 装 32 个 2-bit 权重（`funct3[0]` 选高低半字），**单周期直出点积且 0 乘法器**。
  2. **三源操作数微架构改造成本**：在 Rocket 顺序核 RegFile 新增第 3 读端口（`rs3`），并同步扩展**冒险检测**与 **Bypass 旁路网络**，通过 C 宏内联汇编接入 `bitnet.cpp`/`llama.cpp`（零编译器魔改）。
  3. **瓶颈转移与多核扩缩规律**：350M 模型上量化核耗时占比从 **55.47% 压到 4.40%**，按 Amdahl 定律将瓶颈转移至无硬件加速的 `vec_dot_f16`（占 91.15%）；且 4 线程加速比从 3.24× 降至 2.70×，说明算力卡点打通后多核开始撞向共享 DDR 带宽墙。

---


## [2026-12-25] 长上下文动态稀疏 Prefill 加速器（`arXiv:2602.20515` - FAST-Prefill on Alveo U280）

- **核心指标**：AMD Alveo U280（**175 MHz**，5.4 TOPS，W8A8）运行 Llama-3.2-1B/3B 与 Qwen2.5-1B（**4K–128K** 上下文，Batch=1），资源占用 **64.3% LUT (838k) / 47.3% FF / 55.8% BRAM / 95.0% URAM / 71.6% DSP (6,459)**；相比 Nvidia RTX A5000（222 TOPS），TTFT 提速 **1.5×–2.5×**，能效提升 **4.5×**。
- **面试速记 3 要点**：
  1. **如何用有限 LUT/BRAM 生成动态稀疏索引而不写爆片外？** SIGU 按块号升序长突发顺序读取 Key 块，常驻复用最后 128 个 Query $\hat{Q}$，在 BRAM 内边流边累加 Vertical/Slash/Pooled 得分，并用比较器树+前缀加法器做覆盖率 Top-k（淘汰 `argsort`），把 `~4 GB` 中间张量压成 **`~4 KB`**。
  2. **动态稀疏 KV Cache 怎么防 HBM 短突发与片上颠簸？** SAU 将调度从 Query-Major 反转为 **KV-Block-Major** 线性桶化 Job List；16 MB URAM 采用 **Liveness 驱动双层缓存**——用精确“剩余引用计数”实现**归零即逐出（Evict-on-Nil）**，并设 $T_{hot}=50\%$ 划分 Hot/Cold Tier 防颠簸，达到 **65% 命中率**（**2.5×** TTFT 收益），再用 Keyed Accumulation 原地累加乱序部分和。
  3. **DSP 见顶但 LUT 闲置 85% 怎么破？** Hybrid MPU 对 INT8 乘加实施 **4-bit Nibble 位平面分解**（拆为 4 个 `INT4×INT4` LUT 查找表 + 快速进位链累加），用闲置 LUT 额外搭出 **6 组 32×32** 脉动阵列与原有 6 组 DSP 阵列并行（共 12 组），延迟再提速 **1.8×**。

---



## [2026-12-26] 存内查表驱动的 1B+ LLM FPGA 加速器（`arXiv:2511.06174` - LUT-LLM on Alveo V80）

- **核心指标**：AMD Alveo V80（7 nm，**250 MHz**）部署 **Qwen 3 1.7B**（`G=512, v=2, c_a=64, c_w=16` Co-VQ + INT8 2D 表），资源占用 **52.7% LUT (1,358K) / 26.0% FF (1,204K) / 49.6% BRAM (1,071) / 23.2% URAM (448) / 45.5% DSP (4,930) / 80.2% CLB (258K)** + 40 HBM 通道（32 路 LUT 读 **250 GB/s**）；算术运算削减 **4×**；相对 AMD MI210 (INT8) 提速 **3.29×**、能效 **6.60×**；相对 NVIDIA A100 提速 **1.46× (FP16) / 1.21× (INT8) / 1.10× (INT4)**、能效 **3.05×–5.94×**；相对 Allo/InTAR/FlightLLM 分别快 **5.6×/1.9×/1.6×**。
- **面试速记 3 要点**：
  1. **为什么 Activation-only VQ 跑不动大模型 Decode？如何用 Co-VQ 破局？** 单侧激活 VQ 的 1D 查找表+码本大小是 FP16 权重的 **16×**，把线性层狠狠钉死在 Roofline 左侧访存墙；LUT-LLM 引入**激活-权重联合向量量化（Co-VQ）**，让每 $G=512$ 个权重向量共享一张 `64×16` 的 **INT8 2D 查找表**，既压低片外访存又省掉 W4A8 在线 FP 反量化，且 MMLU-Pro 仅比 SpinQuant 降 1.8% 均分。
  2. **BPCSU + 2D-PSum 如何消除查表延迟与扇出墙？** BPCSU 用免乘法 **$L_\infty$ 切比雪夫距离**构建 **16×4 dPE 阵列 + 2 级归约树**，按 HBM 带宽解析求解链长 $l=16$，将质心搜索延迟完全隐藏在 2D 表加载时间下；2D-PSum 单周期整行读出表项至 Row Register 并做**寄存器物理复制降扇出**，再按权重索引 MUX 展开做 SIMD 级联累加。
  3. **时空混合（Hybrid）流式架构**：LUTLinear **沿序列维顺序流水**（避免码本随隐藏维变化而反复重载），后接 **Dataflow Attention / SwiGLU / RMSNorm**（避免顺序架构占大块高分区 Score Buffer），一举省出 **14%** 片上缓冲给并发查表。

---



## [2026-12-28] 统一 MXFP4/BF16 微缩浮点点积引擎（`arXiv:2611.27323` - Cruella on Alveo U55C）

- **核心指标**：AMD Alveo U55C（16 nm，**185.4 MHz**，16 GB HBM2 @ 460 GB/s）部署 **8 × UDPU（16 Lanes）**，整卡仅占 **~33% LUT (661K) / ~26% DSP (2,328) / 915+ BRAM**；相比等吞吐分立方案省下 **23% DSP 与 36% LUT**；打满 **93%** 的 HBM 端口流率（**349–358 GB/s**），单 Batch 解码（512 上下文）相对 BF16 平均提速 **1.54×**（Llama-3.1-8B 达 **1.87× / 36.8 tok/s @ 67.4 W**）；每 Token 能耗仅相当于 NVIDIA A40（vLLM + Marlin，300 W）的 **0.50×–1.09×**（512 上下文平均省电 **1.75×**）。
- **面试速记 3 要点**：
  1. **为什么混合精度 LLM 解码不能用分立单元或全反量化？** 激活不耐 4-bit（Attention 用 MXFP4 长上下文暴跌 32–71 分），必须保留 BF16 KV Cache，导致 `BF16×BF16` 占 **56%–77%** 周期，分立单元一半时间闲置；全反量化又会让 LUT 暴涨 **3.18×**。Cruella 利用 `FP-FP` 乘加率恰好为 `MX-FP` **1/4** 的比例，让两者共享全套 DSP 与占 50% LUT 的归约累加流水线。
  2. **组内预对齐（$G=4$）+ 共享尺度解耦**：每 4 个 BF16 激活截断预对齐到最大指数转 **8-bit MXINT8**（截断比 RNE 省 40% LUT，PPL 变幅 ≤0.7%），4 路乘积整数预累加为 1 个组和，使两端送入归约树速率完全相同；MXFP4 的 **E8M0** 尺度偏置（127）与 BF16 一致，不进乘法器直接走指数加法器，最后仅在规格化前对组指数加 **+7** 补齐小数位差。
  3. **DSP48E2 双路打包与 BF16 位切片零开销复用**：`P=(A+D)*B+C` 中 `B` 喂 9b 共享激活，`A` 喂 Lane 0 5b 权重，`D` 喂 Lane 1 5b 权重左移 15 位；Lane 0 负积借位通过提前判定“非零且异号”延时对齐，由端口 **`C` 加 $2^{15}$** 在片内无气泡纠偏；`FP-FP` 模式把 9b BF16 权重尾数切成两个 5b 切片复用同一套打包 DSP（零新增 DSP）。

---


## [2026-12-31] 端侧三值 LLM 查表与 URAM 编排加速器（`arXiv:2510.15926` - TeLLMe v2 on KV260）

- **核心指标**：AMD Kria KV260（**250 MHz**，17.1 GB/s DDR 带宽，**4.8 W**）部署 **BitNet 0.73B（`W1.58-A8`）**（680M PL 端 + 49M Embedding/LM Head PS NEON `9 ms`），资源占用 **98,303 LUT (84%) / 136,721 FF (28%) / 98.5 BRAM (68%) / 60 URAM (94%) / 610 DSP (49%)**；达成 **143 tok/s Prefill / 25 tok/s Decode**（**5.2 TK/J 解码能效**，Intelligence/J 达 **0.407**），相比 Orin Nano（68.3 GB/s, 25 W）解码能效反超 **1.9×**，相比 ZCU102 LLaMAF/MEADOW 提速 **12.5×–16.7×**。
- **面试速记 3 要点**：
  1. **为什么 TLMM 宁可存全表（27 项）也不用对称半表（13 项）？** 当并发度高达 $T \times Q = 28 \times 16$ 路时，半表方案每路都要插入符号判别和条件取反逻辑，导致查找外围逻辑 **`LUT_LPL` 高达 25,643（总 LUT 35,200）**；用 `RAM32X1` 存全全部 $3^3=27$ 种部分和可把 `LUT_LPL` 压到 **6,329**，总 LUT 反降 **34%（23,082 LUT）**，比非查表基线省半。
  2. **WBMU 解析法贴合 72-bit URAM 架构**：取级联 $c_{\text{URAM}}=2$（144-bit 装 `T×B_idx = 28×5 = 140b`）、按端口循环分区 $Q/2=8$（总计 **48 块 URAM**）并用三维地址翻译统一 QKV/O/Up/Down 投影；靠 **HP0/HP1/HP3 三口并跑（768-bit/cycle）** 一拍打包 5 组权重索引 + 1 个 FP16 RMSNorm 权重。
  3. **逆序融合预填充注意力（RPA）如何兼顾省计算与 AXI 突发？** 借 Block=1 在线 Softmax 避免 $N\times N$ 得分矩阵落盘，并**预先逆序重排输入嵌入与 RoPE 索引**，让硬件全程沿用标准 **AXI 递增突发（INCR）** 从 $\mathbf{q}_N$ 逆序算到 $\mathbf{q}_1$，逐出无效下三角键值，将 128 序列延迟从 **14.3 ms 压到 7.6 ms**。

---


## [2026-12-31] Roofline 模型定量指导 FPGA AI 加速器设计（`roofline-bandwidth-wall`）

- **核心公式与铁律**：$P_{\text{attained}} = \min(P_{\text{peak}}, B_{\text{eff}} \times I)$，脊点 $I_{\text{ridge}} = P_{\text{peak}} / B_{\text{eff}}$，其中 $P_{\text{peak}} = N_{\text{DSP}} \times K_{\text{pack}} \times 2 \times f_{\text{clk}}$；GEMV（Decode Batch=1）计算强度 $I \approx 2/b_w$（1–4 OP/Byte）被锁死在 **Memory-Bound 斜坡**，而分块 GEMM（Prefill）因片上复用可达数十上百 OP/Byte 撞上 **Compute-Bound 屋顶**。
- **面试速记 3 要点**：
  1. **看图下药铁律**：$I < I_{\text{ridge}}$（访存受限）堆 DSP 零收益，必须压位宽（W4/1.58b）、做 BRAM/URAM Tiling 复用 + 算子融合消中间写回、扩 256/512b AXI 长突发 + 多 HP 口；$I \ge I_{\text{ridge}}$（算力受限）则靠 **DSP48E2 双路打包（$K_{\text{pack}}=2$）**、闲置 LUT 卸载（TLMM/Nibble）与保 `II=1` 抬高屋顶。
  2. **怎么保证真正在跑在 Roofline 包络线上而不是掉在半空？** 必须用 **独立 `m_axi` bundle + 长突发（`max_read_burst_length>=16`）+ Multi-Outstanding + 显式 Ping-Pong 双缓冲** 让 `load_tile` 与 `compute_tile` 在 Schedule Viewer 里完全水平重叠；同时用解析容量模型防止盲目扩 Tile 导致高扇出降频反伤 $P_{\text{peak}}$。
  3. **实测算力远低于理论 Roofline 的三层排障法**：① **HLS 报告/Co-Sim**：查是否退化为 `II>1` 或 Ping-Pong 串行台阶；② **Vivado ILA**：抓 `ARLEN`/`RLAST` 是否退化为短突发或总线争用；③ **Linux PS 侧**：用 `ftrace`/ILA 查两核启动间隙是否卡在高频 `ioctl`/大块 Cache Flush，改用 **SG-DMA 链或硬件命令队列**消弭调度墙。

---
