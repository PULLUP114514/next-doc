# ePass Next OTA 与软件包管理

适用于 **srgncity / D1s**。镜像刷写见[刷写与回读](flashing.md)，调试覆盖见[用户态部署](applications.md)。ePass 用 `.eppk` 封装 Linux 软件，文件内容遵循 apk-tools 3 的 APKv3 格式。Android 管理器本身仍使用 Android APK。

## 快速使用

应用页右上角的 ⋮ 菜单可读取已安装应用、选择 .eppk 直接安装。应用管理和系统更新共用默认的 [eprv 软件源](https://epmanifest.iccmc.cc/eprv/manifest.json)，均可在右上角「⋮ → 软件源」更改或恢复默认。远端版本和完整固件历史见[静态仓库格式](eppk-repository.md)。

| Android 入口 | 内容 | 构建产物 |
| --- | --- | --- |
| 设备 → 系统更新 | 系统固件、主界面、USB 服务、无线文件服务、远程显示、字体和两项预装程序 | 系统 ZIP 和 `output/images/packages/*.eppk` |
| 应用 → 应用包 | 用户安装的应用，可单独安装、更新、降级和移除 | `output/images/apps/*.eppk` 或开发者提供的单包 |

预装程序仅有首次向导和无线副屏入口。经典游戏、EP-NICCC、电子书、看图、音乐、视频和终端独立出包，按需安装。系统 ZIP 不携带这些应用，更新系统不会顺带升级它们。设备设置里的「系统与应用更新」也能从 `/root/packages/` 或 `/sd/packages/` 安装本地 `.eppk`。

系统和应用都可以自行编译，无需发行私钥。包管理器不验证发布者签名，文件摘要和回读用于发现损坏，不能证明来源。设备程序以 root 权限运行，安装前请确认来源。蓝牙配对及会话加密独立于发布流程。

在已配置的 Buildroot 树执行下列命令。各项按需选择，`plan` 会上传并校验包，不改已安装版本。

```sh
cd buildroot-next
. output/host/environment-setup
epntool package list --scope system
epntool package list --scope app
epntool package info drm_app
epntool package check
epntool package plan video_player
epntool package install video_player
epntool package repair video_player
epntool package remove video_player
# 明确安装指定旧版
epntool package install "$OLDER_EPPK" --allow-downgrade
epntool package poll "$JOB"
```

用已校验的应用目录制作独立仓库。例如在工作区外选定新的 `FEED`，提高修订号后试装，再查看候选版本。

```sh
epntool package pack output/target/app/video_player --revision 3 --feed "$FEED"
epntool package check --feed "$FEED"
epntool package upgrade video_player --feed "$FEED"
epntool package info video_player
```

### 用独立 SDK 制作应用包

在 Linux 上解压 SDK 后，首次运行 `"$SDK/relocate-sdk.sh"`，每个新终端执行 `. "$SDK/environment-setup"`。`SDK` 指向解压后的绝对路径。以下命令可以在应用工程目录执行，无需 Buildroot 源码。打包使用 SDK 自带的 `epntool`、`fakeroot` 和 `apk`，无需连接设备。

`APP_DIR` 指向已编译的应用目录，只放要发布的文件，包括 `appconfig.json`、具有执行权限的入口程序、图标和资源。目录名作为 `APP_ID`，以小写字母开头，制包时下划线会转换为 apk 包名中的连字符。`FEED` 指向应用目录外的独立输出目录，每次制包都会重写其中的 `packages.json`。默认修订号为 0，同一版本重新发布时用 `--revision` 递增。

```sh
epntool package pack "$APP_DIR" --feed "$FEED"
epntool package plan "$APP_ID" --feed "$FEED" --storage sd
epntool package install "$APP_ID" --feed "$FEED" --storage sd
epntool package prefer "$APP_UUID" --storage sd
epntool package remove "$APP_ID" --storage sd
```

分享时只需发送生成的 `.eppk`。收到单个文件后可直接执行 `epntool package plan "$FILE" --scope app` 和 `epntool package install "$FILE" --scope app`，默认安装到 NAND。按 ID 查找包时，SDK 用户需传入 `--feed`。

`epntool package list --json` 返回完整快照。选择 USB 设备时使用 `--serial`。升级 USB 或文件服务可能中断传输，保留开始时输出的作业 ID，重连后使用 `poll` 查询实际结果。运行中的应用返回 `EBUSY` 时先退出再安装。

只更新播放器时，传一个应用包，退出后重新打开即可。更新 rootfs 时，保留个人文件、设置和已装软件，隔离可能遮挡新系统的旧修改。设备不依赖 SD 卡启动，拔掉卡仍能使用内置应用和救援功能。

```text
手机 / epntool ─┬─ 固件更新 ── BMC ─┬─ ESP 备用槽 → srgnboot 按需更新 CH32
                │                   └─ srgnboot → OpenSBI / boot / rootfs
                │
                └─ 软件管理 ── Linux 上的 epass-packages ← 设备主界面
                                   ├─ ROM 清单 + 运行状态 → 统一目录
                                   ├─ apk --root /overlay/packages
                                   └─ apk --root /sd/.epass/packages
```

### 导出系统发布包

在已构建的 Buildroot 目录执行 `epntool package bundle --output "$RELEASE_ZIP"`，输出文件必须尚不存在。ZIP 只收录固件制品、`release-manifest.json` 和 `packages/packages.json`。组件版本清单保留原始内容和摘要，其中的文件名、长度和摘要描述独立制品。ZIP 内没有单独的 .eppk。rootfs 仍含完整的内置组件、预装程序和供 apk 解析 ABI 依赖的 `/usr/lib/epass/platform.eppk`。

用 `epntool package check --feed "$RELEASE_ZIP"` 比对版本。预检、安装、升级或修复组件时，指定独立包或目录，例如 `epntool package plan drm_app --feed output/images/packages --scope system`。默认使用本地构建产物时工具同时查找系统和应用目录，`--scope system` 或 `--scope app` 限定操作范围。

进入「设备 → 系统更新」后，手机并行获取软件源清单和加密蓝牙连接的设备运行清单。未连接时点「连接 ePass」。管理器按平台和架构筛选，再用 rootfs 标识和清单提供的 BMC 版本匹配发布版本。匹配结果不能证明所有分区逐字节一致。发现新版时点「一键升级」，需要旧版时展开「历史版本」。未能唯一匹配时提示可能降级，仍可确认安装线上版本。

「⋮ → 安装本地 ZIP」无需访问软件源。在线和本地 ZIP 均需 Linux 文件服务。确认一次后，管理器校验平台、组件清单、ABI、全部 OTA 镜像 的格式、长度和 SHA-256，在线包另核对仓库摘要。通过临时 Wi-Fi 依次更新包内声明的 BMC、OpenSBI、boot 和 rootfs，包含可选 OTA 目标，跳过仅供 USB 使用的制品。全部提交后请求重启，重连后检查版本。齿轮救援时通过「⋮ → 单镜像救援」直接选镜像。

系统组件默认只列可更新项。「全部版本」可选版或降级，右上角可安装本地 .eppk。展开「设备详情与已安装组件」可移除更新。ABI 变更时先更新固件，重启后重新比对系统包。独立应用从「应用」页面安装。

## 一、更新单位

系统保留 Buildroot、原 NAND 分区和齿轮救援。手机与 PC 按更新目标选择执行路径。

| 用户看到的项目 | 包含内容 | 如何生效 |
| --- | --- | --- |
| BMC 固件 | ESP32-C3 应用、srgnboot、CH32 固件、救援首级 | 写 ESP 备用槽并提交，重启 BMC 后由 srgnboot 按需更新 CH32。子项可查版本，没有独立触控更新按钮 |
| Linux 启动镜像 | 内核与 srgncity 单一设备树 | srgnboot 写 `boot.itb`，重启 D1s |
| OpenSBI | `opensbi.itb` | 有需要时单选，srgnboot 写入 |
| 基础系统 | `rootfs.ubi`，含 preinit、BusyBox、musl、基础库、包工具和内置软件 | srgnboot 写入，重启后切换系统可写层 |
| 系统组件 | 主界面与配套资源、USB 服务、无线文件服务、副屏、字体等 | 按组件发 .eppk，安装到 NAND，重启对应进程或在下次开机启用 |
| 独立应用 | 一个应用的入口、资源、图标和 `appconfig.json` | 每个应用一个 .eppk，退出后切换。符合要求的应用可选 SD 卡 |

静态链接库随使用方重建，例如更新 `srgnvdec` 要重建受影响的播放器和主界面。干员素材继续交给 [epass-operators](../buildroot-next/package/epass-operators/README.md)，保留其缩略图、索引和播放切换逻辑。

### CH32 只跟随首级更新

[mkdt.sh](../buildroot-next/board/rhodesisland/epass-next/scripts/mkdt.sh) 只打包设备树。触控固件由 BMC 固件包提供，[srgnboot](../srgnboot/touch.c) 开机时检查版本。

1. Buildroot 保留触控固件的独立编译、平台和协议检查。让 [BMC 配方](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk) 依赖触控产物和 srgnboot。将两者的版本、目标平台、长度和摘要写进同一份 BMC 构建清单。
2. 将 CH32 镜像作为 BMC 应用内的独立数据段。srgnboot 在 DDR 就绪后读取目标信息，仅在版本落后、空片或需修复时经 SPI0 取到 DDR，校验后写入并重新读取触控版本。同版跳过，高版默认不降级。触控缺失或更新失败时继续保留救援路径，报告实际状态。
3. 发布清单中 `touch_firmware` 是 BMC 的子项。主机、Web、手机和维护协议都不再接受独立触控目标。空板首刷也由配套首级完成触控初始化。单刷 Linux 不改变触控目标版本。
4. 构建检查 [ESP 应用槽](../epass_bmc/partitions.csv) 的 1.5 MiB 上限和 [首级 SRAM 布局](../srgnboot/packed.ld)。保留 64 KiB Logo 预算及 8 KiB 栈。BMC 内嵌的维护网页使用 gzip 压缩。

## 二、避免旧 upper 遮挡新系统

[preinit](../buildroot-next/board/rhodesisland/epass-next/overlay/preinit) 在组装可写根之前运行 [epass-layout](../buildroot-next/board/rhodesisland/epass-next/overlay/usr/sbin/epass-layout)。用户编辑、开发同步、自动修改权限都可能产生覆盖文件。删除标记（whiteout）和不透明目录还会隐藏新镜像的文件或整棵子目录。逐个对比同名文件无法覆盖这些情况。[OverlayFS 目录合并规则](https://docs.kernel.org/filesystems/overlayfs.html#whiteouts-and-opaque-directories)

### 把数据与可写层分开

沿用 28 MiB rootfs 分区、[24 MiB 系统卷](../buildroot-next/board/rhodesisland/epass-next/ubinize.cfg)和 88.75 MiB data 分区。data 挂在 `/overlay`，各目录职责如下。

| 位置 | 用途 | rootfs 换版时 |
| --- | --- | --- |
| `/rom/usr/lib/epass/{apps,components}/` | 只读内置应用、主界面和组件 | 随新镜像替换 |
| `/overlay/system/current/{upper,work}/` | 本版系统的可写修改和 OverlayFS 工作目录 | 整组隔离，创建新的一组 |
| `/overlay/system/retired/` | 待用户取回的旧系统修改 | 不参与挂载，列明来源版本和占用空间 |
| `/overlay/persist/home/` | 挂到 `/root`，包含个人文件和 `.epass/` 设置、存档、FIDO 与擦身记录 | 保留 |
| `/overlay/persist/{assets,dispimg,apps}/` | 分别挂到 `/assets`、`/dispimg`、`/app`，最后一个供用户手动放置应用 | 保留 |
| `/overlay/packages/` | NAND 的 apk 安装根，包含程序和包数据库 | 保留，重新核对兼容性和生效版本 |
| `/sd/.epass/packages/`、`/sd/app/` | 卡上的 apk 安装根与手动放置的应用 | 不修改，插卡后重新识别 |

构建时将 `/root/app_720` 和 `res/` 一起移入内置主界面组件 `epass-drm-app`，再挂载用户主目录。把首次向导完成标志移至 `/root/.epass/`，[S01app](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S01app) 和 [quick_start](../epass_applications/applications/quick_start/src/main.c) 共享同一个标志。保留设置后，系统升级不再触发首次向导。

### 首次采用新布局

确认空白介质后，初始化 data、持久目录和带本版标识的空可写层。若发现现有平铺的 `/overlay/upper`，先在挂载 OverlayFS 前将明确的用户目录和向导标志迁出，逐项记录进度，重启后从未完成项继续。旧 `/app` 里可能混有内置文件的局部副本，只自动接收可确认完整且不冲突的用户应用。把其他内容连同原 upper 隔离，供用户取回。

### 每次启动与断电处理

1. 构建时在只读根写入 `/usr/lib/epass/rootfs-id`。用规范化的发行文件清单生成内容标识，排除标识文件自身。实际文件变化要能改变标识，重复刷入相同内容则沿用原值。
2. 内核从只读根执行 `/preinit`。挂载 data 后、组装 OverlayFS 前读取新标识和 `system/current/` 内的旧标识。仅确认空白介质或明确要求恢复出厂时才允许初始化数据。已有 data 挂载失败时停止写入，进入救援，禁止按挂载错误自动格式化。
3. 标识相同就复用当前 upper。标识变化时，在同一 UBIFS 上准备带新标识的空目录组，记录目标、旧目录去向和换版阶段，落盘后将旧组改名移入 `retired/`，再将准备好的新组改名为 `current/`。只在挂载前操作，不复制整份 upper，不自动恢复旧覆盖文件。
4. 两次改名之间可能断电。下次按记录、目录和标识继续，核对完成才挂载。若空间不足、标识损坏或目录状态无法判定，保留现场进入维护。完成 `pivot_root` 和持久目录挂载后，再启动服务。仅更新 BMC、OpenSBI 或 boot 时无需更换 upper。

更新后用 `epntool package retired` 查看隔离目录占用，`NAME` 取目录名本身，不包含 `./`。用 `epntool package export-retired "$NAME" --output "$ARCHIVE"` 导出单个目录，设备需有足够的临时空间。确认不再需要时才运行 `epntool package remove-retired "$NAME" --confirm`。普通升级不清数据。恢复出厂另行列出将清除的 NAND 用户目录、安装包和隔离内容，不动 SD 卡。

### 防止系统自己产生旧副本

[应用扫描器](../drm_app_neo/src/apps/apps_cfg_parse.c) 在 D1s 上只读检查入口，避免无条件 chmod 导致整文件复制到 upper。[sync-apps](../buildroot-next/package/epntool/epntool.py) 上传到 `/usr/local/epass-debug/`，调试覆盖会标出来源，可用 `epntool package clear-debug` 撤销，rootfs 换版时自动隔离。构建时重新安装应用前会清理目标应用目录，避免已删除应用残留。

## 三、统一清单与版本选择

应用开发者只维护应用目录里的 `appconfig.json`。名称、简介、UUID、入口、应用类型、图标、兼容条件、扩展名和应用版本都来自这份文件。文件名和 apk 包名使用目录 ID，例如目录 `video_player` 对应 `epass-video-player`。缺少简介时显示「(无描述)」。

| 版本字段 | 用途 |
| --- | --- |
| `appconfig.json.version` | 配置格式，当前为 2 |
| `appconfig.json.app_ver` | 应用版本。手机、设备和主机的应用列表均显示这个值 |
| 发布目录和运行清单的 `version` | apk 包版本，按 `<app_ver>-r<revision>` 生成。更新比较包含修订号，仅重打包时用 `--revision` 递增 |

举例来说，`app_ver` 为 1 的应用在第九次修订时显示版本 1，包版本为 `1-r9`。只改变修订号时，系统发布包比对会单独展示修订差异。主界面和服务等系统组件从打包配方中获取名称、说明和包版本，不需要应用配置文件。

[板端工具 epass-packages](../buildroot-next/package/epass-packages/src/)，复用干员管理的目录快照、分块传输、异步作业和变更通知方式。apk-tools 3 负责包格式、文件摘要、版本比较、依赖求解、文件归属与每个安装根的数据库。ePass 负责设备识别、应用 UUID、存储选择、版本启用和进程切换。

| 清单 | 生成方 | 回答的问题 |
| --- | --- | --- |
| `/rom/usr/share/epass/packages.json` | Buildroot 组装 rootfs 时生成 | 这份 ROM 提供哪些包、平台接口、版本和入口 |
| `/run/epass-packages/catalog.json` | 板端合并实际固件信息、ROM 清单、两盘的 [apk JSON 查询](https://man.archlinux.org/man/apk-query.8.en)与手动应用扫描结果 | 设备上有什么、启动会选谁、当前进程实际跑的是谁 |
| `release-manifest.json`、`packages/packages.json`、`apps/packages.json` | [发布构建](../buildroot-next/board/rhodesisland/epass-next/scripts/release-manifest.py) | 系统镜像及系统包的版本和摘要，独立应用另有目录 |

设备为清单中具有图标的应用生成 `iconVersion`，值为缩略图字节的 SHA-256。手机按需读取 `/run/epass-packages/icons/<iconVersion>`，不需要为取图启动热点。小型 PNG 保留透明通道，较大的图标复用干员缩略图解码器。手机按摘要缓存，缺图时显示占位符。

本机目录是可重建的快照。每项包含类型、包名、可选应用 UUID、来源、存储、版本、完整性、兼容性、入口和可执行操作。分别记录内置版本、各盘已装版本、下次启动选中的版本、正在运行的版本。进程尚未重启时显示“待重启”，读不到硬件版本时显示“未知”。BMC 下的 CH32 单独显示期望版本、实读版本及更新结果。

### 同一应用有多个副本时

1. 先排除缺文件、校验失败、硬件或 ABI 不匹配的候选。用 ROM 清单中的 ID、包名、类型和应用 UUID 识别系统更新关系，用 `appconfig.json` 的 UUID 识别应用。格式字段 `version` 不参与软件版本比较。软件包版本采用 apk 语义，构建时一并校验 `app_ver`。
2. 系统包只接受匹配的 NAND 更新。默认选择兼容的较高版本，同版优先 ROM。用户明确确认后允许使用低于 ROM 的系统包，选择记录绑定 rootfs 标识、ROM 版本、包名和目标版本。卸载更新后直接使用 ROM。保留被取代的安装记录，清理时经 apk 检查依赖并卸载，禁止直接删包目录。
3. 用户包或手动应用与系统包 UUID 冲突时，保留文件并在管理页标出来源，不自动覆盖或替代系统入口。同一用户应用跨盘重复时，沿用用户明确选择，未选择时优先 NAND。拔卡后不把操作转移到另一副本。
4. 使用选定版本的完整目录启动程序，图标、清单、可执行文件和资源取自同一份包。主界面和服务由监督脚本读取选择结果。[应用启动器](../drm_app_neo/src/apps/apps.c) 负责显示、启动和管理进程。启动早期保留能直接运行的 ROM 主界面与首次向导，包数据库或 SD 异常不阻塞它们。

以无线副屏入口的更新为例，假设没有调试覆盖。

| 场景 | ROM | NAND 更新 | 下次启动 | 管理页说明 |
| --- | --- | --- | --- | --- |
| 独立更新完成，旧进程仍在运行 | 1.0 | 1.3 | 1.3 | 当前运行 1.0，退出后更新 |
| 换版后 NAND 更新仍兼容 | 1.2 | 1.3 | 1.3 | 保留独立更新 |
| 新系统已包含更高版本 | 1.5 | 1.3 | 1.5 | 旧更新可清理 |
| 新系统更换了 ABI | 1.5 | 1.6，不兼容 | 1.5 | 保留 1.6，提示需要匹配版本 |

### 两个安装根共用平台约束

通过 [apk 的 --root 参数](https://man.archlinux.org/man/apk.8.en#GLOBAL_OPTIONS) 为每块盘独立维护 `etc/apk/world` 和 `lib/apk/db/`。包内的 `app/video_player/` 会落在所选安装根下。启动器从目录快照读取完整路径，不能假设应用总在 `/app/`。安装根不会自动改变 Linux 的动态库搜索路径。组件优先使用系统提供的稳定接口或包内私有库，首版不允许跨盘软件依赖。

首次安装时，每个根会写入 ROM 提供的 `epass-platform` 元数据包，在 `world` 固定与本机匹配的版本。当前平台提供 `epass-abi=1`。平台能力来自 ROM 和实际硬件，应用不能通过自行升级平台包改变设备能力。换 rootfs 或换卡时先按本机能力重新判断，旧库内的平台记录不能作为放行依据。依赖无解就停用受影响的应用，保留文件和存档，展示原因。

应用的 `appconfig.json` 可增加 `"compatibility": {"platforms":["srgncity"],"arch":["riscv64"],"abi":[1]}`。省略的字段使用当前构建目标，架构须与工具链一致。显示规格由平台决定，无需逐个应用填写。工具拒绝不支持当前设备的 ROM 内置包。仓库按每个发行版本记录 [compatibility](eppk-repository.md#每个发行版本的兼容条件)。

[打包器](../buildroot-next/package/epntool/epntool_pack.py) 为每个支持的平台生成 apk 标签，例如 `epass-platform-srgncity`。架构取自 `arch`。单 ABI 使用精确依赖，多 ABI 使用上下界和冲突项。例如 `[1,3]` 生成 `epass-abi>=1 epass-abi<=3 !epass-abi=2`。为限制展开的依赖数量，ABI 为 1 至 65535 的整数，最大值与最小值之差小于 256。手机和设备核对包头及应用配置，降级不能绕过兼容性检查。板端从设备树根节点 `srgn,platform` 读取平台，并用 apk 数据库的标签与依赖重新判断安装副本。无平台标签的包不能启用。

固件清单中 `board=epass-next` 标识产品系列，`platform=srgncity` 标识软件平台。内置版本清单的 `platform_package` 记录 ABI 元包，`platform` 字段只放平台名。型号由生产时写入 BMC，ZIP 及独立包均不按型号拆分。固件发布文件建议命名为 `epass-srgncity-<版本>.zip`。

## 四、FAT32 卡可以装哪些应用

保留 [sdmount](../buildroot-next/board/rhodesisland/epass-next/overlay/usr/sbin/sdmount) 的单分区 VFAT 挂载和现有 `/sd/app` 手动目录。首版允许自包含的前台应用、游戏和文件打开器选择 SD。主界面、首次向导、后台服务、共享库及预装更新仅用 NAND。

- **打包时**只接受普通文件和目录，统一使用 `root:root`。禁止软硬链接、特殊文件、依赖逐文件权限或扩展属性、大小写折叠后重名、FAT 不可表示的路径及超限文件。不得依赖安装脚本。应用按自身目录找资源，修正[终端串口脚本](../epass_applications/applications/terminal/src/session.c)等写死的路径。[VFAT 挂载和权限规则](https://docs.kernel.org/filesystems/vfat.html)
- **安装前**由板端复查包内容和目标盘。确认 `/sd` 是当前卡的实际挂载点，不能只检查目录是否存在。用 Linux 的 `STATX_MNT_ID_UNIQUE` 和本次启动标识绑定作业，插拔或重挂后旧作业失效，避免写到 NAND 的空挂载点或另一张卡。
- **安装后**同时检查退出码、apk 损坏状态、完整文件清单和摘要。失败项标为“待修复”，不发布为可启动。单凭数据库中有记录无法判断安装成功。
- **拔卡时**中止写入、撤下该卡的应用及扩展名关联。应用运行中若读卡失败，由监督进程处理退出并返回主界面。重新插卡后只刷新本卡，重查未完成的作业。应用应将存档写入 `/root/.epass/` 下的独立子目录，按来源和 UUID 区分。大型可下载资源可留卡上。

## 五、从构建到生效

### 发布和离线安装

[Buildroot 配方](../buildroot-next/package/epass-apk/epass-apk.mk) 构建主机版和精简目标版 apk-tools 3。[打包脚本](../buildroot-next/board/rhodesisland/epass-next/scripts/package-root.py) 在 fakeroot 的镜像副本中挑选预装项，保留 `output/target` 的完整开发输入。主界面只构建 `app_720`，包名 `epass-drm-app`，目录 ID 为 `drm_app`。

1. `apk mkpkg` 生成的 .eppk 只包含一个应用目录 `app/<id>/` 或组件目录 `components/<id>/`。应用包头的 `description` 取自应用简介。apk-tools 生成文件摘要，发布目录另记录整个包的长度和 SHA-256。
2. 电脑的 USB EPAS 34 和手机的 Wi-Fi EFS1 17 共用 JSON。以 `prepare` 申请暂存路径，上传 `image.eppk`，用同一 `job`、`storage` 和 `scope` 提交 `plan`、`install`、`repair` 或 `remove`。手机在系统页传 `system`，应用页传 `app`。设备按 ROM 清单判断归属，拒绝跨页操作。主机和本地安装可以自动识别。
3. 预检返回 `currentVersion`、`version`、`package` 和 `downgrade`。安装旧版必须显式传 `allowDowngrade=true`，手机和本机还传 `fromVersion`、`targetVersion`、`targetPackage` 绑定确认时的选择。版本变化时拒绝提交。板端在目标盘暂存并解包，核对软件包头、架构、ABI、目录、应用入口和 UUID，再用 `apk add --simulate` 预演。两种安装根都使用离线模式、`--allow-untrusted` 和 `--no-scripts`。
4. 设备按作业串行提交。正在使用的普通应用返回 `EBUSY`，管理服务更新由独立进程负责停服、安装和重启。断线后用 `poll` 查结果。刷新时从 apk 数据库的文件归属恢复安装目录，读取其中的 `appconfig.json`，结合包版本、ABI、安装状态和 `apk audit --full` 生成运行清单。配置丢失时仍可按数据库记录定位并修复或移除。未完成或损坏的副本不参与启动。
5. 系统镜像的摘要与回读、软件包的内容完整性检查、蓝牙连接的身份认证分别执行。系统升级没有跨芯片整体回滚保证。

### SD 安装空间和中断恢复

手机、USB 和本机选择 SD 卡后，安装器在 `/sd/.epass/packages/.jobs/<job>/` 暂存安装包、解包并建立首次模拟安装的临时数据库。NAND 只需容纳作业记录及系统自身的写入。系统组件仍装到系统盘。

卡上要能同时容纳暂存包、展开文件和安装数据库。更新时原版本仍占空间，从 `/sd/packages/` 安装也会保留源文件。板端分阶段检查容量并为 SD 卡预留 5 MiB。收到 `ENOSPC`（28）时，清理目标盘后再试。

请配套更新设备系统、手机管理器和 epntool。新客户端收到旧系统返回的 NAND 路径会停止 SD 上传。重新挂载或重启后，刷新清单再选卡。提交前中断时客户端会尝试 `discard`，提交后断线请用 `poll` 确认结果。开机和准备新任务时整理记录，未提交和派发失败的任务在重启或满 24 小时后的整理时回收。拔卡留下的临时文件可在原卡下次准备 SD 任务时回收。整理后仅保留最近 64 条已结束记录。详见[作业恢复说明](../buildroot-next/package/epass-packages/README.md)。

### 手机打开软件包

[Android 管理器](../mobile_app/androidApp/src/main/java/cc/iccmc/epassnext/wireless/EppkReader.kt) 在本机读取 apk-tools 3 的 ADB 包，支持仓库打包器使用的 Deflate 及未压缩格式。选择文件、接收分享或在线下载独立 .eppk 后，手机对同一份临时文件核对包头的内容标识、架构、平台依赖、路径、数据块顺序和每个文件的 SHA-256。应用还需检查 `appconfig.json`、可执行入口和包版本。文件内容流式读取，只保留应用配置和图标供展示。手机不执行包内程序，不要求发行签名。

安装弹窗从包内读取应用信息，未连接设备时也可打开。包损坏时直接显示错误。连接后按设备清单核对 ABI、包的归属和目标盘当前版本。支持 SD 卡且卡已挂载时显示位置选择。用户确认后才提交安装并上传同一份文件，无需单独发起 `plan`。板端仍会复核软件包、实际存储状态和依赖，再决定能否写入。若设备报告了未确认的降级，手机重新展示版本差异，等待用户确认。

### 组合 OTA

分帧更新仅写系统时，电脑、网页和手机都会检查并清除上轮未提交的 BMC 暂存，提交前再次核对。含 BMC 和 NAND 的更新会根据 `ota-bmc` 成功回复中的 `combine=1` 使用 `ota-combine`，明确本轮 BMC 会话、SHA256 和所选系统分区。新固件拒绝普通 `ota` 隐式合并旧暂存，请先更新客户端。旧固件仍使用原组合命令。

中断后查询 `ota-status` 的 `repair` 位图。boot 为 1，rootfs 为 2，OpenSBI 为 4，可相加。完整重传所有标记的分区后才能提交。若旧挂起记录没有分区信息，新固件会要求重传三个分区。网页进入提交阶段后不能中止。成功回复丢失时，只有同一会话的提交状态匹配才会开放启动。详见[分帧升级与中断恢复](../packages/bmc_fw/docs/ota-recovery.md)。

沿用[现有维护链路](../buildroot-next/flasher/bmc_ota.py)。客户端先校验整个发布组合的平台、版本约束和镜像摘要。需要新系统接口的应用延至系统重启后安装。

1. 组合中有 BMC 时先写 ESP 备用槽。涉及 NAND 时由 BMC 启动 srgnboot，依次写选中的 OpenSBI、boot、rootfs。维护环境只写系统分区，保留 data。USB DFU 和无线 OTA 共用新版 preinit 的换版逻辑。
2. 所选镜像完成后提交并按需要重启。重新连接后分别确认 BMC 运行槽、srgnboot、触控结果、内核、rootfs 标识、应用实际版本和 `APP READY`。镜像回读、进入主界面和组件已生效分别报告。
3. BMC 自身镜像分帧上传时，若未完成且 120 秒没有新的帧确认，BMC 保留未完成标志并重启进入救援。NAND 仍按单份镜像原地写入。中断时保留齿轮救援和重刷路径，恢复不依赖 Linux 包服务。若 CH32 更新失败，单列触控异常，下一次启动从同一 BMC 包重试。

## 六、回归验收

| 阶段 | 主要改动 | 通过条件 |
| --- | --- | --- |
| 1. 消除隐式覆盖 | 应用扫描器、Buildroot 安装清单 | 连续启动和重扫后内置程序不出现在 upper。删除应用后新镜像和目录均无残留 |
| 2. 分离数据与系统修改 | preinit、S01app、quick_start、恢复出厂、sync-apps | 同版重启保留修改。换版后旧程序、whiteout、不透明目录均不遮挡新版本，设置、素材、个人文件和首次向导状态保留。模拟两次改名之间断电、空间不足和 data 挂载失败 |
| 3. 合并触控更新 | BMC、srgnboot、Buildroot、各客户端 | 仅更新 BMC 可带动触控，单刷 boot 不改变目标。覆盖空片、同版、高版、缺板和中断重试，并核对 Logo 与救援仍可用 |
| 4. 跑通 NAND 播放器 | 主机打包、板端 apk、目录合并、应用启动器 | 免签离线安装、升级、卸载更新、ABI 拒绝和上表四种版本选择全部通过 |
| 5. 开放 SD 安装 | SDK 文件规则、挂载与热插拔、应用目录 | 真卡完成安装、运行、升级、卸载及换卡。拒绝链接和重名包，拔卡中断后无误写、无残缺可启动项 |
| 6. 接入组件与更新页面 | 服务监督、epntool、手机、设备主界面 | 三端显示同一生效版本。断线可查结果，服务可重新连接，组合 OTA 中断仍可独立救援 |

用预装程序复现“内置 → 独立更新 → rootfs 换版 → 移除更新”，用视频播放器验证按需安装和卸载，再扩展到主界面和通信服务。主机测试入口为 [布局测试](../tests/test_epass_layout.py)、[软件包集成测试](../buildroot-next/package/epass-packages/tests/test_packages.py) 和 [触控检查](../srgnboot/tests/test_touch.c)。软件包集成测试需要 bwrap、宿主 C 编译器、Jansson 和已构建的镜像。发布前需在实机验证启动时间、峰值内存、NAND 剩余空间、SD 异常拔出与断电恢复。

### 模拟 FAT32 换卡

在 x86_64 Linux 主机安装静态 BusyBox、Jansson 开发文件、cpio、dosfstools、e2fsprogs、zstd 和 QEMU。选用具备 virtio-blk、devtmpfs、VFAT、ext4 的可读内核镜像。若 ISO-8859-1 为模块，另将 `NLS_MODULE` 设为与内核匹配的压缩模块路径。测试脚本仅使用临时的虚拟盘。

```sh
cd buildroot-next
KERNEL_IMAGE="$KERNEL_IMAGE" NLS_MODULE="${NLS_MODULE:-}" bash package/epass-packages/tests/test_sd_vm.sh
```
