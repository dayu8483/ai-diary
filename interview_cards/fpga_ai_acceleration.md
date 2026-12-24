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
