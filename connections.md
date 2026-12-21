# 设备连接与客户端

## Next 网页管理器

网页源码位于可选的同级仓库 `devman_web_next/`，构建说明见其中的 `README.md`。进入该目录后用 `npm ci` 安装依赖，再用 `npm run dev` 启动本地站点。前端默认读取同一工作区的 `buildroot-next/output/images/`。

[设备管理器](https://epnext.iccmc.cc/) 通过 WebUSB 连接。USB 选择页的「管理 APP」指向 [手机入口](https://epnext.iccmc.cc/app)。网络组合码和 BLE 配对码（含快速上手「配对手机」页及设置「蓝牙与设备」）使用 `https://epnext.iccmc.cc/pair#`，后接 v1 参数；未安装 App 时浏览器打开下载与配对说明页，已安装时交给 Android 管理器处理，网页本身不建立无线管理会话。新版 Android、投屏程序和 epntool 配对解析器按相同域名校验。

手机访问普通网页时会看到可关闭的 App 提示。`/app` 和 `/pair` 由 Android App Links 关联，站点的 `/.well-known/assetlinks.json` 仅列 Next 包名与发布证书。有效配对链接落入网页时，Android 浏览器尝试通过指定包名的 Intent 打开客户端，也可手动点击。微信与 QQ 内提示改用系统浏览器。回落地址、桌面下载二维码和[手机更新清单](eppk-repository.md)都不含配对数据。安装完成后需重扫通行证上的临时码。

### Android 配对与绑定

Android 从系统链接或投屏扫码入口收到 `mode=ble` 时，转交管理器的蓝牙设备选择框。它与 App 内扫码共用 [配对码解析器](../epass-next-mobile/cast/src/main/java/cc/iccmc/epass/cast/PairCode.java) 和[蓝牙配对流程](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/WirelessScreen.kt)。管理器在已有操作结束、附近设备权限获准后再处理二维码，显示扫描状态和失败原因。热点与局域网投屏码仍由投屏模块处理。

Android 管理器「设备 → 无线连接」在列表下方常驻显示通行证配对路径。只有设备正在发送可连接广播，且开放了配对、处于救援模式或已有匹配的本机绑定时，设备行才可点。管理器按固定管理地址匹配可解密的本机绑定，广播提供设备 ID 尾码时还须核对尾码。列表只预判可用性，连接时仍按完整设备 ID 认证。

Android 已连接时，在「设备 → 断开连接」或「设备 → 调试工具 → 断开连接」结束蓝牙会话并释放管理网络。手机保留绑定，下次可从「设备 → 无线连接」重新连接。

要删除手机保存的绑定，在手机「设备 → 忘记绑定」核对设备标识，再点「确认忘记」。切换设备会关闭确认弹窗。忘记绑定后需重新配对。通行证上保存的绑定仍由「设置 → 连接与设备 → 蓝牙与设备」管理。

管理器的蓝牙配对和无线投屏共用 ZXing 的 `CaptureActivity`。[应用清单](../epass-next-mobile/androidApp/src/main/AndroidManifest.xml) 将扫码页方向设为 `locked`，覆盖组件默认的 `sensorLandscape`，扫码期间保持进入时的屏幕方向。

### 网页 USB 更新

APP 管理接口将 D1s SID 的四个小端字格式化为 `EP-` 加 32 位十六进制序列号。维护引导的 DFU 和 WebUSB 外设桥使用相同序列号，允许浏览器按板匹配分别授权的设备。ROM FEL 没有序列号，必须重新选择，主机写入前复核芯片。仅刷 NAND 时，DFU 结束后直接请求正常启动。组合更新则切至预装的外设桥。

[系统更新](https://epnext.iccmc.cc/system) 可更新 BMC 活动应用槽，支持与 NAND 分区和开机图一起提交。[开机 Logo](https://epnext.iccmc.cc/studio) 可读取首级容量、写入自定义图或恢复默认。网页与 CLI 共享 Buildroot 的 `uopbridge/bridge-srgncity.bin`。网页单独写外设从 FEL 入口偏移 20 进入，组合更新在 Mostima 标志中置位 bit 5，详见[桥描述符和入口](https://github.com/rhodesepass/uopbridge/blob/d4c8144dab6c297c4c97230bb1e395eadf87a1b9/README.md#单一桥镜像)。

网页端「工具 → 首次刷机」可直接从 FEL 启动，使用线上固件重装并清空系统盘和 BMC，支持填写型号。操作范围与启动复核见[网页端首次刷机](flashing.md#网页端首次刷机)。

Windows 下 `ePass Web Bridge` 的 USB 2.00 全速设备描述符和 Microsoft OS 1.0 兼容 ID、接口 GUID 用于匹配 WinUSB。网页端「连接帮助」里的驱动包仅处理 FEL 和 DFU。首次授权仍需在浏览器选择 USB 桥。进入 ESP 下载模式或同步 ROM 时若设备断开或 USB 请求超时，网页会查找唯一匹配原序列号的桥，重新打开后重试一次握手，不自动重放擦写命令。

### BMC 无线更新网页

[BMC 维护页](../packages/bmc_fw/web/ota.html)可通过蓝牙或设备 Wi-Fi 会话传输固件。无线更新 BMC 时先写备用槽。传输期间可点「中止更新」，中止不会撤销已写入的 NAND 内容。进入提交阶段后按钮停用。提交回执丢失时，[页面](../packages/bmc_fw/web/ota.js)查询 `ota-status`，同一会话已完成、升级保护已清除且 BMC 提交状态符合本轮目标时，才开放「启动已更新系统」。遇到「提交结果未确认」请先[检查设备状态](../packages/bmc_fw/docs/ota-recovery.md#网页中止)，勿直接重传。

## 设备配网和飞行模式

[无线网络页](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/src/ui_screens/screens/screen_wifi.c)沿用设置菜单的标题、焦点框和六行滚动列表。首行返回设置，默认选中扫描附近网络。网络名和信号强度分列显示，隐藏网络名称和密码使用[侧滑输入法](applications.md#侧滑输入法-epass-ime)。密码默认英文，以星号显示，开放网络留空。使用已保存网络的应用可以在前台复用 STA 租约，应用退出时释放。

在主界面「设置 → 连接与设备 → 无线网络」扫描或手动输入 2.4 GHz 网络。STA 试连取得 IP 后立即断开，再原子替换 `/root/.epass/wifi.conf` 中的一组凭据。文件权限为 0600，十六进制编码不提供加密。失败或超时保留原配置。「忘记已保存网络」删除配置。设置页创建的临时热点在退出该页时释放。

从扫描结果选择开放网络会直接试连。隐藏网络选「手动输入网络」，输入网络名称（1～32 个 UTF-8 字节），选「完成」进入密码页。加密网络密码为 8～63 字节，密码页禁用中文拼音。第 4 段下滑选「完成」开始试连，长按打开功能菜单选「取消」可返回网络菜单。

手机「设备 → ePass 设置 → 连接与设备 → 无线网络」与「设备 → 调试工具 → 网络配置」打开[同一页面](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/NetworkToolsContent.kt)。点「配置局域网」，填写手机所在的 2.4 GHz 网络，再点「验证并保存」。若要移除通行证上保存的网络，点「忘记已保存网络 → 忘记网络」。

「飞行模式」由 C3 保存，跨关机和重启生效。开启时断开 BLE 管理和 HID、停止管理广播及擦身广播与扫描、关闭 Wi-Fi 并拒绝新的热点、STA 和扫描请求。关机也不做擦身唤醒，救援时可使用 USB。关闭后恢复原蓝牙与擦身策略，Wi-Fi 等应用申请。主界面左上角在电池图标左侧显示蓝牙、双人箭头（擦身正在运行）、天线加 AP（热点）或 Wi-Fi 加 STA（连接路由器）。飞行模式下仅显示飞机。图标来自 BMC 的实际活动状态，Wi-Fi 图标表示模式已开启，连接中也会出现。

本地联调版 BMC 收到普通关机或充电结束请求后，等待 300 ms 再尝试关闭 Wi-Fi 和主电源。停网失败时保持供电，每隔 300 ms 重试，Linux 无需重发。停网成功后，C3 拒绝新建 Wi-Fi 连接和扫描，直至主电源再次成功开启。单独复位 D1s 时，旧的 APP READY 失效，须等新一轮就绪后才能访问无线文件。[启动与关机处理](../packages/bmc_fw/docs/boot-power.md)

板端程序使用 [epnetwork](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/common/epnetwork/epnetwork.h)。在工作线程中用零初始化的 `epnetwork_lease_t` 调用 `epnetwork_acquire`，选择 `EPNETWORK_STA` 或 `EPNETWORK_AP`。用完在所有退出路径调用 `epnetwork_release`。已占用时返回 `-EBUSY`，未配网时 STA 返回 `-ENOENT`，飞行模式下禁止启动。应用只提供业务所需的连接方式选择，配网由主界面负责。

### BMC TCP 与应用 TLS

SDK 的 epnetwork 2 使用 [C3 字节流](../packages/bmc_fw/main/bmc_tcp.c)。拿到本地 STA 租约后，零初始化 `epnetwork_tcp_t` 并调用 `epnetwork_tcp_open(&tcp, &lease, host, port)`。C3 在独立任务中解析 IPv4 地址并建立非阻塞 TCP。每个本地会话同时使用一个流。发送和接收按实际返回字节数推进，单次上限分别为 84 和 1920 字节。`-EAGAIN` 表示稍后重试，非空读请求返回 0 表示对端结束。遇到其他错误应关闭连接，不重发不确定是否已被消费的数据。退出时先 `epnetwork_tcp_close`，再释放租约。

HTTPS 在 D1s 应用里链接静态 mbedTLS，使用上述接口作为 BIO。应用需要提供信任根、设置主机名、要求验证并检查系统时钟。可参考[哔哩哔哩客户端](https://github.com/inapp123/epass-bilibili)中的 `src/https.c`。升级 BMC 和 SDK 后重新链接应用。[Linux 快速轮询补丁](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0056-epass-tcp-fast-poll.patch) 仅优化 net-tcp 请求，使用现有 network_request 节点。[0057](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0057-epass-bmc-tcp-payload.patch) 在 SPI 帧里直接传送二进制负载，由内核转换为 sysfs 文本。必须与支持 pull 的 BMC 和 epnetwork 一起部署。应用这些补丁需重新展开内核源码并重新构建，单独 linux-rebuild 不会重新打补丁。

C3 经 `network_request` 接受 `net-ap`、`net-sta` 和带会话令牌的 `net-drop`。本地会话持有 `/run/epnetwork.owner` 文件锁。进程异常退出后，主界面下次查询 `net-radio` 时可回收失去持有者的本地会话。令牌不匹配时不会停止新会话。手机管理热点沿用 BLE 所有权机制。切换飞行模式用 `net-flight 1` 和 `net-flight 0`。这些接口依赖同版 BMC、主界面、公共库和副屏。无线状态栏还依赖 `epass-fonts` 的新版图标子集，单独替换 `app_720` 会导致旧字库缺字。

## USB 管理与无线管理

通行证「设置 → 连接与设备 → USB 模式」可预选下次连接使用的模式。服务在 FunctionFS 枚举后恢复 `/root/.epass/epass_usb_mode` 中的选择并显示选单。已有模式时，自动弹出的选单可返回或等 30 秒收起。D1s 拔线后 MUSB 可能仍报告 `configured`，[补丁 0035](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0035-usb-gadget-expose-udc-frame-number.patch)提供帧计数供[服务](https://github.com/rhodesepass/usb_aio_handler/blob/8b9a57a941617fa1d27fbb1d282b0b2003da6288/src/manager.c)判断断线，下一次枚举时再恢复模式。

无线文件由 D1s 驱动 SPI0 时钟，通过 `/dev/epass-bmc-files` 交换数据。控制与小帧使用 24 MHz，大帧默认 32 MHz，每片载荷最多 4032 字节。客户端根据 C3 可用内存协商逻辑帧长，两端校验事务编号和 CRC。[epnfiles](../buildroot-next/board/rhodesisland/epass-next/src/epnfiles.c) 在逻辑写入完成 `fdatasync` 后回复。连续块之间先快速轮询，再按 1 ms 间隔等待。

[USB 副屏脚本](../packages/epass-remote-disp/usb.sh)持有 `/run/epass-usb-display.lock` 后调用 `usbaioctl display`。USB 服务释放控制器并进入 `DISPLAY`，期间拒绝切换功能。[接收进程](../packages/epass-remote-disp/receiver.c)继承锁，父脚本异常退出时由内核终止接收进程。电脑断开连接不释放锁。脚本正常退出时自行拆除副屏 gadget，异常退出则由 USB 服务在取得锁后清理。两个组件可独立升级。仅在服务明确不识别 `display` 时，脚本才用 `none` 手动交接。副屏异常退出后的自动回收需要同时安装 USB 服务 1-r4 和远程显示服务 1-r5 或更高版本，详见[恢复与测试](testing.md#usb-服务恢复与测试)。

旧服务的识别依据是 `usbaioctl display` 返回以 `ERR usage:` 开头的答复。脚本先记下 `greeter`、`epass`、`mtp` 或 `fido`，正常退出时恢复原功能。其他错误会中止启动。

USB 和 Wi-Fi 设备信息包含 `platform=srgncity`、`arch=riscv64` 和 `model`。BLE 配对和管理信息使用 BMC 中同一份平台与型号。主机工具校时按平台和架构识别设备。型号供显示，配对和用户别名仍绑定 `device_id`。更改型号见[刷写指南](flashing.md#型号与平台)。

Android 管理器建立热点前读取手机当前 Wi-Fi 频率。设备声明 `wifi_ap_channel`，
且主连接位于 2.4 GHz 信道 1～11 时，通过加密 BLE 发送 `wifi-ap-owned N`，
尽量让两条 Wi-Fi 连接共用信道，减少手机在两个信道之间切换的等待。其他情况由
C3 扫描选频。已经运行的热点沿用原信道和会话。普通文件经 Wi-Fi 批量传输时，
上传、下载和回读校验共用设备在 `/v1/capabilities` 公布的 `files_batch` 与 `files_burst_size`。联调版 BMC 把 lwIP 默认 TCP 发送缓冲限制为 4320 字节，给并发的 BLE 和 Wi-Fi 收发留出内存。排查长时间停滞时，保持蓝牙连接并连续下载大文件，对照 [BMC 批量传输说明](../packages/bmc_fw/docs/wifi-files.md#批量传输)检查可用堆和传输进度。

**USB 管理**从电脑的 `epntool usb` 进入。Android 管理器只使用蓝牙和 Wi-Fi。板上选择「管理 APP」，D1s 的 `usb_aio_handler` 提供文件和命令接口。USB 模式选单在主界面，gadget 配置与枚举在独立守护进程中。若菜单已切换却连不上，先查物理端口、当前枚举模式及守护进程。能读取 `devinfo` 后，再检查目标文件和应用进程。[主机命令](../buildroot-next/package/epntool/README.md) · [USB 服务源码](https://github.com/rhodesepass/usb_aio_handler/tree/8b9a57a941617fa1d27fbb1d282b0b2003da6288/src)

电脑复制文件时，按通行证的 USB 模式区分同名文件的处理。以下行为依赖 [Buildroot 的 USB 服务补丁](../buildroot-next/package/usb_aio_handler/README.md)。

| USB 模式 | 写入与中断处理 |
| --- | --- |
| 管理 APP | `epntool usb cp` 和 `epntool sync-apps` 每次上传都在目标目录独占创建 `.epass-usb-*`，设置所需权限并同步后才改名。设置权限失败会保留原文件。向不支持 Unix 权限的卡复制普通数据时，可用 `epntool usb cp --no-perm`。另一个传输编号同时写同一路径会收到 `upload target busy`，请等前一任务结束或取消。同一编号重新开始会取消前一次传输。 |
| 文件 / MTP | 新建对象遇到同名文件会拒绝访问。请改名上传并核对新文件。部分编辑会直接改原文件，电脑若已主动删除旧文件，设备无法保留副本。写入不足、同步或关闭失败会报告传输不完整，取消或失败后请检查并清理本次新建的残缺文件。 |

使用 [USB 组件工作副本](../packages/usb_aio_handler/PROTOCOL.md#52-上传文件)联调「管理 APP」时，服务还会识别同一目录的不同路径。上传期间，其他上传、删除和改名操作若会改动目标、暂存文件或它们依赖的上级路径，服务会返回 `upload target busy`。请等待原任务结束，或改用其他目标。不同目录仍可同时上传同名文件。数据端点关闭时服务会清理在途上传，保持连接时空闲 300 秒的会话也会释放。

[当前配方](../buildroot-next/package/usb_aio_handler/usb_aio_handler.mk)锁定的 `8b9a57a` 加包内补丁只包含基础暂存保护。联调上述改动时，先从同一版源码构建板端服务和电脑端工具，结束传输后更新板端 USB 组件并重启服务，再使用配套电脑端的 `epntool usb hello` 核对协商结果。重启服务会断开 USB 连接。双方支持 `file_put=offset-sha256` 时，电脑可按偏移重试丢失回执的分块。任一端仍使用旧协议时，中断后请重新上传整个文件。[主机回归与版本核对](testing.md#usb-服务恢复与测试)

通行证「设置 → 连接与设备 → USB 模式 → 文件 / MTP」在进入时核对 SD 卡。请先插好卡，等挂载完成后再进入。换卡或重新挂载后，重新选择该模式，并在电脑上核对存储列表。若上一轮退出超过 6 秒，USB 管理服务会结束等待，旧线程清理完成前无法重新进入 MTP。请稍后重试，持续失败时先停止传输，再重启通行证。详见[存储配置和会话检查](../buildroot-next/package/usb_aio_handler/README.md#文件--mtp)。

主程序缺失、不可执行或干员目录初始化失败时，[S01app](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S01app) 会唤起 USB 服务并最多尝试 15 次切换到 MTP。`MTP rescue ready` 表示服务已接受请求，仍需在电脑上确认设备已枚举。`MTP rescue unavailable` 表示请求未成功。这个入口与 BMC 的齿轮救援相互独立。

**无线管理**从 ESP32-C3 进入。BLE GATT 采用应用层配对与会话加密（`0x0a` `auth` 特征执行 ECDH P-256 + HKDF-SHA256 握手，`0x02..0x09` 全通道 AES-128-GCM 逐包加密，不依赖系统 BLE SMP 绑定），C3 NVS 维护 8 槽 LRU 绑定表与最多 32 字节 UTF-8 自定义设备名。主机端通过 `epntool pair` 配对。Android 在蓝牙选择器中扫板上「设置 → 连接与设备 → 蓝牙与设备 → 配对新设备」的 `mode=ble` 二维码一步配对，也可通过 6 位配对码或统一齿轮救援态 15 秒内短按电源键确认配对。Linux 界面通过 `ble_request` 与 BMC 交互，命令行可用 `epnbmc ble`。认证后可经 BLE 读状态、浏览文件、看 BMC 日志，或通过 BMC 转发的 UART 访问 D1s 控制台。大文件传输时客户端经加密控制通道建立 Wi-Fi 会话，HTTP 请求由 C3 转成 SPI 文件请求。Linux 的 `epnfiles` 通过 `/dev/epass-bmc-files` 收取请求，在 NAND 或 SD 的目标路径执行操作。若能看到电池状态却无法读文件，可沿 SPI 驱动、设备节点、`epnfiles`、目标挂载点依次检查。[BLE 配对与统一齿轮救援协议](../packages/bmc_fw/docs/ble-pairing.md) · [手机管理器](../epass-next-mobile/README.md) · [文件请求和响应格式](../packages/bmc_fw/docs/wifi-files.md)

连续使用临时管理热点时，Android 可能仍在释放上一次连接。管理器会短暂等待。如果同一进程刚关闭热点，重新连入或建立管理会话失败时，管理器会在核对当前蓝牙设备后尝试重新连接一次。这个过程只处理握手，已发出的写入请求不会自动重发。若提示「未能加入 ePass 热点」，请保持管理器在前台，检查 Wi-Fi 和附近设备权限，等旧网络断开后再试。

USB 和 Wi-Fi 的干员包操作最终共用板端目录管理。主素材在 `/assets`，SD 素材在 `/sd/assets`，运行时索引在 `/run/epass-operators/catalog.json`。文件已经上传但主界面未出现新干员时，先查目标盘和索引里的条目，再查主程序是否在播放安全点载入新索引。[干员目录、缩略图与包管理接口](../buildroot-next/package/epass-operators/README.md)

### 无线终端和启动诊断

在手机「设备 → 无线终端」选择「命令行」发送整行和回车，或选「逐字输入」。[逐字输入](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/WirelessTerminal.kt)立即发送输入法已确认的文字，输入区只显示尚未确认的候选。输入法连续组词时，已确认部分会先发出。没有组词且停顿 450 ms 后才清空本地编辑缓冲，停顿本身不会提交拼音。批量删除按 Unicode 码点数发送退格（`0x7f`），替换时先退格再发送新文字。终端根据 APP 串口回显定位闪烁光标，光标不写入可复制文本。开启「跟随输出」时，显示区域随光标移动。

手机「设备 → 调试工具 → 诊断采集」先订阅 BMC 日志和 APP 串口，再复位 D1s。点「完成采集」接收尾部数据并分享日志。诊断采集、实时日志和无线终端共用通知通道，同一时间只能使用一项。联调版 [BMC](../packages/bmc_fw/main/bmc_debug.c) 合并串口短包，按每条成功发送的通知推进读取位置，并为控制事件预留缓冲。若手机提示「BMC 串口缓冲区已覆盖」，说明部分输出已经丢失，需将命令分段执行或限制输出速度后重试。

### Android 文件管理

Android「设备 → 文件管理」默认从 `/root` 开始，可返回 `/`。目录按设备游标分页，最后五项中有一项进入视口时自动续读，失败后保留列表并允许重试。目录帧只含名称，停止滑动后手机通过 BLE 串行查询可见条目的类型和大小。点铅笔图标「打开路径」可直接输入设备绝对路径。目录版本变化、游标停滞或出现重复条目时，刷新后从头读取。旧版文件服务没有目录版本信息，分页期间请避免增删文件。

普通文件每段预览 1536 字节，首段含零字节或解码出现替换字符时默认显示十六进制，可切换为文本或按字节偏移量跳转。点「跳转」可输入从 0 到文件大小减 1 的十进制字节偏移或 `0x` 开头的十六进制数。1 字节到 8 MiB 的 PNG、JPEG、WebP、GIF 可点「预览图片」，手机读取整个文件后缩放显示。

在手机「设备 → 文件管理」进入目标目录，点「新建文件夹」，输入名称后点「创建」。需要支持 BLE 建目录的 BMC。创建成功后自动刷新列表。

已认证的 BLE 文件通道允许在已有目录下创建单层目录。操作码 5 只携带绝对路径，偏移和长度均为零。BMC 拒绝空段、纯空格段、`.`、`..`、反斜杠和 ASCII 控制字符。Linux 遇到同名条目返回 `EEXIST`。[请求校验](../packages/bmc_fw/main/ble_files.h)

打开普通文件后点「下载」。手机收完文件后会再查设备上的类型和大小，核对通过才打开系统保存窗口。取消选择会删除缓存。选好位置后如保存失败，可在详情中核对手机目标地址和通行证来源路径。若保存途中退出管理器，回到文件页后按提示检查目标文件，必要时重新下载。

上传时选择手机文件，检查或修改「设备目标路径」，再点「确认上传」。仅允许替换原名完全一致的普通文件。单个文件须小于 4 GiB，还要留足手机缓存和设备暂存空间。

普通文件不超过 64 KiB 时直接通过加密 BLE 传输，超过时临时连接 Wi-Fi。上传使用同目录逻辑临时名，Linux 在目标挂载点暂存，回读校验后改名。整图预览也按此分界选择通道。覆盖前还要按原文件大小选择核对通道，因此用小文件替换大文件也可能需要 Wi-Fi。目录分页和按偏移读取不受这个文件大小限制。BMC 对普通文件的 BLE 分块写入则检查每块结束位置不超过 65,536 字节。

两盘共用[文件操作限制](../epass-next-mobile/docs/文件操作限制.md)。每级名称最多 255 个 UTF-8 字节，完整绝对路径连同分隔符最多 1916 字节（EFS1 小帧 1948 字节减 32 字节头）。上传绑定时两条路径合计也受此限，管理器为同目录的 `/.epass-upload-` 和 16 位十六进制后缀预留空间。因此能打开的路径可能无法上传。新建和上传时按目录实际名称核对大小写、DOS 8.3 短名冲突及别名。点错误提示左侧的信息图标可查看操作、路径、原因和文件规范。[手机页面](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/DeviceFilesPage.kt) · [目标检查](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/DeviceFileRules.kt)

[Buildroot 配方](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk)锁定的 BMC `6e872cc` 已支持蓝牙新建文件夹（操作 5），尚未包含下文的条件提交及上述蓝牙、TCP 缓冲调整。本地 BMC `17eebed` 的 [BLE 文件通道](../packages/bmc_fw/main/ble_files.h)已允许操作 20～22。条件提交还需配套使用 Android 管理器 `e12e65a` 和 Buildroot `bdbc87b3` 中的 [Linux 文件服务](../buildroot-next/board/rhodesisland/epass-next/src/epnfiles_upload.h)。若提示「设备不支持安全上传」或「无法绑定上传目标」，请核对[实际使用的源码](workspace.md#联调首级和-bmc)和设备上的版本。文件管理会停止上传，不再尝试旧版改名。

### 无线上传的协议路径与落盘路径

以手机「设备 → 文件管理」写入 `/root/music/song.mp3` 为例，点「确认上传」后，手机先经蓝牙排他创建逻辑路径 `/root/music/.epass-upload-abcd`，同时绑定同目录下的原文件或尚未占用的名称。系统盘和数据盘都在扫描目录前完成绑定。切换到 Wi-Fi 后，[WirelessFiles.writeAtomicFrom](../epass-next-mobile/shared/src/commonMain/kotlin/cc/iccmc/epassnext/wireless/WirelessFiles.kt) 沿用同一设备上的任务，分块写入、回读校验后提交。手机与 BMC 均无需知道物理暂存位置。

以下三个 [EFS1 操作](../packages/bmc_fw/docs/wifi-files.md#文件管理的条件提交)的偏移均为 0。C3 检查临时名称中的 `.epass-upload-` 前缀和 1～16 位小写十六进制后缀，绑定时还会核对两条路径的父目录一致。已绑定的任务只能提交到原目标，不能再用旧操作 7（改名）或 6（删除）提交或取消。

| 操作 | 请求与结果 |
| --- | --- |
| 20 绑定 | 路径字段为临时路径，附加数据为目标绝对路径。目标存在时返回 20 字节文件状态，包含大小、修改时间和模式。新名称返回空载荷。 |
| 21 提交 | 只传临时路径。服务复核挂载点、父目录和目标，再发布新文件。 |
| 22 取消 | 只传临时路径。服务核对并移除该任务的暂存文件，保留目标和恢复副本。 |

手机从取得暂存路径起每 45 秒向文件服务续期。若连接长时间阻塞导致暂存过期，请重新确认目标并上传。文件管理在覆盖前记录原文件状态与 SHA-256。临时文件回读通过后，手机再次核对目录、目标类型、状态和内容摘要。原文件发生变化或新文件名已被占用时停止上传。若原文件与待上传内容一致，复核通过后跳过替换。手机复核后，设备还会检查实际移出的目标。

Linux [epnfiles 暂存实现](../buildroot-next/board/rhodesisland/epass-next/src/epnfiles_upload.h) 以完整协议路径登记任务，本例中将文件实际写入 `/root/.epass-upload/part-<16 位随机小写十六进制数>`。不同目录可使用相同的临时名。不使用该临时命名的直接写入和 USB 文件传输不经过这层映射。

新建文件只在原路径仍为空时发布。覆盖时服务先以 `RENAME_NOREPLACE` 移出目标，复核原文件的描述符、状态和写入事件，确认无变化后才以同一标志发布新文件。这几步期间其他程序可能短暂读不到原路径。

出现「上传目标已变化」时请刷新后重新确认。移出旧文件后若提交失败，服务会尝试在原路径仍为空时将它移回。若另一个程序已占用文件名、设备报告再次冲突（`EUCLEAN`），或服务在此时中断，请先核对目标，再用通行证「主菜单 → 05 文件」检查挂载点下的 `.epass-upload/save-<临时路径末尾的十六进制数>`。上例是 `/root/.epass-upload/save-abcd`。该恢复副本不随未完成的 `part-*` 暂存一起清理，请另存并核对内容后决定是否恢复原名。

暂存目录位于目标挂载点根下。即使同在 NAND 上，`/root`、`/assets`、`/dispimg` 和 `/app` 也是独立绑定挂载，跨挂载点改名会返回 `EXDEV`。例如 `/sd/music/song.mp3` 暂存在 `/sd/.epass-upload/`。服务按挂载 ID 选择位置，无法匹配时拒绝上传。无线目录列表隐藏专用目录，本机文件管理器仍可能显示它。

访问 `/sd` 时，服务根据打开的描述符和 `/proc/self/mountinfo` 核对挂载 ID、设备号、`vfat` 类型和 `/dev/mmcblk` 来源。未挂载时拒绝访问（`ENODEV`），避免把数据写到 NAND 上的同名空目录。换卡、重新挂载或父目录被替换后，任务可能返回 `ESTALE`，请刷新并重新确认目标。

- 提交回执丢失时，手机先查临时路径。临时路径已消失，且目标长度、内容和复查状态均符合预期时可确认成功。临时文件仍存在时，先验证内容和目录，确认属于本次上传后才清理。无法判定时显示「上传结果待确认」，请重连并核对目标文件后再决定是否重试。
- 最多同时登记 16 个任务。上传取消后，只在原设备会话内清理本次排他创建的临时文件。发出提交后若结果未明，不盲删临时路径。服务每 10 秒检查一次，回收空闲至少 120 秒的任务。查询临时文件状态、写入和回读均刷新计时，任务过期后继续写入返回 `ENOENT`。
- 正常退出时服务清理在途任务。异常退出或断电后，服务启动、检测到新挂载时只扫描专用目录，只删除符合 `part-*` 暂存命名的普通文件。请勿在其中保存个人文件。旧版散落在用户目录的 `.epass-upload-*` 不会自动删除。
- 在 `buildroot-next/` 执行 `make -j"$(nproc)" epass-tools-rebuild` 更新服务产物。工作区根目录执行 `python3 -m unittest discover -s packages/bmc_fw/tests -p 'test_*files.py'` 验证协议和暂存清理。安装了 `bwrap` 和 C 编译器的 Linux 主机可另跑[未挂载测试](../buildroot-next/package/epass-tools/tests/test_epnfiles_sd.py)。正式构建的 `--stdio` 默认禁用上传映射和自动扫描。跨端测试见[无线文件与管理器](testing.md#无线文件与管理器)。

### 电脑通过 Wi-Fi 传输文件

用 `epntool wifi --ap` 或 `epntool wifi --ssid MY_WIFI` 建立会话。电脑接入同一网络后，用 `epntool wifi --status --show-token` 核对地址和令牌。以上命令默认通过「管理 APP」的 USB 接口控制设备，已配对的电脑也可给每条 `epntool wifi` 命令加 `--via ble`。

将输出中的 `URL` 赋给 shell 变量 `EPASS_WIFI_URL`，将 `BMC_TOKEN` 的值导出为环境变量 `EPASS_WIFI_TOKEN`。在工作区根目录运行 [Wi-Fi 文件工具](../packages/bmc_fw/tools/wifi_files.py)。下面的示例将本机普通文件传到设备并下载到另一文件，完成后关闭本次会话。

```sh
python3 packages/bmc_fw/tools/wifi_files.py --url "$EPASS_WIFI_URL" put ./test.bin /tmp/test.bin
python3 packages/bmc_fw/tools/wifi_files.py --url "$EPASS_WIFI_URL" get /tmp/test.bin ./received.bin
epntool wifi --stop
```

- `put` 用操作 11 排他创建同目录暂存，核对写入量、本机源文件状态和远端暂存长度后，用操作 7 改名覆盖指定路径。两条路径合计最多 1916 字节，设备要能同时容纳新旧文件。中断时工具尝试取消暂存。此命令不绑定原目标，请避免并发修改同一路径。改名回执丢失时，先用 `get` 下载到另一位置核对。
- `get` 先在本机目标目录写入 `.epass-get-*`，复核远端大小、修改时间和模式，完成本机写入、同步及关闭后，才替换目标普通文件或发布新文件。同一秒内等长改写可能无法仅凭元数据识别。更多限制见[维护工具说明](../packages/bmc_fw/tools/README.md)。

## 纯离线擦身通信

「擦身总开关」默认关闭，统一控制名片广播和接收。只在首次打开时弹出提醒，默认选中「暂不开启」。选择「我已知晓，开启」后，通行证、Android 和离线网页共用同一份确认记录。取消或长按返回会保持关闭，下次打开时重新询问。关机、切换策略、关闭再开启或清空名册均保留确认记录，恢复出厂设置后重新询问。

总开关与名片可以按任意顺序设置。只有打开总开关并保存了名片，设备才会按策略收发。关闭总开关后仍可制作名片、查看名册和调整策略，手机管理蓝牙不受影响。

通行证、Android 和离线网页共用 24 款 32×32 四色预设。通行证和手机各自维护本地徽章库，互不自动同步。名片带有独立的图案或预设编号，移动、改名和删除本地徽章都不会改变已经写入的名片。

| 显示序号 | 预设徽章 |
| --- | --- |
| 1～6 | 罗德岛、危机合约、莱茵生命、企鹅物流、整合运动、龙门近卫局 |
| 7～12 | 黑钢国际、巴别塔、深海猎人、拉特兰、卡西米尔、喀兰贸易 |
| 13～18 | 合成玉、至纯源石、热水壶、龙门币、十连寻访凭证、应急理智合剂 |
| 19～24 | 高级作战记录、赤金、固源岩、扭转醇、D32 钢、金酒之杯 |

维护[徽章底稿](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/tools/streetpass_badges.txt)时，每块首行依次为广播编号、名称和四个 RGB 色值，下方每行 32 格，`.`、`+`、`x`、`#` 依次对应色号 0～3。[生成器](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/tools/streetpass_badges.py)将三端底稿转换为 RGB565 调色板和点阵。配方锁定的脚本要求 `drm_app_neo/` 同级的 `mobile_app/`、`epass_bmc/` 分别指向 `epass-next-mobile/` 和 `packages/bmc_fw/`。先核对脚本中的 `ANDROID`、`WEB` 输出位置或在独立检出目录准备这些别名，再从工作区根目录运行 `python3 drm_app_neo/tools/streetpass_badges.py`。加 `--check` 可只核对三端资源。生成后执行 `python3 packages/bmc_fw/web/build_console.py` 打包离线页。

手机未连接时，进入「擦身通信 → 打开徽章库」可离线新建、命名和管理多份画稿。已连接时点顶栏「徽章库」。[像素画编辑器](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/BadgeEditor.kt)直接处理四个小端 RGB565 色值和 256 字节像素索引，每字节从高位到低位排列四格。名片编辑器里的「完成」只更新草稿。「换一个匿名 ID」也要点「写入名片」才生效。

Android [名片协议](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/StreetPass.kt)按 UTF-8 字节计数，昵称必填且最多 48 字节，预设徽章的签名最多 240 字节，自定义徽章的签名最多 153 字节。换成自定义徽章后若超限，手机保留原文并提示缩短签名或改用预设。写入时每次发送最多 108 字节的名片内容，核对累计长度后提交，再回读整张名片。详见[手机端操作](../epass-next-mobile/README.md#擦身通信)。

主菜单「03 擦身通信」右侧的红色角标显示未读偶遇次数，超过 99 次显示「99+」。亮屏时收到的记录和息屏期间暂存、开机后同步的记录都计入。每次有效偶遇加一，同一位博士在冷却期内重复广播或只修改名片不增加次数。角标随名册保留，重启和进入「擦身通信」都不会清零。

「擦身名册」按最近一次偶遇时间从新到旧排列，每位博士保留一张名片，最多 64 人。每页显示三张，签名预览最多两行。翻到一页后，该页的记录标为已读，没看过的页仍保留未读数。滑动逐张选择，越过本页首尾时自动翻页。轻触查看完整昵称、签名和管理选项，长按返回。新记录到达时，名册会保留当前选中的博士。

在名片详情中选择「保存到徽章库」。Android 直接点对应记录下的同名按钮。两端都只收藏图案和配色，遇到相同图案时复用已有徽章。清空名册不影响收藏。

在通行证上打开「03 擦身通信 → 编辑名片」。首次使用时入口显示「创建名片」。昵称、签名和徽章重命名使用[侧滑输入法](applications.md#侧滑输入法-epass-ime)。默认中文拼音，第 2 段上滑输入首选词。按住滑选候选，松手上屏。选词后从第 4 段下滑完成编辑，也可静止长按打开功能页，再点第 4 段。要放弃输入，在功能页选「取消」。昵称不能为空，输入页按 UTF-8 字节计数。昵称和签名先写入草稿，仍需保存名片。徽章重命名在「完成」时直接更新本机徽章库。[名片与徽章输入实现](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/src/ui_screens/screens/screen_streetpass.c)

进入「选择徽章」，上方「我的徽章」每页 12 格，最后一格「+」新建空白画布。分割线下方是全部预设。滑动选图，轻触选用，长按返回。超长按本地徽章约 1.2 秒可打开「移动」「重命名」「删除」「取消」。移动时滑动调整位置，轻触或长按保存顺序。删除需再次确认。板端[徽章库](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/src/system/badge_library.c)按显示顺序保存在 `/root/.epass/streetpass/badges.bin`，最多 64 枚。恢复出厂设置会清空徽章库。

选择「绘制徽章」可基于名片当前的图案创作，左上角实时预览。滑动选行，轻触锁定，再滑动选列。轻触给一格上色，重复点同色格可擦除。长按从选列回到选行，再长按打开工具栏。「图库」可以载入本地或预设图案。「撤销」可回退最近 16 步，包括调色、清空画布和换图。选「绘制」回到画布，选「完成」会将新画稿另存到徽章库并放入名片草稿。在工具栏长按可放弃本次绘制。

在工具栏轻触「换笔」循环选择四个色格，第一格是背景色，也用于擦除。选「调色」后滑动选择红、绿或蓝，轻触进入数值调整。滑动时，使用该色格的所有像素同步预览。画笔使用 RGB565，红、蓝范围为 0～31，绿色为 0～63。轻触确认当前分量，长按还原当前分量。回到分量选择后选「应用」保留修改，或长按取消本次调色。

选择「保存名片」才会写入设备，编辑页长按退出会放弃草稿。只改文字会保留原有自定义徽章。保存不改变已有匿名 ID、总开关或广播策略。轻触「广播策略」可切换「亮屏高频+灭屏低频」和「仅亮屏高频」。手机「擦身通信 → 广播策略」对应「自动」和「仅开机」。两者的区别在于主系统关机后是否继续低频交换，单独调低背光不会切换模式。

命令行用 `epnbmc pass-status` 查看总开关 `enabled`、是否已确认 `confirmed` 和是否有名片 `configured`。`epnbmc pass-set NAME BIO [STYLE]` 只写名片，`epnbmc pass-mode auto|awake` 只改策略。首次开启需要知晓名片内容未经审核、公开后无法撤回、蓝牙广播可被关联追踪，以及自动模式关机后仍可能收发最多 24 小时。确认后使用 `epnbmc pass-enable on --confirm`，以后用 `epnbmc pass-enable off` 和 `epnbmc pass-enable on` 控制收发。

[BMC](../packages/bmc_fw/main/bmc_pass.c) 使用 NimBLE 双广播实例和被动扩展扫描。实例 0 负责手机管理，实例 1 通过 BLE 扩展广播无连接交换 8 字节匿名 ID、昵称、签名和徽章。逻辑帧最多 480 字节，可选裸 DEFLATE，使用一到两个厂商数据段（`0xE9A5`、`0x02`/`0x82`），次级信道用 2M PHY。可从[通行证擦身界面](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/src/ui_screens/screens/screen_streetpass.c)、Android「擦身通信」、`epnbmc pass-*` 或[离线网页](../packages/bmc_fw/web/index.html)的名片工坊管理。

开机时，Wi-Fi 会话、无线副屏、OTA 和快速配对广播会暂时挂起擦身。选「自动」时 D1s 关机后，C3 可定时唤醒交换名片，`MAINSYS` 与 `APP_CORE` 保持断电。记录先存 RTC 内存，满后写入 `storage` 分区。最长持续 24 小时，未接外电且有效电量读数低于 15% 时停止擦身唤醒。详见[休眠逻辑](../packages/bmc_fw/main/bmc_sleep.c)。

### 擦身名册同步与故障排查

BMC 状态里的 `unread` 是**待同步记录数**。Linux 主界面经 `ble_pass_unread` 和 `ble_request` 同步至 `/root/.epass/streetpass/inbox.jsonl`，也可在板端执行 [`epnbmc pass-sync`](../buildroot-next/board/rhodesisland/epass-next/src/epnbmc.c)。主菜单角标统计的是已同步但还没在通行证上读过的偶遇次数。手机点「擦身通信」顶栏刷新图标，只通过蓝牙重读状态、名片和 Linux 名册（读取上限 128 KiB），不会取走 C3 的待同步记录，也不会清除通行证的角标。

以下说明对应本地联调版的擦身收发、名册同步和徽章库。Buildroot 锁定的 BMC `6e872cc` 尚未包含下述射频状态和存储恢复改动。排查时先[核对源码覆盖](workspace.md#联调首级和-bmc)，再确认板上固件和手机安装包的版本。

- **收发状态**可从新版 `epnbmc pass-status` 查看。`rf_target` 表示目标档位，`L1`、`L2` 都要求广播并扫描，`L3`、`off` 要求停止。若 `rf=partial`，查看 `rf_adv`、`rf_scan` 的实际状态和对应的 `rf_adv_err`、`rf_scan_err`。手机只将 `L1`、`L2` 显示为「正在广播」，仅凭「当前暂停广播」无法判断两侧是否都停下。[BMC 状态字段](../packages/bmc_fw/docs/wifi-files.md#ble-文件传输与菜单设置)
- **写入名片**时，BMC 区分本地 SPI、各次蓝牙连接和 Wi-Fi 会话。分片要从偏移 0 开始，按连续偏移在同一会话提交。断线或分片冲突后重新读取名片，确认后从头写入。
- **转存与确认**时，C3 先导出 Flash 中的旧记录，遇到缺页、读错或擦除失败就停止。覆盖环形存储中最旧的页或重写部分已确认的页前，先把原页保存到 NVS 的 `page_undo`，新页写入并回读通过后才移除备份。存在 `storage` 分区但转存失败时保留 RTC 里的旧记录，此时新记录可能无法入队。
- **同步记录**时，Linux 主界面与 `epnbmc` 对名册目录加锁，从 `ble-pass-pop 0` 开始读取。整批持久化后才在下一次请求中确认累计序号。传输、CRC、解压器初始化或存储失败会停止推进。帧完整、CRC 正确但正文无效时，先写入同目录 `rejected.jsonl`，保留最近 64 条。C3 拒绝确认超出已返回范围的序号，重启后须先重新读取。[同步逻辑](../buildroot-next/board/rhodesisland/epass-next/src/epass_pass_inbox.h) · [主界面补丁](../buildroot-next/package/epass_drm_app/0001-streetpass-ack-only-persisted-batches.patch)
- **手机端**的[名册页](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/StreetPassPage.kt)按匿名 ID 去重，最多显示最近 64 人。无法解析的行单独计数，其他有效记录仍可查看。末行疑似不完整时稍后刷新。[本机徽章库](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/BadgeLibrary.kt)在回到前台和修改前重读。若其他窗口已改名、删除或调整相关顺序，请核对后重新选择徽章。

清空或屏蔽操作失败时，先分清 [BMC 名册](../packages/bmc_fw/main/bmc_pass.c)和 Linux 上已保存的名册。

| BMC 操作 | 成功范围与中断处理 |
| --- | --- |
| `ble-pass-clear` | 清空待同步记录和冷却记录。保留本机名片、开关、策略及屏蔽表。 |
| `ble-pass-reset` | 清空记录并重置擦身配置。删除本机名片和屏蔽表，恢复自动策略及首次开启前的状态。 |
| `ble-pass-block`、`ble-pass-unblock` | 先将变动写入 NVS，成功后更新内存。保存失败时保留原屏蔽表和 RTC 记录。 |

前两项在开始擦除前持久化 `pending_clear`，中断后可在下次初始化或重试时继续。若收到 `streetpass reset pending, retry`，先完成原重置再修改配置。单独清空 BMC 不会删除 Linux 的 `inbox.jsonl`。

联调主界面时，先用 `epass-tools` 将共用头文件安装到 staging。已展开的主界面源码需要重新展开并应用补丁，单独 `epass_drm_app-rebuild` 不会应用新增补丁。使用 `EPASS_DRM_APP_OVERRIDE_SRCDIR` 时，须在实际源码中核对对应逻辑。测试入口见[擦身通信与名册同步](testing.md#擦身通信与名册同步)。

## 有线和无线副屏

三种入口都运行 [`/usr/bin/epass-remote-disp`](../packages/epass-remote-disp/receiver.c)。

| 从哪里启动 | 参数 | 连接与退出 |
| --- | --- | --- |
| 通行证 USB 模式选单 → USB 副屏 | `--usb` | 通过 FunctionFS 收帧。Windows 和 Linux 客户端随 `drivers.iso` 以虚拟光盘提供。断开投屏后可回到等待页。 |
| 通行证应用 → 无线副屏 | `--wifi` | 手动选「使用已保存的 Wi-Fi」或「创建临时热点」。手机扫等待页组合码，Linux 客户端可用页面上的地址和令牌连接。退出副屏时释放本次连接。 |
| Android 设备 → 手机投屏 | `--wifi-managed` | 管理器先连热点，再请通行证启动接收器。跳过网络选择页，手机持有热点，热点关闭后接收器退出。 |

手动选择网络时，有已保存的网络就默认选中第一项，否则选中「创建临时热点」。复现菜单问题时从通行证手动进入，手机管理器自动启动会跳过此页。

从 Android 管理器「设备 → 手机投屏」启动时，保持通行证停留在主界面。手机连接自己的管理热点后，[无线文件服务](../buildroot-next/board/rhodesisland/epass-next/src/epnfiles.c)先请副屏接收器核对热点，再通知主界面退出。接收器为本次热点预留一次启动机会，**从预留成功起六秒内有效，只能使用一次**。这是通行证内部的交接时限。主界面退出失败时，文件服务会请求取消本次预留。

交接期间换了热点、预留过期或新旧组件混用导致交接失败时，通行证会停留在主界面或返回主界面。请先确认热点连接和组件版本，再从手机「设备 → 手机投屏」重新发起。通行证「应用 → 无线副屏」和「USB 模式选单 → USB 副屏」不需要这次预留。退出投屏时如果关闭通知未获确认，Linux 在后续状态轮询中重试。若文件管理仍提示繁忙，请等待控制通信恢复。

部署时一并更新 [BMC](../packages/bmc_fw/main/bmc_link.c)、无线文件服务和[副屏接收器](../packages/epass-remote-disp/receiver.c)，再启用手机投屏。三端支持上述交接的配套提交分别为 `638f690`、`af7938f` 和 `40a6571`。构建前按[工作区配置](workspace.md#联调首级和-bmc)核对实际源码。旧版配方锁定的 BMC 和接收器缺少该功能，单独更新文件服务无法完成交接。

[副屏配方](../buildroot-next/package/epass-remote-disp/epass-remote-disp.mk)锁定的 [`c621a95`](https://github.com/rhodesepass/epass-remote-disp/blob/c621a959b123d18cc095bad6999aa2e1c74cb514/controls.c) 使用[侧滑输入法](applications.md#侧滑输入法-epass-ime)。收到视频后短按机身键，选「输入字符」即可发送按键。当前工作区的[本地覆盖](workspace.md#联调首级和-bmc) `8ea4a22` 仍使用[副屏字符菜单](../packages/epass-remote-disp/controls.c)。与新版应用库一起构建时，请先[检查副屏覆盖](workspace.md#联调首级和-bmc)。两版的网络选择页都使用双缓冲，LVGL 完成整帧绘制后才同步翻页。

Linux [epass-cast](../packages/epass-remote-disp/linux/main.c) 默认按 VA-API、NVIDIA NVENC、CPU（x265）的顺序尝试 HEVC 编码。每个后端最多等待 5 秒获取首帧。重试沿用桌面门户授权，重新申请 PipeWire 连接。客户端收到完整首帧才发送配置和视频，首帧发出后通过桌面通知显示编码方式。传输失败或共享关闭时结束会话。显式选择 `--encoder va|nv|cpu` 可单独测试指定后端。退出时先等编码进程 0.5 秒，再强制结束仍未退出的进程。再等 0.5 秒仍无响应时，客户端报告超时并继续清理显示和 USB 资源。

Android 无线投屏使用硬件编码时从 2.5 Mbit/s 开始。按至少一秒的窗口统计封包和发送耗时，
占比达到一半时下调目标码率，最低 400 kbit/s。连续三个窗口有足够画面变化且发送耗时占比
低于两成时，每次回升 200 kbit/s，最高 2.5 Mbit/s。静止画面不会触发提速。
编码器不支持动态调整时沿用原码率，软件编码仍使用独立参数。实现见
[码率控制](../epass-next-mobile/cast/src/main/java/cc/iccmc/epass/cast/CastBitrate.java)。

排查卡顿时，先用 [Wi-Fi 直收与文件校验](../packages/bmc_fw/docs/wifi-files.md#批量传输)
区分无线链路与 SPI 文件转发。再用已知时长的视频比较发送耗时、结束回执和显示帧数，
检查客户端是否在持续扫描蓝牙设备。帧数相符只能证明最终显示完整，不能证明实时性。

Android 管理器选择 BLE 设备后点「手机投屏」，先建立管理热点连接，再通过加密 BLE 控制通道发送 `display-start`。C3 已有显示流会话时直接返回 `ready`，否则通过 EFS1 操作 18 请求 Linux 的 `epnfiles` 执行 `epassctl app exit 6`，由 S01app 接手前台。手机轮询 `display-status`，确认接收器已打开流设备后再进入共享页面。其他前台应用需要手动退出。升级时需同步更新 Android、BMC 和含 S01app、epnfiles 的系统镜像。画面通过 Wi-Fi 传输。

日常管理使用固定的 BLE 静态随机地址，广播和 GATT 服务列表均隐藏 HID。设备 ID 仍取自蓝牙公共地址。管理器按管理服务扫描，已有应用配对记录继续按设备 ID 使用。命令行工具指定蓝牙地址时使用重新扫描到的管理地址。升级此功能需同时更新 BMC 和 Android 管理器。

蓝牙键鼠在投屏启动弹窗中选择。勾选「投屏时使用蓝牙键鼠」后，Android 发出首帧才申请切换。C3 确认管理热点和视频流属于当前连接，断开管理连接后短暂以公共地址广播键鼠。手机使用同一应用绑定重新认证，接管原热点和视频流，再完成系统键鼠配对。切换保持 Wi-Fi 令牌不变。取消共享授权、未勾选键鼠或仅扫码连接时均不打开 HID。拒绝键鼠配对时继续共享画面。停止共享时管理器先安排退出键鼠和网络会话，再释放编码器。如硬件编码器输出的首帧过大，会在发送配置前改用软件编码。

D1s 通过 `ble_request` 发送 `ble-hid` 和十六进制 USB HID 报告。C3 只在受管视频流有效、绑定匹配、链路加密且对应报告已订阅时转发。C3 按报告 ID 选择鼠标或键盘通知特征，发送时去掉 ID。视频流结束、蓝牙断开或键鼠保活超时后，C3 退出键鼠身份并恢复管理广播。管理器自动重连管理地址，系统可保留键鼠配对记录。详见[蓝牙身份切换与超时](../packages/bmc_fw/docs/ble-pairing.md#24-投屏键鼠)。

无线入口由 C3 接收网络数据，板端从 `/dev/epass-bmc-stream` 读取。USB 和 Wi-Fi 都将 HEVC 访问单元交给 `srgnvdec`，将解码输出的 DMA-BUF 导入 DRM 显示。定位黑屏时，把连接成功、接收数据、完成解码和实际翻页分别核对。[接收器实现](../packages/epass-remote-disp/receiver.c) · [操作与客户端构建](../packages/epass-remote-disp/README.md)

## 手机端改哪里

Android 的[无线会话](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/NextWireless.kt)用 `busy` 控制操作互斥。页面只显示本功能的消息和进度。蓝牙选择框、设备卡片、调试工具和系统更新各自持有[操作状态](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/OperationStatus.kt)。投屏提示显示在「手机投屏」行内，管理网络异常显示在网络配置页，采集日志的分享错误显示在启动诊断页。新增操作时，将开始、完成、失败和取消都交给同一功能处理。切换页面不清空其他功能仍在使用的状态。

- [androidApp](../epass-next-mobile/androidApp/) 管理 Android 的设备连接、权限、素材和设备工具，[cast](../epass-next-mobile/cast/) 负责屏幕采集、无线发送和共用的 x265 编码库。
- [shared](../epass-next-mobile/shared/) 放 Android 和 iOS 共用的协议、设备标识及图像处理。[iosApp](../epass-next-mobile/iosApp/) 是 Xcode 宿主；iOS 目前提供通过已有 Wi-Fi 会话查询 Logo 状态的入口。

Android「设备 → ePass 设置」通过 BLE 的 EFS1 操作 19 连接 `epnfiles`，由 [主界面 IPC 23](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/docs/ipc_reference.md#settings-子模块) 逐项校验、保存并返回当前设置。亮度 1～9 档，主题、启动画面和干员播放选项与设备菜单一致。日期时间与自动校时走 BMC 控制通道。配置无线网络时先试连，验证成功后保存 `/root/.epass/wifi.conf`。飞行模式和蓝牙策略留在本机设置。

「调试工具」收纳实时日志、诊断采集、网络配置、设备信息和电源控制。普通文件操作见 [Android 文件管理](#android-文件管理)。素材、软件包和 Logo 保留各自的专用写入流程。蓝牙诊断队列丢失的包数与页面截去的历史文本分开显示。配对记录写入失败时，检查手机存储后重新配对。

读取菜单设置需要主界面正在运行。若通行证正运行独立应用，先退出该应用。涉及跨端协议变化时，按实际改动核对 Android、BMC、`epnfiles` 和主界面的版本，再按[更新流程](ota-and-packages.md)制包。菜单和时钟分别读取。保存设置后若未收到确认，请先刷新再调整。校时后管理器会回读时区和时间，核对成功才显示已校时。

### 扩列图与开机 Logo

底栏「扩列图」直接管理设备 `/dispimg` 中的扩列图，经 BLE 读取列表、板端 240 像素缩略图及执行删除与刷新，选图裁剪为 720 × 1280 JPEG 后按大小走 BLE 或临时 Wi-Fi 上传。点卡片可预览原图。点右上角「＋」从相册选图，在 [9:16 裁剪框](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/manager/ui/components/ImageCropDialog.kt)内缩放、拖动、旋转 90°，也可选「完整显示」补黑边。点「上传」将新图直接写入设备，手机不维护本地图库。

**上传扩列图后，NAND 至少要剩 5 MiB。** [管理器](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/manager/dispimg/RemoteDispImgStore.kt)先通过 EFS1 操作 14 读取容量，按设备分配块向上取整计算整张新图占用的空间。空间不足时不会开启临时 Wi-Fi。管理器用 EFS1 操作 20～22 绑定和提交新文件，遇到同名图片时保留设备原图。请刷新列表后重新添加。若设备不支持安全新增，请先更新 BMC 和文件服务。

设备已经写入或删除图片后，若提示重扫未确认，请刷新列表，管理器会重试操作 10 并重新读取预览。提示手机缓存失败时无需重复上传。删除图片后管理器也会清理本机对应的原图和缩略图缓存。

经蓝牙或 Wi-Fi 写入 `/dispimg`、`/overlay/persist/dispimg` 及其子目录时，[文件服务](../buildroot-next/board/rhodesisland/epass-next/src/epnfiles_dispimg.h)也会在暂存、写入和发布时复查空间。遇到「设备空间不足，上传后需留出 5 MiB」时，请先清理不再需要的扩列图或其他 NAND 文件。SD 卡余量不计入这项检查。

Android 开机 Logo 页通过 [CanHub 裁剪组件](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/manager/ui/components/LogoCropDialog.kt) 选择正方形区域，按原图取样后输出到 480 × 480 画布。选择「使用全图」会保留完整图像并用黑色补齐。

开机 Logo 按实际 gzip 大小适配容量。离线预览和导出默认使用 64 KiB，读取设备状态后使用设备预算。点写入时管理器会再读一次容量。若设备容量不足以容纳当前预览，管理器会重新编码并显示新预览。核对画面后再次点写入。[本地 BMC](../packages/bmc_fw/docs/boot-power.md#自定义开机图)在启动时重新校验压缩数据。校验失败时本次启动和状态查询均使用默认图，原记录保留，可重新上传或恢复默认。

### 手机素材与构建

Android 和 [Web 素材编辑器](https://epnext.iccmc.cc/editor) 新建素材均写入 `epconfig.json` 的整数 `version: 3` 和 `screen: "720x1280"`。入场和循环各自输出单视频轨的 720×1280 HEVC Main MP4，8 位 4:2:0，无音轨。已有素材的导入和在线库下载不做转码。

通行证模板的徽标、Logo 和职业图标可从本地或「在线图标」选择。两端打开图库时读取 [图标清单](https://epmanifest.iccmc.cc/eprv/opinfo-icons/manifest.json)，按 `category` 首次出现的顺序生成分类，按空格拆词匹配分类、名称、文件名和 `keywords` 别名。图片只从清单同目录加载，见[各模板图标尺寸](applications.md#通行证图标尺寸)和[图库发布](eppk-repository.md#发布通行证图标)。选中在线图标后直接应用，无需手动裁剪。Web 工程和 Android 编辑缓存保留所选原图，预览与导出按模板和字段等比缩放。切换共用字段的模板时从同一原图重新取样。导出包引用包内 PNG，设备播放无需联网。整屏图片和转场仍从本地选择。

两端按[通行证模板](applications.md#干员通行证的入场与退场)生成 `overlay.type` 和 `overlay.options`。出现时间写正整数微秒。模板图片保存在包内，用相对路径引用，`overlay.options.icon` 与列表缩略图 `icon` 独立。Web 与 Android 素材编辑器预览均按 `drm_app_neo` 的 720×1280 C8 调色板、烘焙模板、Code128 条码与时间轴曲线绘制入场及待机动画。

Android 的「导出 zip」和「分享」使用[同一打包入口](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/manager/material/ZipExport.kt)，沿用包内安全相对路径。`epconfig.json` 位于 ZIP 根目录，徽标等子目录保持原样。同名分享使用不同的临时目录。通过系统打开 ZIP 后，管理器重建页面时不会重复导入。在线素材下载阶段最多显示 90%，校验、解包和刷新完成后才显示完成。

手机导入或发送素材时，检查包内名称以及 `epconfig.json` 引用的图标、视频、叠加图片和 Spine 资源。引用须与实际名称的大小写和类型一致，循环视频、已启用的入场视频及所用 Spine 资源须存在且非空。ZIP 中每个文件解压后最多 200 MiB。发送前还要为设备暂存路径和数据预留空间，使用 32 位批次号时，包内相对路径最多 1849 个 UTF-8 字节。已有旧素材即使能导出，重新导入或发送时仍需通过这些检查。发送前还会检查带连字符的 36 字符 UUID、最多 32 层的路径和不超过 128 KiB 的配置文件。发送中若长时间等待设备确认，可暂停查询。暂停不能撤回已提交的素材，请先核对设备目录再决定是否补发。

手机「素材 → 通行证 → 素材卡片右侧 ⋮ → 下载到本机」先核对清单和配置，逐个校验内容，全部通过后才替换本机同一 UUID 的素材。若替换失败且无法立即恢复，手机保留旧目录，刷新本机列表或再次写入该素材时重试恢复。若直接改了板端素材文件，在手机「素材 → 通行证 → 重扫」重建设备索引。[设备素材传输](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/manager/material/OperatorPackages.kt) · [本机素材恢复](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/manager/material/LocalMaterialStore.kt)

[Android 素材导出](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/manager/material/MaterialTranscoder.kt) 通过 MediaExtractor 和 MediaCodec 读取选区，按解码后的显示时间戳取帧，上限 60 fps。转场和整屏叠加图片按 720×1280 输出。Web 用 Worker 执行 x265 WebAssembly 编码，Mediabunny 封装 MP4，帧率可选 30 或 60 fps。

投屏优先使用硬件编码。软件投屏和素材通过同一个 [JNI 编码库](../epass-next-mobile/cast/src/main/cpp/encoder.cpp) 分别创建会话，共用 8 位 4:2:0、每帧一个切片的约束。投屏使用低延迟码率控制，参数集随关键帧发送。素材使用 CRF 21、14 Mbit/s VBV 上限和闭合 GOP，MediaMuxer 将参数集写入 MP4 的 `hvcC`。两条编码路径的验证方法见[素材压制](../epass-next-mobile/README.md#素材压制)。

在 `epass-next-mobile/` 执行 `./gradlew :androidApp:assembleDebug :androidApp:testDebugUnitTest :cast:testDebugUnitTest` 构建 Android 应用并运行单元测试。连接、投屏和固件更新的实机结果按平台分别记录。[构建环境与验证方法](../epass-next-mobile/README.md)

### 管理器与设备更新

Android 的「设备 → 系统更新」管理通行证固件和系统包，「设备 → 管理器更新」检查手机端 APK，「应用 → 应用包」管理独立应用。对于通行证软件包，手机通过加密蓝牙读取版本和图标，安装与移除使用临时 Wi-Fi。管理请求走 EFS1 操作 17，文件仍走已有分块通道。

安装到 SD 卡或移除卡上的应用前，[管理器](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/PackageControls.kt)复核本次启动标识、挂载标识及设备保存的任务记录。换卡、重新挂载或设备重启后，请刷新列表并重新选择。安装包按所选存储暂存，SD 目标应返回 `/sd/.epass/packages/.jobs/<任务号>/image.eppk`，并在卡上为安装包和解包文件留足空间。设备返回的位置不符时停止上传。提交前失败或取消会尝试撤销准备好的任务。已发出提交请求时先查询任务结果，避免清理正在执行的任务。参见[更新流程](ota-and-packages.md)。

「设备 → 系统更新 → ⋮ → 安装本地 ZIP」按整包更新，要求包含 Linux 启动镜像、根文件系统以及清单指定的默认更新目标。「单镜像救援」用于单独选择镜像，Linux 启动镜像应为同时包含设备树和内核的完整 `boot.itb`。若提交结果待确认，请先检查设备状态和版本，避免重复提交。系统 OTA 会切换到维护环境，镜像入口见[启动与镜像](boot-and-images.md)。

同时更新 BMC 和系统时，手机根据 `ota-bmc` 的回执决定是否使用[组合升级](../epass-next-mobile/docs/ota-combine.md)。支持 `combine=1` 的设备会校验本轮会话号、BMC 镜像的 SHA-256 和所选 NAND 分区，任何一项不符都停止。旧设备未声明该能力时沿用原组合流程。只更新系统时先检查并清除上轮未提交的 BMC 暂存。若已提交 BMC，请先重启并核对运行版本。
