# srgncity 系统刷写与 NAND 回读

开发时建议优先通过 USB 刷写；接线不便或需要验证无线升级时，可使用 OTA。

Linux 主机使用当前 Buildroot 输出树的 `epntool` 和 `output/images/`。日常修改界面、应用或解码库时，用 [sync-apps 部署用户态改动](applications.md#一次用户态改动怎么部署)。改了首级或 BMC，可在已有配套系统的板上[只更新 BMC 应用](#只更新-bmc-应用)。若上次无线升级中断，先看 [OTA 中断后的 USB 恢复](#ota-中断后的-usb-恢复)。各分区内容见[启动与系统镜像](boot-and-images.md)。

## 看板端刷写进度

USB DFU 和无线 OTA 复用正常启动的 `ePASS next`、`RHODES megatrends` 页眉与芯片、DDR、NAND、eFuse 信息。USB 由 FEL 注入，显示通用型号；无线维护读取 BMC 提供的型号和启动参数。维护模式始终显示硬件信息，中央显示百分比和当前分区，下方列出起始地址、最近一次回读通过的物理末地址和四段进度条。跳过坏块时物理地址会跳变。

进度条按**当前镜像已接收字节数**计算，切换目标时重新计数。屏幕分别列出 `Received` 和 `Written`。两条路径都在块回读通过后更新 `Written` 和 `LAST BYTE`。opensbi 会先整包接收和校验，再集中写入，此时进度条在接收过程中就会移动，写入前 `LAST BYTE` 保持 `--`。USB 完成 flush、OTA 通过整包校验和结束确认后才显示 100%。`rootfs` 擦除分区剩余空间时停留在 99% 和 `Finalizing`。独立回读仍用 `epntool verify`。仅更新 BMC 或通过 USB 桥写外设时不经过这套界面。

仅写系统且没有可预装的桥时，Mostima flags 的 bit 3（`0x08`）请求 srgnboot 在 DFU 正常退出后通过 UART3 发送结束维护帧 `EPASS-DFU-DONE`，由 C3 冷启动 D1s。CLI 使用配套桥时（含仅写 NAND）及网页组合更新使用 bit 4（`0x10`），在首次 FEL 时把外设桥预装到 `0x40110000`。信箱偏移 `0x18` 为 32 位小端长度，随后是 32 字节 SHA-256。两个退出标志互斥。网页在组合更新时另置 bit 5（`0x20`）选择 WebUSB 接口。CLI 保持 bit 5 为零，两端使用同一镜像。srgnboot 在写入前核对桥镜像，完成后以 M 模式从桥偏移 8 进入。交接前的 `EPASS-DFU-NEXT` 通知 BMC 将下次启动模式设回正常启动，不打断当前桥。旧 BMC 首次升级时还可能在外设回读后多枚举一次 FEL。切换失败后回到 FEL 的设备仍需在原端口确认身份。[首级退出路径](../packages/srgnboot/main.c) · [BMC 处理条件](../packages/bmc_fw/main/bmc_debug.c)

联调版 BMC 遇到 OTA 忙、升级保护尚未解除或 BMC 已提交待重启时，会暂存本轮 FEL 收到的完整 NEXT 和 DONE 请求。离开 FEL 或准备休眠就丢弃，不能跨轮使用。[默认锁定的 BMC](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk) `6e872cc` 可能直接丢弃忙时的请求。主机仍须等原端口重新枚举，不能用发送成功判断维护已经结束。

USB DFU 的下载请求只提供当前块长度。`epntool flash` 和发布包的 `flash.sh` 通过 Mostima 信箱在偏移 `0x0a` 写入 `UI`，从 `0x0c` 起依次写入 opensbi、boot、rootfs 的 32 位小端镜像字节数，未选中的位置填零。首级拒绝写入未选中的分区。OTA 直接使用 BEGIN 帧里的总长度。[USB 信箱](../buildroot-next/flasher/flash.py) · [板端显示](../packages/srgnboot/boot_logo.c)

## 选择 USB DFU 速度

`epntool flash` 默认使用 `--dfu-speed hs`，允许协商到 480 Mbps。如果 FEL 正常但 DFU 枚举不稳定，或传输中途出现 `LIBUSB_ERROR_IO`，可在原命令中加 `--dfu-speed fs`，例如 `epntool flash --via usb --only boot rootfs --dfu-speed fs --dry-run`。这会让 srgnboot 以 12 Mbps 全速枚举，写入耗时会增加。发布包的 `flash.sh` 也支持此参数。

主机将 FS 请求写入 Mostima 信箱偏移 `0x09` 的 bit 2（`0x04`）。bit 0 和 bit 1 仍分别控制 wipe 和 scrub。srgnboot 在 MUSB 启动时据此关闭高速协商。速度选择仅作用于 DFU，不改变 FEL、串口桥、Linux USB 或无线 OTA，也不写入设备配置。

通过 USB 桥写 ESP 时，`epntool flash` 先以 115200 连接，加载 esptool stub 后切到 500000 写入和回读。直接用 `flasher/flash.py` 写入 BMC 应用时，默认使用 115200。只有该脚本的 `--help` 明确列出 `--esp-baud` 时，才可传入 `--esp-baud 500000`。配套桥的 UART 时钟无法准确分频到 460800 或 921600。`epntool flash` 本身没有 `--esp-baud` 参数。[主机入口](../buildroot-next/package/epntool/epntool.py) · [ESP 连接与回读](../buildroot-next/flasher/flash_esp.py)

## 主机准备

```sh
cd buildroot-next
. output/host/environment-setup
epntool doctor
```

`doctor` 检查主机侧的 xfel、dfu-util、usbaiohost、Python 依赖、tmux 与 BLE 适配器。USB 刷写需要能访问同一物理端口上重新枚举的 FEL、DFU 和刷写目标所需的桥接接口。BLE 控制另需 BlueZ，且首次使用 BLE 命令（`ota-ble`、`ota-wifi` 默认经 BLE 配网、`flash` 默认经 BLE 切 FEL、`info`、`monitor` 等）前须先运行 `epntool pair` 完成应用层配对（绑定凭据默认保存在 `~/.config/epass/ble-bonds.json`，权限 `0600`）。工具从当前目录取已配置的构建树，改过主机工具或 `flasher/` 源码可用 `make -j8 host-epntool-reinstall` 更新已安装副本。[主机工具包](../buildroot-next/package/epntool/epntool.mk) · [BLE 配对与救援协议](../packages/bmc_fw/docs/ble-pairing.md)

[关机充电](boot-and-images.md#关机充电)时，长按满 1.5 秒会转入普通启动。要进入救援，需在启动就绪前先松键再长按。

在纯电池关机或普通启动未就绪态长按电源键 5 秒、上次 OTA 未完成、D1s 连续 3 次启动未达 `APP READY` 或发送 `rescue-bridge` 命令时，设备进入**统一齿轮救援态**：屏幕显示纯英文仿 BIOS 硬件信息、触发原因、黄色齿轮与恢复指引，同时保持有线 `uopbridge` USB 桥（可直接 `epntool flash`）与无线 BLE 救援在线（未配对设备执行 `epntool pair` 后 15 秒内短按 1 次电源键确认配对，再跑无线 OTA/调试）。在救援画面下再长按电源键 2 秒可安全断电关机。

刷写前核对板型、物理 USB 端口和当前模式。例如用 `lsusb -t` 确认连接位置，APP 模式下用 `epntool usb devinfo` 查看设备信息。R0.5 和 F1C 的正常 USB 标识可能相同。D1s 原生 FEL 为 `1f3a:efe8`，`xfel version` 可核对 D1/F133。uopbridge 匹配 `1a86:8010` 及序列号 `D1S-C3-0001`，FEL 加载和齿轮救援使用相同标识。刷写器会优先选取已有的 FEL 或 uopbridge，并在模式切换后核对原物理端口。普通串口的 RTS/DTR 不参与复位或启动选择。[探测与目标选择](../buildroot-next/package/epntool/epntool.py) · [桥接识别](../buildroot-next/flasher/flash.py)

## 网页端首次刷机

网页端「工具 → 首次刷机」使用[官方软件源](eppk-repository.md)的首个兼容 srgncity / riscv64 固件。开始前核对 ZIP、发布清单、首级与 BMC 镜像、ESP 分区布局、初始 OTA 槽和开机图。可从 D1s FEL 直接开始，或由已连接的「管理 APP」请求 FEL。原生 FEL 无机型信息，操作者须确认板型。按 D1s SID 绑定后续 DFU、WebUSB 桥和 APP 接口。

确认擦除后 Mostima flags 使用 `0x33`（全速模式 `0x37`），全擦 NAND 后重装三个系统分区。外设桥全擦 ESP NOR，逐项写入并回读引导程序、初始 OTA 数据、型号 NVS、ota_0 和开机图，最后提交并回读分区表。型号留空写入 `ArkEPassNext`。系统盘用户数据、BMC 配置和蓝牙绑定均会清除。普通「系统更新」不使用这条擦除路径。

网页不直接擦写 CH32，首次正常启动时由 srgnboot 按需更新。进入「快速上手」后可结束向导，或切到「管理 APP」再核对 NAND 摘要、BMC、开机图、型号和触控状态。需要强制擦写并回读 CH32 全片时使用下文的 `epntool flash --factory`。[网页管理器](connections.md#next-网页管理器)的可选源码仓库 `devman_web_next` 中，操作步骤见 `src/manual/03-连接/09-firmware.md` 的「首次刷机」，实现见 `src/device/factory.ts`。

网页在三个 NAND 分区写完后，将芯片标识、型号和 ZIP 摘要暂存于当前标签页。桥仍连接时使用「继续首次刷机」。若已回到原生 FEL，在原标签页打开「工具 → 首次刷机 → 从 FEL 重新加载 USB 桥」。网页核对同一份固件和同一颗 D1s，经 FEL 直接加载网页配套的桥，跳过 NAND 擦写和 DFU，重新擦写 BMC。更换网页桥后，已经运行的旧桥需要重新加载才能生效。

网页端在「进入 ESP32-C3 下载模式」阶段发送 `0x53/3`，等待 400 ms 后通过 `0x54/0` 设置 115200。为避免 ESP32-C3 启动输出使 UART3 持续忙，[WebUSB 桥](../uopbridge/main.c)启动时先将 PG9 设为输入，复位 UART3 并校验分频，再接回 RX。设置 115200 时若接收忙或寄存器校验失败，桥只在发送端完全空闲时恢复一次 UART3，不额外复位 ESP32-C3。同步并启动内存刷写程序后，网页通过 `0x54/1` 切至 500000，此时不自动复位 UART3。

## 擦回空片待刷

**`epntool erase` 不可撤销。** 它清空 D1s NAND 可用块、CH32V006 主 Flash 和 ESP32-C3 NOR，不写任何系统镜像。型号、配置、用户数据和板端配对都会清除，SD 卡、芯片出厂信息和 NAND 坏块标记保留。坏块不保证可擦除，不能将此流程用于安全销毁数据。若希望擦完立即重装，使用下文的 `epntool flash --factory`。

只连接一台 srgncity。可从原生 FEL、配套 USB 救援桥或「管理 APP」开始。若正在「快速上手」，先退出，再在通行证「主菜单 → 设置 → 连接与设备 → USB 模式」选择「管理 APP」。在已配置的构建目录执行，旧构建树先运行 `make -j8 srgnboot-rebuild uopbridge-rebuild host-epntool-reinstall`。正式命令会直接开始擦除，请先备份并保持供电稳定。

```sh
epntool erase --dry-run
epntool erase
```

可用 `--usb-port PORT` 限定物理端口。APP 入口核对平台和架构，FEL 入口需操作者确认是目标板。`--dry-run` 只检查本地产物和工具，不连接设备。实际执行时，主机加载 srgnboot 包单独构建的 `erase-nand.bin`（`EPNER002`）到 SRAM。先探测型号和容量，不解锁或擦除。128、256、512 MiB 分别对应 1024、2048、4096 个 128 KiB 块。每批 8 块，板端解锁前重新核对 D1s SID、块数与范围。主机检查每批回执，未知容量、容量变化、进度不符或逐页空白校验失败时停止。已擦除的块不会恢复。

擦除程序与首级使用同一份 NAND 驱动。HYF2GQ4U（`C9 52`）的 75 MHz 四线空白校验使用一周期采样延迟。上面的重建命令会更新 `output/images/erase-nand.bin`。这个主机辅助文件不在系统更新 ZIP 内。

全部可用块通过校验后，通过 uopbridge 清空并回读 CH32 主 Flash，最后擦除 ESP NOR，核对整片空白摘要。保持供电，等待原 USB 端口和 SID 重新枚举为 FEL。此时可直接进入[网页端首次刷机](#网页端首次刷机)，或用命令行[空白板首刷](#空白板与出厂重置)。[主机流程](../buildroot-next/package/epntool/epntool_erase.py) · [NAND 擦除程序](../buildroot-next/package/srgnboot/erase-nand.c)

## USB 更新与空白板首刷

### 型号与平台

`srgncity` 固定在配套固件中。机型写在 ESP32-C3 的 NVS 命名空间 `bootinfo` 的 `model` 键，允许 1 至 48 字节可打印 ASCII，首尾不带空格。型号不决定平台、分区、面板或软件包兼容性。空板没有型号时显示 `ArkEPassNext`。工厂全擦清除 NVS，如需保留机型，在工厂命令上显式提供 `--model`。

首次切换到单设备树启动链时，用同一次 USB 操作更新 BMC 应用（含首级）、boot 和 rootfs。下例用于已有配套 bootloader 和分区布局的开发板，传入板上实际型号。先加 `--dry-run` 检查写入范围，再执行正式命令。首级和设备树不能分开跨代 OTA。

```sh
epntool flash --via usb --only boot rootfs --bmc --no-bmc-bl --model "ArkEPassNext R0.5"
epntool verify --only boot rootfs
epntool usb devinfo
```

已有系统只改型号时，在 APP USB 管理模式下执行 `epntool model set "ArkEPassNext R0.6"`。工具更新单个 NVS 键，使用同一物理端口的 USB 桥重启 BMC，回读 `model`、`platform` 和 `arch`。仅重启 Linux 不能更新 BMC 中缓存的启动信息。日常固件更新和清理 Linux 用户数据均保留型号。

### 不同容量的 NAND

先按 [srgnboot 型号表](../packages/srgnboot/nand.c) 核对芯片。支持的 128、256、512 MiB 器件共用一套系统镜像，页大小为 2 KiB，擦除块为 128 KiB。三个系统分区的位置和上限不变，增加的空间归 `data`。USB DFU 用主机注入的首级，正常启动和无线写入用**设备当前 BMC 中的首级**。首次适配新芯片时要配套更新 BMC、boot 和 rootfs。HYF2GQ4U（`C9 52`）需同时具备首级和 Linux 的 75 MHz 一周期采样支持。

普通更新保留用户卷，首次启动可能需要[扩容或校验迁移](boot-and-images.md#已有用户卷自动扩容)。等待迁移完成，勿因首启较慢而执行 `--wipe`。若写 rootfs 时报告 `ENOSPC`，检查该分区可用好块，扩大 data 无法补足。联调版 [srgnboot](../packages/srgnboot/flash.c) 在擦除 rootfs 前按镜像长度和固定卷需求取较大值，24 MiB 系统卷加上 UBI 预留至少需 205 个好块。[Buildroot 默认锁定的首级](../buildroot-next/package/srgnboot/srgnboot.mk) `bf4802c` 只按镜像长度预检。

### 刷写入口

`epntool flash --via usb --serial <序列号>` 需要从 APP 模式开始，不能同时指定 `--manual-fel`。先断开其他 FEL 或救援桥设备。工具在发出切换请求前锁定目标物理端口，切换后只接受原端口的唯一 D1s FEL。

刷写 boot 前，[主机](../buildroot-next/flasher/boot_fit.py)校验 srgncity 设备树和偏移 1 MiB 的 Linux 内核，检查两段 FIT 的 CRC32、内核地址和 gzip 载荷。请选完整的 `boot.itb`。独立 OpenSBI 请选择 opensbi 目标。USB 下载前还会区分带 `epass_bmc` 项目描述的应用与 ESP32-C3 引导程序。USB 传输使用私有临时副本，无线传输复用已校验的内存数据。本轮运行期间重新构建不改变传输内容。

只切换到 FEL 时使用 `epntool fel`。它依次尝试 uopbridge、APP USB 和 BLE，也可用 `--via uop`、`--via app` 或 `--via ble` 指定单一通道。USB 发起的切换在同一物理端口确认 FEL 枚举。

从原生 FEL 或齿轮救援启动设备上已有的系统时，保持 USB 连接并运行 `epntool boot --via usb`。只连接一台处于这两种模式的设备。已在救援桥时直接发送结束维护请求，原生 FEL 则先用 `xfel` 把桥加载到 SRAM。原生 FEL 路径在构建树根目录取 `output/images/uopbridge/bridge-srgncity.bin`，也可通过 `--bridge-bin PATH` 指定镜像。全程无需 BLE，不写入固件，成功以同一端口重新枚举为正常 USB 模式为准。[命令选项](../buildroot-next/package/epntool/README.md#usb-配网fel启动和只读校验)

先执行带 `--dry-run` 的命令，查看对应产物和范围，再移除该参数执行实际刷写。离线预检只读取本地文件。有发布清单时，工具还会核对所选固件与清单中的摘要。若提示清单不一致，先重新生成配套镜像和清单。[清单校验](../buildroot-next/package/epntool/epntool_packages.py)

- **默认系统更新**用 `epntool flash --dry-run`。写入 NAND 的 opensbi、boot、rootfs，并通过桥接用发行 Logo 替换 ESP 中的开机图，默认保留已有 BMC 应用、bootloader、CH32 固件和 Linux data。若需要保留自定义开机图，加 `--no-logo`。未指定 `--model` 时，保留现有 BMC 型号。
- **只更新 boot、rootfs** 用 `epntool flash --only boot rootfs --via usb --dry-run`。如需主动切 FEL，`--via usb` 通过运行中的 APP 请求 BMC。DFU 仅接收所选两个镜像，前提是设备已使用配套的 srgncity 首级。[维护环境](../packages/srgnboot/flash.c)
- **只换成发布 Logo** 用 `epntool flash --via usb --only logo --dry-run`。只写 ESP 的 `boot_logo`，跳过系统 DFU。
- **同时更新 boot 和 BMC 应用** 用 `epntool flash --via usb --only boot bmc --no-bmc-bl --dry-run`。保留 bootloader、rootfs 和开机图。

`--only` 限定目标，可选 `opensbi`、`boot`、`rootfs`、`logo` 和 `bmc`。`--bmc` 会在原有目标上追加 BMC，**单独加 `--bmc` 仍会写全部三个系统分区和 Logo**。以上命令适用于 `epntool flash`。发布包的 `flash.sh` 直接调用底层脚本，默认只刷三个系统分区，外设参数见 [flasher 使用说明](../buildroot-next/flasher/README.md)。

普通 USB 桥更新 BMC 或 Logo 时，刷写工具通过桥的 USB 控制请求进入下载模式，回读通过后再请求正常复位。esptool 连接和写入结束均使用 `no-reset`，桥不支持控制请求时停止操作。仅有外设目标且已在救援桥时，主机直接复用桥。若从 FEL 开始，主机先加载桥。

### 只更新 BMC 应用

先执行 `epntool flash --via usb --only bmc --no-bmc-bl --dry-run`。核对后去掉 `--dry-run`，写入并回读 ESP 当前活动槽，保留 bootloader、NAND 和开机图。省略 `--no-bmc-bl` 会同时写入 bootloader。

已有配套 ESP bootloader 和分区表时，可用这条命令更新 BMC、内嵌的 srgnboot 或触控固件。预检应只列出「外设更新包含 BMC 应用」。写入期间保持供电，等设备重启完成。分区表和 OTA 选槽数据保持不变。CH32 由首级在正常启动时按需更新。

首次启用依赖新版 bootloader 的深睡功能时，先用 `epntool flash --via usb --only bmc --dry-run` 核对两项，再一并更新。`--only bmc` 不能与 `--no-bmc` 同用。[BMC 休眠与恢复](../packages/bmc_fw/README.md#休眠与恢复) · [目标选择](../buildroot-next/package/epntool/epntool.py)

工具在预检中列出能否初始化空片。首刷需要 BMC 应用、bootloader 和同目录的 `partition-table.bin`、`ota_data_initial.bin`。初始选槽必须是 `ota_0`。如果缺少初始文件，普通更新仅支持已有分区表的设备。

### 空白板与出厂重置

- **空白板首刷**用 `epntool flash --manual-fel --bmc --model "ArkEPassNext R0.5" --dry-run`。从能由主机识别的 D1s 原生 FEL 开始，选择系统镜像、Logo、带 srgnboot 与 CH32 的 BMC 应用及 bootloader。当 ESP 分区表扇区全部为 FF 时，刷写器使用发布包中的分区表和初始 OTA 数据，把 BMC 安装到 ota_0 并执行回读。已有分区表时按设备布局定位活动应用槽。空白 ESP 首刷需要随包的 bootloader。[ESP 首刷和回读实现](../buildroot-next/flasher/flash_esp.py)
- **三芯片出厂重置**先执行 `epntool flash --factory --dry-run`，确认产物后运行 `epntool flash --factory`。D1s 对 NAND 执行 scrub、重扫坏块并重装 opensbi、boot 和 rootfs。CH32 通过 WCH OpenOCD 全片擦除主 Flash、写入触控固件并回读整片。ESP 擦除整片 NOR，再写入并回读 bootloader、发布分区表、初始 OTA 数据、ota_0 的 BMC 应用和发布 Logo。Linux 用户数据、BMC 配置和板端 BLE 绑定都会清除。通过 BLE 使用设备前需要重新配对。

工位可用 `--bridge-bin /path/to/bridge-srgncity.bin` 指定独立桥镜像。出厂重置使用支持 USB 下载控制请求的 uopbridge 和 Buildroot 提供的 WCH OpenOCD。更新源码后在构建树运行 `make -j8 uopbridge-rebuild host-epntool-reinstall`，确保桥镜像和主机工具配套。需要手动进 FEL 时加 `--manual-fel`，遇到旧桥按提示在同一端口再次进入 FEL。`--factory` 要求完整重装，和 `--only`、`--no-logo`、`--no-bmc`、`--no-bmc-bl` 互斥。

OpenOCD 打印 WCH-LinkE 版本后若在 `init` 报 `failed to connect with riscvchip`，说明 USB 桥已响应，CH32 的 SWIO 握手失败。若已识别 CH32，但后续报调试模块版本错误，检查是否用了带读槽时序修复的桥镜像。新版桥启用 D1s 指令和数据缓存，并为位间高电平和读取换向留出时间。如果仍失败，检查 D1s PG13 到侧键板 CH32 SWIO 的连通性，以及 PG6 复位线。OpenOCD 的双线调试提示是通用报错，板上使用单线 SWIO。

每次进入 FEL 时，工具都会重新确认 D1/F133 芯片与原 USB 端口。单个 FEL 阶段中 USB 设备重新枚举时会停止写入。请保持原 USB 线连接，排除多台设备同时进入 FEL 的情况，核对目标后再继续。

普通 USB 桥进入 ESP 下载模式后，如果在首次写入前连接或切换波特率失败，工具只会向同一端口、同一次枚举的原桥请求恢复启动。请检查设备重新上线及运行版本。若已经开始写入或回读失败，保持供电并用原桥修复。

### 系统刷写期间的模式切换

系统阶段按 **D1s FEL → srgnboot → USB DFU → D1s 复位** 执行。初始已运行 uopbridge 时，主机发送 `0x52` 请求复位 D1s，由 BMC 预置的状态进入 FEL。已经在原生 FEL 时可直接继续。在正常系统中默认通过 BLE 请求 FEL，`--via usb` 改由 APP 请求。使用 `--manual-fel` 时，刷写器等待手动进入 FEL，包括启动时已经枚举了桥的情况。配套的 uopbridge 在首次 FEL 时预装，DFU 结束后进入桥接。仅写 NAND 时由桥请求正常启动，缺少配套桥时由 srgnboot 直接请求冷启动。组合更新先核对原物理端口、桥和 CDC 串口，再通过桥写入外设。自选旧桥缺少维护入口时才需从 FEL 再加载。

R0.5 的 FEL 加载桥复用齿轮救援画面，显示 USB FEL 注入原因并省略 BMC 和 BLE 字段。长按电源键 2 秒由 BMC 执行关机。DDR 或屏幕初始化失败时仍继续枚举 USB。保持同一物理 USB 连接，按工具提示处理模式切换。结束时应看到该端口重新枚举为正常 USB 模式（MTP、APP、FIDO、Electric Pass 或 Quick Start）。回读 NAND 还需切到 APP USB。[完整 USB 流程](../buildroot-next/package/epntool/epntool.py)

普通刷写保留 data。`--wipe` 会擦除 Linux 用户数据，`--scrub` 会强擦整片 D1s NAND 并重扫坏块，隐含 `--wipe` 且要求选齐三个系统分区。两者都不能用于只刷外设的命令。仅在任务明确要求相应操作时使用。

### OTA 中断后的 USB 恢复

BMC 发现 NVS 的 `app_ota/pending` 置位时会进入救援并拒绝普通启动请求。上次 OTA 中断后，须选齐受影响的系统分区。已确认受影响分区时也可走[无线恢复流程](ota-and-packages.md#分区修复和提交回执)。

**包含 `3fcc836a` 的主机工具仅在完整刷写 opensbi、boot 和 rootfs 后才会尝试清除升级保护。** 单刷 BMC、Logo 或只更新部分 NAND 会保留挂起标志。需要保留开机图、BMC 和用户数据时，可先用 `epntool flash --via usb --no-logo --dry-run` 核对计划。确认计划列出三个分区后，去掉 `--dry-run` 在原端口执行。恢复需要配套 USB 桥和 ESP 串口权限。

| 本次操作 | 检查挂起标志的时机 |
| --- | --- |
| 完整写入三个 NAND 分区，另写 BMC 或 Logo | 写入并回读通过，核对 ESP 分区表和 OTA 选槽数据后，在复位 BMC 前检查。 |
| 只写完整的三个 NAND 分区 | DFU 成功并直接进入预装桥后，先尝试正常启动。主机间隔 4 秒发送结束维护请求，连续两次后仍停在同一桥上，才通过原端口的 CDC 串口连接 ESP 检查。需要 esptool 和串口读写权限。未直接进入预装桥时无法自动清理。 |
| 仅写外设或部分 NAND、`epntool boot --via usb` 或 `--dry-run` | 均不清除。 |

键不存在或值为 0 时保留 NVS。仅在确认存在唯一且置位的有效 U8 条目（旧值 1 或新值 0x80 至 0x87）时，工具才将其标为已删除，随后回读整个 NVS 核对差异，保留型号、配对等配置。遇到加密 Flash、条目校验错误或串口归属不明时停止清理。恢复后仍需[核对实际写入结果](#刷后回读)。[结束维护与重试](../buildroot-next/flasher/flash.py) · [NVS 检查与回读](../buildroot-next/flasher/flash_esp.py) · [挂起标志读取](../packages/bmc_fw/main/app_ota.c)

上游 `f46be7ab` 中的主机工具检查范围较宽。USB 更新 BMC 或同时写入 NAND 与开机图时，工具在回读通过后检查 NVS 中的 `app_ota/pending`。仅写开机图不会清除标志。使用此版本时，挂起标志消失并不表示系统分区已经修复。

## 已运行设备的无线 OTA

首选与现场连接条件匹配的入口，以下预检同样只读取本地镜像。执行实际更新时移除 `--dry-run`。

```sh
# 通过 APP USB 让 BMC 开热点，电脑接入热点后经 HTTP 传输
epntool ota-wifi --via usb --ap --dry-run

# 直接通过 BLE 更新；实际执行时可用 --mac 指定 BMC
epntool ota-ble --dry-run

# 协商 MTU 为 247 时，使用 224 字节的加密前载荷
epntool ota-ble --att-payload 224 --dry-run

# 仅更新 BMC 应用（含 srgnboot 和 CH32）
epntool ota-wifi --via usb --ap --bmc --no-boot --no-rootfs --dry-run
```

电脑单独更新 BMC 时，正常运行的设备可通过 Wi-Fi 直接写 **ESP 备用槽**，D1s 保持运行至重启。此路径要求运行槽与启动槽一致、无暂存且未提交。主机确认回执为 `staged`、分区为另一槽且尚未重启后才提交。发送计数到达文件长度仍需等待确认。回执丢失时先查运行槽、启动槽和版本，不自动重传。若仅 BMC 的分帧更新中断且已进入齿轮救援，可用 `epntool ota-ble --bmc --no-boot --no-rootfs` 恢复。应用 OTA 保留 ESP bootloader，提交重启后需重建 BMC 的 Wi-Fi 会话。

主机 OTA 默认更新 boot、rootfs，可用 `--opensbi` 或 `--bmc` 增选目标。`--no-boot` 排除 boot 分区，只提交不重启用 `--no-reboot`。Wi-Fi STA 模式把 `--ap` 换为 `--ssid 网络名`，密码按提示输入。已有 Wi-Fi 会话可用 `--url` 并提供会话令牌。

主机组合 OTA 先暂存 BMC，再由**当前运行的 BMC** 提供 srgnboot 写入所选 NAND 分区，最后统一提交。首次切换直接刷写协议前，先单独更新含新版首级的 BMC 并重启。若组合升级中断，先核对 BMC 暂存、提交状态及已写分区，避免直接改刷其他目标。手机整包要求和暂存处理见[组合 OTA](ota-and-packages.md#组合-ota)，有线恢复见 [USB 恢复步骤](#ota-中断后的-usb-恢复)。[目标选择与预检](../buildroot-next/flasher/ota.py) · [无线协议实现](../buildroot-next/flasher/bmc_ota.py)

### 分帧 OTA 提交确认和延迟重启

操作前记录已配对设备的 ID 和本轮命令打印的最后一份 END 回执。会话号用十进制。`bmc` 表示只更新 BMC，`system` 表示只更新 NAND，`combined` 表示组合更新。组合更新使用最后一份 NAND 镜像的会话号和长度。将下例中的变量替换为本轮记录。

```sh
epntool ota-status --mac "$BLE" --device-id "$ID"
```

- 若 `ota-finish` 超时，提交结果未知。先核对设备 ID、会话、目标和持久化字节数。仅当同一轮 END 已完成且仍待提交时，执行 `epntool ota-finish --mac "$BLE" --device-id "$ID" --target "$TARGET" --session "$SESSION" --size "$BYTES"`。如果设备已经提交，工具只查询，不再提交。
- 若使用 `--no-reboot` 或已确认 BMC 提交，执行 `epntool ota-reboot --mac "$BLE" --device-id "$ID" --target "$TARGET" --session "$SESSION" --size "$BYTES"`。纯系统更新提交后使用 `epntool boot --mac "$BLE"`。
- 若重启回复丢失，设备可能已启动。重新连接并核对运行版本和槽位，避免重复发送重启或重新上传。状态不全、会话不同、需要修复其他分区时，工具停止操作。

仅通过 Wi-Fi 直传 ESP 备用槽时，没有分帧 END 回执。请通过原 Wi-Fi 固件接口检查暂存和运行槽，按该接口的独立流程处理。

## 刷后回读

设备完成启动并切到 **APP USB** 后，仍在生成本次镜像的 Buildroot 根目录执行。先检查本地计算出的计划，再读取设备。

```sh
epntool verify --only boot rootfs --dry-run
epntool verify --only boot rootfs
```

完整系统刷写后执行 `epntool verify` 会依次比较 opensbi、boot 和 rootfs。工具按各镜像的**实际字节长度**读取对应 MTD 分区，对照主机和设备的 SHA-256；每项应输出 `VERIFIED`。分区尾部、data、ESP、CH32 和屏幕/触控行为均超出这条命令的检查范围。使用 `epntool package list` 核对实际启动的 BMC 槽、首级、触控版本和应用来源。rootfs 换版会自动隔离旧 upper，见[软件包管理](ota-and-packages.md)。[回读实现](../buildroot-next/package/epntool/epntool_device.py) · [根文件系统组装](../buildroot-next/board/rhodesisland/epass-next/overlay/preinit)
