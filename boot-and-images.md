# 从上电到主界面

ePass Next（srgncity）正常上电依次运行 **D1s BootROM → srgnboot → OpenSBI → Linux → /preinit → BusyBox init → 主程序**。正常启动和无线系统 OTA 使用 ESP32-C3 上 BMC 应用内嵌的首级。USB DFU 则由主机从本次镜像目录注入首级，两者可能版本不同。构建版本由 [epass_next_defconfig](../buildroot-next/configs/epass_next_defconfig) 指定，当前为 Linux 7.3.9、OpenSBI 1.9。镜像脚本使用 Buildroot 传入的内核源码目录编译板级设备树并校验 CH32 协议头。

Buildroot [系统版本](../buildroot-next/board/rhodesisland/epass-next/release-version)为 `2026.12.20.2`。下文按两种源码来源区分启动行为。两项 [local.mk 覆盖](workspace.md#联调首级和-bmc)可分别设置，实际镜像可能混用两列。

| 组件 | 配方锁定版 | 本次核对的本地联调版 |
| --- | --- | --- |
| [srgnboot](../buildroot-next/package/srgnboot/srgnboot.mk) | `bf4802c`，支持多容量 NAND 和 HYF2GQ4U 采样设置 | [`feedf36`](../packages/srgnboot/)，增加充电转开机确认、中断清理、rootfs 最低好块数检查和 SPI 调频失败检查 |
| [bmc_fw](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk) | `6e872cc`，支持用户卷迁移等待窗口 | [`17eebed` 及工作树修改](../packages/bmc_fw/)，更新启动计数、关机重试和分区升级保护 |

核对已有产物时，将 `output/images/esp/manifest.json` 的 `srgnboot_sha256` 与 `output/images/srgnboot.bin` 的 SHA-256 对照。清单的 `source_revision` 指向 BMC 源码。覆盖构建时 `source_url` 为 `local-override`，另看 `source_dirty` 与 `source_tree_sha256`。无 Git 元数据时提交和修改状态为空，仍有源码摘要。安装及发布时还会核对应用描述、版本和 `app_elf_sha256`。[镜像与内嵌固件检查](../buildroot-next/package/epass-bmc-firmware/build.py)

## 更新 BMC 内嵌的救援首级

修改桥或救援首级后先运行 `make uopbridge-rebuild`，再运行 `make epass-bmc-firmware`。恢复桥、正常首级或触控镜像重新安装后，BMC 会在下次构建重新嵌入对应文件。安装和整包发布会检查救援首级的头部、校验和以及 BMC 中的实际内容。发现旧镜像时先重新构建，保留上一套已通过校验的产物。

清单的 `recovery_spl_sha256` 对应 `output/images/uopbridge/d1s-recovery-spl.bin`。从没有该字段的旧构建目录升级时，先运行一次 `make epass-bmc-firmware-rebuild`。

## 从哪个存储器启动

1. BMC 在 D1s 的 SPI0 上模拟启动 NAND，BootROM 从中读取 eGON 镜像到 SRAM。镜像中的 `srgnboot.bin` 由 Buildroot 构建，并在编译 BMC 应用时嵌入。改了首级后，要重建 `srgnboot` 和 `epass-bmc-firmware` 并更新 BMC，设备下次上电才会使用新代码。[BMC 打包依赖](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk) · [首级入口](../packages/srgnboot/main.c)
2. BMC 将固件平台和 NVS 中的型号写入 eGON 首页，BootROM 随首级一起读入 SRAM。srgnboot 初始化 DDR，先检查 BMC 维护请求，再判断是否进入[关机充电](#关机充电)。普通启动才初始化 SPI1 物理 NAND，并按 srgncity 配置点亮 BOE 面板。直接由 FEL 注入时使用通用型号 `ArkEPassNext`。
3. 首级在面板唤醒期间预读最多 768 KiB 内核 FIT。随后按内置版本和摘要检查 CH32，按需经 SPI0 从 BMC 获取触控固件并更新。从 `boot` 分区头部的 `dtbs.itb` 加载唯一节点 `fdt-srgncity`，核对根属性 `srgn,platform`，按实际 NAND 修正 SPI1 频率上限和 data 长度，处理启动画面交接并将实际型号写入根节点的 `model`。再从 `opensbi` 分区装入 OpenSBI，从 `boot` 分区内偏移 1 MiB 处读完内核 FIT，校验后将 Linux 解压到 `0x40200000`。首级把设备树及下一阶段入口交给 OpenSBI，由它进入 Linux。已点亮的屏幕通过设备树交接，到原生 DRM 图层就绪时切换。[设备树打包](../buildroot-next/board/rhodesisland/epass-next/scripts/mkdt.sh) · [载荷读取](../packages/srgnboot/payload.c) · [首级与显示交接](../packages/srgnboot/README.md)
4. 正常启动的内核参数来自平台设备树的 `/chosen/bootargs`。内核按 `ubi.mtd` 顺序附接 rootfs 和 data，以只读方式挂载 `ubi0:rootfs`，执行 `init=/preinit`。[正常启动的设备树](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/epass-next.dtsi)

## 关机充电

本节适用于同时包含[关机唤醒](../packages/bmc_fw/main/bmc_sleep.c)和[首级充电显示](../packages/srgnboot/charge.c)的 BMC 应用。已具备配套深睡 bootloader 和 READY 协议的设备，可[只更新 BMC 应用](flashing.md#只更新-bmc-应用)。首次启用深睡时需通过 USB 同时更新 ESP bootloader。若 `power-status` 报 `sleep=bootloader_required`，先核对 bootloader 版本。

| 在通行证上的操作 | 设备行为 |
| --- | --- |
| 关机后插入外电 | C3 确认外电从无到有，给 D1s 上电。首级初始化 DDR、检查维护请求后直接绘制电量，跳过开机图、物理 NAND 和 Linux。 |
| 插着线关机或充电画面已熄灭 | 持续供电不会反复亮屏。短按电源键可再看电量。 |
| 充电画面亮起后短按 | 松手后重新计时 10 秒。 |
| 亮屏后等待 10 秒或拔线后连续检测到放电 2.5 秒 | 松键状态下首级灭屏并请求关机。C3 接受后留出 300 ms 回应，再尝试停网断电。电量读数无效不会当作拔线。 |
| 充电画面中长按电源键满 1.5 秒 | 按满后即可松手。首级从 XRGB8888 充电画面切换到 C8 开机画面，切换时短暂灭背光，D1s 不复位。 |

仅本轮启动的 BI01 文本追加独立一行 `charge=1`。首级只在 BMC 引导时消费该字段，保留原始 `srgn,bootinfo`，不改 NVS、`extracmd` 或 Linux 的 `bootargs`。充电时 UI1 交替扫描两块 XRGB8888 帧缓冲，首帧完成后才开背光。首级每 250 ms 发送带 `CHRG` 的 GET，刷新 C3 的 30 秒超时。关屏时用普通 GET 取得本轮启动标识 epoch，再发 `CHARGE_DONE`（op 9）。应答丢失时只在同一 epoch 重试。一旦接受，重发或 D1s 自行复位都不会推迟断电。只显示电量时不发 APP READY，保留启动失败计数。[SPI0 请求](../packages/srgnboot/maintenance.c) · [C3 运行期处理](../packages/bmc_fw/main/bmc_runtime.c)

长按转开机时，首级尽量保持 DSI 连接。**联调版 srgnboot** 还会检查 PLIC 的 LCD0 中断（106）。若仍挂起，先[停止扫描](../packages/srgnboot/boot-common/recovery/display.c)，在 M 模式只使能该路并完成应答，随后恢复中断配置。若重试 16 次仍挂起或收到意外中断号，首级报告开机画面不可用，打印 `FALCON charge-tcon-irq` 并停止本次引导。通过检查才会打印 `FALCON charge-to-boot`。[DrainChargeTcon](../packages/srgnboot/charge.c)

C3 首次收到本轮有效的 `boot-screen-lit` 或 `boot-screen-unavailable` 后，撤销充电超时，拒绝迟到的充电关机请求，开始等待普通启动的 30 秒 READY。**锁定版首级**未收到确认时再试一次，仍失败会打印 `bmc-screen-unacknowledged` 并继续。**联调版首级**每隔 50 ms 重试，合计最多 8 次，须确认后才检查触控并装载 FIT。全部失败时打印 `FALCON charge-handoff` 并停止。如果 C3 已收到上报，等待 READY 超时后重试启动。如果一次也没收到，按最后的充电心跳期限关机。[上报与重试](../packages/srgnboot/main.c) · [验收步骤](testing.md#关机充电)

纯电池开机时，开机图亮起后即可松键。首级已报告无法点屏时，按满 1 秒可松键。过早松键会取消启动。持续按满 5 秒进入齿轮救援。充电画面长按转开机后，先松键再发起下一次长按。

## BMC 启动信息

eGON 偏移 `0x78` 是标识 `BI01`，随后的小端 32 位长度为 768。从 `0x80` 开始存放 UTF-8 文本，每行一个 `key=value`，以 NUL 结束，余下补零。原始镜像将该区域置零。完整文本通过 `/chosen/srgn,bootinfo` 传给 Linux。启动使用 `platform=srgncity`、`model`、`verbose` 和可选的 `extracmd`。型号只参与显示。硬件型号和用户给设备取的别名独立。BMC 还提供 `bmc_ble_mac`、`bmc_sta_mac`、`bmc_chip`、`bmc_version`、`bmc_idf_version`。BLE MAC 对应管理器使用的设备身份。

BMC 启动时生成一次配置和小端 32 位累加和。没有自定义图时，用基础镜像校验和加上配置累加和；有图时，同时计入 Logo 的已缓存累加和、头部长度变化和对齐后的 eGON 长度。BootROM 从同一次读取取得配置、Logo 和校验和。SPI0 模拟 NAND 的前六个虚拟副本提供带图首级，最后两个提供裸首级，供 ROM 在前面的副本无法通过校验时继续启动。Linux 的根文件系统参数随系统设备树更新，srgnboot 只追加 `extracmd`。[BMC 生成配置](../packages/bmc_fw/main/bootinfo.c) · [Logo 合成](../packages/bmc_fw/main/boot_logo.c)

自定义 Logo 的 gzip 资产由 256 项小端 ARGB8888 调色板和 480×480 C8 索引组成。联调版 BMC 上电时还会复核最新记录对应的压缩数据 CRC32，失败时本轮使用并报告默认图，保留原记录。电脑端可用 `epntool logo encode --max-bytes` 指定离线预算，`logo set` 接收普通图片时使用设备回复的 `capacity`。编码器按实际 gzip 大小选取色数和采样分辨率，极紧的容量可退化成纯色。[命令和格式](../buildroot-next/package/epntool/README.md#开机-logo)

在 Linux 上查看 `cat /proc/device-tree/chosen/srgn,bootinfo`。用 `epnbmc control 'bootinfo-set extracmd=loglevel=7'` 或 `epnbmc control 'bootinfo-set verbose=2'` 写入本机 BMC 的 NVS。用 `epnbmc control 'bootinfo-set verbose='` 恢复默认值 1。配置在 BMC 下次重新启动时生效，单独重启 D1s 会继续使用当前缓存。

BOE 启动画面的 0 档只显示居中 Logo，缺图时显示 `ePASS next`。1 档依次显示 SoC efuse、触控 Chip ID 和 UID、BMC 参数、FIT 和跳转地址。2 档从 chip 行开始滚动，触控标识在读取完成后追加到日志，后续包含 OpenSBI 的平台、域和 HART 输出，以及内核控制台级别允许的 printk。日志可以覆盖中间的图，顶部品牌和底部进度条始终留在窗口以外。内核启用屏幕 console 时从 printk 缓冲回放早期消息，在原生 DRM 首个可见图层接管前停止写屏。

启动画面底部四段进度依次对应首级加载 FIT、OpenSBI 完成平台初始化、Linux 进入核心初始化、内核装入 PID 1。视频和原生界面的接管见[显示交接](linux.md#启动和显示交接)。

srgnboot 通过 `/chosen/srgn,touch-signature` 将触控标识交给 Linux，内容为 8 位十六进制 Chip ID 和 24 位十六进制 UID 拼接成的字符串。每个寄存器按 8 位十六进制数输出。读取失败时省略该属性，开机继续。

在通行证上打开「设置 → 显示与外观 → 启动选项」，可选择「仅显示 Logo」「标准信息」（默认）或「滚动日志」。左右滑动选择，轻触写入 BMC，长按取消。设置页同时标出本次开机实际使用的档位。关机再开机后应用新档位。

## 根文件系统与用户数据

当前 Buildroot 工作树的 [package-root.py](../buildroot-next/board/rhodesisland/epass-next/scripts/package-root.py) 在组装只读镜像前检查 `/dev`、`/proc`、`/sys`、`/overlay`、`/newroot`、`/rom`、`/root`、`/assets`、`/dispimg` 和 `/app` 都是目录，拒绝缺失项和符号链接。若看到 `invalid or missing /preinit mount point`，先检查[板级 overlay](../buildroot-next/board/rhodesisland/epass-next/overlay/) 下 `overlay/`、`newroot/`、`rom/`、`assets/` 和 `dispimg/` 的 `.empty` 占位文件。它们让源码保留空目录，Buildroot 复制目录时会排除占位文件。

[preinit](../buildroot-next/board/rhodesisland/epass-next/overlay/preinit) 临时挂载 sysfs，确认 `ubi1` 对应 data 分区后，在 `/overlay` 挂载 `ubi1:rootfs_data`。只有卷数为零时才直接创建用户卷。data 不可用或已有用户卷无法挂载时保留数据并停止启动，由 BMC 接管救援。`/.factory_reset` 触发下一次启动的显式出厂清理，清除 NAND 上的设置、用户文件、包与隔离内容，不改 SD。

[主程序](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/system/factory_reset.c)创建、同步、关闭临时文件并成功改名为 `/.factory_reset` 后，才请求清除 BMC 配对等数据。若已提示「恢复出厂已排定」，即使没有立即重启也不要再写入需保留的文件。下一次启动时，`epass-layout` 先同步 `/overlay/.resetting`，清理完成后再移除它。清理中断后会继续执行。[存储与启动故障处理](../buildroot-next/board/rhodesisland/epass-next/storage-recovery.md)

### 已有用户卷自动扩容

更换大容量 NAND 或启用完整 data 分区后，需配套更新 BMC、boot 和 rootfs。普通系统更新保留 data，首次开机请保持供电。已有数据必须可读，扩容不会跨芯片搬运数据。挂载 overlay 前，[epass-grow-data](../buildroot-next/board/rhodesisland/epass-next/overlay/usr/sbin/epass-grow-data) 根据 UBI 实际可分配的块数处理，保留坏块储备。

有空闲逻辑块或检测到两个卷时，`preinit` 调用扩容脚本。脚本检查 UBI 可写、最小 I/O 为 2048 字节、逻辑擦除块为 126976 字节，并核对源卷为动态卷，`corrupted` 和 `upd_marker` 均为 0。

- 若只有一个卷且 UBIFS 超级块的 `max_leb_cnt` 足以覆盖目标，先只读挂载检查，再卸载并用 `ubirsvol` 增大卷，随后读写挂载时由 UBIFS 扩展文件系统。
- 旧内核就地格式化的 UBIFS 通常把上限设为初始卷大小。此时在空闲块里创建以源文件系统 UUID 命名的临时卷，用 [`epass-tools` 提供的空 UBIFS 镜像](../buildroot-next/package/epass-tools/epass-tools.mk)预留 4096 个逻辑擦除块的增长上限。原卷只读，复制全部目录、权限、硬链接、特殊文件和扩展属性。卸载并只读重挂临时卷，用 rsync 校验文件内容与元数据。无差异才通过 `ubirename` 原子改名替换 `rootfs_data`，再将释放的空间并入新卷。
- 临时卷需要至少与原卷等量的空闲块。有其他用途的卷、空间不足、BMC 拒绝延时、复制或校验失败时不替换原卷。切换前中断，下次启动从原卷重新复制。切换后中断，已校验的新卷使用原名，下次按原地扩容路径继续。没有空闲块和待续迁移时，直接挂载。

临时卷名为 `epass-grow-<源卷 UUID>`，所需空闲块按原卷的 `reserved_ebs` 计算。若已存在第二个卷，只复用名称和卷属性都匹配的暂存卷。复制前经 [Linux 的 BMC 控制接口](linux.md#spi1-nand) 发送 `boot-grow-start`，退出时尝试发送 `boot-grow-done`。[READY 等待时间](#init-怎样启动应用和服务)由 BMC 调整。

扩容脚本报错时内核日志会记录 `preinit: data growth deferred`，随后仍尝试挂载当前 `rootfs_data`。先查 [Linux 识别的分区和可用块](linux.md#检查运行时的-nand-与用户卷)，勿为扩容格式化 data。

### 可写层与持久目录

[epass-layout](../buildroot-next/board/rhodesisland/epass-next/overlay/usr/sbin/epass-layout) 先核对新镜像中的 `/usr/lib/epass/rootfs-id`。内容变化时将上一组 upper 和 work 移入 `/overlay/system/retired`，启用新的 `/overlay/system/current/{upper,work}`。软件包有独立的 NAND 和 FAT32 安装根。查看版本选择、调试覆盖和隔离内容导出方法见 [OTA 与软件包管理](ota-and-packages.md)。

- 首次从旧布局迁入时，主目录、素材和扩列图逐层合并，包含隐藏文件。重名时使用持久目录的版本，旧件留在 `/overlay/system/retired/legacy/upper/`。符合条件的旧应用按整个目录迁移。
- 同版沿用 `/overlay/system/current/{upper,work}`。需要创建新层时，即使上次中断留下的 `pending` 标注同一版本，也先移到 `/overlay/system/retired/pending.<随机后缀>/layer/`。脚本另建空层，隔离旧 `current` 后再切换。
- `preinit` 在 `pivot_root` 前检查合并后的挂载点，拒绝符号链接。切换后只读根保留为 `/rom`。将 `/overlay/persist/` 下的 `home`、`assets`、`dispimg`、`apps` 分别绑定到 `/root`、`/assets`、`/dispimg`、`/app`，四项全部挂好后逐对复核。出现 `invalid mount point` 或 `wrong bind` 时不会执行 init，先备份持久数据，再检查当前可写层。

## init 怎样启动应用和服务

- BusyBox 按 `inittab` 完成 `mount -a` 后立即执行 `S01app start`。脚本在后台运行主程序监督循环、干员资源监听和 BMC 时间同步；稍后 `rcS --started /etc/init.d/S01app` 继续其余启动项并跳过已经启动的 S01app。[inittab](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/inittab) · [S01app](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S01app)
- 板端重复执行 `/etc/init.d/S01app start` 会分别检查主监护、干员资源监听和校时进程，补启动已经退出的服务。执行 `stop` 或 `restart` 时，监护会一并终止本次会话中的前台应用和副屏接收器。等待约 4 秒仍有占用时命令失败，请先检查残留进程，再重试。
- 监督循环在 `/root` 下工作。等待 SD 挂载任务结束后，`epass-packages boot` 先尝试[回收中断的安装任务](../buildroot-next/package/epass-packages/src/staging.c)，再生成目录及 `/run/epass-packages/live/` 下的选用入口。若刷新失败，脚本保留上次发布的入口和目录。首次启动还没有目录时，才尝试 `/rom` 中的内置组件和快速上手。缺少必要入口或存在同名目录冲突时，不写初始化标记。脚本先检查主程序文件，最多等 3 秒让 DRM DSI connector 出现，再初始化干员目录。缺少 `/root/.epass/.quick_start_done` 且快速上手可执行时，先运行 `quick_start/quick_start`，再启动 `drm_app/app_720`。只有在[向导末页确认](../buildroot-next/package/epass_applications/0001-guide-completion.patch)后才写入完成标记，中途退出会在下次启动时再次显示向导。
- 首次设置由 `quick_start` 在首帧提交成功后写 `boot_ready`，BMC 收到 `APP READY` 后停止本轮启动计时并清零连续失败计数。常规开机须等待[主程序菜单或视频首帧提交成功](../buildroot-next/package/epass_drm_app/0027-confirm-first-presentation-and-index-all-images.patch)，且显示和 LVGL 线程仍在运行，才确认就绪。BMC 通常等 30 秒，用户卷复制期间临时放宽至 5 分钟，结束后重新等 30 秒。连续 3 次未收到握手即进入齿轮救援。[首次设置握手](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/quick_start/src/main.c) · [BMC 超时处理](../packages/bmc_fw/main/bmc_debug.c)
- 锁定版 BMC 在按键开机确认松手时，若还没 READY 会额外记一次失败。联调版仅在 READY 超时时记失败，前两次自动重试。D1s 正常运行后单独复位会重新开始等待，等待期间重复复位不延时。上轮残留的 READY 不能开启本轮文件服务。[联调版启动与复位处理](../packages/bmc_fw/docs/boot-power.md)
- 主程序退出码由 S01app 解释。返回 0 结束监督，1 等待 2 秒后重启主程序，不卸载或重挂 SD，2 执行 `/tmp/appstart` 后重启，3 关机，5 执行 `srgn_config`，6 执行 `epass-remote-disp --wifi-managed`，接收器退出后重启主程序。其他退出码按崩溃处理，等待 2 秒后重启。[退出分派](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S01app)
- `S98epnfiles` 等待软件包入口可执行，再启动 Linux 侧文件服务。`S99usbaio` 独立监督 USB gadget，检测到 quick_start 或主程序后再等 3 秒再检查 `usb_aio_handler`，入口尚未就绪时继续等待。因此从已看到主界面到主机 USB 枚举还有一段等待。[S98epnfiles](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S98epnfiles) · [S99usbaio](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S99usbaio)
- 主程序缺失、不可执行或干员目录初始化失败时，S01app 创建 `/run/epass-mtp-rescue`，让 S99usbaio 跳过界面等待和 3 秒延迟。S01app 最多尝试 15 次 `usbaioctl select mtp`，每次失败后等 1 秒。`MTP rescue ready` 表示控制器接受请求，还需检查电脑是否已枚举。`MTP rescue unavailable` 表示重试用尽。该路径依赖 Linux 已启动，BMC 齿轮救援仍独立工作。

## 镜像与分区如何对应

Buildroot 将可分发镜像写在 `buildroot-next/output/images/`。板级设备树以 128 MiB 为基准。srgnboot 按 [SPI1 NAND 型号表](../packages/srgnboot/README.md#spi1-nand)识别 128、256 或 512 MiB，要求 2 KiB 页和 128 KiB 擦除块。三种容量共用同一套系统镜像和分区起点。下列数值均为字节偏移。修改布局时需对照 [镜像拼装脚本](../buildroot-next/board/rhodesisland/epass-next/post-image.sh)、[Linux 分区表](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/epass-next.dtsi)、[首级刷写分区表](../packages/srgnboot/flash.c) 和 [首级读盘逻辑](../packages/srgnboot/payload.c)。

- `0x0000000 boot0`，256 KiB 保留区。正常首级由 BMC 供给。
- `0x0040000 opensbi`，1 MiB，写 `opensbi.itb`，其中封装 `fw_dynamic.bin`。
- `0x0140000 boot`，10 MiB，写 `boot.itb`。前 1 MiB 是设备树 FIT 槽，其后是封装 gzip 内核的 `kernel.itb`。
- `0x0b40000 rootfs`，28 MiB，写 `rootfs.ubi`，含一个 24 MiB 的 `rootfs` 卷。[UBI 卷定义](../buildroot-next/board/rhodesisland/epass-next/ubinize.cfg)
- `0x2740000 data`，延伸到芯片末尾。128、256、512 MiB 分别对应 88.75、216.75、472.75 MiB，实际可用空间还要扣除坏块、UBI 和文件系统开销。首次启动在空的 UBI 设备上按剩余空间创建 `rootfs_data`。常规系统更新保留该分区，满足条件的[已有用户卷自动扩容](#已有用户卷自动扩容)。

首级先用 24 MHz 探测 SPI1，再按型号限速并复核 ID 和配置。加载 FIT 后只修改内存里的设备树，取板级和型号频率上限中较低的一项，复核失败且低速重试成功时限制为 24 MHz。只有标准布局的末尾 `partition@2740000` 会随容量扩展。首级检查 `data` 的标签、起点和基准长度，并确认其他分区都位于它之前。只改 DTS 中的长度可能导致首级拒绝交接。USB 维护的 `--wipe` 从 data 起点扫描到片尾，`--scrub` 覆盖整片。

HYF2GQ4U（`C9 52`）在 75 MHz 四线读取时延迟一周期采样。正常启动、DFU、无线维护和 `epntool erase` 共用此驱动，首级通过设备树把采样要求传给[配套 Linux 驱动](linux.md#spi1-nand)。其他型号仍使用各自的时钟和采样规则。[芯片型号与总线时序](hardware-and-firmware.md#spi1-系统-nand)

默认配置的[镜像记录](../buildroot-next/board/rhodesisland/epass-next/scripts/image_identity.py) `epass-image-identity.json` 将根目录的 `rootfs-id` 与 `rootfs.ubifs`、`rootfs.ubi` 和 `boot.itb` 的摘要关联起来。生成时检查 UBI 的卷 0 确实包含本轮 UBIFS。[发布脚本](../buildroot-next/board/rhodesisland/epass-next/scripts/release-manifest.py)复核两份默认 OTA 镜像，并在 `release-manifest.json` 中为它们及包目录标注同一个 `rootfs_id`。遇到镜像不匹配时，检查是否混入旧输出。

## 更新哪一层

逐步操作、首次刷写及回读示例见[刷写与回读指南](flashing.md)。电脑端 `epntool` 固定本轮要传输的镜像内容，使用同一份数据核对发布清单并传输。USB 和无线传输前均[检查 boot.itb](../buildroot-next/flasher/boot_fit.py)，包括两个 FIT 的节点、CRC32、平台、内核加载地址及解压后的 RISC-V 镜像头。

[首级链接布局](../packages/srgnboot/packed.ld)把 DDR 初始化和 gzip 解压器留在 SRAM。其余代码与数据压缩在同一份 `srgnboot.bin` 中，DDR 就绪后展开到 `0x43000000`，校验失败即停止。eGON 的首级区为 56 KiB，紧接 64 KiB 自定义 Logo 和 8 KiB 栈。BootROM 一次读入首级和 Logo，正常启动无需另取素材。

[USB DFU](../packages/srgnboot/dfu.c) 与 [SPI0 OTA](../packages/srgnboot/ota.c) 共用[刷写逻辑](../packages/srgnboot/flash.c)。首级先检查可用好块容量，按 128 KiB 擦写并回读，跳过坏块，写完 rootfs 后擦除分区内剩余好块。OpenSBI 先整包校验 FIT 再写入。维护复用正常启动的 C8 页眉和硬件信息，在[刷写进度画面](flashing.md#看板端刷写进度)的中央显示当前分区和进度，点屏失败仍可刷写。

锁定版首级按镜像长度检查空间。**联调版首级**还要求 rootfs 分区的 224 个物理块中至少有 205 个好块。24 MiB 卷需 199 个 124 KiB 逻辑块，另预留 6 块给 UBI 布局、磨损均衡、原子更新和 fastmap。容量不足时在该目标解锁和擦除前返回 `-ENOSPC`。缩小镜像不能降低固定卷所需容量，之前写完的其他分区也不会回滚。显式全片擦除不受这项检查保护。

首次切换到直接刷写协议时，无线系统更新前须先单独更新 BMC 应用并重启。USB 从主机注入新首级，可以直接进行组合更新。

- **USB 更新系统镜像**可用 `epntool flash --dry-run` 查看计划。默认写 opensbi、boot、rootfs 和发布 Logo。系统阶段由 D1s 原生 FEL 装入 srgnboot，由它根据信箱进入 DFU 并写 SPI1 NAND。使用配套桥时，DFU 完成后进入预装的外设桥。仅刷 NAND 时由桥请求正常启动，缺少配套桥时由 srgnboot 通知 BMC 启动。操作前确认物理端口与型号，模式切换后重新核对。普通更新保留 data，清数据和全片擦除须明确选择。[USB 实现](../buildroot-next/flasher/flash.py) · [维护入口与 DFU 分区](../packages/srgnboot/flash.c)
- **USB 更新首级或 BMC** 可用 `epntool flash --via usb --only bmc --no-bmc-bl --dry-run` 预检。仅刷 NAND 使用的首级只在内存中运行。要让常规启动也使用新首级，需将其嵌入 BMC 并[更新 ESP 应用槽](flashing.md#只更新-bmc-应用)。
- **无线系统 OTA** 可在已运行的设备上用 `epntool ota-wifi --via usb --ap` 通过 USB 建立 BMC 的 Wi-Fi 会话，再通过 HTTP 上传。BMC 复位 D1s，首级探测到维护请求后直接进入阶段 2，接收并写入选定分区。系统默认更新 boot 和 rootfs。Linux 运行时的文件传输与维护模式的 OTA 是两条独立链路。仅更新 BMC 应用走 ESP 自身的 OTA 槽，包含 srgnboot 和触控固件。[OTA 主机流程](../buildroot-next/flasher/ota.py) · [首级维护实现](../packages/srgnboot/ota.c)
- **核对写入结果**时，重启并进入 APP USB 模式后，运行 `epntool verify --only boot rootfs`。工具按本地镜像的字节长度计算 SHA-256，并和设备对相应分区的读回摘要比较。功能验收还需观察实际启动、显示和目标应用行为。[校验实现](../buildroot-next/package/epntool/epntool_device.py)

### 升级中断与启动保护

分帧 OTA 原地写 NAND，中止不能还原已写的块。出现 `ota_pending` 救援时，先查正在运行的 BMC 版本和 `ota-status`。即使此次还上传了新 BMC，重启前也由原固件执行升级。

- **锁定版 BMC** 只记录布尔型 `app_ota/pending`，无法从中判断中断在哪个分区。来源不明的旧记录应完整重传 opensbi、boot、rootfs。
- **联调版 BMC** 在拉住 D1s 复位前先写入保护。`ota-status` 的 `repair` 是待修复分区位图，boot 为 1，rootfs 为 2，opensbi 为 4，可相加。每个目标在开始前记入，收到整份镜像的 END 和完整回读确认后才从内存中扣除。若此时掉电，最后一项可能要再传一次。旧布尔型保护按三项处理。
- **联调版分帧组合更新**在 `ota-bmc` 返回 `combine=1` 时，用 `ota-combine` 绑定本轮 BMC 会话、镜像摘要及所选 NAND 分区。修复项和选定项必须全部完成，`ota-finish` 才能先清除保护，再选择 BMC 启动槽。清除失败不选槽，选槽失败尝试恢复保护。重启后仍需查版本和启动槽。[分帧恢复协议](../packages/bmc_fw/docs/ota-recovery.md) · [BMC 实现](../packages/bmc_fw/main/app_ota.c)
- **普通 USB 恢复**只有在同一轮 DFU 完整刷完 opensbi、boot、rootfs 后，工具才允许经原 USB 端口的桥检查并清除保护。仅刷部分 NAND、单刷 BMC 或单刷 Logo 都会保留保护。使用配套 RAM 桥且只刷三项 NAND 时，若结束维护后仍停在桥上，工具才尝试该恢复路径。[USB 恢复步骤](flashing.md#ota-中断后的-usb-恢复) · [NVS 检查与回读](../buildroot-next/flasher/flash_esp.py)
