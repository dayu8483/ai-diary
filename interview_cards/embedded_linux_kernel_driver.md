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


## [2026-12-24] 设备树 DTB 解析与 `platform_driver` `probe` 底层机制（`device-tree-platform-probe`）

- **核心链路**：U-Boot 经 `x0`/`r2` 传 DTB 物理基址 → `setup_arch()` 扫描内存与 `bootargs` → `unflatten_device_tree()` 展开为 `device_node` 树 → `of_platform_default_populate_init()` 实例化 `platform_device` → `platform_match()` 匹配 → `really_probe()` 自动执行 `pinctrl_bind_pins()` & `of_dma_configure_id()` → 驱动 `probe()`。
- **面试速记 4 连击**：
  1. **`platform_match()` 5 级优先级**：`driver_override` → **`of_match_table`（`compatible`）** → `acpi_match_table` → `id_table` → 同名字符串兜底；匹配成功后用 `of_device_get_match_data()` 取 IP 私有配置。
  2. **核心 API 防坑**：寄存器用 `devm_platform_ioremap_resource()`；中断**必须用 `platform_get_irq()`**（走 `irq_domain` 把 `hwirq` 映射为 `virq`）而非旧 `IORESOURCE_IRQ`；GPIO 用 `devm_gpiod_get()` 自动处理 `GPIO_ACTIVE_LOW` 逻辑反转。
  3. **`pinctrl` 与 `-EPROBE_DEFER` 时机**：`pinctrl_bind_pins()` 在驱动 `probe()` **之前**由 `really_probe()` 自动执行；若 pinmux 控制器未就绪或引脚冲突，驱动根本不会进入自己的 `probe()`。
  4. **无日志不进 `probe()` 秒级排障**：先查 `/sys/bus/platform/devices/`（检查父节点是否缺 `simple-bus` 或错把 I2C/SPI 子节点当平台设备）；再查 **`/sys/kernel/debug/devices_deferred`** 抓静默 `-EPROBE_DEFER`；最后用 `dtc -I fs /sys/firmware/devicetree/base` 反编译运行态设备树核对覆盖情况。

---


## [2026-12-25] Linux 中断子系统：GIC 分发、上半部与下半部选型（`interrupt-top-bottom-halves`）

- **核心链路**：FPGA PL `pl_ps_irq` (GIC SPI) → GIC Distributor 路由 → CPU 读 `IAR` 取 `hwirq` → `irq_domain` 映为 `virq` → `handle_fasteoi_irq` → 上半部 `handler`（微秒级确认，返回 `IRQ_WAKE_THREAD`）→ `irq/<virq>` 实时线程（`SCHED_FIFO=50`）安全持锁、清硬件中断、同步 DMA 并 `wake_up` 用户态。
- **面试速记 4 连击**：
  1. **四大下半部怎么选？** `Softirq`（不可睡眠、可多核并发、仅核心子系统静态用）；`Tasklet`（不可睡眠、单核串行、**已逐步弃用**）；`Workqueue`（`kworker` 进程可睡眠，适合非紧迫后台任务）；**`Threaded IRQ`（现代驱动首选，独占实时内核线程、可睡眠拿 `mutex`）**。
  2. **电平中断用 Threaded IRQ 必传什么标志？** 必须加 **`IRQF_ONESHOT`**！否则上半部返回 `IRQ_WAKE_THREAD` 并写 GIC `EOI` 后，高电平未清会导致 GIC 立即重入硬中断，瞬间引发无限中断风暴死机。
  3. **跨上下文加锁铁律**：只要自旋锁可能被 HardIRQ 访问，进程上下文必须用 **`spin_lock_irqsave()`**；中断上下文严禁 `mutex_lock`/`msleep`/`GFP_KERNEL`（防 `scheduling while atomic`），测试期必开 `CONFIG_PROVE_LOCKING (lockdep)`。
  4. **中断延迟毛刺怎么定量定位？** 软件侧用 `ftrace`（`irqsoff` tracer + `irq_handler_entry` → `sched_wakeup` → `sched_switch`）拆解硬中断延迟与线程调度延迟；软硬协同侧把 `pl_ps_irq` 与驱动入口翻转的 EMIO GPIO 同接 **Vivado ILA** 直测端到端微秒延迟。

---



## [2026-12-26] Linux 内核并发与同步原语对比与死锁排查（`kernel-concurrency-locking`）

- **核心定位**：围绕多核 SMP + 硬/软中断 + 内核抢占并发环境，按“**能否中断使用 / 能否睡眠 / 读写比**”精准选型 `atomic_t`、`spinlock_t`、`mutex` 与 **RCU**，并依托 `lockdep` + `irqsoff` + `lock_stat` 根治死锁与毛刺。
- **面试速记 4 连击**：
  1. **`spin_lock` vs `spin_lock_irqsave` 铁律**：只要锁会被硬中断（或软中断）访问，进程上下文**必须用 `spin_lock_irqsave()`** 关本地中断并保存 `flags`；否则进程持锁时被同核中断打断去抢同一把锁，瞬间同核死锁（Hard Lockup）。
  2. **`qspinlock` 为什么取代 `ticket_spinlock`？** `ticket` 全局轮询导致多核 Cache Line Bouncing（MESI 广播风暴）；`qspinlock`（基于 MCS）让每个竞争核在各自的 **Per-CPU 节点**上自旋，仅监听本地缓存行，彻底解决多核争用扩展性瓶颈（ARM64 依托 LSE/LL-SC）。
  3. **RCU 读端防坑与宽限期原理**：读端 `rcu_read_lock()` 仅禁抢占且**绝不能睡眠**，取指针必须用 **`rcu_dereference()`**（保证数据依赖屏障）；写端用 `rcu_assign_pointer()` 原子切换后，等所有 CPU 核都至少经历一次 **静止状态（QS：切换/用户态/Idle）** 即完成宽限期（`synchronize_rcu()` / `call_rcu()`），随后安全 `kfree` 旧内存。
  4. **死锁与长持锁工具链**：测试必开 **`CONFIG_PROVE_LOCKING`（`lockdep`）** 提前捕获 AB-BA 锁环与“关中断/开中断混用”隐患（配合 Pstore/Ramoops 留存看门狗复位前现场）；用 `ftrace (irqsoff)` 抓单次关中断最长调用栈，用 `/proc/lock_stat` 抓高争用锁并拆分或改无锁 `kfifo`。

---