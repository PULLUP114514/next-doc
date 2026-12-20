# ePass Next 开发手册

## 快速配置 AI Agent

打开能在电脑上操作文件、运行命令的 AI 助手（例如 Codex），把下面整段复制给它。**不用自己下载项目，也不用打开终端。** 只想先配好环境，原样发送就行。有具体目标，可以在最后加一句，比如「我想在电脑上看看主菜单」或「帮我编译完整固件包」。

```text
请帮我配置 ePass Next 开发环境。我不熟悉开发，请你直接操作，用中文告诉我结果。

先检查电脑环境和已有项目。如果没有工作区，选一个合适的空目录。检查 Git 和 GitHub 连接，缺少工具就帮我安装。请在工作区里执行
git clone https://github.com/rhodesepass/next-doc.git next-doc
如果已有这份手册，直接复用，保留本地改动。不要覆盖同名目录。

读 next-doc/README.md 和 next-doc/workspace.md，按「首次配置」完成检查。把 next-doc/AGENTS.md.example 安装到工作区根目录的 AGENTS.md，已有规则要合并保留。请自行检查磁盘空间和国外下载源。若在中国大陆访问 GitHub 或下载依赖很慢、经常超时，提醒我开启代理，确认终端也能使用，再帮我重试。

按我的目标准备源码和依赖，做一次实际验证。没指定目标就先配好基础环境，不启动完整编译，也不刷机。需要我授权或登录时，告诉我具体怎么做。最后告诉我哪些已能使用、哪些还没验证。
```

如果要从头编译完整固件和应用，建议准备 **50 GiB 可用磁盘空间**。首次编译会从多个国外网站下载大量文件。在中国大陆，如果下载卡住，可以先打开常用代理，再告诉助手「已开启，请检查并继续」。

## 开发环境与平台

**建议在 x86_64 Linux 主机上开发。** 本手册的 Buildroot 构建、USB 刷写、BLE 日志和无头界面测试命令都按 Linux 环境编写。随构建树提供的主机工具 `epntool` 使用 x86_64 Linux（glibc 2.34 或更高）。[主机环境和依赖](../buildroot-next/package/epntool/README.md)

本工作区的软件平台为 **srgncity**（Allwinner D1s、BOE 720×1280），出厂型号由 BMC NVS 单独保存。设备分三个执行域。D1s 运行 Linux、访问物理 SPI-NAND、解码媒体并驱动显示。ESP32-C3 运行 BMC，管理上电、启动引导、BLE 和 Wi-Fi。侧键板上的 CH32 扫描触摸条。手机管理器和电脑工具在设备外运行。

## 按任务找入口

- **接手现有工作区**先查[仓库与目录](workspace.md#仓库与目录)。从 `packages/` 联调首级、BMC 和副屏时，请[确认 Buildroot 实际使用的源码](workspace.md#联调首级和-bmc)。
- **写界面提示或操作步骤**先查[界面用语词库](terminology.md)，核对通行证和手机各自的菜单路径。
- **开发独立应用**可从 [SDK 编译与制包示例](applications.md#用-sdk-编写原生应用)开始，了解 LVGL、侧键事件、自绘缓冲区和应用数据目录。
- **接入侧滑输入法**见[编辑、终端和副屏三种模式](applications.md#板端字符输入)、[SDK 接入示例](applications.md#侧滑输入法-epass-ime)和[输入法测试](testing.md#侧滑输入法)。
- **发布第三方应用**见[上架指南](app-publishing.md)，从公开源码、提交登记 PR 到提醒维护者，首次上架和后续更新都适用。
- **开发联网应用**见 [BMC TCP 与应用 TLS](connections.md#bmc-tcp-与应用-tls) 和 [哔哩哔哩客户端](https://github.com/inapp123/epass-bilibili)。
- **跟踪启动过程**见[启动、存储与维护](boot-and-images.md)。正常启动和无线 OTA 使用 BMC 内嵌的首级，USB DFU 使用主机从镜像目录注入的首级。
- **核对 NAND 容量或升级后可用空间**见[芯片与分区](hardware-and-firmware.md#spi1-系统-nand)、[用户卷扩容](boot-and-images.md#已有用户卷自动扩容)、[运行时检查](linux.md#检查运行时的-nand-与用户卷)和[模拟测试](testing.md#spi-nand-与-fel-擦除)。
- **刷写设备**见[网页端首次刷机](flashing.md#网页端首次刷机)、[擦回空片待刷](flashing.md#擦回空片待刷)和[刷写与回读操作](flashing.md)。改首级或 BMC 时可[只更新 BMC 应用](flashing.md#只更新-bmc-应用)。无线更新中断时先查 [USB 恢复方法](flashing.md#ota-中断后的-usb-恢复)。
- **维护在线仓库**见 [ePass 静态仓库 v3](eppk-repository.md)，包括全量清单、按版本声明兼容性、固件历史版本和组件降级。
- **发布、安装和排查软件更新**可查阅 [OTA 与软件包管理](ota-and-packages.md)，包括固件 ZIP、独立发布的系统组件和应用、NAND 和 FAT32 安装、rootfs 换版隔离及 CH32 随首级更新。
- **恢复中断的安装或找回旧文件**见 [SD 安装空间和中断恢复](ota-and-packages.md#sd-安装空间和中断恢复)、[作业回执与修复](ota-and-packages.md#作业回执与修复)和[导出旧层](ota-and-packages.md#导出旧层和恢复个人文件)。
- **复现和验收问题**：[测试与日志](testing.md)、[板端模拟输入](input-testing.md)、[抓取设备画面](screen-capture.md)。可先在 PC 无头回放菜单，再到板上核对输入、图层和前台进程。
- **改菜单、播放器、独立应用或 USB 模式**：[用户态包与部署](applications.md)，其中包括[干员和应用的列表操作](applications.md#干员和应用的列表操作)。先找负责该行为的包，再确定构建和同步范围。
- **改供电、触摸、BMC 通信或查板图**：[硬件与固件](hardware-and-firmware.md)。先确认板型，再对照设备树、引脚表和固件接口。
- **改手机管理、无线文件或投屏**见[连接与客户端](connections.md)。排查[文件管理](connections.md#android-文件管理)和[擦身名册同步](connections.md#擦身名册同步与故障排查)时，可从[主机回归测试](testing.md#无线文件与管理器)开始。
- **修改内核或排查显示、视频和 DMA 问题**见 [D1s Linux 移植与驱动](linux.md)，包括 IOMMU、CMA、启动画面交接和外设驱动对照表。
- **查阅规格与配置**见 [参考文件](references/README.md)，包括芯片手册、板型说明、发布配置及工位自检入口。
