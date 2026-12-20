# 测试、日志与现场取证

## SPI NAND 与 FEL 擦除

在已有完整镜像和 host-epntool 的工作区根目录运行。以下测试使用模拟寄存器、模拟 NAND 和本地镜像，不会擦写设备。

```sh
out=$(mktemp -d)
make -C srgnboot test
cc -O2 -Wall -Wextra -Werror -Isrgnboot -Isrgnboot/boot-common \
    buildroot-next/package/srgnboot/test-erase-nand.c -o "$out/test-erase-nand"
"$out/test-erase-nand"
buildroot-next/output/host/lib/epntool/venv/bin/python -m unittest discover \
    -s buildroot-next/package/epntool -p test_erase.py
```

首级测试覆盖 READ ID、ECC、坏块缓存、频率回退、设备树和维护擦除范围。FEL 测试覆盖只探测不解锁、三种容量的最后一批、越界拒绝、保留坏块和空白校验失败。主机测试检查每批回执和异常中止。接板验收还需对照芯片型号、Linux 的 MTD 分区大小和实际读写。仅在明确允许清空设备时执行[擦回空片待刷](flashing.md#擦回空片待刷)。

### 用户卷扩容

在工作区根目录用 [QEMU 测试](../buildroot-next/package/epass-tools/test-grow-vm.sh)验证[已有用户卷自动扩容](boot-and-images.md#已有用户卷自动扩容)。主机需有 x86_64 静态 BusyBox、可静态链接的 C 编译器、rsync、mtd-utils、cpio 和 QEMU。使用内建 nandsim、UBI、UBIFS、LZO、UBIFS 扩展属性、devtmpfs、procfs、sysfs、串口控制台并支持 gzip initramfs 的 x86_64 测试内核。先重建 epass-tools 生成空 UBIFS 模板。下面的 `KERNEL_IMAGE` 指向测试内核。

```sh
make -C buildroot-next epass-tools-rebuild
KERNEL_IMAGE="$KERNEL_IMAGE" bash buildroot-next/package/epass-tools/test-grow-vm.sh
python3 tests/test_epass_layout.py
```

虚拟机用 Linux NAND 模拟器和真实 UBI、UBIFS，替代板上的分区名和 BMC 控制节点。按 128 → 256、256 → 512、128 → 512 MiB 三种组合检查文件系统可用空间增长和重复启动。注入控制请求失败、临时卷文件损坏、切换前失败和切换后扩容失败，重新挂接 UBI 后检查文件内容、属主、权限、硬链接、符号链接、FIFO、白化设备及扩展属性。每组都应出现 `DATA_GROW_PASSED`。实机还需检查迁移时长、BMC 超时、断电重启和实际挂载容量。

## 联网应用

在工作区根目录使用主机编译器。以下测试用本地回环连接核对令牌、短写、二进制传输、EOF 和失效句柄。在线部分需要主机版 mbedTLS 3.6 和 Jansson，使用打包时的证书。主机桥接用 pthread 和本地函数调用替换 FreeRTOS、SPI 与 sysfs，保留实际 BMC TCP 处理和 SDK 命令编码。上板另测 Wi-Fi 重连、传输速率、SD 卡及播放。

```bash
bridge="epass_bmc/main/bmc_tcp.c tests/epnetwork_tcp_bridge.c"
cc -pthread $bridge tests/epnetwork_tcp_test.c -o "$BUILD/loopback"
"$BUILD/loopback"
cc -pthread -DTEST_BMC -Iepass_applications/applications/common/epnetwork \
  -Iepass-bilibili/src $bridge epass-bilibili/tests/probe.c \
  epass-bilibili/src/bili.c epass-bilibili/src/https.c \
  -lmbedtls -lmbedx509 -lmbedcrypto -ljansson -o "$BUILD/probe"
"$BUILD/probe" epass-bilibili/build/bilibili/roots.pem
```

## 没有接板时，先回放一次主菜单

在 Linux 主机用 SDL 运行主 UI。需要宿主机编译器、SDL2、FFmpeg、FreeType、Fontconfig、libpng 和 libdrm 开发文件。下面从 eprv 根目录开始，在普通 shell 中构建 PC 程序；交叉编译工具链环境留给板端构建。已有 `drm_app_neo/build_pc/app_pc_720` 时可从第二段开始。[PC 构建配置](../drm_app_neo/CMakeLists.txt)

```bash
cmake -S drm_app_neo -B drm_app_neo/build_pc -DTARGET_PC=ON
cmake --build drm_app_neo/build_pc --target app_pc_720 -j
```

```bash
cd drm_app_neo/build_pc
out=$(mktemp -d)
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  EPASS_AUTOKEY='1500:end:100' EPASS_SHOT_MS=4500 EPASS_SHOT="$out/menu.bmp" \
  ./app_pc_720 >"$out/run.log" 2>&1
file "$out/menu.bmp"
```

从播放态开始，1500 毫秒时按住模拟机身键 100 毫秒再松开，4500 毫秒时写出 720×1280 的 BMP 并退出。打开图片应看到主菜单；若只见背景，先对照日志里的 `[sdl] autokey`、UI 初始化和 `EPASS_SHOT saved`。工作目录会影响 `./pcdata` 素材及设置。 [本例输出（PNG）](references/sdl-menu-720.png)

`EPASS_AUTOKEY` 接受按时间排列的 `毫秒:键名[:持续毫秒]` 序列，逗号分隔；键名为 `end`、`left`、`right`、`enter`、`esc`。例如 `1500:end:100,2600:right,3500:enter` 可打开菜单、移动焦点并选择。需要检验按键逻辑时，把预期页面、焦点或退出码也写进断言。项目已有对比两次截图、检查模态窗口和长短按的 [SDL 输入回归脚本](../drm_app_neo/scripts/test_sdl_input.py)；它要求同时构建 Debug 版 360 和 720 两个目标，并安装 Python Pillow。

## 按改动选择测试

- **擦身总开关**可用 `ctest --test-dir drm_app_neo/build_pc -R streetpass --output-on-failure` 回放两个主题下的取消、长按返回、首次开启和再次开启，覆盖先建名片与先开总开关两种顺序。运行 SDL 程序时设置 `EPASS_STREETPASS_NEW=1` 可模拟未创建名片、尚未确认的设备。控制器端执行 `python3 epass_bmc/tests/test_bmc_pass.py`。
- **改主程序逻辑**：在 eprv 根目录执行 `cmake --build drm_app_neo/build_pc -j`，再执行 `ctest --test-dir drm_app_neo/build_pc --output-on-failure`。用 `ctest --test-dir drm_app_neo/build_pc -N` 可以查看这个构建树登记了哪些用例。列表布局和菜单渲染还可用项目单列的 `check_catalog` 目标。[主程序测试入口](../drm_app_neo/tests/)
- **改独立应用**时先在主机用 `-DBUILD_TESTING=ON` 配置 epass_applications，构建后运行 `ctest --test-dir "$BUILD" --output-on-failure`。`app_runtime` 测试信号、资源路径和设置存储，`app_ui` 用模拟 HAL 测试 LVGL、输入、双缓冲提交和异常清理。再用[独立 SDK 示例](applications.md#用-sdk-编写原生应用)检查编译和制包。首次设置、读卡、硬解、真实按键和显示时序按[用户态部署](applications.md)上板复测。
- **改刷机工具或镜像**：先跑对应的[主机工具测试](../buildroot-next/package/epntool/)，再对相同参数执行 `--dry-run` 并确认分区。写后按[刷写与回读](flashing.md)比对摘要，重启后再查实际功能。
- **改触摸或显示**：先用[板端输入回放](input-testing.md)复现手势，再取[板端截图](screen-capture.md)核对界面。电极灵敏度、面板亮度、闪烁、撕裂和物理拔插需要在实物上观察；截帧只能说明采样时可读的缓冲内容。
- **新板整机检查**：在已配置的 Buildroot 树执行 `make epass-factory-qc` 生成工位包。工位通过 FEL 加载 RAM 自检，按 SID 保存报告。根据报告分别记录自动检测、操作员目视和跳过项。[工位操作与报告说明](../buildroot-next/factory-qc/README.md)

### 侧滑输入法

引擎回放只需要 C 编译器。用 [测试用例](../buildroot-next/package/epass-ime/src/test.c) 检查编码、字节限制、滑选、长按、控制键和 HID 事件。

```bash
ime=buildroot-next/package/epass-ime/src
cc -std=c11 -Wall -Wextra -Werror "$ime/engine.c" "$ime/dictionary.c" "$ime/test.c" -o /tmp/epass-ime-test
/tmp/epass-ime-test
dict="$PWD/buildroot-next/output/target/usr/share/epass-ime/words.bin"
cc -std=c11 -O2 -DIME_DICTIONARY="\"$dict\"" "$ime/engine.c" "$ime/dictionary.c" "$ime/test_dictionary.c" -o /tmp/epass-ime-dict
/tmp/epass-ime-dict
```

先在 Buildroot 构建 `epass-ime-data`。词库测试追加参数 `all` 时从标准输入逐行读取「九键编码 词条」并检查候选。设备内存测试用 SDK 编译 `test_memory.c`，在进程内用 LVGL 分块缓冲重放输入，无需接管屏幕。参数 `engine` 只跑输入引擎，遍历四位编码。`once` 回放一轮界面，不带参数回放三轮。对比同一程序有无词库时的匿名内存、词库映射 RSS、私有脏页及关闭后的释放情况。整机 MemAvailable 受其他进程影响，不能直接当作词库开销。

```bash
. buildroot-next/output/host/environment-setup
$CC -O2 -UNDEBUG "$ime/test_memory.c" $(pkg-config --cflags --libs epass-ime) -o /tmp/ime-mem-check
epntool usb put --perm 0755 /tmp/ime-mem-check /tmp/ime-mem-check
epntool usb exec --shell-timeout 60000 /tmp/ime-mem-check engine
epntool usb exec --shell-timeout 280000 /tmp/ime-mem-check
```

主机有 LVGL 9.5 的 pkg-config 文件和 FreeType 支持时，执行 `cmake -S "$ime" -B "$BUILD" -DIME_FONT="$FONT"`，其中 `FONT` 是正文字体的绝对路径。执行 `cmake --build "$BUILD"` 和 `ctest --test-dir "$BUILD" --output-on-failure`，检查 RGB565 编辑页、ARGB8888 副屏、回调和输入释放。主程序和应用各自的测试构建另跑 `ctest --test-dir "$BUILD" -R 'input_evdev|input_gestures' --output-on-failure`。`test_ime_overlay` 可选第一参数为仓库外的候选帧文件路径，第二参数用 `light` 或 `dark` 选择主题，第三参数为首屏原始帧文件路径。

实机分别检查触摸条两端、跨区短滑、按住后滑选超过 1.2 秒、静止长按、边缘滚动以及中途切屏。确认取消编辑保留旧值，终端中文选词前无输出，密码不在窗口明文回显，投屏中止后不会向下一会话发送旧按键。

### Android 投屏键鼠

同时更新 BMC 和 Android 管理器后，重新扫描管理地址。断开其他实体键盘，保持手机原有输入法设置。每次切换都在同一文本框中核对软键盘，并在系统的「物理键盘」页核对当前连接。蓝牙列表中的已配对记录可以保留。

1. 连接管理器、浏览文件、启动未勾选键鼠的投屏，分别确认没有 ePass 实体键盘。
2. 勾选键鼠，停在屏幕共享授权页，再取消授权。确认未出现系统键鼠配对提示。
3. 再次勾选并同意共享，首帧发出后确认键鼠配对。验证触摸条滚动和字符输入，结束投屏后检查实体键盘消失、软键盘恢复，并再次读取设备电量。
4. 保留系统配对记录，再次投屏。分别测试关闭接收器和强行停止管理器，确认键鼠连接会自动断开，重新扫描时只出现管理设备。

## 关机充电

从工作区根目录运行 `python3 -m unittest discover -s epass_bmc/tests`，在已有完整镜像的构建树运行 `make -C srgnboot test`。BMC 的 `TestChargeDone` 在关机确认后模拟 BootROM 复位，检查 epoch 已变、READY 被拒绝且原定的 300 ms 到期时断电。

实机分别检查[充电显示与普通启动](boot-and-images.md#关机充电)。关机插线，核对首次亮屏、短按延时、灭屏和接电再短按。观察 D1s 供电轨确认断电，用电流表单独确认充电状态。再测拔线、重新插线、带线关机和充满中断，确认没有反复唤醒。最后长按转开机，确认面板重新点亮、Linux 和主界面正常启动、APP READY 到达。纯电池开机与长按救援分别回归。

## USB 服务恢复与测试

在设备本地运行 `usbaioctl status`。进程退出由 [S99usbaio](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S99usbaio) 监管。进程仍在运行时，按 [manager](../usb_aio_handler/src/manager.c) 返回的状态区分：

- `state=RETRYING func=-` 表示 gadget 初始化失败或 greeter 未能启动。服务按 2、4、8、16、30 秒的间隔重试，之后每 30 秒一次。收到 `menu` 时立即尝试一次，成功后才受理选单请求。
- `state=NONE func=-` 表示已执行 `usbaioctl none`。定时重试和 `menu` 都不会重新绑定控制器。[终端串口会话](../epass_applications/applications/terminal/serial-session.sh)在切回外设角色后恢复原功能。如果进入会话前处于重试状态，则执行 `resume`。
- `state=DISPLAY func=-` 表示 USB 副屏占用控制器或正在清理残留。服务等待副屏专用锁释放，清理成功后恢复投屏前的功能。服务中途重启则在锁释放后回到 greeter。可在设备本地检查 `/sys/kernel/config/usb_gadget/epass-display/UDC` 和 `/dev/ffs-display`。锁文件会保留，不能用文件存在与否判断占用。

在工作区根目录运行以下主机测试，模拟绑定失败、功能回退失败、重试和主动释放，并用 SIGKILL 终止持有副屏锁的测试子进程。测试替代了 USB 硬件和界面 IPC，实际枚举仍需上板验证。

```sh
cd usb_aio_handler
out=$(mktemp -d)
cc -D_GNU_SOURCE -Wall -Wextra -Werror -Isrc tests/test_manager.c src/aio_log.c src/ctl_sock.c -o "$out/test_manager" && "$out/test_manager"
```

## 系统已启动，用 USB 留存状态

在已核对机型和物理端口、设备处于 APP 管理模式时，从 `buildroot-next/` 载入主机环境。以下重定向都在主机执行，测试结束后日志留在 `$out`。

```bash
. output/host/environment-setup
out=$(mktemp -d)
epntool usb devinfo >"$out/devinfo.txt"
epntool usb exec cat /proc/cmdline >"$out/cmdline.txt"
epntool usb exec cat /proc/mounts >"$out/mounts.txt"
epntool usb exec ps >"$out/processes.txt"
epntool usb exec dmesg >"$out/dmesg.txt"
```

- **判断是否跑到新程序**：以上传主程序为例，在主机运行 `sha256sum output/target/root/app_720`，与 `epntool usb exec sha256sum /root/app_720` 比较；再用 `epntool usb exec 'readlink /proc/$(pidof app_720)/exe'` 核对当前进程。进程路径带 `(deleted)` 表示进程仍持有被替换的旧文件。处于独立前台应用时查对应进程名。
- **启动后回到菜单或反复重启**：在保存的 dmesg 中找 `epass_app:` 及 `epass_app_timing:`。结合 `ps` 区分首次设置、独立应用返回和主程序异常退出。监督循环把自己的消息写入内核日志，正常启动的主程序 stdout/stderr 则被重定向。[S01app](../buildroot-next/board/rhodesisland/epass-next/overlay/etc/init.d/S01app)
- **排查内存或存储**：用 `epntool usb exec cat /proc/meminfo`、`epntool usb exec df -k` 对照操作前后数据。遇到掉线或重启，尽早拉回采样；需要跨重启保留时写到已确认可写且空间充足的持久目录，恢复连接后取回。

## 启动太早或 USB 会重新枚举时

选用独立通道。开发机运行 `epntool monitor --mac <设备BLE地址> --log-dir ./logs`，一个 BLE 连接同时采集 D1s UART 和 BMC 日志。上窗格可输入 APP 串口命令，下窗格显示 BMC 日志；`Ctrl-a d` 结束采集。对照故障前后最后一条 APP 消息、BMC 复位/电源事件及重新枚举时间。设备操作存在互斥，刷写若报告占用，应结束相应 monitor 会话。手机端也有「诊断采集」入口，该操作会在订阅日志后复位 APP，适合专门采集启动过程。[monitor 行为](../buildroot-next/package/epntool/README.md) · [手机诊断采集](../mobile_app/README.md)
