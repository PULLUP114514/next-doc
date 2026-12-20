# 构建工作区

从 `buildroot-next/` 构建设备系统。顶层汇集多个独立源码仓库；检查改动时对实际仓库运行 `git -C <目录> status --short`。产品默认配置在 [epass_next_defconfig](../buildroot-next/configs/epass_next_defconfig)，本机已配置树的实际选择看 `buildroot-next/.config`。新输出树使用 `make epass_next_defconfig` 选择产品；已有配置树直接使用其配置。

## 首次配置

本手册以 `next-doc/` 为文档目录。把 [AGENTS.md.example](AGENTS.md.example) 的规则合并到工作区根目录的 `AGENTS.md`，保留已有约定。已有工作区若把手册检出为 `docs/`，沿用原目录，按实际位置调整示例和规则中的手册路径即可。

### 仓库与目录

下表的路径都从工作区根目录算起。每行单独检出，按任务取用。仅构建设备系统时，Buildroot 可以自行下载包源码。手机工程和硬件图纸分别维护。

| 工作区路径 | 用途 | 入口 |
| --- | --- | --- |
| `next-doc/` | 开发手册、规则模板、抓图脚本 | [手册首页](README.md) |
| `buildroot-next/` | Linux、根文件系统、包配方、刷写工具 | [构建树](../buildroot-next/README.md) |
| `packages/srgnboot/` | D1s 首级、关机充电和维护环境 | [首级源码](../packages/srgnboot/README.md) |
| `packages/bmc_fw/` | ESP32-C3 固件、无线协议和主机测试 | [BMC 工程](../packages/bmc_fw/README.md) |
| `packages/epass-remote-disp/` | 板端副屏和桌面发送端 | [副屏工程](../packages/epass-remote-disp/README.md) |
| `epass-next-mobile/` | Android 管理器、投屏模块、共享协议和 iOS 宿主 | [手机工程](../epass-next-mobile/README.md) |
| `epass-next/` | 主板、FR4 侧键板和机械装配 | [硬件工程](../epass-next/README.md) |

