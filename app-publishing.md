# 第三方应用发布与上架规范

想让大家在 ePass Next 的官方软件源里找到你的应用？先把应用源码公开，再向 [第三方应用登记仓库](https://github.com/rhodesepass/epass-app-registry) 提交一个 Pull Request（PR，合并请求）。**只提交 `apps/<应用 ID>.json`，不用上传安装包，也不用手改线上 `manifest.json`。** 提交后记得[提醒维护者](#提醒维护者)。

第一次投稿可以直接把下面这段发给能操作本地项目的 AI 助手。

```text
请帮我把当前应用提交到 ePass Next 官方软件源。先读 https://github.com/rhodesepass/next-doc/blob/main/app-publishing.md 和 https://github.com/rhodesepass/epass-app-registry 的投稿要求。检查源码、许可证、版本和构建结果，确认要发布的提交能公开访问。用应用源码的完整提交号准备登记文件，运行登记校验。把准备公开的内容、实际测试结果和 PR 草稿给我看，经我确认后再推送并创建 PR。最后把 PR 链接和一段可以发给白银的提醒给我。
```

开发与制包见[用 SDK 编写原生应用](applications.md#用-sdk-编写原生应用)和 [epass-app-template](https://github.com/rhodesepass/epass-app-template)。以下流程适用于 ePass Next（srgncity / D1s）独立原生应用。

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

## 向官方软件源投稿

### 1. 发布应用源码

在电脑上载入官方 SDK，进入**自己的应用源码仓库**，执行 `make package`。连接通行证并确认目标设备后，用 `make plan` 预检、`make deploy` 安装。检查启动、退出、保存数据、升级和卸载。支持 SD 卡安装时，另测 `--storage sd`。

把要发布的源码、构建文件和许可证提交并推送到公开仓库。确认当前提交就是测试过的版本，再在应用源码目录运行：

```sh
git status --short
git rev-parse HEAD
```

若还有未提交的应用改动，先确认是否漏交。复制第二条命令输出的 **40 位提交号**，稍后填入 `commit`。它指向应用源码，切换到登记仓库后再取就会取错。

### 2. 在登记仓库添加应用

在 GitHub 打开 [epass-app-registry](https://github.com/rhodesepass/epass-app-registry)，点 **Fork**，在自己账号下创建副本。把副本克隆到电脑，新建一个投稿分支。下面的命令中，把 `YOUR_NAME` 换成自己的 GitHub 用户名，把 `myapp` 换成应用 ID。

```sh
git clone https://github.com/YOUR_NAME/epass-app-registry.git
cd epass-app-registry
git switch -c publish-myapp
```

首次投稿新建 `apps/myapp.json`。更新应用直接修改原文件。先查 [保留 ID](https://github.com/rhodesepass/epass-app-registry/blob/main/reserved.json)，再参考下面这份 [bilibili 登记示例](https://github.com/rhodesepass/epass-app-registry/blob/main/apps/bilibili.json)，把各项换成自己应用的信息。

```json
{
  "id": "bilibili",
  "uuid": "35968eba-72ca-41da-91a2-eebcbeba7859",
  "repo": "https://github.com/inapp123/epass-bilibili",
  "version": "1.1.0",
  "revision": 0,
  "commit": "b643788b8466c0106ee5b957747d2d214d84f4cf",
  "author": "inapp123",
  "license": "MIT"
}
```

| 字段 | 从哪里取 |
| --- | --- |
| `id`、`uuid` | 与应用 `appconfig.json` 的 `executable.file`、`uuid` 一致。文件名为 `<id>.json`。 |
| `repo`、`commit` | 公开源码仓库的 HTTPS 地址和第 1 步取得的完整提交号。 |
| `version` | 填 `appconfig.json` 的 `app_ver`，别填配置格式字段 `version`，也不要加 `-r0`。 |
| `revision` | 新版本通常从数字 `0` 开始。同一版本仅重新打包时递增，例如从 `0` 改为 `1`。 |
| `author`、`license` | 作者署名和源码实际采用的开源许可证。 |

**更新应用时**保留原 ID 和 UUID。改了功能或修了问题，先在应用源码里提升 `app_ver`，再同步登记文件的 `version`、`revision` 和 `commit`。

### 3. 校验并提交 PR

在**登记仓库**根目录执行 `python3 tools/registry.py check`。它会检查格式、保留 ID 和重复登记。通过后再提交，仍以 `myapp` 为例。

```sh
git add apps/myapp.json
git diff --cached
git commit -m "收录 myapp 1.0.0-r0"
git push -u origin publish-myapp
```

打开自己的 GitHub 副本，点 **Compare & pull request**。确认目标是 **`rhodesepass/epass-app-registry` 的 `main` 分支**，来源是自己的 `publish-myapp`。检查差异只包含本次登记文件。标题可以写「收录 myapp 1.0.0-r0」，正文参考下面的模板，附上 1～2 张去掉个人信息的界面照片或预览图。图片直接贴在正文里。

```text
应用名称和版本：
首次上架或更新：
应用用途或本次改动：
源码链接和提交号：
验证情况（登记校验、制包、真机运行，未测项请注明）：
```

填好后点 **Create pull request**，复制新建的 PR 页面链接。

### 提醒维护者

提交 PR 后，**在 QQ 群里喊一声白银（inapp123）**，或者发邮件到 [inapp@iccmc.cc](mailto:inapp@iccmc.cc)。任选一种方式，带上 PR 链接，方便维护者直接打开审核。

> 白银，我给 ePass Next 投稿了「应用名」1.0.0，主要用来……。PR 在这里（粘贴链接），有空帮忙看一下，谢谢！

如果需要修改，继续推送到同一个投稿分支，原 PR 会自动更新。如果改了应用源码，记得同步更新登记文件里的 `commit`。PR 合并后还要等维护者构建并发布，应用才会出现在[官方软件源](https://epmanifest.iccmc.cc/eprv/manifest.json)里。

## 维护者复现与入库

第一方应用随主构建输出到 `output/images/apps/`。第三方应用由维护者按登记的提交号拉取源码，核对 `appconfig.json` 并构建。准备好静态仓库目录 `$REPO` 后，在工作区根目录载入对应 SDK，执行[登记工具](https://github.com/rhodesepass/epass-app-registry/blob/main/tools/registry.py)。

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
