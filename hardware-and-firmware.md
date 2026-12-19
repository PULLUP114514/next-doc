# R0.5 硬件与芯片间接口

本文描述 `srgncity` 平台，硬件连线以 R0.5 为例。平台固定包含 BOE 720×1280 面板。设备树的 `model` 来自 BMC NVS，可由刷写工具指定。核对连线前先检查原理图标题栏，主板和 FR4 侧键板均使用 R0.5 对应图纸。R0.6a 的引脚分配需另行核对。[型号与平台](../epass_bmc/main/identity.h) · [平台设备树](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/devicetree-srgncity.dts)

## 三颗处理器

- **全志 D1s 是应用处理器（APP）**。C906 运行 Linux，封装内有 64 MiB DDR2。SPI1 接系统 SPI NAND。D1s 负责显示、音频、存储、USB 和输入。视频引擎 VE 通过 Cedrus 解码，G2D 提供旋转及混合，DE2 经 TCON 和三通道 MIPI DSI 驱动 BOE 720×1280 面板。R0.5 用 PWM5 调背光，PG12 复位面板。平台 DTS 包含板上管脚和面板节点，并引入共用的初始化序列。[SoC 公共设备树](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/epass-next.dtsi) · [面板配置](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/screen/boe_035.dtsi)
- **ESP32-C3 是板级管理控制器（BMC）**。它维持 APP 电源和复位时序，向 D1s 提供启动首级，管理充电、电池状态、时钟与无线连接。主机和手机的 BLE、Wi-Fi 控制请求在 C3 上终结。D1s 需要联网时使用 BMC 提供的服务，例如经 SPI 请求 C3 发起 HTTP GET。APP 关机后，C3 可独立处理电源键、充电唤醒和深睡。[固件入口](../epass_bmc/main/epass_bmc.c) · [电源管理](../epass_bmc/main/bmc_power.c) · [深睡](../epass_bmc/main/bmc_sleep.c) · [HTTP 请求代理](../epass_bmc/main/bmc_net_http.c)
- **CH32V006 是 FR4 侧键板上的触摸处理器**。它采集六个电极，将触点、位置和手势计数写入寄存器快照。Linux 驱动读取快照并上报 evdev，应用从输入子系统获取侧键事件。R0.5 实体电源键单独接 D1s PG7，在 Linux 注册为 `KEY_0`。[触控输入驱动](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0024-input-add-ch32-touch-slider.patch)

## 按链路查问题

- **D1s SPI0 ↔ C3**。D1s 是主机。上电时 C3 模拟 SPI NAND，向 D1s BootROM 提供内嵌的正常首级或救援首级（救援首级同样经 `BI01` 注入板级信息、BLE 标识与触发原因，显示纯英文 BIOS 风格硬件/原因/恢复指引及黄色齿轮并枚举 `uopbridge` USB 桥）。进入统一齿轮救援态后，C3 被动预置 `serve_fel` 并保持 BLE 救援态在线（置位 `RESCUE | PAIRABLE`），不再自行跳入 ESP ROM 下载；两层 RTC 恢复计数仅在 C3 自身早期连续崩溃 3 次时由 bootloader 兜底进入 ESP ROM 下载。Linux 接管后，`epass,bmc` 驱动复用这条总线做状态、控制、`ble_request`、文件、时间和数据流交换。运行期 SPI 出错时先区分是否已完成启动握手，以及问题发生在哪类请求。D1s SPI1 则连接存放系统镜像的实体 NAND。[首级服务](../epass_bmc/main/spl_nand.c) · [运行期 SPI](../epass_bmc/main/bmc_runtime.c) · [Linux 板级补丁](../buildroot-next/board/rhodesisland/epass-next/patches/linux) · [BLE 配对与救援协议](../epass_bmc/docs/ble-pairing.md)
- **主机或手机 ↔ C3 ↔ Linux 文件系统**。Wi-Fi HTTP 文件请求经 C3、SPI、内核 `/dev/epass-bmc-files` 到 Linux 的 `epnfiles` 服务。加密 BLE 提供文件浏览、64 KiB 以内的普通文件传输及菜单设置读写。排查无线已连接但文件不可用时，可分别检查 C3 会话、Linux SPI 设备和 `S98epnfiles` 启动的进程。系统镜像升级走维护环境，有独立的传输实现。[无线文件协议](../epass_bmc/docs/wifi-files.md) · [设备端文件服务](../buildroot-next/board/rhodesisland/epass-next/src/epnfiles.c) · [服务启动脚本](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S98epnfiles)
- **D1s UART3 ↔ C3**。控制台在 `ttyS3`，8N1。早期首级、FEL 和维护使用 115200 baud。正常启动时，首级与 C3 在 SPI0 协商成功后将 Linux 控制台切到 500000 baud，协商失败则保留 115200。[切速握手](../srgnboot/maintenance.c) · [设备树更新](../srgnboot/payload.c)C3 转发 APP 串口，BLE 调试、控制、文件浏览与 OTA 均经 `0x0a` 应用层配对握手并由 AES-128-GCM 加密后访问，可分别读取 APP 控制台和 BMC 自身日志。复位和启动模式由板级控制路径处理，串口调试不要切换 RTS/DTR。[调试工具](../epass_bmc/tools/bmc_ble.py) · [BMC 串口与 BLE 服务](../epass_bmc/main/ble_debug.c) · [BLE 安全协议](../epass_bmc/docs/ble-pairing.md)
- **C3 I²C ↔ BQ25601，C3 ADC ← 电池分压**。BMC 配置充电器并读取充电阶段和故障位，结合电池电压估算电量及充满时间。Linux 通过 SPI 获取同一快照，经 `/sys/class/power_supply/epass-bmc/` 提供给界面。排查充电时分别看输入限流设定、充电电流设定、芯片状态和 ADC 电压；需要实际电流时用仪表测量。[充电器驱动](../epass_bmc/main/bq25601.c) · [电量估算](../epass_bmc/main/bat_gauge.c)
- **D1s I²C2 ↔ CH32**。总线为 100 kHz，从地址 `0x2a`，PG5 接低电平有效中断。协议 v1 使用 64 字节快照（寄存器 `0x00`）、序号及确认寄存器（`0x80`），位置范围 0–1023。修改帧格式须同步触控固件和 Linux 解码，Buildroot 在编译前会对照协议。调侧键先区分设备是否应答、快照序号是否推进、evdev 是否收到事件。[协议头](../buildroot-next/board/rhodesisland/epass-next/src/touch_protocol.h) · [构建时协议检查](../buildroot-next/package/ch32-touch-firmware/manifest.py)

