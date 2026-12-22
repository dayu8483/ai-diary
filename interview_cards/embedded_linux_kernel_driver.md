# 嵌入式 Linux 内核与驱动面试速记卡片

> 本文件由每日定时任务自动提炼追加，聚焦：**设备树与驱动模型、中断与并发锁、虚拟内存与 CMA/DMA-BUF、系统启动与 PREEMPT_RT 实时性、内核崩溃排障**。

---


## [2026-12-22] CMA 连续内存分配器与 DMA-BUF 跨子系统零拷贝（`linux-cma-dmabuf-zerocopy`）

- **核心定位**：**CMA** 解决碎片化下大块物理连续内存分配与平时不闲置的矛盾（`reusable;` 可借给可移动页，用时 `migrate_pages()` 迁出）；**DMA-BUF** 解决 V4L2/FPGA/NPU/DRM 跨子系统免 `memcpy` 共享。
- **面试速记 4 连击**：
  1. **`reusable;` vs `no-map;`**：`reusable;`（CMA）空闲时可供 Page Cache/匿名页使用，但申请时迁移可能引发几十 ms 延迟抖动；`no-map;` 直接从系统线性映射剔除，零迁移延迟但永久占用内存。
  2. **为什么每个 Importer 必须单独 `attach` + `map_attachment`？** 不同外设的 `dma_mask`、`dma-ranges` 偏移及 SMMU/IOMMU 域各不相同，不能直接传裸物理/总线地址，必须由 Exporter 按 `attach->dev` 重新 `dma_map_sgtable()` 生成专属 `sg_table`（`dma_addr_t`）。
  3. **无 SG 的简单 FPGA DMA 防呆**：接到 DMA-BUF 后必须校验 `sgt->nents == 1`；用户态需从 `/dev/dma_heap/linux,cma` 分配物理连续缓冲，并配合 `DMA_BUF_IOCTL_SYNC` 维护 CPU Cache 一致性。
  4. **隐形内存泄漏怎么抓？** 直查 `/sys/kernel/debug/dma_buf/bufinfo`，核对未归零的 `count`（引用计数）、Exporter 名称与残留的 Attached Devices；延迟抖动查 `ftrace` 的 `cma:cma_alloc_*`。

---