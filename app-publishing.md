# 第三方应用发布与上架规范

本规范适用于面向 **ePass Next（srgncity / D1s）** 编写的独立原生应用。应用开发与制包见[用 SDK 编写原生应用](applications.md#用-sdk-编写原生应用)和 [epass-app-template](../epass-app-template/README.md)，仓库清单格式见 [ePass 静态仓库 v3](eppk-repository.md)。

## 分发方式

ePass 独立应用支持两种分发途径，开发者可按场景选择：

| 方式 | 适用场景 | 是否需审核 |
| --- | --- | --- |
| 自行分发 | 实验性工具、闭源应用、个人自用或高频试错 | 否。直接分享 `.eppk`（Android 管理器支持本地导入，主机端可用 `epntool package install`），或用 `epntool package repository` 托管自建 HTTPS 静态源 |
| 收录至官方源 | 面向全体用户的开源应用，进入默认软件源 `https://epmanifest.iccmc.cc/eprv/manifest.json` | 是。按本规范提交源码信息，由维护者使用官方 SDK 从源码复现构建并入库 |

当前 Android 管理器一次配置一个软件源地址，在线应用与系统更新共用默认入口。社区应用规模扩大后，可拆分为独立的社区源或由客户端支持多源订阅。

## 上架官方源的硬性要求

设备上独立应用以原生可执行文件运行，无应用沙箱，且静态仓库不依赖开发者私钥签名。为保证安全与可复现，**官方源仅收录可从公开源码构建的开源应用**，不直接接收预编译的 `.eppk` 二进制。

### 1. 身份与版本

- **应用 ID**：匹配 `^[a-z][a-z0-9_-]{0,33}$`，在仓库内全局唯一，对应的 apk 包名为 `epass-<id>`（下划线转连字符）。禁止使用 `platform`、`hello`、`test`、`system`、`settings`、`launcher` 等保留或通用名。
- **UUID**：新建应用必须通过 `make init` 生成独立 UUID，**禁止复用模板默认 UUID**（`d64166f1-0482-4507-afce-ad8ff8a4f596`）。首次上架后永久保持不变，变更 UUID 或 ID 会被仓库生成器拒绝。
- **版本号**：`app_ver` 使用点分数字（如 `1.0.0`），最长 31 字符；`version` 由打包器生成为 `<app_ver>-r<revision>`。同一兼容范围内的已发布版本不可覆盖，内容改动必须提升 `app_ver` 或打包修订号 `REVISION`。
- **兼容性**：默认沿用所用 SDK 的目标平台、架构和 ABI。若手动在 `appconfig.json` 填写 `compatibility`，`platforms`、`arch`、`abi` 须与实际测试环境一致。

### 2. 源码、许可证与可复现构建

- 源码托管在公开 Git 仓库，根目录下包含明确的开源许可证文件（如 MIT、Apache-2.0、GPL-3.0）。
- **依赖自包含**：应用只能动态依赖系统根文件系统和官方 SDK 已提供的库；系统没有的第三方库必须静态编译进可执行文件或随 `.eppk` 自带，**禁止依赖其他独立应用**（不得以已安装其他应用作为运行前提）。
- 在载入对应版本官方 SDK 后，仓库根目录执行 `make package` 即可离线完成编译并在 `dist/` 输出 `packages.json` 与 `.eppk`。若需额外依赖，须在 README 中注明且仅使用 SDK 内或构建机标准系统包（例如 `ca-certificates`）。
- 构建过程禁止下载未锁定校验和的外部二进制，禁止在仓库或产物中打包个人私钥、账号凭据或内部绝对路径。

### 3. 包体与展示信息

- `appconfig.json` 必须填写清晰的 `name`、`description` 和 `icon`。
- 图标放在应用目录内（推荐 `assets/icon.png`），为清晰的 PNG，大小不超过 64 KiB（建议 96×96 ~ 256×256）；仓库生成器会自动生成最长边 96 像素的缩略图。
- 单包体积不超过 32 MiB；包内文件路径仅使用可移植 ASCII 字符，禁止符号链接、硬链接和 Windows 保留文件名，见 [epntool_pack.py](../buildroot-next/package/epntool/epntool_pack.py)。

### 4. 运行行为与合规边界

- **存储隔离**：持久化数据必须写入 `epass_data_dir()` / `epass_data_path()` 或 `epass_set_int` / `epass_set_string`；临时文件写入 `epass_cache_dir()`。不得修改系统分区、其他应用目录或系统关键配置。
- **生命周期**：正常响应长按退出、SIGINT 和 SIGTERM；退出前释放 Wi-Fi 租约、关闭工作线程、清理内存缓冲与子进程。
- **网络安全**：联网应用必须执行 TLS 证书链与主机名校验，不得静默降级为明文 HTTP，不得在未经用户明确操作的情况下上报设备信息或写入第三方账号凭据。
- **合规底线**：不侵犯第三方版权，不绕过站点付费或访问控制，不执行刷写分区、修改 BMC 等破坏设备稳定的操作。

## 提交与审核流程

第一方基础应用（如 `video_player`、`music_player`、`ebook_reader` 等）保留在 `epass_applications`，随主构建直接输出到 `output/images/apps/` 并入库，其 ID 在 [reserved.json](../epass-app-registry/reserved.json) 中保留。第三方应用统一登记在独立的 [epass-app-registry](../epass-app-registry/README.md) 仓库，不嵌入 Buildroot。

1. **自检**：在目标真机上完成 `make package`、`make plan`、`make deploy` 验证（若支持 SD 卡安装，额外验证 `--storage sd`），确认安装、运行、保存数据、升级与卸载正常。
2. **登记信息**：在 [epass-app-registry/apps/](../epass-app-registry/apps/bilibili.json) 新增或更新 `<id>.json`，例如：

```json
{
  "id": "bilibili",
  "uuid": "35968eba-72ca-41da-91a2-eebcbeba7859",
  "repo": "https://github.com/inapp123/epass-bilibili",
  "version": "1.0.0",
  "revision": 0,
  "commit": "<40位完整SHA>",
  "author": "inapp123",
  "license": "MIT"
}
```

提交前在 `epass-app-registry/` 运行 `python3 tools/registry.py check`，并附上 1~2 张实机界面照片或无头预览图，以及变更说明（更新时说明相对上一版本的改动）。

3. **维护者复现与入库**：
   - 在主构建生成（或从线上同步）`$REPO` 后，载入对应 SDK 环境执行 [registry.py](../epass-app-registry/tools/registry.py) 自动拉取指定 `commit`、核对 `appconfig.json`、构建并追加到仓库：

```sh
. "$SDK/environment-setup"
python3 epass-app-registry/tools/registry.py sync --output "$REPO" --channel stable --dry-run
python3 epass-app-registry/tools/registry.py sync --output "$REPO" --channel stable
```

仓库中已存在的同版本兼容条目会自动跳过；仅同步单个应用可加 `--only <id>`。完成后按 [静态仓库同步步骤](eppk-repository.md#同步到发布站) 先上传新增的 `packages/` 和 `icons/`，确认可读后再替换 `manifest.json`。

## 自建第三方静态软件源

不计划进入官方源，或希望独立发布测试版的开发者，可直接利用 `epntool` 生成符合 v3 契约的静态目录并托管在任意 HTTPS 静态站点（如 GitHub Pages）：

```sh
. "$SDK/environment-setup"
epntool package repository --output ./repo --channel community --scope app --feed ./dist
```

将 `./repo` 下的 `packages/`、`icons/` 和 `manifest.json` 部署到 HTTPS 目录后，用户可在 Android 管理器的「应用 → ⋮ → 软件源」填入该 `manifest.json` 地址进行安装，需要系统更新时再「恢复默认」切回官方源。
