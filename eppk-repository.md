# ePass 静态仓库 v3

一个仓库入口为一个 `manifest.json`，同目录下存放应用、组件、图标和固件。Android 只下载用户选中的文件，设备端仍通过本地 apk-tools 和现有 OTA 协议安装。仓库可放在静态 HTTPS 服务上，无需数据库或设备联网。第三方独立应用的投稿与上架约定见 [第三方应用发布与上架规范](app-publishing.md)。

## 官方发布地址

[清单目录](https://epmanifest.iccmc.cc/) 列出以下入口。Android 管理器默认使用 `https://epmanifest.iccmc.cc/eprv/manifest.json`。

- [eprv 稳定仓库](https://epmanifest.iccmc.cc/eprv/manifest.json) 按渠道收录全部平台的应用、系统组件和固件历史。
- [通行证在线图标](https://epmanifest.iccmc.cc/eprv/opinfo-icons/manifest.json) 的目录键为 `opinfoIcons`。Web 和 Android 共用该入口，独立于固件版本发布。分类、检索词和来源随 PNG 和清单一起维护，见[各模板图标尺寸](applications.md#通行证图标尺寸)和 [Android 图标清单读取逻辑](../epass-next-mobile/androidApp/src/main/java/cc/iccmc/epassnext/manager/material/IconCatalog.kt)。
- [Android 管理器](https://epmanifest.iccmc.cc/android/manifest.json) 使用独立的 `android` 入口。网页下载区和 Android 的「管理器更新」共用这份清单。只接受包名 `cc.iccmc.epassnext.manager`，按 `versionCode` 比较新旧，`versionName` 用于显示和文件名。按版本保存已签名的 `android/ePass-Next-<versionName>.apk`，清单中的 `apkUrl` 使用完整 HTTPS 地址，`bytes` 与 `sha256` 取自签名后文件，`certificateSha256` 为签名证书的 SHA-256 小写十六进制，`changelog` 为更新说明。先验证 APK 可下载，再替换清单。
  Android 管理器启动或回到前台时异步检查版本，自动检查间隔为 24 小时，失败静默处理。手机「设备 → 管理器更新」可随时手动检查，遇到正在进行的自动检查时复用请求。手机保存检查时间、上次成功获取的版本号和跳过的版本号。跳过只影响该 `versionCode` 的红点和自动弹窗。仅在签名证书匹配且存在新版时提供「立即更新」，由浏览器下载、系统安装器安装。
- [Next 素材库](https://epmanifest.iccmc.cc/operators/next/manifest.json) 是目录中唯一的干员清单，键为 `operators.next`。Web 与 Android 使用同一 JSON 数组，每个 UUID 只对应一个 ZIP。高清重制和AI动态写 epconfig v3，未匹配的原版沿用包内版本。AI动态有独立 UUID，可以与静态原版共存。

素材条目的 `name`、`desc`、`badges` 用于列表与筛选，`version`、`screen`、`overlay` 来自包内配置。按清单所在目录解析 `icon`、`poster` 和 `preview`。封面可展示通行证，MP4 预览取循环视频片段。ZIP 下载地址为 `https://epassfile.slstudio.top/assets_next/<uuid>.zip`，本地保存使用 `zip` 文件名。下载后先校验 `bytes` 与 `sha256`，再解包核对 UUID。发布时先同步 ZIP 和预览，再切换清单。下载站的 `/assets_next/` 允许 `https://epnext.iccmc.cc` 跨域读取。

## 发布通行证图标

发布图标时另备 `opinfo-icons/` 维护目录，包含 PNG、`manifest.json` 和 `check.py`。下列命令在其上一级目录执行。只构建固件或使用在线图标时无需准备该目录。

添加 PNG 后编辑 `manifest.json`。每项填写 `category`、`name`、`file`、`source` 和可选字符串数组 `keywords`。分类按首次出现顺序展示。`source` 记录原图出处，仅供维护者追溯，图片仍从清单同目录下载。文件名使用英文字母、数字、下划线或连字符，扩展名为 `.png`，同一清单内不可重复。单边不超过 1024 像素，清单和每张 PNG 分别不超过 1 MiB。替换图片请用新文件名，保留打开旧清单的用户仍会引用的文件。

需要 Python 3 和 Pillow。将 `PUBLISH_HOST` 指向有发布权限的 SSH 目标，先传图片，再切换清单。线上校验逐文件对比内容并检查跨域许可。

```sh
DEST="${PUBLISH_HOST:?}:/var/www/epmanifest/eprv/opinfo-icons/"
python3 opinfo-icons/check.py &&
rsync -rtc --chmod=D755,F644 opinfo-icons/*.png "$DEST" &&
rsync -tc --chmod=F644 opinfo-icons/manifest.json "$DEST" &&
python3 opinfo-icons/check.py --remote
```

## 从构建产物生成

在已完成构建的 `buildroot-next/` 执行。先将 `REPO` 指向新的输出目录，后续在同一目录追加版本。`--release` 由发布者指定，建议采用日期和当天的递增序号。

```sh
. output/host/environment-setup
epntool package repository --output "$REPO" --channel stable --release 2026.12.20.2
epntool package repository --output "$REPO" --scope app --feed "$APP_FEED"
epntool package repository --output "$REPO" --scope system --feed "$SYSTEM_FEED"
epntool package repository --output "$REPO" --release 2026.12.14.1 --feed "$HISTORICAL_ZIP"
```

第一条命令读取 `output/images/packages` 和 `output/images/apps`，打包完整固件。第二、三条只追加指定目录内的包，第四条只导入同一格式的历史固件 ZIP。显式指定 `--feed` 后，可在 Buildroot 树外使用已加载的工具。示例版本号需换成实际版本号。导入已经发布的包目录时必须保留对应的 `packages.json` 和 .eppk。不要将独立应用放入系统更新源。命令只生成本地目录。部署时先放文件，确认可读后再替换清单。

多个 `epntool package repository` 进程向同一目录追加版本时，[生成器](../buildroot-next/package/epntool/epntool_repository.py)在读取清单前锁定输出目录，发布清单后才释放锁。请使用支持目录 `flock` 的文件系统。若同一版本的兼容范围重叠且内容不同，请提高版本或修订号后重新制包。

固件 ZIP 只含 `release-manifest.json` 列出的固件制品、该清单本身及内置组件版本清单 `packages/packages.json`。仓库导入时拒绝包含 .eppk、重复条目或未列明文件的 ZIP。系统组件与应用均通过下方的独立包地址发布。设备内部使用的 `platform.eppk` 保留在 rootfs 内，不在在线清单中单列。固件中的组件版本用于比对，在线更新和降级以对应组件的 `releases[]` 为准。

**整机打包与历史 ZIP 导入共用[完整性检查](../buildroot-next/package/epntool/epntool_packages.py)。** 发布清单的 `default_ota_targets` 必须恰好包含 `boot`、`rootfs`，各自只对应一个非空镜像。`boot.itb` 不超过 10 MiB，`rootfs.ubi` 不超过 28 MiB。两条制品记录的 `rootfs_id` 都必须与发布清单中 `packages.rootfs_id` 一致（64 位小写十六进制）。[仓库生成器](../buildroot-next/package/epntool/epntool_repository.py) 对同一份 ZIP 内容核对文件集、长度和 SHA-256 后归档。

缺少镜像标识的旧 ZIP 仍可用 `epntool package check --feed "$HISTORICAL_ZIP"` 比对有效的组件清单。需要重新收录时，按对应源码版本[重新生成配套镜像和发布清单](ota-and-packages.md#导出系统发布包)，遵守已发布版本不可改写的约定。单镜像救援文件单独分发。[Android 整包更新](ota-and-packages.md#用-android-管理器更新系统) 还会检查启动镜像布局，写入包内全部 OTA 目标。

```text
manifest.json
packages/<sha256>.eppk
icons/<sha256>.png
firmware/<sha256>.zip
```

## 同步到发布站

将 `PUBLISH_HOST` 设为有发布权限的 SSH 目标。首次在新工作区追加版本时，先将线上仓库同步到空的 `REPO` 目录，再按上节生成。本地目录锁只协调使用同一目录的生成器。向同一站点同步时，请协调发布顺序，避免不同工作区或手工上传覆盖线上更新。

```sh
REMOTE="${PUBLISH_HOST:?}:/var/www/epmanifest/eprv/"
rsync -rt "$REMOTE" "${REPO:?}/"
```

生成后先传内容文件，成功后再更新清单。只用专门的仓库输出目录，避免上传整个构建目录。

```sh
rsync -rtc --chmod=D755,F644 "${REPO:?}/packages" "$REPO/icons" "$REPO/firmware" "${REMOTE:?}" &&
rsync -tc --chmod=F644 "$REPO/manifest.json" "$REMOTE" &&
curl -fsS https://epmanifest.iccmc.cc/eprv/manifest.json | cmp - "$REPO/manifest.json"
```

## 清单契约

[JSON Schema](eppk-repository.schema.json) 定义字段、类型与限制。下面是可直接使用的空仓库。

```json
{
  "schema": 3,
  "channel": "stable",
  "packages": [],
  "firmware": []
}
```

一个清单对应一个渠道。每个版本分别声明支持的平台，设备型号只用于显示。按目录 ID 和包名合并历史版本，保持范围、类型和 UUID 不变。仓库生成器只接受 schema 3。新建仓库时从空目录开始，后续追加时沿用本渠道的完整仓库。旧版清单、未声明平台的包与旧固件不参与选版。

| 字段 | 约定 |
| --- | --- |
| `packages[].id`、`package` | 目录 ID 和对应的 apk 包名，例如 `video_player` 和 `epass-video-player`。两者均不可重复 |
| `scope`、`kind` | `app` 范围为独立应用，`system` 范围为组件及预装程序。程序的 `kind` 为 `app`，带稳定的 UUID。组件为 `component`，只能属于系统 |
| `releases[]` | 每版独立记录名称、描述、`version`、`compatibility` 和 `artifact`。程序还带 `app_ver`、类型、扩展名、SD 安装资格和可选图标。软件信息从 `appconfig.json` 和构建产物生成 |
| `firmware[]` | 每项对应完整系统 ZIP。记录发布版本、根文件系统标识、ABI、Linux、BMC、触控版本和 `targets`。同一 rootfs 可搭配不同的 BMC，匹配 rootfs 只表示根文件系统一致 |
| `targets` | 记录 ZIP 内所有 OTA 目标及对应镜像的 SHA-256。Schema 允许 `boot`、`rootfs`、`opensbi`、`bmc` 的非空子集。当前生成器要求整机包至少有 `boot`、`rootfs`，另可含 `opensbi`、`bmc`。CH32 跟随 BMC |
| `artifact`、`icon` | 文件记录包含相对路径 `path`、正整数长度 `bytes`、64 位小写十六进制 `sha256`。内容只允许从清单所在目录或其子目录取得。图标为最长边 96 像素的 PNG |

### 每个发行版本的兼容条件

下例是一个示意软件包的 `releases[].compatibility`，实际发布只能填写已经支持的设备。各维度同时满足，同一维度内任选一项即可。

```json
{
  "platforms": ["srgncity"],
  "arch": ["riscv64"],
  "abi": [1, 3]
}
```

- 每个二进制制品对应一种架构。需要不同二进制时，在同一版本下追加不同的制品。相同版本的兼容范围必须互斥，避免同一设备有多个候选。完全相同的记录可重复导入。
- 包的 ABI 列表是精确集合。示例允许 1 和 3，拒绝 2。各数组非空且不重复。平台名以小写字母开头，后续允许小写字母、数字、下划线和连字符，最长 32 字符。屏幕由平台确定。
- 固件 `firmware[].compatibility` 只含 `platforms` 和 `arch`，每个 ZIP 只对应一个平台和架构。`firmware[].abi` 是安装该固件后提供的接口，不限制升级前的 ABI。管理器在 OTA 前再次核对 `release-manifest.json` 与 `packages/packages.json` 中的平台以及内置组件兼容性。
- 设备运行清单在 `firmware.platform`、`firmware.arch` 及顶层 `abi` 报告实际环境。`firmware.model` 来自 BMC NVS，只用于显示。未连接时可浏览在线应用，连接后默认选取最新兼容版本，仍可选择兼容的历史版本。缺少对应内置组件的设备不能安装该组件更新。

软件版本使用 `<数字版本>-r<修订号>`，固件使用点分数字。客户端按数字分段比较，修订号 10 大于 2。同一兼容范围内的已发布版本不可改写。改变包内容应提升应用版本或打包修订号。命令保留历史版本，不自动清理旧文件。生成器写完所有文件才以同目录改名替换清单。

Android 拒绝未知主格式、兼容范围重叠的同版制品、越界路径和重定向。清单上限 2 MiB，图标 64 KiB，单包 32 MiB，固件 ZIP 256 MiB。下载长度和摘要须一致。只允许 HTTPS，开发调试可用本机回环地址或 Android 模拟器的 `10.0.2.2`。无发行私钥要求，摘要无法独立证明来源。可新增客户端能忽略的展示字段。改变安装条件、版本语义或校验要求时提升 `schema`，旧客户端拒绝未知主版本。

## 选择版本

打开「应用 → 在线」自动加载用户应用。「设备 → 系统更新」自动读取同一软件源和当前设备版本。应用页可点「⋮ → 刷新软件源」，系统页可点「⋮ → 重新检查更新」。两页均可从「⋮ → 软件源」修改清单地址。自定义地址通过读取和解析后才会保存。点「恢复默认」再保存可切回 eprv 稳定仓库。

点击版本列表选择目标，核对当前版本和存储位置后操作。文件先通过手机网络下载并校验，再按需连接设备热点。下载只进入临时缓存，不导入手机应用库。

设备按所选盘的实际版本判断降级。主机或手机未明确同意时，设备拒绝写入并返回当前和目标版本。低于 ROM 的系统包只在本次 rootfs 身份下优先，移除后使用 ROM。更换 rootfs 后重新按兼容性和版本选择。调试覆盖仍优先，降级不清理用户存档。旧程序可能不能读取新版数据。

展开「历史版本」可选兼容固件并确认降级。线上和本地 ZIP 都按包内全部 OTA 目标连续安装，不能依靠一次跨芯片事务回退。提交结果待确认时先核实设备状态和版本，详见[组合 OTA 与中断恢复](ota-and-packages.md#组合-ota)。
