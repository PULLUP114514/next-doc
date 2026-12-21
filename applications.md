# Linux 用户态与应用开发

[软件包管理器](ota-and-packages.md) 从 ROM、NAND、SD 和手动目录选择软件。主界面由 `/run/epass-packages/live/drm_app/app_720` 提供。独立应用使用目录快照中选定的完整入口。

配网界面归主界面管理。应用使用公共库申请并释放 Wi-Fi，见[设备配网和飞行模式](connections.md#设备配网和飞行模式)。

## 开源软件致谢

通行证主菜单 → 关于 → 开源软件致谢。主程序每次打开时读取系统文件 `/usr/share/epass/credits.txt`，使用 UTF-8 纯文本，最多 16 KiB。修改 [Buildroot 覆盖目录中的清单](../buildroot-next/board/rhodesisland/epass-next/overlay/usr/share/epass/credits.txt) 后重新制作系统镜像。单独更新主程序不会安装清单。PC 回放可用环境变量 `EPASS_CREDITS_FILE` 指向该文件。

清单按 Linux 用户态和预装应用直接使用的外部开源库上游项目去重。更新依赖时，检查 `output/target` 中 ELF 的 `DT_NEEDED`，合并 util-linux、e2fsprogs 等同源库，再核对静态链接和随源码编入的库。工具、内核、构建系统和库内部的嵌套依赖不单独计数。致谢不替代各项目的许可证和版权声明。

## 应用信息

在 `applications/<id>/appconfig.json` 编辑应用名称、简介、版本、UUID、图标、入口、应用类型、可选兼容条件和文件关联。打包器生成包头及发布清单，设备根据 apk 数据库和实际应用目录重建运行清单，Android 从该清单读取已安装应用信息。应用列表和更新页使用 `app_ver` 显示版本，包管理器使用带修订号的版本判断更新。参考[视频播放器配置](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/video_player/appconfig.json)和[共享打包模块](../buildroot-next/package/epntool/epntool_pack.py)。使用独立 SDK 时见[应用制包与安装](ota-and-packages.md#用独立-sdk-制作应用包)。

`epntool package pack` 会在临时副本中把应用 UUID 统一为带连字符的小写形式。包内的 `appconfig.json` 和清单使用相同的值，源目录保持原样。已有应用请保留原 UUID。旧包因使用无连字符的 UUID 被拒绝时，使用新版工具重新制包。

## 用 SDK 编写原生应用

新项目可直接克隆 [epass-app-template](https://github.com/rhodesepass/epass-app-template)。在仓库根目录运行 `make init ID=myapp NAME="我的应用"` 生成独立 UUID 和入口，再载入 SDK 执行 `make package`、`make plan`、`make deploy`。包名和根目录由 ID 决定，应用文件来自 src 和可选的 assets。仓库外的 [哔哩哔哩客户端](https://github.com/inapp123/epass-bilibili) 演示工作线程、网络租约、TLS、封面、收藏和播放器交接。两个项目均独立制包，不属于系统预装清单。对外分发与上架官方源的要求见 [第三方应用发布与上架规范](app-publishing.md)。

从 [Hello 示例](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/examples/hello/main.c) 和[应用清单](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/examples/hello/appconfig.json)开始。它显示中文、轻触计数、长按保存并退出。创建自己的应用时更换 UUID、目录名和入口。只需要示例目录和已重定位的 SDK。以下命令从示例目录运行，`SDK` 指向解压后的绝对路径。

```bash
. "$SDK/environment-setup"
mkdir -p build/hello
cp appconfig.json build/hello/
"$CC" -O2 main.c -o build/hello/hello $(pkg-config --cflags --libs epass-app)
epntool package pack build/hello --feed dist
epntool package install hello --feed dist --scope app
```

[公共头文件](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/common/app/epass/app.h) 由 `#include <epass/app.h>` 引入。SDK 安装静态库 `libepass-app.a`，pkg-config 同时提供 LVGL、HAL 和 Jansson 的链接参数。改动静态库后需重新链接应用。

| 需求 | 用法 |
|---|---|
| 普通前台界面 | 在主线程调用一次 `epass_run(argc, argv, &app)`。显示和输入就绪后调用 `on_create`，循环分发事件、执行 `on_tick` 和 LVGL 定时器。调用 `epass_exit()` 或收到 SIGINT、SIGTERM 后执行 `on_destroy`，随后释放显示资源。回调失败调用 `epass_fail()`，主函数返回非零。 |
| 导航与触摸 | `on_event` 收到 `EPASS_UP/DOWN/CONFIRM/BACK`，对应上滑、下滑、轻触、长按。在 `on_tick` 调用 `epass_get_touch` 获取按下状态、0～1023 的位置和毫秒时长。`slider_only` 限定触摸条。自行读取 HAL 时设置 `manual_input`，此时公共库不消费事件，也不更新触摸快照。 |
| 中文字体 | LVGL 回调中使用 `epass_font(px)`，字体由库缓存并释放。手动管理显示的应用仍可使用 `media_ui.h`。 |
| 软件绘制 | 提供 `on_frame` 时使用 RGB565 双缓冲，跳过 LVGL 初始化。每次回调重画完整画面，`stride` 以字节计，像素指针只在本次回调内有效。已有游戏框架可用 `pkg-config --cflags --libs epass-game`。 |
| 专用图层或循环 | 先调用 `epass_init`，再用 `epass_loop` 或检查 `epass_running()`，自行管理显示和输入。视频和首次向导保留独立图层，首次向导仍负责首帧后的 BMC 握手。 |
| 文件与资源 | `epass_open_file()` 返回唯一的启动参数，未传入时返回 NULL。`epass_app_dir()` 从实际入口定位目录。`epass_resource(buf, sizeof(buf), "assets/icon.png")` 拼出资源路径，成功时返回 true。 |
| 数据与缓存 | 首次使用时从入口旁的 appconfig.json 读取 UUID。`epass_data_dir()` 使用 `/root/.epass/apps/<uuid>/`，`epass_cache_dir()` 使用 `/tmp/epass/<uuid>/`。失败返回 NULL。通过 `epass_data_path` 拼接数据路径，或用 `epass_get_int/set_int`、`epass_get_string/set_string` 分文件读写设置。键为单个文件名，避免和自行管理的文件重名。 |

阅读进度和书签、游戏成绩、音视频音量、终端字号和串口设置使用各自的 UUID 目录。旧路径的数据不会自动导入。更新应用时保持 UUID 不变。应用以 root 运行，目录划分不提供权限隔离。系统主题、配网信息和首次向导完成标记仍由系统共享。

通行证「主菜单 → 05 文件」打开 TXT 后，电子书阅读器若提示「保存失败」，进度和书签仍在内存。检查存储空间后轻触重试，也可长按返回阅读。退出时仍会检查保存结果，强制关机可能丢失尚未保存的内容。阅读器和经典游戏写完新文件后才替换旧存档。

### 板端字符输入

默认配置由[平台应用](../buildroot-next/package/epass_applications/Config.in)选中 `epass-ime` 和词库。主界面、板端终端和副屏共用侧滑手势，提交后的处理各不相同。

| 场景 | 实现与排查要点 |
| --- | --- |
| [无线网络](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/ui_screens/screens/screen_wifi.c) | 使用 `IME_EDIT`，网络名称和密码分步编辑。初始语言为英文，密码框不允许中文。[配网流程](connections.md#设备配网和飞行模式) |
| [擦身名片](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/ui_screens/screens/screen_streetpass.c) | `IME_EDIT` 默认中文。昵称和签名按 UTF-8 字节计数，「完成」只更新草稿，选「保存名片」才写入设备。 |
| [板端终端](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/terminal/src/main.c) | `IME_TERMINAL` 直接发送已确认的字符，libvterm 编码按键并处理会话回显。手机上的[无线终端](connections.md#无线终端和启动诊断)另有输入和光标逻辑。 |
| [副屏控制菜单](https://github.com/rhodesepass/epass-remote-disp/blob/c621a959b123d18cc095bad6999aa2e1c74cb514/controls.c) | 收到视频后，短按机身键，选「输入字符」打开 `IME_HID`。按键立即发给主机，实际字符由主机键盘布局和输入法决定。 |

### 侧滑输入法 epass-ime

[输入引擎](../buildroot-next/package/epass-ime/src/engine.c)和 [LVGL 覆盖层](../buildroot-next/package/epass-ime/src/overlay.c)由独立的 [Buildroot 包](../buildroot-next/package/epass-ime/epass-ime.mk)构建。SDK 提供静态库 `libepass-ime.a`、`epass-ime/` 下的头文件和 `epass-ime.pc`。核心只链接 LVGL，使用系统正文字体。`epass_ime_hal.h` 是供应用使用的适配层，需要 `epass-app-common` 的 HAL 头文件。用 `pkg-config --cflags --libs epass-app epass-ime` 链接。每个前台进程同时打开一个输入窗口。窗口覆盖默认显示的顶层，沿用宿主的 LVGL 刷新循环。自绘程序可用自己的帧缓冲创建 LVGL 显示，参考 [RGB565 示例](../buildroot-next/package/epass-ime/src/test_overlay.c)。只实现 `on_frame` 时 SDK 不初始化 LVGL。

D1s 主程序、应用和输入法共用[触摸条布局](../buildroot-next/package/epass-ime/src/epass_touch_layout.h)。在 360 × 640 设计画布上，右侧轨道从 y=64 到 y=336，输入法四行各占 68 个单位。菜单布局独立。位置调整只影响显示，触摸条上报的 0–1023 仍按每 256 个位置划分一区。

轻触输入大字，从该行短滑输入箭头旁的内容。短滑回到起点取消。触点块沿右侧移动，进度条前 600 毫秒填满，后 600 毫秒换色。按住 600 毫秒，等第一段进度填满后滑动即可选词，停在边缘连续滚动，松手上屏。没有预编辑拼音时同一手势选择标点、空格或更多符号。保持静止 1.2 秒进入功能页，子页长按返回。

| 起点 | 上滑 | 点按 | 下滑 |
|---|---|---|---|
| 1 | — | ABC | DEF |
| 2 | 首选或空格，英文切大小写 | GHI | JKL |
| 3 | PQRS | MNO | 退格 |
| 4 | WXYZ | TUV | 完成（仅编辑主页无待选拼音时） |

编辑主页提示「轻触选大字，短滑选小字」。中文空框显示简拼示例，英文先选组再选字母。中文、英文和数字均可从第 4 段下滑完成编辑，滑回起点取消本次操作。终端和投屏直输不响应这个快捷操作。

中文用九键编码，支持单音节全拼、词组全拼和简拼。输入「明日方舟」依次点 3、上滑 3、下滑 1、上滑 4，再上滑 2。英文先选组再点字母。功能页点 1、2、3 切中文、英文、数字，点 4 完成编辑或发送 Enter，第 3 段下滑取消编辑或退出直输。数字页的退格在功能页第 4 段上滑。

[epass-ime-data](../buildroot-next/package/epass-ime-data/epass-ime-data.mk) 固定 [Rime 简体拼音](https://github.com/rime/rime-pinyin-simp) 版本，随词库安装 Apache-2.0 许可、作者和改动说明。[词库生成器](../buildroot-next/package/epass-ime-data/compile.py) 按设备正文字体过滤缺字，保留多音词读法，每个简拼编码保留最多 8 个高频通用词。[方舟及项目专词](../buildroot-next/package/epass-ime-data/arknights.tsv) 单独维护，干员名取自 Ark-Models 中文默认干员快照，拼音按音节用空格分开，异读另列。专词简拼不占通用词名额。

[查询器](../buildroot-next/package/epass-ime/src/dictionary.c) 在首次输入中文编码时只读映射 `/usr/share/epass-ime/words.bin`，按编码长度和前两位分桶，二分查找剩余编码。候选解码到已有缓冲区，关闭窗口时解除映射。密码、英文和 HID 直输不触发查词。文件缺失或头部不匹配时仍可使用内置字表和基础词组。可分别运行[引擎和词库测试](testing.md#侧滑输入法)定位问题。

D1s 主程序的无线网络、名片和徽章重命名，以及哔哩哔哩搜索使用编辑模式。终端和 USB、无线副屏使用直输模式。PC 预览和 F1C 的名片编辑保留按键菜单。

在 `buildroot-next/` 执行 `make -j8 epass-ime-rebuild` 更新 SDK，再执行 `make -j8 epass_applications-rebuild epass_drm_app-rebuild epass-remote-disp-rebuild` 重新链接宿主。首次从应用合集内置版本迁移时，把这三个宿主目标的 `-rebuild` 换成 `-reconfigure`。哔哩哔哩等独立应用须使用更新后的 SDK 重新构建。修改词表或字体后执行 `make -j8 epass-ime-data-rebuild`。词库在系统镜像中共享，调试时单独同步 `output/target/usr/share/epass-ime/`，先上传临时文件再同目录改名替换，避免截断已映射文件。仅更新词条时重新打开输入法即可。

普通 LVGL 应用在选择输入项时调用下列入口，销毁显示或输入设备前调用 `epass_ime_close()`。回调在输入线程同步执行，文本仅在回调内有效。返回 false 可拒绝提交并保留草稿。完成或取消成功后库自行关闭，回调中不要销毁窗口或重入打开。

```c
#include <epass-ime/epass_ime_hal.h>
#include <media_platform.h>
#include <string.h>

static bool accept(void *ctx, ime_event_t event, const char *text)
{
    if (event == IME_DONE) strcpy(ctx, text);
    return true;
}

static bool edit_name(char name[49])
{
    return epass_ime_attach(&epass_platform()->input, &(ime_config_t){
        .mode=IME_EDIT, .title="昵称", .initial=name, .limit=48,
        .output=accept, .ctx=name
    });
}
```

编辑模式按 UTF-8 字节限制提交，最大 511 字节。密码模式用星号显示，禁用中文。设置 `english` 可以从英文开始。HAL 在导航手势识别前独占分发触摸帧，机身键仍由宿主处理。自有 evdev 循环用 `epass_ime_open`，按帧调用 `epass_ime_frame` 传入接触、归一化位置、CH32 状态和单调毫秒时间，空闲轮询调用 `epass_ime_tick`，丢帧时调用 `epass_ime_interrupt`。手动刷新显示时通过 `epass_ime_dirty` 读取并清除重绘标记。

- 终端接入 `IME_TERMINAL` 时，英文立即发送，拼音只在选词后输出。功能页第 1 段下滑进入方向键、Tab、Esc、Ctrl+C 和 Ctrl+D。libvterm 负责输出编码，本地不维护回显副本。退出输入不会撤销已发出的字符。
- 副屏接入 `IME_HID` 时，只发送美式键盘可表示的 ASCII 与 Enter、Tab、Backspace。中文组词由对端处理。视频会话切换时关闭输入窗口并清理待发送报告。

### 视频播放器的内存预算

D1s 独立播放器在开播和切换角度时读取 `MemAvailable`，用 [srgnvdec 的 DMA 估算接口](../srgnvdec/include/srgnvdec/stream.h) 合计解码帧、运动矢量表、工作区、压缩数据缓冲和 G2D 旋转输出。界面和音频等预留 4 MiB，渐进播放另留 3 MiB 预读空间。H.265 按最大样本大小加余量分配压缩数据缓冲，每个上限 2 MiB。

[缓冲分配策略](../epass_applications/applications/video_player/src/player/buffers.c) 将旋转输出固定为两帧。Cedrus 解码的 NV12 帧按显示顺序交给 G2D。屏幕读取一帧时，G2D 写入另一帧，DRM 阻塞翻页完成后才能复用旧帧。播放队列只传递下一帧的引用。直接显示时按预算缩减预缓冲和额外解码槽，两条路径都保留码流要求的最低解码槽数。

自动旋转超出预算时尝试直接显示。直接显示仍超出预算时，本地播放提示「内存不足，无法播放此视频」，渐进播放向调用方返回失败。排查时对照播放器日志里的 DMA 估算、可用内存和实际槽数。

### 向视频播放器传递渐进式 MP4

应用通过运行目录清单定位选中的 video_player。先用 memfd 写入完整 MP4 索引、mdat 头和首批媒体数据。交还显示后以 `video_player --stream-v1 DATA_FD CTRL_FD` 启动子进程，两个参数都是跨 exec 保留的文件描述符。DATA_FD 为按媒体长度设置的稀疏文件，CTRL_FD 是 [epass_stream_t](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/common/app/epass/stream.h) 的共享映射。父进程继续收流，子进程负责 DRM、按键、硬件解码和 PCM。

生产者写完连续数据才发布 available。音频与视频线程在读取前分别发布当前样本的位置，等待数据就绪时播放器显示缓冲状态。生产者根据两轨中较慢的一轨回收已消费的页，预读达到上限后等待。异常退出设 failed，正常退出取消后台下载并关闭文件。该模式不使用 SD 卡，不支持循环、跳转或手动重新旋转。普通文件播放沿用原行为。验证可在 [客户端仓库](https://github.com/inapp123/epass-bilibili) 运行 tests/progressive.c。

## 按改动找包

| 要改的功能 | 包与代码入口 | 安装结果或使用方 |
| --- | --- | --- |
| 主页、干员展示、设置、文件管理、USB 选单、应用启动 | `epass_drm_app`，见 [drm_app_neo](https://github.com/rhodesepass/drm_app_neo/tree/ee8212f421651078d7d1785ec319628ac3000bed/src) 和[配方](../buildroot-next/package/epass_drm_app/epass_drm_app.mk) | `/rom/usr/lib/epass/components/drm_app/` 下的 `app_720` 及 `res/` |
| 终端、快速上手、音视频播放器、阅读器、游戏、网络公共库 | `epass_applications`，见[平台应用登记表](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/CMakeLists.txt)和[配方](../buildroot-next/package/epass_applications/epass_applications.mk) | 构建目录为 `output/target/app/`，仅首次向导和无线副屏入口进入 `/rom/usr/lib/epass/apps/`，其余应用输出到 `output/images/apps/*.eppk`；`app_common` 静态库和头文件进入 staging，供其他包构建 |
| 视频解码、旋转后处理与播放器诊断 | `srgnvdec`，见[库源码](https://github.com/rhodesepass/libsrgnvdec/tree/20c0e38ee0d227718accaa088f3fbf4b05227e21/src)和[配方](../buildroot-next/package/srgnvdec/srgnvdec.mk) | 主程序及媒体应用静态链接。D1s 配方选择 stable V4L2 stateless UAPI，启用 MP4、H.265 和 G2D 旋转；设备另装 `srgnvdec_play` |
| USB 模式切换、设备管理接口、主机文件传输 | `usb_aio_handler`，见[设备端](https://github.com/rhodesepass/usb_aio_handler/tree/8b9a57a941617fa1d27fbb1d282b0b2003da6288/src)、[主机端](https://github.com/rhodesepass/usb_aio_handler/tree/8b9a57a941617fa1d27fbb1d282b0b2003da6288/pyhost)和[协议](https://github.com/rhodesepass/usb_aio_handler/blob/8b9a57a941617fa1d27fbb1d282b0b2003da6288/PROTOCOL.md) | 设备上 `/usr/sbin/usb_aio_handler` 管理 gadget，`usbaioctl` 本地控制；主机上 `usbaiohost` 通过 USB 通信。见 [USB 服务恢复与测试](testing.md#usb-服务恢复与测试) |
| USB / Wi-Fi 副屏及主机发送端 | `epass-remote-disp`，见[接收端](../packages/epass-remote-disp/receiver.c)和[构建与操作说明](../packages/epass-remote-disp/README.md) | USB 选单启动 `/usr/bin/epass-remote-disp --usb`；[无线副屏入口](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/wifi_display/start.sh)启动同一程序的 `--wifi` 模式。Linux、Windows 客户端打包到 `/usr/share/epass-remote-disp/drivers.iso` |
| 干员目录、资源包与缩略图 | [epass-operators](../buildroot-next/package/epass-operators/src) | `epass-operators init` 建立目录，`watch` 跟踪变化；资源来自 `/assets` 与 `/sd/assets`，运行时缓存位于 `/run/epass-operators` |
| 板端 BMC 命令、校时、无线文件服务、截图及硬件诊断 | [epass-tools 配方](../buildroot-next/package/epass-tools/epass-tools.mk)和[工具源码](../buildroot-next/board/rhodesisland/epass-next/src) | `epnbmc` 操作 BMC，`epnfiles` 处理文件与设备请求，`input-gesture` 回放触摸条与机身键输入，`epass-screenshot` 将当前 DRM 画面保存为 JPEG。`cedrus-probe`、`rot-probe`、`vectest` 用于硬件诊断 |
| 字体缺字、图标子集、共享字体路径 | [epass-fonts 配方](../buildroot-next/package/epass-fonts/epass-fonts.mk) | 构建机按配置裁剪字体，设备从 `/usr/share/fonts/epass` 使用；staging 中提供 `epass-fonts.pc` |
| 给运行中的主程序发送 IPC 请求 | [epassctl 配方](../buildroot-next/package/epassctl/epassctl.mk)、[主程序 IPC 处理](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/apps/ipc_handler.c) | 设备端命令 `/usr/bin/epassctl` |
| 从开发机识别设备、同步程序、刷写、OTA | [host-epntool](../buildroot-next/package/epntool/epntool.py)及[打包配方](../buildroot-next/package/epntool/epntool.mk) | 安装到 `output/host`；`epntool usb` 转交给主机端 `usbaiohost` |

### 擦身名册和无线副屏

名册有两处写入入口。主程序在 [streetpass.c](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/system/streetpass.c) 同步，[epnbmc pass-sync](../buildroot-next/board/rhodesisland/epass-next/src/epnbmc.c) 可在设备端主动同步。`epass-tools` 向 staging 安装两者共用的[校验和写入逻辑](../buildroot-next/board/rhodesisland/epass-next/src/epass_pass_inbox.h)。联调时同时检查这两处，验证[写入失败后的重试与确认](testing.md#擦身通信与名册同步)。

配方锁定的[副屏接收器](https://github.com/rhodesepass/epass-remote-disp/blob/c621a959b123d18cc095bad6999aa2e1c74cb514/receiver.c)和[本地副屏](../packages/epass-remote-disp/receiver.c)均为 Wi-Fi 连接菜单分配两块 ARGB8888 缓冲区。LVGL 以 DIRECT 模式绘制，`flush_wifi_menu` 等最后一个脏区完成才同步切换 UI 图层。静态[等待画面](https://github.com/rhodesepass/epass-remote-disp/blob/c621a959b123d18cc095bad6999aa2e1c74cb514/waiting.c)仍用单缓冲。排查菜单闪烁时，分别观察滑动选项、连接提示和进入等待画面的过程。

## 干员和应用的列表操作

干员列表和应用列表共用侧边触摸条的两段长按进度。按住约 1.2 秒后弹出「移动」「删除」「取消」，默认选中「取消」。选择移动后，上下滑动调整顺序，轻触或普通长按保存。应用顺序按 UUID 保存到 `/root/.epass/epass_apporder.txt`，文件查看器只能在列表底部的同组条目内移动。

删除需要再次确认。干员素材通过 `epass-operators` 删除，独立应用包由 `epass-packages` 卸载，手动安装的应用从 `/app` 或 `/sd/app` 移除。内置兜底干员、只读内置应用、调试覆盖和正在运行的后台应用会禁用删除选项。卸载内置应用的更新包后，列表可重新显示系统自带版本。

后台应用的超长按菜单还有「设为开机自启动」或「取消自启动」。设置按 UUID 保存到 `/root/.epass/epass_autostart.txt`，从下次整机开机生效。主程序扫描完应用后尝试启动一次，回到主界面时重新拉起主程序也不会再次自动启动。找不到对应的后台应用时会弹出错误并移除该 UUID。应用存在但启动失败时会提示并保留设置。应用目录读取失败时保留自启动名单。

## 主菜单中的设置

[设置页](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/ui_screens/screens/screen_settings.c)首屏保留返回主菜单和屏幕亮度，下面五个分类使用 Font Awesome 图标。选中分类时底部列出本机可用的项目，轻触进入并选中第一项功能。长按先取消当前编辑，再次长按返回上一级并保留原分类的焦点。也可以选中「返回设置」轻触返回。

| 分类 | R0.5 上的项目 |
| --- | --- |
| 显示与外观 | 主题、启动选项 |
| 干员播放 | 跳过入场动画、不显示信息层、切换模式、自动切换间隔 |
| 连接与设备 | 飞行模式、无线网络、蓝牙与设备、USB 模式、FIDO 令牌 |
| 系统设置 | 日期和时间、低电量自动关机 |
| 系统维护 | 系统与应用更新、格式化数据盘、恢复出厂、重启系统 |

主菜单的[设备信息](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/ui_screens/screens/screen_sysinfo.c)显示按当前负载估算至 0% 的续航，估算不可用时显示「—」。「内核版本」取 `uname` 的 release，与 `uname -r` 相同。若开启低电量自动关机，实际使用时间可能更短。[状态栏电池图标](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/ui/battery_level.h)在 25%、50%、75% 三处使用回差，例如降至 49% 减格、升至 52% 加格。5% 空电图标、低电量告警及关机判断仍直接读取 BMC 百分比。[电量估算与续航接口](hardware-and-firmware.md#背光与放电电量)

通行证「设置 → 系统设置 → 日期和时间」提供手动设置和自动校时。C3 保时，D1s 启动时通过 `epnbmc time-sync` 导入有效时间。打开主菜单时左上角显示 `HH:MM`，时间无效、读取失败或设时失败时显示 `--:--`，下次校时成功后恢复。电脑端 `epntool sync-time` 默认通过 BLE 遵循设备的自动校时设置，`--usb` 切换通道，`--force` 强制校时。[校时命令](../buildroot-next/package/epntool/README.md#日期和时间)

系统运行中充电时，主界面右上角并排显示闪电和分档电池图标。[关机充电画面](boot-and-images.md#关机充电)由首级绘制。

## 界面和进程如何衔接

1. [S01app](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S01app) 在 `/root` 下启动监护循环，启动 srgncity 的 `app_720`。它在 SD 挂载任务结束后初始化干员目录；首次运行时，如 `quick_start` 可执行且 `/root/.epass/.quick_start_done` 不存在，先运行快速上手。只有末页确认后才写完成标记，未确认则下次开机重试。D1s 的 `quick_start` 通过 `/run/epass-quick-start` 识别首次启动，首帧提交成功后向 BMC 握手；向导依次展示操作指引、设备信息，并在时间设置前引导扫码下载管理器与配对手机（支持跳过后在设置中配对，配对并自动校时后直接跳过手动设时），随后再介绍播放页与各功能页面。设备设置、应用扫描日志等位于 `/root/.epass/`。
2. [主程序入口](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/main.c) 创建 DRM 图层、播放器、叠加层和应用管理器。[driver](https://github.com/rhodesepass/drm_app_neo/tree/ee8212f421651078d7d1785ec319628ac3000bed/src/driver) 对接 DRM 与 evdev，[render](https://github.com/rhodesepass/drm_app_neo/tree/ee8212f421651078d7d1785ec319628ac3000bed/src/render) 负责视频缓冲、调色板与 LVGL 显示，[ui_screens](https://github.com/rhodesepass/drm_app_neo/tree/ee8212f421651078d7d1785ec319628ac3000bed/src/ui_screens) 组织设置和文件管理等页面。视频层使用 NV12，叠加层模式由编译配置选择。
3. [应用管理器](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/apps/apps.c) 读取 `/run/epass-packages/catalog.json` 中选用的目录，再解析其中的 `appconfig.json`。手动安装目录 `/app`、`/sd/app` 由板端工具统一扫描。[解析器](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/apps/apps_cfg_parse.c) 检查可执行入口和应用类型。包管理器统一检查平台、架构和 ABI，应用无需声明屏幕尺寸。`fg` 可由用户直接启动，`fg_ext` 由文件扩展名触发，`bg` 由主程序管理后台进程。在应用列表中，`fg_ext` 应用固定排在最底部并以灰色条目及分隔线与可启动应用区分，仍可选中并提示需通过文件管理器打开。两个可用的清单样例是[终端](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/terminal/appconfig.json)和[电子书阅读器](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/ebook_reader/appconfig.json)。
4. 前台程序需要接管屏幕。主程序先准备 `/tmp/appstart`，退出并将控制权交回 S01app；监护循环收到退出码 `2` 后执行该脚本。前台程序返回后，循环重新启动主界面。主程序退出码 `0` 结束循环，`1` 等待 2 秒再试，`3` 请求关机，`6` 启动 `epass-remote-disp --wifi-managed`。开发独立应用时，显示和输入可复用 [HAL](https://github.com/rhodesepass/epass-applications/tree/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/hal/include)，媒体界面可复用 [applications/common](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/applications/common/CMakeLists.txt)。
5. USB 管理服务有独立的 [S99usbaio](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S99usbaio) 监护，等主界面或快速上手出现后延迟启动。BMC 文件请求走 [S98epnfiles](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S98epnfiles) 启动的另一个进程。排查 USB 文件传输和 Wi-Fi 文件传输时应分别看对应服务。

`/rom/usr/bin/epass-packages refresh` 一次切换组件入口、快速上手和清单。`/run/epass-packages/catalog.json` 指向同一版本的 `live/catalog.json`。刷新失败时，上次发布的入口、清单和图标继续保留。换卡后请确认挂载状态并重新刷新。刷新不会撤销安装器已写入的文件，也不会替换运行中的进程。部署时请一起更新软件包管理器、启动脚本、无线文件服务和板端 USB 服务，让手机和电脑都能读取清单的实际大小。USB 主机会自动分段读取超过 8 MiB 的清单。分段期间如应用列表发生变化，请[重新获取清单](../buildroot-next/package/usb_aio_handler/README.md#usb-应用清单读取)。

### 播放器与菜单切换

D1s 速度档使用 128 行绘制缓冲、最多 256 KiB 的主菜单 C8 行缓存和 XTheadVector 加速。主页、功能页和干员前景通过整层滑动、淡入淡出完成交接。显示线程等隐藏提交生效后再重绘，切换时共用一张 C8 扫描缓冲。当前 USB 模式用勾标记，正在播放的干员用播放符号标记。

在通行证「主菜单 → 05 文件」打开 MP3、WAV 或 FLAC 时，音乐播放器列出同目录歌曲，使用 TinyALSA 输出音频，并显示歌词和专辑封面。内嵌封面随播放器进程退出而释放，同目录的外置封面保留。播放普通视频文件时连续跳转，以最后一次定位为准。图片查看器浏览大目录时共用路径前缀。扩列图超过 128 张后仍可翻页，重扫失败时保留上次列表。

在通行证「应用 → 终端」关闭外接串口后，程序尝试恢复 USB 外设角色。若提示无法确认升压已关闭或无法恢复 USB 外设角色，请先重启通行证再接回电脑。

### 干员通行证的入场与退场

新素材写 `epconfig.json` 的整数 `version: 3`。设备需同时更新 `epass-operators` 和 `app_720`，两者均接受到 v3。索引条目中的 `bytes` 是安装目录各层普通文件的总字节数，不跟随符号链接。无法完整统计时省略该字段。它与[在线素材库](eppk-repository.md)中的 ZIP 下载大小可能不同。

批量发送干员素材前，先装好目标 SD 卡。设备会在批次开始时记录挂载实例和素材目录。中途换卡、重新挂载或收到换卡通知后，原批次不能向卡上继续写入。遇到 `ESTALE` 时，先结束当前批次，核对目标卡和已写入的素材，再开新批次补发剩余项。只发到系统盘时无需插卡。

覆盖干员素材中断时，先保留正式目录和 `.epass-operators-<批次号>`。如果正式目录缺失，启动恢复会还原 `.original`。如果正式目录仍在，系统核对 UUID、上传清单、文件长度、摘要和循环视频，全部通过才移除备份。校验失败时保留两份目录，按[覆盖中断后的恢复](../buildroot-next/package/epass-operators/README.md#覆盖中断后的恢复)处理。

在素材的 `epconfig.json` 中用 `overlay.type` 选择通行证。[主程序](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/overlay/opinfo.c)等待 `overlay.options.appear_time` 指定的微秒数，再播放 **3 秒**入场。切换干员时，屏幕上可见的旧通行证用 **0.5 秒**退场，同时预载下一位干员的素材，随后播放新素材的 `transition_in`。入场中途切换时直接从当前画面退场。

| `overlay.type` | 素材和入场 | 退场 |
|---|---|---|
| `arknights` | 左右装饰展开，条码、姓名、编号和职业图标依次显现，主题色扫光收尾。完成后右上箭头滚动 | 斜线收起资料，条码下收，装饰向上撤出 |
| `bluearchive` | 按学生资料自动排版，或直接使用整张透明 `image`。光环带出姓名和社团，右侧字母错时出现，校徽与标志浮入 | 光环缩回，文字向两侧散开，徽标下落 |
| `endfield` | 使用干员文字、主题色和可选的职业图标与标志。测量刻度从两侧展开，分段显示姓名、台词和档案。原片下方已有印刷标题时可设 `options.opaque_panel` 为 `true`，用黑底遮住重叠文字 | 刻度收起，信息牌按横条交错撤出 |
| `bangdream` | 舞台灯扫过，黑胶唱片转入，演出证跟着频谱弹出 | 唱片横移，演出证下落 |
| `starrail` | 星轨点亮站点，车票和副券合拢打孔 | 沿打孔线撕开票根 |
| `manosaba` | 书签垂落，卷宗展开、划线、落印 | 卷页收起，书签上提 |
| `genshin` | 星座连线，晶石和风叶向两侧展开 | 星图隐去，饰带向中心合拢 |
| `zzz` | 街头斜贴滑入，录像带短暂错位后转轴启动 | 画面压缩成线，回卷消失 |
| `wuwa` | 双向波形带出姓名与仪表，底部共鸣波扩展 | 波形与表盘收束 |
| `danganronpa_v3` | 圆盘转入，姓名逐字旋转落位，英文名、才能条、编号和台词各自进场 | 姓名逐字散开，色带抽离，圆盘收拢 |

十套通行证的 3 秒入场、展示和 500 毫秒退场共用一个 30 帧/秒的定时器。每帧按单调时钟取样，绘制超时时只保留最近一次唤醒。该帧率是前景动画的目标，背景视频按自身帧率播放。

入场完成后进入展示态。姓名、台词、素材包徽标保持稳定，装饰按各自周期循环。明日方舟沿用原来的箭头滚动，其他九套只刷新局部区域，不需要给素材增加配置。

| 模板 | 展示态动画 |
|---|---|
| 碧蓝档案、终末地 | 姓名上方的光环与星芒、沿两侧刻度巡回的指示条和底部流光 |
| BanG Dream!、星穹铁道、魔法少女的魔女审判 | 唱片反光与跳动的频谱、航线和票根上的光点、蜡封与书签上的微光 |
| 原神、绝区零、鸣潮 | 星座连线和晶石反光、录像带转轴与播放灯、动态共鸣波与仪表 |
| 弹丸论破 V3 | 姓名条背后的圆盘持续转动，台词区上沿掠过双色光条 |

### 通行证图标尺寸

以下为 720×1280 屏幕的实际像素，宽×高。建议使用透明 PNG，去除无用留白。图库每种图案保留一份原图。Web 和 Android 按字段的目标尺寸等比缩放、居中补透明边。明日方舟右下 Logo 按右下角对齐，只缩小超出上限的图片，不补边。[配置](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/config.h) 的 `UI_SCALE` 为 2，[资料模板](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/overlay/pass_cards.c) 将图片等比居中放进下表的框。明日方舟单独按图片原生尺寸绘制。

| 模板 | 图标或职业 | Logo |
|---|---|---|
| 明日方舟 | 100×100 | 建议 150×70，编辑器上限 224×112 |
| 蔚蓝档案 | 校徽 160×132，社团 224×116 | 264×120 |
| 终末地 | 98×98 | 160×68 |
| BanG Dream! | 64×52 | 172×88 |
| 崩坏：星穹铁道 | 64×64 | 112×52 |
| 魔法少女的魔女审判 | 40×38 | 64×84 |
| 原神 | 52×52 | 184×68 |
| 绝区零 | 70×70 | 218×76 |
| 鸣潮 | 64×64 | 168×86 |
| 弹丸论破 V3 | 76×76 | 164×96 |

[明日方舟](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/overlay/opinfo.c) 的职业图标从 (140, 1050) 开始绘制，横条从 y=1154 开始。右下 Logo 距右、下边缘各 20 像素，绘制范围受三角渐变限制。224×112 的左上角仍在三角形内，240×120 会裁掉左上角。其他主题详见[舞台与书签](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/overlay/pass_stage.c)、[星轨与星盘](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/overlay/pass_celestial.c)、[录像带与共鸣](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/overlay/pass_signal.c)、[编号盘](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/overlay/pass_verdict.c)。

从 `bangdream` 到 `danganronpa_v3` 的七套模板在 `overlay.options` 中共用 `name`、`alias`、`group`、`role`、`code`、`tag`、`quote`、`detail`、`rating` 和 `color`。只填正数 `appear_time` 即可使用顶层素材名。可选的 `options.icon` 和 `options.logo` 分别读取包内小图标和标志，顶层 `icon` 仍为干员列表缩略图。字段用途见[七套主题通行证](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/docs/overlay_elements.md#七套主题通行证)。只有显式选择对应 `type` 才会启用它们。

[素材解析器](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/prts/operators.c)也识别现有包的明确标记。`image` 包的顶层 `description` 为 `Blue Archive.`、`Blue Archive` 或以 `Blue Archive - ` 开头时使用 `bluearchive`。`arknights` 包的 `options.top_left_rhodes` 为 `ENDFIELD TALOS-II` 或 `ENDFILED TALOS-II` 时使用 `endfield`，允许末尾空格和制表符。素材包保持原样。新包建议直接声明类型，详见[通行证配置示例](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/docs/overlay_elements.md#通行证配置示例)。

结构化 `bluearchive` 不填 `image`。校徽、社团徽标和作品标志只取自素材包的 `school_logo`、`club_logo`、`logo` 相对路径，固件不携带学生徽标库。学校和社团可只填文字，右下标志缺省时留空。文字使用共享的思源黑体 SC Regular，缺字用中点替代。首次部署该版本时同时更新 `epass_drm_app` 和 `epass-fonts` 的 `/usr/share/fonts/epass/SourceHanSansSC-Regular.otf`。仅同步主程序不会更新共享字体。

打开菜单会暂停入场和展示动画，返回后从原进度继续。菜单已经接管前景时切换干员，旧通行证保持隐藏。PC 构建启用 Spine 时，可用 `cmake --build drm_app_neo/build_pc --target check_foreground` 检查两档分辨率的配置解析、入场、展示循环、退场和前景交接。

## 一次用户态改动怎么部署

以下命令在已有完整构建产物的工作区运行。先通过物理 USB 端口和设备信息确认连接的是目标 D1s 板；进入设备的 USB 管理接口。

```sh
cd buildroot-next
. output/host/environment-setup
epntool usb devinfo
epntool usb sid
epntool sync-apps --dry-run --only quick_start
epntool sync-apps --only quick_start
```

- 多台通行证接入时用 `epntool sync-apps --serial "$APP_SERIAL" --only quick_start` 指定目标。省略 `--serial` 时应只连接一台有序列号的管理 APP 设备。建目录、上传、刷新应用列表均沿用第一次选定的序列号。设备断开时请核对连接后重试。`--dry-run` 无需连接设备。
- `--only quick_start` 会重建 `epass_applications`，只上传选中的应用目录；`--only epass_drm_app` 会更新 `app_720` 和资源。无筛选时，按 `SYNC_APPS` 清单依次同步。清单在重建前会检查 `output/target` 是否已有目标文件，所以首次新增应用应先用 Buildroot 构建对应包，再运行同步命令。[选择和上传逻辑](../buildroot-next/package/epntool/epntool.py)
- 副屏用 `epntool sync-apps --only epass-remote-disp --dry-run` 核对同步清单，确认后去掉 `--dry-run`。接收器和 `drivers.iso` 同步到 `/usr/local/epass-debug/components/display/`。若只改了应用列表里的启动脚本，选择 `--only wifi_display`。
- 改静态库后，把实际链接它的包也加入本次重建。例如修改 `srgnvdec` 后验证主程序和视频播放器，用 `epntool sync-apps --only srgnvdec epass_drm_app video_player`。只上传 `srgnvdec_play` 更新的是诊断工具。
- 修改字表或图标表后，常规增量构建会重新裁剪字库并更新依赖程序。更换字体母本时，同时更新共享字库的 `roles.conf` 与 Buildroot 配方版本，配套部署字库、主界面、应用和输入法。
- `epntool sid` 和 `epntool usb sid` 读取 D1s SID、C3 BLE MAC、触控 Chip ID 和 UID。连接多台设备时用 `epntool sid --serial SERIAL` 选择设备。主程序的设备信息页也显示触控 Chip ID 和 UID，选中 UID 行可滚动查看完整编号。
- 调试内置应用时使用 `epntool sync-apps --only quick_start`，其本版覆盖位于 `/usr/local/epass-debug/app/quick_start/`，用 `epntool package clear-debug` 撤销。手动安装非内置应用时用 `epntool usb cp -r "$APP_DIR" /app/`，然后执行 `epntool usb exec epassctl app reload_list`。
- 上传后重新进入对应应用，让新程序生效。更新主程序时可在目标板执行 `/etc/init.d/S01app restart`。需要确认版本时，比较本机产物与板端文件的哈希，并核对运行进程的 `/proc/<pid>/exe`。
