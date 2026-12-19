# 构建工作区

从 `buildroot-next/` 构建设备系统。顶层汇集多个独立源码仓库；检查改动时对实际仓库运行 `git -C <目录> status --short`。产品默认配置在 [epass_next_defconfig](../buildroot-next/configs/epass_next_defconfig)，本机已配置树的实际选择看 `buildroot-next/.config`。新输出树使用 `make epass_next_defconfig` 选择产品；已有配置树直接使用其配置。

## 首次配置

将本手册放在工作区的 `docs/`，把 [AGENTS.md.example](AGENTS.md.example) 的规则安装到上一级的 `AGENTS.md`，使其适用于同级源码仓库。已有规则应合并保留。只做单个应用或模拟器任务时，按对应章节准备所需源码和依赖即可。例如，在电脑上查看主菜单时，从 [drm_app_neo](https://github.com/rhodesepass/drm_app_neo) 检出 `libsrgnvdec` 分支，按[主菜单回放步骤](testing.md#没有接板时先回放一次主菜单)验证。

### 给 AI Agent 的环境检查步骤

1. 确认工作区位置，先读现有规则，检查各仓库的本地改动。用 `apply_patch` 安装或合并规则，读回确认。检查系统、架构、glibc 和目标所需的工具。完整构建推荐 x86_64 Linux，随附的主机工具需要 glibc 2.34 或更高。
2. 用 `df -h .` 检查实际构建位置。首次完整构建建议预留 **50 GiB**，包括下载缓存、解压后的源码、交叉工具链、编译中间文件和最终软件包。这是规划估算。若下载目录、输出目录或临时目录在其他分区，分别检查。已有构建树要考虑能复用的缓存，单独编译应用按实际需求估算。空间不足时先找其他可用位置，告诉用户还差多少，不要自行删除文件。
3. 从运行 Buildroot 的终端检查下载能力，尤其是用户在中国大陆时。用 `git ls-remote https://github.com/rhodesepass/buildroot-next.git HEAD` 检查源码访问，再按当前配置抽查内核源、GNU 镜像和 Python 依赖。可用 `curl -IL --connect-timeout 5 --max-time 20` 逐个检查实际下载链接，跟随重定向。常见域名包括 `cdn.kernel.org`、`ftpmirror.gnu.org`、`files.pythonhosted.org` 和备用源 `sources.buildroot.net`。遇到不支持 HEAD 的站点，改用小范围 GET 验证。
4. 若多处超时、连接重置或下载极慢，告诉用户哪些站点受影响，提醒开启可供终端使用的代理。检查 Git 和实际下载工具是否生效，再重试失败项。不要回显代理密码或令牌。遇到 SSH 公钥错误或仓库拒绝访问，单独核对权限。BMC 和触控固件配方使用 GitHub SSH，网页能打开也可能缺少源码访问权限。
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
| `epass_applications/`、`usb_aio_handler/` | `master` | `eprv` |
| `drm_app_neo/` | `main` | `libsrgnvdec` |
| `epass-fonts`、`epassctl` | `master` | `master` |

先推送组件分支，确认配方所用提交能从对应远端分支追溯，再更新该平台 Buildroot 包的完整提交号。组件源码已经包含的变更应从该包的补丁目录移除。检查发布版本时，在已配置的构建树里执行 `make BR2_PACKAGE_OVERRIDE_FILE= epass_applications epass_drm_app usb_aio_handler` 可跳过 `local.mk`，直接构建配方锁定的源码。

1. 在 [package/](../buildroot-next/package/) 找包的 `Config.in` 和 `.mk`。前者决定选择关系，后者定义源码、依赖、构建命令和安装位置。
2. 若存在 `buildroot-next/local.mk`，检查其中的路径。设有 `*_OVERRIDE_SRCDIR` 的包从指定工作副本单向同步到 `output/build/`。改源码要回到工作副本。更换机器时检查绝对路径，包括主 UI 的 Spine 构建依赖。
3. 触控固件默认使用包配方锁定的 Git 提交，下载需要仓库访问权限或已有源码缓存。若要使用工作区顶层的 `tp_fw/`，可在 `local.mk` 设置 `CH32_TOUCH_FIRMWARE_OVERRIDE_SRCDIR = $(TOPDIR)/../tp_fw`。要在这种情况下构建锁定版本，可运行 `make CH32_TOUCH_FIRMWARE_OVERRIDE_SRCDIR= ch32-touch-firmware`。[触控包定义](../buildroot-next/package/ch32-touch-firmware/ch32-touch-firmware.mk)
4. `output/host/` 放工具链和主机工具，`output/staging/` 是交叉构建的 sysroot 入口，`output/target/` 是组装根文件系统的目录，`output/images/` 放镜像和发布清单。单个应用上板从 [用户态部署](applications.md) 进入；涉及内核、首级或 BMC 时按[镜像链路](boot-and-images.md)重新生成相应产物。

## 联调首级和 BMC

将 [srgnboot](https://github.com/rhodesepass/srgnboot) 和 [bmc_fw](https://github.com/rhodesepass/bmc_fw) 分别检出到工作区的 `srgnboot/` 和 `epass_bmc/`。在 `buildroot-next/local.mk` 中设置

```make
SRGNBOOT_OVERRIDE_SRCDIR = $(TOPDIR)/../srgnboot
EPASS_BMC_FIRMWARE_OVERRIDE_SRCDIR = $(TOPDIR)/../epass_bmc
EPASS_BMC_FIRMWARE_OVERRIDE_SRCDIR_RSYNC_EXCLUSIONS = --exclude=build --exclude=.venv
```

在已配置的 Buildroot 根目录依次执行

```sh
make -j8 srgnboot-rebuild
make -j8 epass-bmc-firmware-rebuild
```

`output/images/srgnboot.bin` 同时供主机 FEL 注入和 BMC 内嵌。`make uopbridge` 在 `output/images/uopbridge/` 生成 USB 桥与齿轮救援镜像。[BMC 配方](../buildroot-next/package/epass-bmc-firmware/epass-bmc-firmware.mk)将首级与救援镜像嵌入 `output/images/esp/epass_bmc.bin`。已具备配套深睡引导和 READY 协议的设备，部署[关机充电](boot-and-images.md#关机充电)只需[更新 BMC 应用](flashing.md#已运行设备的无线-ota)，无需改写 NAND。首次启用深睡时还需通过 USB 更新 BMC bootloader。

## 系统与应用发布

先验证并推送组件，确认提交能从相应远端分支取得，再更新包配方的完整提交号。可用独立输出目录验证锁定版本，避免本地覆盖掩盖缺失的依赖。

```sh
make O="$PWD/output-release" epass_next_defconfig
make O="$PWD/output-release" BR2_PACKAGE_OVERRIDE_FILE= -j8
```

开发构建运行 `make` 生成系统镜像、`output/images/packages/` 下的系统包和 `output/images/apps/` 下的独立应用。`local.mk` 生效时应使用同一工作区配套的 BMC、首级、应用与 USB 工程。发布构建先执行 `make epass_next_defconfig` 和 `make clean`，再执行 `make BR2_PACKAGE_OVERRIDE_FILE=`，从配方固定的源码完整构建。根文件系统和主界面使用[板级版本文件](../buildroot-next/board/rhodesisland/epass-next/release-version)中的版本号。更新软件源时使用同一个版本号，并在产品配置中递增 EPPK 打包修订号。免签制包及验收见[软件包管理](ota-and-packages.md)。

## 修改内核或设备树

外设、驱动和内存配置见 [D1s Linux 移植与驱动](linux.md)。

[板级目录](../buildroot-next/board/rhodesisland/epass-next/)集中维护内核配置、设备树、补丁、根文件系统覆盖层和打包脚本。产品配置用 `BR2_GLOBAL_PATCH_DIR` 在 Buildroot 解包后应用补丁。Linux 7.3.9 源码取自 kernel.org，SHA-256 记录在[板级源码哈希文件](../buildroot-next/board/rhodesisland/epass-next/patches/linux/linux.hash)。修改板级补丁后，执行 `make linux-dirclean` 再运行 `make`，让 Buildroot 重新解包、应用补丁并生成镜像。

[sync-patches.sh](../sync-patches.sh) 从产品配置读取 Linux 版本，使用 `linux-<版本>/` 下 Git 工作树的 `v<版本>` 标签作为源码基线。已有编号补丁继续按顺序使用，工作树新增改动汇入最后应用的 `zz-epass-local-changes.patch`。`--no-clean` 保留构建目录。发布镜像的设备树在 [devicetree/linux](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/)。

## 工位自检

在已配置的 Buildroot 树执行 `make epass-factory-qc`，取得 `output/images/epass-srgncity-qc.zip`。工位使用 FEL 临时加载 RAM 自检系统，按 D1s SID 生成报告。查“能否进工位”“能否启动板载系统”“面板画面或声音是否正常”时分别记录对应结果。[工位使用说明和判定口径](../buildroot-next/factory-qc/README.md)

启用 `BR2_TARGET_EPASS_FACTORY_QC` 后，普通构建也会生成工位包。用 `EPASS_QC_REFERENCE_DIR` 指向含 opensbi.itb、boot.itb 和 rootfs.ubi 的发布目录，可只读比对已安装系统。加载主机环境后运行 `epntool qc`，报告默认保存在调用目录的 `qc-reports/`。
