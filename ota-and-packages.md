# ePass Next OTA 与软件包管理

适用于 **srgncity / D1s**。镜像刷写见[刷写与回读](flashing.md)，调试覆盖见[用户态部署](applications.md)。ePass 用 `.eppk` 封装 Linux 软件，文件内容遵循 apk-tools 3 的 APKv3 格式。Android 管理器本身仍使用 Android APK。

## 快速使用

Android 管理器的「应用 → 在线」和「设备 → 系统更新」共用默认的 [eprv 软件源](https://epmanifest.iccmc.cc/eprv/manifest.json)，均可在右上角「⋮ → 软件源」更改或恢复默认。「应用 → 应用包」列出设备上的独立应用，可从「⋮ → 读取已安装应用」刷新，或从「⋮ → 选择 .eppk 应用包」安装本地文件。远端版本和完整固件历史见[静态仓库格式](eppk-repository.md)。

| Android 入口 | 内容 | 构建产物 |
| --- | --- | --- |
| 设备 → 系统更新 | 系统固件、主界面、USB 服务、无线文件服务、远程显示、字体和两项预装程序 | 系统 ZIP 和 `output/images/packages/*.eppk` |
| 应用 → 在线 / 应用包 | 用户安装的应用，可单独安装、更新、降级和移除 | `output/images/apps/*.eppk` 或开发者提供的单包 |

预装程序仅有「快速上手」（首次向导）和「无线副屏」入口。经典游戏、EP-NICCC、电子书、看图、音乐、视频和终端独立出包，按需安装。系统 ZIP 不携带这些应用，更新系统不会顺带升级它们。通行证上从「设置 → 系统维护 → 系统与应用更新」也能安装 `/root/packages/` 或 `/sd/packages/` 中的本地 `.eppk`。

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
# APP_SERIAL 为提交作业时的设备序列号
epntool package poll "$JOB" --serial "$APP_SERIAL"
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

`epntool package list --json` 返回完整快照。选择 USB 设备时使用 `--serial`。升级 USB 或文件服务可能中断传输，保留提交前输出的 `job=` 后面的 32 位小写十六进制作业号，重连后使用 `poll` [查询实际结果](#作业回执与修复)。运行中的应用返回 `EBUSY` 时先退出再安装。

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

当前 `bundle` 和 [`repository` 导入](eppk-repository.md#从构建产物生成)都要求默认目标为 boot 和 rootfs。构建时，[镜像记录](boot-and-images.md#镜像与分区如何对应) `output/images/epass-image-identity.json` 用于生成发布清单，不随包分发。若提示镜像与标识不符，从同一份输出树重新生成 UBIFS、UBI、boot 和发布清单。不要手工补写 `rootfs_id`。打包器写完临时 ZIP 后会重新核对清单、各制品长度和 SHA-256，通过后才改名发布。

用 `epntool package check --feed "$RELEASE_ZIP"` 比对设备当前选用的系统组件，列出兼容且版本更高的项。完整固件的校验见下节。预检、安装、升级或修复组件时，指定独立包或目录，例如 `epntool package plan drm_app --feed output/images/packages --scope system`。默认使用本地构建产物时工具同时查找系统和应用目录，`--scope system` 或 `--scope app` 限定操作范围。

### 用 Android 管理器更新系统

进入「设备 → 系统更新」后，手机并行获取软件源清单和加密蓝牙连接的设备运行清单。未连接时点「连接 ePass」。管理器按平台和架构筛选，再用 rootfs 标识和清单提供的 BMC 版本匹配发布版本。匹配结果不能证明所有分区逐字节一致。发现新版时点「一键升级」，需要旧版时展开「历史版本」。未能唯一匹配时提示可能降级，仍可确认安装线上版本。

「⋮ → 安装本地 ZIP」无需访问软件源。在线和本地 ZIP 都要先通过 Linux 文件服务读取设备清单。确认后，[管理器](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/ReleaseBundle.kt) 在手机上核对平台、架构、组件清单、目标 ABI 以及每个 OTA 镜像的格式、长度和 SHA-256。在线包另核对 ZIP 长度与摘要、rootfs 标识、目标集合和各目标摘要。

**整包必须包含 `boot.itb` 和 `rootfs.ubi`，还要包含 `release-manifest.json` 中 `default_ota_targets` 列出的全部目标。** 即使软件源与 ZIP 同时漏列 boot 或 rootfs，管理器也会在传输前拒绝。校验通过后，手机通过临时 Wi-Fi 依次写入包内声明的 BMC、OpenSBI、boot 和 rootfs，包含可选 OTA 目标，跳过仅供 USB 使用的制品。提交成功后自动请求重启，重连后检查版本。中断时按[组合 OTA](#组合-ota)中的提示判断进度。

齿轮救援时，连接蓝牙后打开「设备 → 系统更新 → ⋮ → 单镜像救援」，无需读取 Linux 运行清单。选定目标和对应的单个镜像，用 Wi-Fi 或蓝牙写入。选「Linux 启动镜像」时须提供完整的 [双 FIT `boot.itb`](../epass-next-mobile/shared/src/commonMain/kotlin/cc/iccmc/epassnext/wireless/BootFit.kt)。前 1 MiB 放 srgncity 设备树 FIT，偏移 1 MiB 处为 Linux 内核 FIT。整包和单镜像都校验两段的结构及数据 CRC32，独立内核、设备树和 `opensbi.itb` 均不能替代 `boot.itb`。单镜像提交成功后，点「启动新固件」。

系统组件默认只列可更新项。「全部版本」可选版或降级，「⋮ → 安装系统组件 .eppk」可安装本地包。展开「设备详情与已安装组件」可移除更新。ABI 变更时先更新固件，重启后重新比对系统包。独立应用从「应用」页面安装。

## 一、更新单位

系统保留 Buildroot、原 NAND 分区和齿轮救援。手机与 PC 按更新目标选择执行路径。

| 用户看到的项目 | 包含内容 | 如何生效 |
| --- | --- | --- |
| BMC 固件 | ESP32-C3 应用、srgnboot、CH32 固件、救援首级 | 写 ESP 备用槽并提交，重启 BMC 后由 srgnboot 按需更新 CH32。子项可查版本，没有独立触控更新按钮 |
| Linux 启动镜像 | 内核与 srgncity 单一设备树 | srgnboot 写 `boot.itb`，重启 D1s |
| OpenSBI | `opensbi.itb` | 手机整包包含该目标时一并写入，主机 OTA 可用 `--opensbi` 增选，由 srgnboot 写入 |
| 基础系统 | `rootfs.ubi`，含 preinit、BusyBox、musl、基础库、包工具和内置软件 | srgnboot 写入，重启后切换系统可写层 |
| 系统组件 | 主界面与配套资源、USB 服务、无线文件服务、副屏、字体等 | 按组件发 .eppk，安装到 NAND，重启对应进程或在下次开机启用 |
| 独立应用 | 一个应用的入口、资源、图标和 `appconfig.json` | 每个应用一个 .eppk，退出后切换。符合要求的应用可选 SD 卡 |

静态链接库随使用方重建，例如更新 `srgnvdec` 要重建受影响的播放器和主界面。干员素材继续交给 [epass-operators](../buildroot-next/package/epass-operators/README.md)，保留其缩略图、索引和播放切换逻辑。

### CH32 只跟随首级更新

[mkdt.sh](../buildroot-next/board/rhodesisland/epass-next/scripts/mkdt.sh) 只打包设备树。触控固件由 BMC 固件包提供，[srgnboot](../packages/srgnboot/touch.c) 开机时检查版本。

1. Buildroot 保留触控固件的独立编译、平台和协议检查。让 [BMC 配方](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk) 依赖触控产物和 srgnboot。将两者的版本、目标平台、长度和摘要写进同一份 BMC 构建清单。
2. 将 CH32 镜像作为 BMC 应用内的独立数据段。srgnboot 在 DDR 就绪后读取目标信息，仅在版本落后、空片或需修复时经 SPI0 取到 DDR，校验后写入并重新读取触控版本。同版跳过，高版默认不降级。触控缺失或更新失败时继续保留救援路径，报告实际状态。
3. 发布清单中 `touch_firmware` 的 `parent` 为 `bmc`。无线 OTA 不提供独立触控目标。空板首刷也由配套首级完成触控初始化。单刷 Linux 不改变触控目标版本。USB 工厂重置的写入范围见[刷写与回读](flashing.md)。
4. 构建检查 [ESP 应用槽](../packages/bmc_fw/partitions.csv) 的 1.5 MiB 上限和 [首级 SRAM 布局](../packages/srgnboot/packed.ld)。保留 64 KiB Logo 预算及 8 KiB 栈。BMC 内嵌的维护网页使用 gzip 压缩。

## 二、避免旧 upper 遮挡新系统

[preinit](../buildroot-next/board/rhodesisland/epass-next/overlay/preinit) 在组装可写根之前运行 [epass-layout](../buildroot-next/board/rhodesisland/epass-next/overlay/usr/sbin/epass-layout)。用户编辑、开发同步、自动修改权限都可能产生覆盖文件。删除标记（whiteout）和不透明目录还会隐藏新镜像的文件或整棵子目录。逐个对比同名文件无法覆盖这些情况。[OverlayFS 目录合并规则](https://docs.kernel.org/filesystems/overlayfs.html#whiteouts-and-opaque-directories)

### 把数据与可写层分开

沿用 28 MiB rootfs 分区和[24 MiB 系统卷](../buildroot-next/board/rhodesisland/epass-next/ubinize.cfg)。[data 分区](boot-and-images.md#镜像与分区如何对应)从 `0x2740000` 到 NAND 末尾，挂在 `/overlay`。若换版后仍显示旧容量，先检查 [`rootfs_data` 的扩容与迁移条件](boot-and-images.md#已有用户卷自动扩容)。各目录职责如下。

| 位置 | 用途 | rootfs 换版时 |
| --- | --- | --- |
| `/rom/usr/lib/epass/{apps,components}/` | 只读内置应用、主界面和组件 | 随新镜像替换 |
| `/overlay/system/current/{upper,work}/` | 本版系统的可写修改和 OverlayFS 工作目录 | 整组隔离，创建新的一组 |
| `/overlay/system/retired/` | 待用户取回的旧系统修改 | 不参与挂载，列明来源版本和占用空间 |
| `/overlay/persist/home/` | 挂到 `/root`，包含个人文件和 `.epass/` 设置、存档、FIDO 与擦身记录 | 保留 |
| `/overlay/persist/{assets,dispimg,apps}/` | 分别挂到 `/assets`、`/dispimg`、`/app`，最后一个供用户手动放置应用 | 保留 |
| `/overlay/packages/` | NAND 的 apk 安装根，包含程序和包数据库 | 保留，重新核对兼容性和生效版本 |
| `/sd/.epass/packages/`、`/sd/app/` | 卡上的 apk 安装根与手动放置的应用 | 不修改，插卡后重新识别 |

构建时将 `/root/app_720` 和 `res/` 一起移入内置主界面组件 `epass-drm-app`，再挂载用户主目录。把首次向导完成标志移至 `/root/.epass/`，[S01app](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S01app) 和 [quick_start](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/quick_start/src/main.c) 共享同一个标志。保留设置后，系统升级不再触发首次向导。

### 首次采用新布局

若发现原有的 `/overlay/upper`，挂载 OverlayFS 前先迁出用户主目录、素材、扩列图和向导标志。个人目录逐层合并，含隐藏文件。同名冲突保留持久目录中的版本，旧件可从 `/overlay/system/retired/legacy/upper/` 的对应路径取回。旧主界面程序 `app_360`、`app_720` 和 `res` 单独归档，避免带入用户主目录。

旧 `/app` 中带非空 `appconfig.json` 的应用按**整个目录**迁入 `persist/apps/`，跳过与内置应用同名的目录、`system_maintenance` 和目标已存在的目录。迁移后仍需检查入口与资源是否完整。已隔离的旧目录不会自动再次合并。

### 每次启动与断电处理

1. 构建时在只读根写入 `/usr/lib/epass/rootfs-id`。用规范化的发行文件清单生成内容标识，排除标识文件自身。实际文件变化要能改变标识，重复刷入相同内容则沿用原值。
2. 内核从只读根执行 `/preinit`。确认 `ubi1` 对应 data 且卷数为零时才创建新卷。已有卷挂载失败时停止启动，保留现场。挂载成功后、组装 OverlayFS 前读取新标识和 `system/current/` 内的旧标识。
3. 标识相同就复用当前 upper。需要新建或换版时，若发现中断遗留的 `system/pending` 目录，即使标识匹配也将其移入 `system/retired/pending.<随机后缀>/layer/`。再新建空的 `system/pending/{upper,work}/`，写入新 `rootfs-id` 并同步。将旧组移入 `system/retired/<旧标识>.<随机后缀>/layer/` 并同步，最后将新 `pending/` 改名为 `current/`。两次改名之间断电时，下次启动仍重新准备空层。
4. [打包脚本](../buildroot-next/board/rhodesisland/epass-next/scripts/package-root.py) 在当前工作树中预查只读根的挂载目录。启动时还要检查合并后的根。若日志出现 `invalid mount point`、`bind` 失败或 `wrong bind`，系统不会执行 init。先备份持久数据，核对 `current/upper` 中对应目录是否被链接等替换，再检查上表四组持久目录绑定。不要为修复挂载而格式化 data。

### 导出旧层和恢复个人文件

在 APP USB 模式运行 `epntool package retired` 查看目录及占用量（KiB）。将 `NAME` 设为列表中的完整目录名，去掉开头的 `./`。可选 `legacy`、`pending.<六位后缀>` 或 `<旧 rootfs-id>.<六位后缀>`。将 `ARCHIVE` 指向主机上尚不存在的 `.tar.gz` 文件。

```sh
epntool package export-retired "$NAME" --output "$ARCHIVE"
tar -tzf "$ARCHIVE"
```

工具先在设备 `/overlay` 临时打包，下载并比对两端 SHA-256。设备须留出压缩包空间。检查归档后按需取回个人文件，避免把整个旧 upper、删除标记和系统程序覆盖回当前层。确认不再需要时才运行 `epntool package remove-retired "$NAME" --confirm`。

[设备菜单的恢复出厂](../buildroot-next/board/rhodesisland/epass-next/storage-recovery.md)先同步临时文件、改名发布清理标志，成功后才请求清理 BMC 配对等数据。看到「恢复出厂已排定，下次开机时执行」后，下次开机会清除系统盘上的个人数据、已安装软件和隔离层，保留 SD 卡。需要的旧件应提前导出。三芯片擦写范围见[空白板与出厂重置](flashing.md#空白板与出厂重置)。

### 防止系统自己产生旧副本

[应用扫描器](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/src/apps/apps_cfg_parse.c) 在 D1s 上只读检查入口，避免无条件 chmod 导致整文件复制到 upper。[sync-apps](../buildroot-next/package/epntool/epntool.py) 上传到 `/usr/local/epass-debug/`，调试覆盖会标出来源，可用 `epntool package clear-debug` 撤销，rootfs 换版时自动隔离。构建时重新安装应用前会清理目标应用目录，避免已删除应用残留。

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

本机目录是可重建的快照。每项记录类型、包名、可选应用 UUID、来源、版本和状态。判断哪份副本生效时，分别看 `selected`（已选用）和 `running`（运行中）。选中的目录发生变化后，已有进程可能仍在使用旧目录。读不到硬件版本时显示「未知」。触控固件的目标版本、实读版本和检查结果见 `firmware` 下的 `touchTarget`、`touchVersion` 和 `touchOK`。

### 同一应用有多个副本时

1. 先排除缺文件、校验失败、硬件或 ABI 不匹配的候选。用 ROM 清单中的 ID、包名、类型和应用 UUID 识别系统更新关系，用 `appconfig.json` 的 UUID 识别应用。格式字段 `version` 不参与软件版本比较。软件包版本采用 apk 语义，构建时一并校验 `app_ver`。
2. 系统包只接受匹配的 NAND 更新。默认选择兼容的较高版本，同版优先 ROM。用户明确确认后允许使用低于 ROM 的系统包，选择记录绑定 rootfs 标识、ROM 版本、包名和目标版本。卸载更新后直接使用 ROM。保留被取代的安装记录，清理时经 apk 检查依赖并卸载，禁止直接删包目录。
3. 用户包或手动应用与系统包 UUID 冲突时，保留文件并在管理页标出来源，不自动覆盖或替代系统入口。同一用户应用跨盘重复时，沿用用户明确选择，未选择时优先 NAND。拔卡后不把操作转移到另一副本。
4. 使用选定版本的完整目录启动程序，图标、清单、可执行文件和资源取自同一份包。主界面和服务由监督脚本读取选择结果。[应用启动器](https://github.com/rhodesepass/drm_app_neo/blob/c69bac82364e2f7c203ef1ae5cf6690e9e000d88/src/apps/apps.c) 负责显示、启动和管理进程。启动早期保留能直接运行的 ROM 主界面与首次向导，包数据库或 SD 异常不阻塞它们。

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

- **打包时**只接受普通文件和目录，统一使用 `root:root`。禁止软硬链接、特殊文件、依赖逐文件权限或扩展属性、大小写折叠后重名、FAT 不可表示的路径及超限文件。不得依赖安装脚本。应用按自身目录找资源，修正[终端串口脚本](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/terminal/src/session.c)等写死的路径。[VFAT 挂载和权限规则](https://docs.kernel.org/filesystems/vfat.html)
- **安装前**由板端复查包内容和目标盘。确认 `/sd` 是当前卡的实际挂载点，不能只检查目录是否存在。用 Linux 的 `STATX_MNT_ID_UNIQUE` 和本次启动标识绑定作业，插拔或重挂后旧作业失效，避免写到 NAND 的空挂载点或另一张卡。
- **安装后**同时检查退出码、apk 损坏状态、完整文件清单和摘要。失败项标为“待修复”，不发布为可启动。单凭数据库中有记录无法判断安装成功。
- **拔卡时**中止写入、撤下该卡的应用及扩展名关联。应用运行中若读卡失败，由监督进程处理退出并返回主界面。重新插卡后只刷新本卡，重查未完成的作业。应用应将存档写入 `/root/.epass/` 下的独立子目录，按来源和 UUID 区分。大型可下载资源可留卡上。

## 五、从构建到生效

### 发布和离线安装

[Buildroot 配方](../buildroot-next/package/epass-apk/epass-apk.mk) 构建主机版和精简目标版 apk-tools 3。[打包脚本](../buildroot-next/board/rhodesisland/epass-next/scripts/package-root.py) 在 fakeroot 的镜像副本中挑选预装项，保留 `output/target` 的完整开发输入。主界面只构建 `app_720`，包名 `epass-drm-app`，目录 ID 为 `drm_app`。

1. `apk mkpkg` 生成的 .eppk 只包含一个应用目录 `app/<id>/` 或组件目录 `components/<id>/`。应用包头的 `description` 取自应用简介。apk-tools 生成文件摘要，发布目录另记录整个包的长度和 SHA-256。
2. 电脑的 USB EPAS 34 和手机的 Wi-Fi EFS1 17 共用 JSON。以 `prepare` 申请作业，上传 `image.eppk`，用同一 `job`、`storage` 和 `scope` 提交 `plan`、`install` 或 `repair`。移除也先执行 `prepare`，随后按 ID 提交 `remove`，无需上传包。手机在系统页传 `system`，应用页传 `app`。设备按 ROM 清单判断归属，拒绝跨页操作。主机和本地安装可以自动识别。
3. 预检返回 `currentVersion`、`version`、`package` 和 `downgrade`。安装旧版必须显式传 `allowDowngrade=true`，手机和本机还传 `fromVersion`、`targetVersion`、`targetPackage` 绑定确认时的选择。版本变化时拒绝提交。板端在目标盘暂存并解包，核对软件包头、架构、ABI、目录、应用入口和 UUID，再用 `apk add --simulate` 预演。两种安装根都使用离线模式、`--allow-untrusted` 和 `--no-scripts`。
4. 设备按作业串行提交。正在使用的普通应用返回 `EBUSY`，管理服务更新由独立进程负责停服、安装和重启。断线后用 `poll` 查结果。刷新时从 apk 数据库的文件归属恢复安装目录，读取其中的 `appconfig.json`，结合包版本、ABI、安装状态和 `apk audit --full` 生成运行清单。配置丢失时仍可按数据库记录定位并修复或移除。未完成或损坏的副本不参与启动。
5. 系统镜像的摘要与回读、软件包的内容完整性检查、蓝牙连接的身份认证分别执行。系统升级没有跨芯片整体回滚保证。

### SD 安装空间和中断恢复

手机、USB 和本机选择 SD 卡后，安装器在 `/sd/.epass/packages/.jobs/<job>/` 暂存安装包、解包并建立首次模拟安装的临时数据库。NAND 只需容纳作业记录及系统自身的写入。系统组件仍装到系统盘。

卡上要能同时容纳暂存包、展开文件和安装数据库。更新时原版本仍占空间，从 `/sd/packages/` 安装也会保留源文件。板端分阶段检查容量并为 SD 卡预留 5 MiB。收到 `ENOSPC`（28）时，清理目标盘后再试。

请配套更新设备系统、手机管理器和 epntool。新客户端收到旧系统返回的 NAND 路径会停止 SD 上传。重新挂载或重启后，刷新清单再选卡。提交前中断时客户端会尝试 `discard`，提交后断线请用 `poll` 确认结果。开机和准备新任务时整理记录，未提交和派发失败的任务在重启或满 24 小时后的整理时回收。拔卡留下的临时文件可在原卡下次准备 SD 任务时回收。整理后仅保留最近 64 条已结束记录。详见[作业恢复说明](../buildroot-next/package/epass-packages/README.md)。

[`epntool`](../buildroot-next/package/epntool/epntool_packages.py) 选择 SD 时从设备清单读取 `sdMount`，有 `sdBoot` 时一并传给 `prepare`。上传包还会声明 `bytes`。主机核对返回的 `stage` 必须指向所选盘、本作业的 `image.eppk`。[板端](../buildroot-next/package/epass-packages/src/staging.c) 在准备时检查挂载和启动标识，处理时复核挂载及暂存目录的归属。最多同时保留 64 个未结束或可重试任务。

### 作业回执与修复

不论目标盘，设备都在 `/overlay/persist/packages/jobs/<job>/` 保存 `request.json` 和 `status.json`。选择 NAND 时也在这里暂存 `image.eppk`。**提交后失联先用 `epntool package poll "$JOB" --serial "$APP_SERIAL"` 查询**。只有尚未提交的作业可以用相同的 `job`、`storage` 和 `scope` 发送协议请求 `discard`，它不能撤销安装。 提交后的自动轮询只等待原设备。另开终端查询时应明确指定原设备序列号。

| 作业状态 | 后续操作 |
| --- | --- |
| `pending=true` | 作业仍在处理。继续等待，同一请求不会并发执行两次 |
| `pending=false` 且 `dispatchFailed=true` | 派发或取锁失败，尚未变更软件包。原暂存仍有效时，协议客户端可用原作业号重发相同请求 |
| 作业中断、记录损坏或找不到记录 | 先刷新清单，核对目标盘目录和实际版本。如仍需变更，用新作业号重新准备 |
| `applied=true` | 安装或移除命令已成功。若后续失败，先核对目录及服务。已移除时不要重复移除 |
| `verified=true`、`activated=true` | 分别表示变更通过目录核验、启用和收尾已完成。服务启动脚本成功后仍要确认进程实际运行 |
| `reloadPending` 或 `cleanupPending` | 前者请重新打开应用列表。后者表示暂存清理未完成，若涉及 SD 卡，插回原卡，在下次准备任务时检查回收结果 |

[安装器](../buildroot-next/package/epass-packages/src/install.c)在变更前写入安装根的 `.pending-<应用标识>`。校验或启用失败时保留标记，重新扫描会停用未完成的副本，系统组件可退回 ROM。已写入的文件不会自动还原。如需同版本修复，选原包和原盘执行 `epntool package repair "$FILE" --storage sd`，系统盘改用 `--storage nand`。板端使用配套 apk 的 `add --reinstall` 离线重装，无需先卸载。

### 手机打开软件包

[Android 管理器](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/EppkReader.kt) 在本机读取 apk-tools 3 的 ADB 包，支持仓库打包器使用的 Deflate 及未压缩格式。选择文件、接收分享或在线下载独立 .eppk 后，手机对同一份临时文件核对包头的内容标识、架构、平台依赖、路径、数据块顺序和每个文件的 SHA-256。应用还需检查 `appconfig.json`、可执行入口和包版本。文件内容流式读取，只保留应用配置和图标供展示。手机不执行包内程序，不要求发行签名。

安装弹窗从包内读取应用信息，未连接设备时也可打开。包损坏时直接显示错误。连接后通过加密蓝牙读取设备清单，核对 ABI、包的归属和目标盘当前版本。安装和移除使用临时 Wi-Fi。用户确认安装后才上传已检查的同一份文件，无需单独发起 `plan`。板端复核软件包、实际存储状态和依赖。若设备报告了未确认的降级，手机重新展示版本差异，等待用户确认。提交后断线，重连后点「查询上次任务」核实结果。

### 在手机上安装或移除 SD 卡应用

手机显示作业待确认时，请重新连接原设备查询，待结果明确后再提交下一项。切换设备后需重新选择降级目标或待移除的应用。操作成功后若读取应用列表失败，先刷新列表再继续。

应用支持 SD 卡且管理器能确认挂载状态时，安装弹窗才显示「系统盘」和「SD 卡」。读不到启动标识或挂载号时，系统盘仍可用，卡上应用的「移除」按钮会置灰。**换卡、重新挂载或设备重启后**，从「应用 → 应用包 → ⋮ → 读取已安装应用」刷新，再选择目标盘或要移除的副本。拔插同一张卡也要重新确认。

[管理器](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/PackageControls.kt) 将选择绑定到 Linux 的 `/proc/sys/kernel/random/boot_id` 和清单中的 `sdMount`，降级二次确认也沿用这两个值。`prepare` 后，手机先读取 `/overlay/persist/packages/jobs/<job>/request.json`，核对作业、操作、范围、目标盘和设备实际记录的 `boot`、`mount`。记录缺失或不符时，停止上传和提交。[板端](../buildroot-next/package/epass-packages/src/install.c) 在提交时核对本次启动标识，处理作业时再检查挂载号。无卡可返回 `ENODEV`（19），旧作业失效可返回 `ESTALE`（116）。这些检查针对软件包作业。

### 组合 OTA

手机安装系统 ZIP 时会写入包内全部 OTA 目标。[主机 OTA](flashing.md#已运行设备的无线-ota) 默认只更新 boot 和 rootfs，可增选 OpenSBI 和 BMC。需要新系统接口的应用延至系统重启后安装。

**以设备当前运行的 BMC 为准。** 写到备用槽的新 BMC 要重启后才生效。分帧更新仅写系统时，当前[电脑工具](../buildroot-next/flasher/bmc_ota.py)、[联调版网页](../packages/bmc_fw/web/ota.js)和[手机管理器](../epass-next-mobile/docs/ota-combine.md)都会检查并清除上轮未提交的 BMC 暂存，提交前再次核对。含 BMC 和 NAND 时，先等 BMC 镜像的 END 确认，再按 `ota-bmc` 成功回执选择命令。

- [Buildroot 默认锁定的 BMC](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk) `6e872cc` 不返回 `combine=1`，客户端沿用普通 `ota` 进入 NAND 维护。它只保存布尔挂起标志，无法据此分辨中断的分区。
- [联调版 BMC](../packages/bmc_fw/main/app_ota.c) 返回 `combine=1` 时，客户端发送 `ota-combine <session> <targets> <sha256>`。绑定本轮 BMC 的非零会话号（8 位小写十六进制）、所选 NAND 分区位图（1 到 7）和 BMC 镜像的 SHA-256。不能夹带、漏写或重复写入目标。绑定失败时停止，不降级重试。已有暂存时普通 `ota` 和 `ota-rescue` 均会被拒绝，请先更新客户端。

[Android 管理器](../epass-next-mobile/shared/src/commonMain/kotlin/cc/iccmc/epassnext/wireless/NextOta.kt) 对整包和单镜像使用同一套提交步骤。

1. **准备 BMC。** 本轮包含 BMC 时，`ota-bmc` 取消旧暂存，再将本轮镜像写到 ESP 备用槽。仅写 NAND 时，手机先查询 BMC，有上轮未提交的暂存就发 `ota-abort`，确认暂存已清除后才进入 NAND 维护。若 BMC 已提交，先重启并核对版本。
2. **写入 NAND。** 有 NAND 目标时，BMC 启动 srgnboot，依次写入选中的 OpenSBI、boot、rootfs，保留 data。每个镜像使用独立会话，切换前清空上一项进度。手机分别显示「已传输」和「已回读」，核对回执的会话号、序号和接收偏移，收到 `state=4` 的 END 确认且 `durable` 等于镜像长度后才继续。
3. **核对并提交。** 手机通过 [Wi-Fi 状态接口或蓝牙 `ota-status`](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/wireless/ManagementHttp.kt) 再读 BMC 暂存与提交状态。本轮包含 BMC 时应有暂存，仅更新 NAND 时应无暂存。状态无效、BMC 已提交或暂存情况与本轮目标不符时，手机停止操作。核对通过后发送 `ota-finish`。确认提交后，启动命令为 `ota-reboot`（含 BMC）或 `boot`（仅 NAND）。

救援入口请选择 `epass_bmc` 的 ESP32-C3 应用镜像。管理器在进入维护前检查芯片、应用描述头和项目名，选择引导程序会被拒绝。

同一次运行中，管理器收到成功提交回执后会保留原设备的启动操作。断线重连及点启动时都会核对 `ota-status`。新固件还需确认 `finished=1` 和 `repair=0`。旧固件缺少这两个字段时，管理器会核对其余完整状态和本次最后一帧回执。提交后等待启动期间请勿重复上传。若已退出管理器或未收到提交回执，请先检查设备状态。

### 分区修复和提交回执

中断后先查 BMC 控制命令 `ota-status`。联调版还支持通过已认证的 [Wi-Fi `POST /v1/control`](../packages/bmc_fw/main/bmc_link.c) 发送这条命令。以下按联调版[分帧升级与中断恢复协议](../packages/bmc_fw/docs/ota-recovery.md)判断。

| 字段或阶段 | 判断与处理 |
| --- | --- |
| `pending=1` | 升级保护仍有效。BMC 先持久化保护再拉住 D1s 复位。中止只取消暂存，保留保护，已写的 NAND 不会回滚 |
| `repair` | boot 为 1，rootfs 为 2，OpenSBI 为 4，可相加。每个分区开始前记入，完整回读并确认 END 后才从内存中扣除。掉电后最后一项可能需要重传。旧布尔挂起记录按三个分区处理 |
| `ota-finish` | 待修复分区与本轮声明的目标均须写完。先清除 NVS 保护，再按需选择 BMC 启动槽。清除失败不选槽，选槽失败会尝试恢复保护。两步之间掉电仍可能从旧 BMC 启动 |
| 网页丢失提交回执 | 网页进入提交阶段后不能中止。只有 `session` 对应最后一个镜像，且 `pending=0`、`finished=1`、`bmc_committed` 与本轮是否包含 BMC 一致，才开放启动。其他情况先核实设备状态 |

例如 `repair=5` 时，必须完整重传 OpenSBI 和 boot。可用 `epntool ota-ble --opensbi --no-rootfs --dry-run` 核对计划。涉及多个分区时，一次选齐所需目标，或用 [USB 完整恢复](flashing.md#ota-中断后的-usb-恢复)。若升级中断而设备没有 `repair` 字段、又无法确定受影响范围，请重传三个 NAND 分区。仅凭 `repair=0` 也不能断定已经提交。

| 手机提示或现象 | 如何处理 |
| --- | --- |
| 更新在某个镜像阶段中断 | 记下目标和已回读字节。按上表核实所有受影响分区，通过齿轮救援或 [USB 恢复](flashing.md#ota-中断后的-usb-恢复)重传 |
| 提交前核对失败 | 手机尚未发出最终提交命令。核实暂存和已写入的镜像，不能据此认定 NAND 未改动 |
| 最终提交结果待确认 | 可能是提交回执丢失。先检查设备状态、运行槽和版本，勿直接重复提交或重新上传 |
| 固件已提交，未收到重启确认 | 重新连接，核对 BMC 运行槽、srgnboot、触控结果、内核、rootfs 标识和 `APP READY`。进入主界面后再检查组件实际版本 |

BMC 自身镜像分帧上传时，若未完成且 120 秒没有新的帧确认，[BMC 会保留未完成标志并重启进入救援](../packages/bmc_fw/main/bmc_debug.c)。恢复不依赖 Linux 包服务。若 CH32 更新失败，单列触控异常，下一次正常启动时由首级重新检查版本。

## 六、回归验收

| 阶段 | 主要改动 | 通过条件 |
| --- | --- | --- |
| 1. 消除隐式覆盖 | 应用扫描器、Buildroot 安装清单 | 连续启动和重扫后内置程序不出现在 upper。删除应用后新镜像和目录均无残留 |
| 2. 分离数据与系统修改 | preinit、S01app、quick_start、恢复出厂、sync-apps | 同版重启保留修改。换版后旧程序、whiteout、不透明目录均不遮挡新版本，设置、素材、个人文件和首次向导状态保留。模拟两次改名之间断电、空间不足和 data 挂载失败 |
| 3. 合并触控更新 | BMC、srgnboot、Buildroot、各客户端 | 仅更新 BMC 可带动触控，单刷 boot 不改变目标。覆盖空片、同版、高版、缺板和中断重试，并核对 Logo 与救援仍可用 |
| 4. 跑通 NAND 播放器 | 主机打包、板端 apk、目录合并、应用启动器 | 免签离线安装、升级、卸载更新、ABI 拒绝和上表四种版本选择全部通过 |
| 5. 开放 SD 安装 | SDK 文件规则、挂载与热插拔、应用目录 | 真卡完成安装、运行、升级、卸载及换卡。拒绝链接和重名包，拔卡中断后无误写、无残缺可启动项 |
| 6. 接入组件与更新页面 | 服务监督、epntool、手机、设备主界面 | 三端显示同一生效版本。断线可查结果，服务可重新连接，组合 OTA 中断仍可独立救援 |

用预装程序复现「内置 → 独立更新 → rootfs 换版 → 移除更新」，用视频播放器验证按需安装和卸载，再扩展到主界面和通信服务。换版时对照 [epass-layout](../buildroot-next/board/rhodesisland/epass-next/overlay/usr/sbin/epass-layout) 核对持久目录和旧层归档。主机测试入口见[软件包集成测试](../buildroot-next/package/epass-packages/tests/test_packages.py)和[触控检查](../packages/srgnboot/tests/test_touch.c)。发布前需在实机验证启动时间、峰值内存、NAND 剩余空间、SD 异常拔出与断电恢复。

### 验证手机端的更新与换卡逻辑

在 `epass-next-mobile/` 运行以下命令。可将 `EPASS_TEST_RELEASE` 设为包含四个 OTA 目标和七个内置组件的标准发布 ZIP 绝对路径，并加 `--rerun-tasks` 强制重新读取样本。未提供时会跳过该实包用例。测试使用模拟传输，不会向设备写入固件。

```sh
./gradlew :androidApp:testDebugUnitTest \
    --tests '*.ReleaseBundleTest' --tests '*.BootFitTest' \
    --tests '*.WirelessProtocolTest' --tests '*.PackageInstallTest'
```

检查缺失默认目标、只有一段 FIT、旧 BMC 暂存、组合命令的会话和摘要、切换目标时中断及提交回执丢失。SD 卡用例覆盖准备任务前后换卡、设备重启、记录缺失、错误暂存路径和上传取消，确认错误任务不会提交。

### 模拟 FAT32 换卡

软件包集成测试与 [FAT32 虚拟机测试](../buildroot-next/package/epass-packages/tests/test_sd_vm.sh) 都依赖已有的 `output/host/` 和 `output/images/rootfs.tar`，还需宿主 C 编译器、Jansson、libpng 和 libjpeg 开发文件。两个脚本优先从工作区的 `packages/srgnboot/` 取 `sha256.c`，找不到该目录时再查旧位置 `srgnboot/`。

集成测试另需 bwrap。虚拟机测试在 x86_64 Linux 主机使用静态 BusyBox、cpio、dosfstools、e2fsprogs、zstd 和 QEMU。选用具备 virtio-blk、devtmpfs、VFAT、ext4 的可读内核镜像。若 ISO-8859-1 为模块，另将 `NLS_MODULE` 设为与内核匹配的压缩模块路径。测试脚本仅使用临时的虚拟盘。

```sh
cd buildroot-next
python3 package/epass-packages/tests/test_packages.py
KERNEL_IMAGE="$KERNEL_IMAGE" NLS_MODULE="${NLS_MODULE:-}" bash package/epass-packages/tests/test_sd_vm.sh
```

虚拟机内的[空间测试](../buildroot-next/package/epass-packages/tests/sd-space)覆盖系统盘仅剩 5 MiB 时在 SD 卡安装大包、本机安装时保留源包、错误挂载号、提交前取消与重启回收。卡上空间不足时应返回 28，保留至少 5 MiB。检查日志中的 `SPACE_CASES_PASSED` 和 `FAT32_MANAGER_PASSED`。