## 关机供电和触控恢复

关机后，C3 记录 BQ25601 的外电状态。GPIO2 中断也可能来自充满或故障，C3 读取 REG08 的 PG 位并排除 OTG，确认插入外电才自动唤醒 D1s。接电时还可通过 GPIO0 电源键唤醒。显示结束后 C3 切断 APP 核心和主系统电源，等按键释放后进入深睡。判断[关机充电](boot-and-images.md#关机充电)是否工作，分别检查外电、电池充电状态和 D1s 供电。[唤醒判断](../epass_bmc/main/bmc_sleep.c) · [断电时序](../epass_bmc/main/bmc_runtime.c)

进入普通启动后，首级通过 I²C 查询 FR4 侧键板版本，按需经 SPI0 从 BMC 获取 CH32 固件，校验、写入并重读版本。电脑端可用 `epntool package list` 查询触控版本和更新结果。工位使用 `host-wch-riscv-toolchain` 提供的 WCH OpenOCD 和 [uopbridge](../uopbridge/README.md) 进行整片回读，按桥的 USB 序号和位置选择目标。

## 背光与放电电量

调高背光会增加负载，短时间内拉低电池端电压。Linux 的 [BMC 驱动](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0058-power-supply-epass-bmc-backlight.patch)每两秒查询状态时，按[设备树](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/devicetree-srgncity.dts)的 `brightness-levels` 把生效的背光档位换成 PWM 值，熄屏按 0 处理。SPI 的 GET 请求（op 1）用第 4 号字（从 0 计，偏移 16 字节）携带 PWM 加 1，范围 1～256。0 和越界值表示未知。其他请求及所有响应在该位置仍传 epoch。APP 复位或满 6 秒没有新上报时，BMC 丢弃旧值。

[BMC 电量估算](../epass_bmc/main/bat_gauge.c)以 P0.1 的放电曲线和 1509 mAh 容量作为 R0.5 的初始模型。仅在纯电池供电、D1s 上电且 PWM 有效时，按上个采样周期的估算电流和实际时长累计耗电。超过 10 秒的空档不补算。首个带亮度的放电样本可校正开机轻载估算。此后用同一时间尺度滤波的背光和端电压，在 3 档与 9 档曲线之间插值，低于 3 档使用 3 档电压曲线，亮度未知时回到平均曲线。电压估算以约 60 秒的时间常数校正累计值。目标高于 8% 时，偏差方向持续 20 秒才调整 1 个百分点。8% 及以下直接按统一低电量曲线更新，跳过积分和延时确认。

[负载模型](../epass_bmc/main/bat_load.c)按 1、3、5、9 档的整机电流估算值进行分段插值。D1s 运行时按 Wi-Fi AP、STA、BLE 连接、擦身扫描、投屏传输和普通文件传输区分负载组合。仅打开投屏会话不会持续算作传输。亮度和无线状态同时变化、采样中断、充电、故障或电压不稳时不学习该次变化。

- 无线负载不变、背光大幅调节且两端均亮屏时，对比切换前后的稳定电压与参考压降，逐步修正背光压降。修正范围为 ±15 mV。
- 背光不变时，根据负载切换压差和当前电量下的背光参考压降换算等效附加电流。已学过的负载组合直接使用对应估值。未学过时沿用已知子组合中最大的估值，缺少依据时仅用背光基准。额外电流上限为 220 mA。学习前后均需稳定采样，切换后跳过前两次，再检查四次采样的极差是否不超过 10 mV。学习参数经 CRC 校验后可跨深睡保留，其他复位重新学习，不写 NVS。

接入或拔出外电时重新开始电压滤波。由放电转为充电时，按预充或快充设定电流限制百分比上升速度，充满仍由 BQ25601 确认。拔线后的首分钟不因端电压回弹增加百分比。对外报告的电压始终是未补偿的端电压。

[Linux 续航接口](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0059-power-supply-epass-bmc-time-to-empty.patch)从 SPI `reply[14]` 读取剩余秒数加 1，0 表示未知。`/sys/class/power_supply/epass-bmc/time_to_empty_now` 和 BLE `power-status` 的 `bat_tte_s` 按当前负载估算至 0% 的秒数，自动关机可能更早。充电、无有效负载信息或电池快照过期时，Linux 返回 `ENODATA`，BLE 返回 -1。BQ25601 无法测量实际电流，估值不能代替电流表。

部署涉及 `boot.itb`、`esp/epass_bmc.bin` 和主程序 `epass_drm_app`。在工作区运行 `python3 -m unittest discover -s epass_bmc/tests -p 'test_bat_gauge.py'` 验证调档、负载学习、插拔充电和低电量。实机复核时使用纯电池供电，固定前台内容，分别切换亮度和无线负载，每个状态保持至少 30 秒。在设备端记录 `actual_brightness`、`voltage_now`、`capacity`、`status` 和 `time_to_empty_now`。校准电流时还要用外部仪表记录整机电流。BLE 连接本身影响负载，断开对比时应在 D1s 本地留存数据。

## 固件从哪里改，产物在哪里

触控的只读寄存器 `0xa0` 返回 16 字节。第一个小端 32 位字为 CH32V006 Chip ID，随后三个小端 32 位字为出厂 UID，按芯片寄存器地址升序排列。srgnboot 在检查或更新触控固件之后读取该寄存器。[触控固件补丁](../buildroot-next/package/ch32-touch-firmware/0001-report-chip-signature-over-i2c.patch) · [首级 I²C 实现](../srgnboot/touch-io.c)

**BMC** 在 `epass_bmc/main/` 开发，Buildroot 的 `epass-bmc-firmware` 负责集成。CMake 使用工程 `sdkconfig` 的工作副本。核查当前固件 GPIO 时以这份配置为准，例如 SPI SCLK/CS 是 GPIO19/18，APP_CORE_DIS/MAINSYS_DIS 是 GPIO4/5。包依赖 `srgnboot` 和 `uopbridge`，二者分别提供正常启动和救援首级。救援首级嵌入同一份供主机从 FEL 加载的桥镜像，负责初始化显示并从桥的救援入口启动。改动首级或桥时先重建对应包，再执行 `make epass-bmc-firmware-rebuild` 将新镜像嵌入 ESP 应用。普通 BMC 应用更新使用 `output/images/esp/epass_bmc.bin`，同目录还有初装所需的 bootloader、分区表及清单。[桥构建与入口](../uopbridge/README.md) · [实际引脚配置](../epass_bmc/sdkconfig) · [固件构建配方](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk) · [ESP 分区布局](../epass_bmc/partitions.csv)

**触控固件** 的独立源码由 `ch32-touch-firmware` 包指定，目标板为 `fr4_side_keys`。输出在 `buildroot-next/output/images/ch32-touch.{bin,elf,map,json}`，其中 JSON 记载构建来源和工具链。若本地 override 指向缺失的源码目录，可在 `buildroot-next/` 执行以下命令使用包配方锁定的 Git 版本。需要修改固件时，将 override 指向实际开发检出目录。触控属于 BMC 发布包。改动后顺序执行 `make ch32-touch-firmware-rebuild srgnboot-rebuild epass-bmc-firmware-rebuild` 和 `make`，然后单独升级 BMC。首级的触控版本与摘要必须和 BMC 中的固件一致。`sync-apps` 只同步 Linux 文件。[触控固件配方](../buildroot-next/package/ch32-touch-firmware/ch32-touch-firmware.mk) · [Buildroot 本地源码设置](workspace.md#首次配置)

```sh
make CH32_TOUCH_FIRMWARE_OVERRIDE_SRCDIR= ch32-touch-firmware
```

Chip ID 支持随 Buildroot 包补丁应用。已有构建目录时，先执行 `make CH32_TOUCH_FIRMWARE_OVERRIDE_SRCDIR= ch32-touch-firmware-dirclean` 让构建系统重新应用补丁。使用开发检出构建时，该检出需包含相同改动。