只在电脑上回放主菜单时，从 [drm_app_neo](https://github.com/rhodesepass/drm_app_neo) 检出 `libsrgnvdec` 分支到工作区的 `drm_app_neo/`，按[主菜单回放步骤](testing.md#没有接板时先回放一次主菜单)验证。其他可选仓库的本地目录见[源码对照表](#从构建目标找源码)。

### 给 AI Agent 的环境检查步骤

1. 确认工作区位置，先读现有规则，检查各仓库的本地改动。用 `apply_patch` 安装或合并规则，读回确认。检查系统、架构、glibc 和目标所需的工具。完整构建推荐 x86_64 Linux，随附的主机工具需要 glibc 2.34 或更高。
2. 用 `df -h .` 检查实际构建位置。首次完整构建建议预留 **50 GiB**，包括下载缓存、解压后的源码、交叉工具链、编译中间文件和最终软件包。这是规划估算。若下载目录、输出目录或临时目录在其他分区，分别检查。已有构建树要考虑能复用的缓存，单独编译应用按实际需求估算。空间不足时先找其他可用位置，告诉用户还差多少，不要自行删除文件。
3. 从运行 Buildroot 的终端检查下载能力，尤其是用户在中国大陆时。用 `git ls-remote https://github.com/rhodesepass/buildroot-next.git HEAD` 检查源码访问，再按当前配置抽查内核源、GNU 镜像和 Python 依赖。可用 `curl -IL --connect-timeout 5 --max-time 20` 逐个检查实际下载链接，跟随重定向。常见域名包括 `cdn.kernel.org`、`ftpmirror.gnu.org`、`files.pythonhosted.org` 和备用源 `sources.buildroot.net`。遇到不支持 HEAD 的站点，改用小范围 GET 验证。
4. 若多处超时、连接重置或下载极慢，告诉用户哪些站点受影响，提醒开启可供终端使用的代理。检查 Git 和实际下载工具是否生效，再重试失败项。不要回显代理密码或令牌。遇到 SSH 公钥错误或仓库拒绝访问，单独核对权限。首级、救援桥、BMC、触控固件和副屏配方使用 GitHub SSH，网页能打开也可能缺少源码访问权限。
5. 只配置环境时，验证规则文件、工具和源码访问，报告可用空间和未验证项。用户要求构建时再按目标执行，完成后检查对应产物。

### 准备构建树

构建设备系统时，若工作区缺少构建树，在工作区根目录运行以下命令。已有检出先检查分支、改动和配置。

```sh
git clone https://github.com/rhodesepass/buildroot-next.git buildroot-next
cd buildroot-next
make epass_next_defconfig
```

`local.mk` 是可选的本地配置。没有它时使用包配方锁定的源码。需要联调时只为已检出的组件设置覆盖路径，例如主程序可用 `EPASS_DRM_APP_OVERRIDE_SRCDIR = $(TOPDIR)/../drm_app_neo`。配置后核对实际源目录和依赖。需要主机工具时按 [epntool 安装说明](../buildroot-next/package/epntool/README.md) 构建并运行 `epntool doctor`。

## 从构建目标找源码

F1C 和 ePass Next 共用以下组件仓库。每个仓库保留同一条原始历史，Next 从已有的 F1C 提交分支。更新 Next 时保留 F1C 分支、标签及其 Buildroot 锁定的提交。

| 源码目录或仓库 | F1C 分支 | Next 分支 |
| --- | --- | --- |
| [epass-applications](https://github.com/rhodesepass/epass-applications) 检出为 `epass_applications/`、[usb_aio_handler](https://github.com/rhodesepass/usb_aio_handler) 检出为 `usb_aio_handler/` | `master` | `eprv` |
| [drm_app_neo](https://github.com/rhodesepass/drm_app_neo) 检出为 `drm_app_neo/` | `main` | `libsrgnvdec` |
| `epass-fonts`、`epassctl` | `master` | `master` |

手册中指向 GitHub 具体提交的源码链接对应包配方的原始源码。查看实际编入镜像的实现，还要核对包目录里的补丁和本地覆盖。检查发布版本时，在已配置的构建树里执行 `make -j8 BR2_PACKAGE_OVERRIDE_FILE= epass_applications epass_drm_app usb_aio_handler` 可跳过 `local.mk`。

1. 在 [package/](../buildroot-next/package/) 找包的 `Config.in` 和 `.mk`。前者决定选择关系，后者定义源码、依赖、构建命令和安装位置。
2. 若存在 `buildroot-next/local.mk`，检查其中的路径。设有 `*_OVERRIDE_SRCDIR` 的包从指定工作副本单向同步到 `output/build/<包名>-custom/`，跳过常规下载、解包和打补丁步骤。需要的补丁要在工作副本中落实。[主界面配方](../buildroot-next/package/epass_drm_app/epass_drm_app.mk)直接使用所选的 `drm_app_neo` 源码。发布时须核对锁定版本是否已包含擦身名册、恢复出厂和 SD 卡格式化修复。修改源码回到工作副本，勿在 `output/build/` 下直接改。[Buildroot 包规则](../buildroot-next/package/pkg-generic.mk)
3. 触控固件默认使用包配方锁定的 Git 提交，下载需要仓库访问权限或已有源码缓存。若要使用工作区顶层的 `tp_fw/`，可在 `local.mk` 设置 `CH32_TOUCH_FIRMWARE_OVERRIDE_SRCDIR = $(TOPDIR)/../tp_fw`。要在这种情况下构建锁定版本，可运行 `make -j8 CH32_TOUCH_FIRMWARE_OVERRIDE_SRCDIR= ch32-touch-firmware`。[触控包定义](../buildroot-next/package/ch32-touch-firmware/ch32-touch-firmware.mk)
4. `output/host/` 放工具链和主机工具，`output/staging/` 是交叉构建的 sysroot 入口，`output/target/` 是组装根文件系统的目录，`output/images/` 放镜像和发布清单。单个应用上板从 [用户态部署](applications.md) 进入；涉及内核、首级或 BMC 时按[镜像链路](boot-and-images.md)重新生成相应产物。

## 联调首级和 BMC

在工作区根目录按需检出缺少的仓库。已有目录先检查各自的分支、提交和工作树，保留本地修改。

```sh
mkdir -p packages
git clone https://github.com/rhodesepass/srgnboot.git packages/srgnboot
git clone https://github.com/rhodesepass/bmc_fw.git packages/bmc_fw
git clone https://github.com/rhodesepass/epass-remote-disp.git packages/epass-remote-disp
```

合并以下设置到 `buildroot-next/local.mk`，只保留已检出且要参与联调的包。仅当副屏工作副本已迁移到 `epass-ime` 时才加入副屏两项，并保留对 `android/` 的排除。

```make
LOCAL_PACKAGES_DIR := $(abspath $(TOPDIR)/../packages)
SRGNBOOT_OVERRIDE_SRCDIR = $(LOCAL_PACKAGES_DIR)/srgnboot
EPASS_BMC_FIRMWARE_OVERRIDE_SRCDIR = $(LOCAL_PACKAGES_DIR)/bmc_fw
EPASS_BMC_FIRMWARE_OVERRIDE_SRCDIR_RSYNC_EXCLUSIONS = \
    --exclude='/build/' --exclude='/build-*/' --exclude='/sdkconfig.old' \
    --exclude='.venv/' --exclude='__pycache__/' --exclude='.pytest_cache/'
EPASS_REMOTE_DISP_OVERRIDE_SRCDIR = $(LOCAL_PACKAGES_DIR)/epass-remote-disp
override EPASS_REMOTE_DISP_OVERRIDE_SRCDIR_RSYNC_EXCLUSIONS = \
    --exclude='/android/' --exclude='/build/' --exclude='/cmake-build-*/'
```

在已配置的 `buildroot-next/` 中运行以下两条查询，对比当前配置与禁用本地覆盖后的版本。前者对启用覆盖的包显示 `custom` 和工作副本路径，后者显示配方锁定的完整提交号。两条命令都不编译固件。

```sh
versions='SRGNBOOT_VERSION EPASS_BMC_FIRMWARE_VERSION EPASS_REMOTE_DISP_VERSION'
sources='SRGNBOOT_OVERRIDE_SRCDIR EPASS_BMC_FIRMWARE_OVERRIDE_SRCDIR EPASS_REMOTE_DISP_OVERRIDE_SRCDIR'
make -s printvars VARS="$versions $sources"
make -s BR2_PACKAGE_OVERRIDE_FILE= printvars VARS="$versions"
```

核对[首级](../buildroot-next/package/srgnboot/srgnboot.mk)、[BMC](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk)和[副屏](../buildroot-next/package/epass-remote-disp/epass-remote-disp.mk)时，同时查看各工作副本的 `git rev-parse HEAD` 和 `git status --short`。本版配方锁定首级 `bf4802c`、BMC `6e872cc`、副屏 `c621a95`。首级和 BMC 的差异见[启动链路](boot-and-images.md)，副屏的差异见[板端字符输入](applications.md#板端字符输入)。

**旧副屏覆盖与新版应用库不兼容。** 本地 `8ea4a22` 的 [controls.c](../packages/epass-remote-disp/controls.c) 仍调用 `media_keyboard_*`，而应用库 `522369c` 已移除这些接口。要保留首级和 BMC 覆盖，同时使用配方副屏，可在已配置树运行 `make -j8 EPASS_REMOTE_DISP_OVERRIDE_SRCDIR= epass-remote-disp`。该参数只在本次调用生效。后续使用 `sync-apps` 前也要核对 `local.mk`，避免重建旧接收器。

构建后检查 `output/images/esp/manifest.json`。[BMC 打包脚本](../buildroot-next/package/epass-bmc-firmware/build.py)对本地覆盖记录 `source_url=local-override`、源码树摘要 `source_tree_sha256` 和版本号。Git 检出还记录实际 `source_revision` 和 `source_dirty`。脚本会比对同步后的源码树，安装时校验应用描述符中的版本和 ELF 摘要。若报告覆盖源与同步目录不符，先检查排除项和残留文件，再清理对应包的构建目录并重建。

更新首级并重新嵌入 BMC 时，在已配置的 Buildroot 根目录依次执行以下命令。第二步会构建 ESP-IDF 固件，使用 Buildroot 安装的 SDK。只改副屏时用 `make -j8 epass-remote-disp-rebuild` 或[同步副屏](applications.md#一次用户态改动怎么部署)即可。

```sh
make -j8 srgnboot-rebuild
make -j8 epass-bmc-firmware-rebuild
```

`output/images/srgnboot.bin` 同时供主机 FEL 注入和 BMC 内嵌。`make -j8 uopbridge` 在 `output/images/uopbridge/` 生成 USB 桥与齿轮救援镜像。BMC 包将首级与救援镜像嵌入 `output/images/esp/epass_bmc.bin`。已具备配套深睡引导和 READY 协议的设备，部署[关机充电](boot-and-images.md#关机充电)可选 [USB 单刷 BMC 应用](flashing.md#只更新-bmc-应用)或[无线 OTA](flashing.md#已运行设备的无线-ota)，无需改写 NAND。首次启用深睡时还需通过 USB 更新 BMC bootloader。

## 系统与应用发布

先验证并推送组件，确认提交能从相应远端分支取得，再更新包配方的完整提交号，移除源码已包含的包补丁。默认产品配置会构建 ESP-IDF 的 BMC 固件。准备完整发布时，可用新的独立输出目录验证锁定版本，避免本地覆盖掩盖缺失的依赖。

```sh
make O="$PWD/output-release" epass_next_defconfig
make O="$PWD/output-release" BR2_PACKAGE_OVERRIDE_FILE= -j8
```

上述发布构建把产物放在 `output-release/images/`。常规开发构建运行 `make -j8`，默认输出到 `output/images/`。两种情况下，`images/packages/` 存放系统包，`images/apps/` 存放独立应用。根文件系统和主界面使用[板级版本文件](../buildroot-next/board/rhodesisland/epass-next/release-version)中的版本号。更新软件源时使用同一个版本号，并在产品配置中递增 EPPK 打包修订号。免签制包及验收见[软件包管理](ota-and-packages.md)。

`2026.12.20.2` 的产品配置使用 `--revision 6`。在已有构建树中用 `grep BR2_ROOTFS_POST_FAKEROOT_SCRIPT_ARGS .config configs/epass_next_defconfig` 对照打包修订号，旧配置可能仍为 `3`。还要检查 `BR2_PACKAGE_EPASS_IME` 与 `BR2_PACKAGE_EPASS_IME_DATA` 是否启用。保留原有定制配置时，可用上面的独立输出目录核对默认配置。

发布前检查 `images/epass-image-identity.json`。[镜像校验脚本](../buildroot-next/board/rhodesisland/epass-next/scripts/image_identity.py)检查 UBI 中的实际卷内容与 `rootfs.ubifs` 是否一致，并把 `rootfs.ubi`、`boot.itb` 的摘要绑定到同一 `packages/rootfs-id`。记录缺失或摘要不符时，从同一输出树重新生成整套镜像和发布清单。

## 修改内核或设备树

外设、驱动和内存配置见 [D1s Linux 移植与驱动](linux.md)。

[板级目录](../buildroot-next/board/rhodesisland/epass-next/)集中维护内核配置、设备树、补丁、根文件系统覆盖层和打包脚本。产品配置用 `BR2_GLOBAL_PATCH_DIR` 在 Buildroot 解包后应用补丁。Linux 7.3.9 源码取自 kernel.org，SHA-256 记录在[板级源码哈希文件](../buildroot-next/board/rhodesisland/epass-next/patches/linux/linux.hash)。修改板级补丁后，执行 `make linux-dirclean` 再运行 `make`，让 Buildroot 重新解包、应用补丁并生成镜像。

在[内核补丁目录](../buildroot-next/board/rhodesisland/epass-next/patches/linux/)按现有编号顺序维护补丁。可在已配置且清理过旧内核构建目录的树中运行 `make -j8 linux-patch`，先检查解包和补丁应用结果。发布镜像的设备树在 [devicetree/linux](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/)。

## 工位自检

在已配置的 Buildroot 树执行 `make -j8 epass-factory-qc`，取得 `output/images/epass-srgncity-qc.zip`。工位使用 FEL 临时加载 RAM 自检系统，按 D1s SID 生成报告。查“能否进工位”“能否启动板载系统”“面板画面或声音是否正常”时分别记录对应结果。[工位使用说明和判定口径](../buildroot-next/factory-qc/README.md)

启用 `BR2_TARGET_EPASS_FACTORY_QC` 后，普通构建也会生成工位包。用 `EPASS_QC_REFERENCE_DIR` 指向含 opensbi.itb、boot.itb 和 rootfs.ubi 的发布目录，可只读比对已安装系统。加载主机环境后运行 `epntool qc`，报告默认保存在调用目录的 `qc-reports/`。
