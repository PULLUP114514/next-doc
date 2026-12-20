# D1s Linux 移植与驱动

srgncity 使用 Linux 7.3.9。排查时先对照[板级配置](../buildroot-next/board/rhodesisland/epass-next/linux.config)、[设备树](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/)和[内核补丁](../buildroot-next/board/rhodesisland/epass-next/patches/linux/)，再检查构建目录中 Linux 的完整 `.config`。修改与重建步骤见[构建工作区](workspace.md#修改内核或设备树)。

## 启动和显示交接

D1s 封装内有一块连续的 64 MiB DDR2，使用 FLATMEM。系统时钟中断走 SBI，设备树关闭 Timer 节点，保留 OpenSBI 所需的 CLINT。内核模块安装在 `/lib/modules/7.3.9-epass1`。

BOE 面板和 sun4i DRM 驱动内建。DSI 使用 mixer → TCON 路由，TCON TOP 在探测时注册时钟。首级通过设备树交接 C8 索引帧缓冲和调色板。首张 YUV 视频帧就绪后，DE2 将启动画面叠在视频上，用 18 次刷新淡出。先就绪的原生界面也可直接接管。切换到原生缓冲后回收 904 KiB 启动帧缓冲。涉及交接的改动需要核对首级、boot 和 rootfs 的配套版本。

视频引擎的 MBUS QoS 在正常启动时由首级设为 3。data 卷的 UBIFS 使用 `bulk_read` 加快连续读。用户态通过 DRM/KMS、V4L2 m2m、TinyALSA 和 USB gadget configfs 使用板级驱动。musl 的 XTheadVector 字符串实现按 4 KiB 页做向量搜索，拷贝使用 e8/m4。

## SPI1 NAND

[补丁 0060](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0060-mtd-spinand-heyangtek-hyf2gq4u.patch)在 Linux 7.3.9 的 HeYangTek 驱动中加入 HYF2GQ4UAACAE 和 HYF2GQ4UADCAE。两种封装都用 `9F 00` 读取 `C9 52`。共 2048 块，每块 64 页，每页 2048 字节数据和 128 字节 OOB。每 512 字节由片内 ECC 纠正最多 14 位。OOB 每组含 8 字节元数据和 24 字节校验码，共四组，首组前两个字节保留给坏块标记。原有 `C9 21` 的 64 字节 OOB 布局保持不变。[规格书第 31–34 页](https://img.eecart.com/dev/file/part/spec/HYF2GQ4UAACAE-HeYangTek.pdf#page=31)

两种器件都用状态寄存器 C0 的位 5、4 表示 ECC 结果。`00` 无错误，`01` 已纠正但没有精确位数，按纠错强度的一半上报，`10` 不可纠正，`11` 已纠正且达到上限。

HYF2GQ4U 的 SPI1 频率上限为 75 MHz。[首级交接](boot-and-images.md#镜像与分区如何对应)按 `C9 52` 识别型号，交接上限为 75 MHz 时在 `flash@0` 添加 `allwinner,spi-one-cycle-at-75mhz`。[补丁 0062](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0062-spi-sun6i-hyf2gq4u-sample.patch)让普通传输和 SPI-MEM 共用此设置。仅带标记的设备在实际时钟为 75 MHz 时使用一周期延迟（SDM=0、SDC=1、SDC1=0），保留四线读取。其他器件即使分频到 75 MHz 也不改变采样。更新时需同时安装配套 BMC 和 boot 镜像。

首级及[Linux SPI 控制器](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0065-spi-retry-clock-errors.patch)调频失败时终止本次传输。即使下次请求同样的频率，也会重新设置时钟。首级随 BMC 应用更新，内核随 `boot` 更新。

[补丁 0061](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0061-power-supply-epass-boot-grow.patch)允许 preinit 通过 `/sys/class/power_supply/epass-bmc/bmc_control` 发送 `boot-grow-start` 和 `boot-grow-done`，仅在[旧用户卷迁移](boot-and-images.md#已有用户卷自动扩容)时调整 APP READY 等待时间，不改变 READY 状态。

## 内核体积与加固

内核保留 kallsyms。initrd 和解压器、perf、RISC-V IOMMU、多余的 cpufreq
governor、未接设备树的 i2c-gpio / gpio regulator / power-reset / mailbox，
以及没有调用方的 RSA、AES、GCM 等算法已从 `linux.config` 去掉。zram 默认使用 LZO-RLE，UBIFS 支持 LZO。重启走 OpenSBI 的 SBI reset。

板端 `/etc/init.d/S00zram start` 只有在交换设备启用后才调整 `swappiness`。失败时检查 `/proc/swaps` 和内核日志，排障后重新执行。脚本可重置未启用的半初始化设备，已经启用的交换设备会继续使用。

内核关闭栈保护和函数入口的自动变量清零。用户态关闭
`-fstack-protector-strong`、PIE 和 full RELRO。musl 不启用 FORTIFY。
产品配置关闭 `BR2_TARGET_ROOTFS_CPIO`，防止 Buildroot 配置内核时重新打开 initrd。改动加固选项后需重编用户态程序。

## IOMMU 与 CMA

`CONFIG_SUNXI_IOMMU=y`，`CONFIG_CMA_SIZE_MBYTES=0`，启动参数指定 `cma=0`。板级配置让 DE、Cedrus 与 G2D 通过 IOMMU 访问 DMA 缓冲，CMA 预留设为 0。
srgnboot 将启动画面的帧缓冲交给 Linux，并为它保留 IOMMU 恒等映射。
没有启动画面时，由 Linux 初始化显示。
「快速上手」的设备自检显示 CMA 和显示引擎的 IOMMU 状态。CMA 为 0 且显示引擎
未使用 IOMMU 地址转换时会告警。

[补丁 0038](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0038-iommu-sunxi-keep-shared-L2-tables-and-flush-high-IOVAs.patch)修正 32 位 IOVA 高地址区的缓存失效范围回绕，并在局部解除映射时保留其他缓冲仍在使用的二级页表。

[IOMMU 刷新超时](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0064-iommu-propagate-invalidation-timeouts.patch)会使新映射失败。严格 DMA 路径保留未能解除的地址，连续故障可能耗尽可用地址。出现对应内核报错时，先排查超时原因再重启设备。

## 核心 / 系统

| IP | 手册 | Linux | 用户态 |
| -------------- | ------------------------------------------ | ---------------------------- | ------------------- |
| C906 | RV64GC，32KB I/D | `THEAD_C906`，xtheadvector | `-mtune=thead-c906` |
| BROM | SD / eMMC / SPI NOR / SPI NAND 启动，USB 强制升级 | — | xfel |
| DRAMC | 封装内 64MB DDR2，最高 533 MHz | `memory@40000000` | — |
| CCU | 8 PLL，门控/复位 | mainline `sun20i-d1-ccu` | — |
| PLIC | ≤256 源，32 级优先级 | `thead,c900-plic` | — |
| CLINT | M-mode 定时器 / IPI | OpenSBI 使用 | — |
| DMAC | 16 通道 | `sun6i-dma` | — |
| THS | CPU 热传感器 ±3°C | `sun8i-thermal` + cpufreq 降温 | — |
| 片内 LDOA/B | 1.8V IO / DRAM | — | — |
| RTC | 日时分秒、定时唤醒、掉电保持寄存器 | `rtc-sun6i` | — |
| Timer0/1 + AVS | 32-bit 递减；AVS 音视频同步 | 节点强制 `disabled` | — |
| HSTimer0/1 | 56-bit，跟 AHB 同步 | 未启用 | — |
| WDT | 系统复位 | `sunxi-wdt` | 无喂狗守护 |
| IOMMU | VE / CSI / DE / G2D / DI 地址转换，可独立 bypass | `sunxi-iommu`，DE、Cedrus、G2D 启用 | — |
| SID / eFuse | 2 Kbit | `nvmem-sunxi-sid` | — |

## 显示 / 视频

| IP | 手册 | Linux | 用户态 |
| --------- | ---------------------------------------------------------- | ------------------------------------------- | ----------------------------- |
| DE | 最大 2048²，主显两通道各 4 overlay，辅显一通道 | `sun4i-drm`：4 UI overlay + C8 + `drm_panic` | libdrm / LVGL |
| TCON LCD | RGB 1080p60 / LVDS 双链路 / i8080 / BT656 | `sun4i-tcon` | — |
| MIPI DSI | DSI v1.01，4 lane，RGB888/666/565 | `sun6i-mipi-dsi` + `phy-sun6i-mipi-dphy` | — |
| TCON TV | TV 时序 | 未启用 | — |
| TVE | 1 路 CVBS OUT，NTSC/PAL | 未启用 | — |
| DI | YUV420/422 去隔行，最大 2048×1280 | 未编 | — |
| G2D 旋转 | 翻转 / 0 / 90 / 180 / 270 | `sun8i-rotate` @ G2D+0x28000 | `/dev/video*` m2m，`rot-probe` |
| G2D mixer | BitBlit / StretchBlit / Porter-Duff | sun8i-rotate 共用 TOP、IRQ 和时钟 | V4L2 私有同步提交 |
| VE 解码 | H.265/H.264/H.263/MPEG-4/2/1/Xvid/Spark/VC-1/MJPEG，1080p60 | cedrus，跳过 VE SRAM，非 tiled NV12 | srgnvdec / cedrus-probe |
| VE 编码 | JPEG/MJPEG 1080p60 | Cedrus 仅解码 | 无 |
| CSI | 8-bit RAW/YUV，BT656/BT601 | 未编 `sun6i-csi` | — |
| TVD | 2 路 CVBS IN，1 路解码 | 无 | — |

板端运行 `cedrus-probe` 后，若格式协商失败或驱动替换了请求格式，程序会保留各布局的诊断输出并返回 1。`rot-probe` 设置失败返回 1，硬件异常、方向或色度未知、数据导出不完整时返回 2。自动检查需同时核对退出状态和诊断输出。

## 存储

| IP | 手册 | Linux | 用户态 |
| -------------- | -------------------------------------- | --------------------- | --- |
| SMHC0/1/2 | SD 3.0 / SDIO 3.0 / eMMC 5.0，三套控制器同一驱动 | `sunxi-mmc`，板上 mmc0 以 `broken-cd` 轮询插卡 | `sdmount`、`/sd` |
| SPI0 | D1s 主机对接 C3 | `spi-sun6i`、`epass,bmc` | `epnbmc`、`epnfiles` |
| SPI1（SPI 模式） | 标准/双线/四线，Mode0–3 | `spi-sun6i`、SPI NAND、MTD、UBI、UBIFS | `/rom`、`/overlay` |
| SPI1 DBI | Type-C 3/4 线，RGB 屏 | 未做 | — |

### 检查运行时的 NAND 与用户卷

[板级 DTS](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/epass-next.dtsi)以 128 MiB NAND 和 100 MHz 上限为基准。[srgnboot](../packages/srgnboot/payload.c) 在内存中按识别结果修正 `flash@0` 下的频率上限与最后一个分区的长度。大容量板显示空间偏小时，先在 D1s 上只读检查运行时设备树和 MTD，再看 UBI 与文件系统。

```sh
flash=/proc/device-tree/soc/spi@4026000/flash@0
hexdump -C "$flash/spi-max-frequency"
hexdump -C "$flash/partitions/partition@2740000/reg"
if [ -e "$flash/allwinner,spi-one-cycle-at-75mhz" ]; then
    echo 'HYF2GQ4U one-cycle sampling at 75 MHz'
fi
cat /proc/mtd
ubi=/sys/class/ubi/ubi1
for attr in mtd_num ro_mode eraseblock_size total_eraseblocks avail_eraseblocks volumes_count; do
    echo "$attr=$(cat "$ubi/$attr")"
done
for vol in "${ubi}_"*; do
    [ -f "$vol/name" ] || continue
    echo "$vol $(cat "$vol/name") reserved_ebs=$(cat "$vol/reserved_ebs")"
done
df -h /overlay
dmesg | grep -Ei 'spi-nand|ubi[01]|ubifs|preinit'
```

- **分区大小**。设备树的 `reg` 是两个大端 32 位数，起点为 `0x02740000`。128、256、512 MiB 对应的 data 长度分别是 `0x058c0000`、`0x0d8c0000`、`0x1d8c0000`。对照 `/proc/mtd` 的 `data` 行和 `ubi1/mtd_num`。若大容量板仍用基准长度，先核对正常启动时 BMC 内嵌的首级。[芯片型号与总线时序](hardware-and-firmware.md#spi1-系统-nand)
- **频率上限**。`spi-max-frequency` 不能单独证明实际时钟。HYF2GQ4U 的采样标记及生效条件见 [SPI1 NAND](#spi1-nand)。
- **卷和文件系统**。`avail_eraseblocks` 是尚未分给卷的逻辑块数，`df` 显示卷内的文件系统空间。按卷名找 `rootfs_data`，复制迁移后卷编号可能变化。若分区已变大而卷仍小，查[用户卷扩容条件](boot-and-images.md#已有用户卷自动扩容)及 `preinit` 日志。
- **无线写入扩列图**。`/dispimg` 与 `/overlay/persist/dispimg` 指向同一目录。[epnfiles](../buildroot-next/board/rhodesisland/epass-next/src/epnfiles_dispimg.h) 为该卷保留 5 MiB 余量。覆盖时须先容纳完整新图，不能提前扣除旧图占用。即使 `df` 显示仍有剩余，按块取整后的写入也可能返回 `ENOSPC`（28）。[容量检查与测试](../buildroot-next/package/epass-tools/README.md)

### 无线文件管理

管理器分页读取时，增删目录项、换卡或替换目录都可能让翻页失效。遇到“目录已变化”，回到第一页重新加载整个列表，重新选定需要操作的文件。上传同名文件前若原件已经变化，请刷新并重新确认覆盖。取消上传后不能续写原暂存件，必要时先等设备清理再新建上传。

应用清单由包管理器、启动脚本和文件服务配合发布。升级时应一起更新这三项。管理器从固定入口读取当前清单，发布失败时仍能读取上一套清单和图标。

### SD 卡格式化与换卡

NAND 启动后，板端运行 `sdmount mount` 可补建已挂载卡的 `app` 和 `assets` 目录。热插拔后若主界面尚未就绪，后台先刷新应用清单，再重试通知。[epassctl](../buildroot-next/package/epassctl/0001-bound-ipc-wait.patch) 的本地连接、发送和接收分别限时 2 秒。超时返回非零，请确认主界面已启动后再重试。

旧版 SD 启动分区处理只在最后一个独立的 `root=` 参数为 `/dev/mmcblk0p2`，且 `/` 或 `/rom` 确实来自该分区时启用。分区布局与预期不符时停止初始化共享区。

[主程序](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/system/sd_format.c)在进入确认页时读取内核的磁盘序号，确认后复核并获取 `/var/run/sdmount.lock`。重新插拔、换卡、取不到序号或挂载锁被占用时，退出维护页，核对卡后再进入确认。维护页退出时释放挂载锁和热插拔保护。

主程序将 `--epass-diskseq` 传给 [BusyBox fdisk](../buildroot-next/board/rhodesisland/epass-next/patches/busybox/0001-check-disk-generation-before-formatting.patch) 和 [dosfstools mkfs.fat](../buildroot-next/board/rhodesisland/epass-next/patches/dosfstools/0001-check-disk-generation-before-formatting.patch)。两个工具对实际打开的写入描述符执行 `BLKGETDISKSEQ`，因此需要随主程序配套部署。旧工具不支持该参数会报错。分区操作开始后拔卡，原卡可能已被部分改写，停止操作无法回滚。

## USB / 网络

| IP | 手册 | Linux | 用户态 |
| --------- | ----------------------------------- | -------------------------- | ------------------ |
| USB0 DRD | HS/FS/LS，EHCI/OHCI 主机或 11 端点 gadget | musb sunxi + 厂修 eFuse trim | configfs ACM / FFS |
| USB1 HOST | 独立 EHCI + OHCI | 主线有 EHCI/OHCI，本树没编 | 无 |
| EMAC | 10/100/1000，RGMII/RMII，MDIO | 未编 `sun8i-emac` | 无协议栈 |

## 音频

| IP | 手册 | Linux | 用户态 |
| --------------- | -------------------------------- | ---------------------------------------- | -------- |
| Audio Codec DAC | 双 DAC 16/20 bit，8–192 kHz，立体声 HP | `sun4i-codec` + `sun20i-d1-codec-analog` | tinyalsa |
| Audio Codec ADC | 五路 ADC，MIC / LINEIN / FMIN | 捕获路径随补丁带过来，标 incomplete | 未用 |
| I2S1 / I2S2 | I2S/PCM/TDM，最多 16 ch @ 48 kHz | 未启用 | — |
| DMIC | 最多 8 路 PDM，8–48 kHz | 未启用 | — |
| OWA | S/PDIF TX+RX，IEC-60958/61937 | 未启用 | — |

## 接口

| IP | 手册 | Linux | 用户态 |
| ------- | --------------------------------------- | ---------------------- | ---------- |
| UART0–5 | 6 路 16550；UART1/2/3 可 4 线 | `8250_dw`，`NR_UARTS=6` | getty |
| TWI0–3 | 4 路 I2C，100/400 kbit/s，主从 | `i2c-mv64xxx` | — |
| PWM0–7 | 8 路，互补对、死区、捕获 | `pwm-sun20i` | — |
| PIO | PB–PG，中断、复用 | `sun20i-d1-pinctrl` | — |
| GPADC | 1 通道 12-bit SAR，最高 1 MHz | 节点保持 disabled | — |
| TPADC | 4 线电阻屏 + 最多 4 路 Aux ADC | 未启用 | — |
| LEDC | 智能灯带，最多 1024 颗 | 未启用 | — |
| CIR RX | NEC 红外接收 | 未启用 | — |
| CIR TX | 任意波形 + 载波 | 未启用 | — |
| CE | AES/DES/TDES、SHA/MD5/HMAC、RSA、PRNG/TRNG | `CONFIG_CRYPTO_HW` 关闭 | 软件 AES/SHA |
