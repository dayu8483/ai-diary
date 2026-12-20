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
