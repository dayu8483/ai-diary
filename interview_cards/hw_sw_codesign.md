# ARM (Linux) + FPGA 异构软硬协同面试速记卡片

> 本文件由每日定时任务自动提炼追加，聚焦：**AXI-DMA 驱动、Cache 一致性、UIO vs 内核态驱动、PCIe/XDMA、OpenAMP/RPMsg、V4L2+FPGA 异构流水线**。

---

## [2026-12-20] Linux DMA 映射体系与 ARM-FPGA Cache 一致性排障（`linux-dma-cache-coherency`）

- **选型铁律**：
  - **BD 描述符环 / 小块双向状态区** → `dma_alloc_coherent()`（Non-Cacheable，免手动刷 Cache，但 CPU 大量读取极慢）；
  - **MB 级图像帧 / AI 张量缓冲区** → 流式 DMA（`dma_map_single`/`sg` + `dma_sync_single_for_{device,cpu}`）或 Cacheable `DMA-BUF`，保证 CPU 前后处理命中 L1/L2 Cache。
- **高频必杀追问**：
  1. **为什么 `DMA_FROM_DEVICE` 启动前和结束后都要管 Cache？** 启动前不清 Dirty Line，DMA 途中一旦触发 Cache Eviction 回写就会覆盖踩坏 FPGA 刚写进 DDR 的新数据；结束后再 Invalidate 是为了清掉 DMA 期间 ARM 投机预取（Speculative Prefetch）进来的旧数据。
  2. **为什么 DMA Buffer 必须按 64B（Cache Line）对齐？** 否则与相邻变量共用同一条 Cache Line，执行 Invalidate 时会连坐抹掉相邻变量的未落盘修改。
  3. **Zynq MPSoC `HPC` 硬件一致性不通查哪三处？** ① ILA 查 `AxCACHE=4'b1111` 且 `AxPROT[1]=1`（Non-Secure EL1 匹配）；② ATF/FSBL 中 CCI-400 Snoop 使能位；③ 设备树节点 `dma-coherent;` 属性。

---


## [2026-12-23] Zynq/MPSoC AXI-DMA Scatter-Gather 驱动设计与吞吐调优（`zynq-axi-dma-driver`）

- **架构铁律**：高速流式传输必开 **SG 模式**（独立 `M_AXI_SG` 读 DDR 中 **64B 对齐** 的循环 BD 链表），CPU 仅批量填充 BD 后 `wmb()` + 写 `TAILDESC` 门铃；Vivado 侧务必把 `Buffer Length` 从默认 14-bit（16KB）扩至 **23~26 bit（8~64MB）**，数据位宽升至 **128/256-bit**、Max Burst **64/256**。
- **高频必杀追问**：
  1. **中断合并（Interrupt Coalescing）怎么避免低帧率卡死？** 必须同时配 **`IRQThreshold`**（批量聚合数，降中断频率）与 **`IRQDelay`**（超时计时器），否则凑不够阈值时尾包永远不会触发完成回调。
  2. **写 `TAILDESC` 前为什么必须加 `wmb()`？** BD 在内存中可能先被 ARM 写缓冲/乱序滞留，若 `writel(TAILDESC)` 先到达 PL，DMA 引擎去 DDR 取 BD 会读到半残数据或旧 `Cmplt=1`，直接引发 `SGIntErr`/`SGDecErr`。
  3. **`S2MM_DMASR` 报 `Halted + DMAIntErr` 查哪三处？** ① PL 端 `AXIS_TLAST` 脉冲时机是否与 BD 期望字节数严格对齐（提前/滞后均炸）；② BD 长度是否超出 Vivado IP 的 `Buffer Length` 位宽；③ 拆包时是否误把中间 BD 设为 `EOF`。

---
