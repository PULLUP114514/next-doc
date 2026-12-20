# 在板上模拟触摸条和机身键

要验证菜单选中项、文件打开或应用退出，可以在 D1s 的 Linux evdev 节点写入手势，再观察实际界面或进程。[input-gesture.c](../buildroot-next/board/rhodesisland/epass-next/src/input-gesture.c) 提供单步滑动、轻触、普通长按和机身键短按。这条路径经过应用正在使用的输入后端，覆盖手势识别、导航和页面逻辑。CH32 电极、I²C 采样与 GPIO 电气响应需要实际操作验证。

## 找到输入节点

`epass-tools` 将工具安装到板上的 `/usr/bin/input-gesture`。在通行证选择「设置 → 连接与设备 → USB 模式 → 管理 APP」，再在开发机从工作区根目录执行以下命令。先按 USB 物理端口及 `devinfo` 核实目标板，以下示例假设管理接口上只有一个目标；多台时在 `epntool usb` 后、子命令前加 `--serial <序列号>`。

```sh
cd buildroot-next
. output/host/environment-setup
epntool usb devinfo
epntool usb exec 'for e in /dev/input/event*; do echo "$e: $(input-gesture "$e" probe)"; done'
```

已有开发板若缺少此命令，在 `buildroot-next/` 运行 `make -j8 epass-tools-rebuild` 后，用 `epntool usb put --perm 0755 output/target/usr/bin/input-gesture /usr/bin/input-gesture` 单独更新。

记下名字为 `CH32 touch slider` 的节点。机身键从板上 `cat /proc/bus/input/devices` 的 GPIO 按键设备一节查 `Handlers` 中的 event 编号。R0.5 DTS 将该键注册为 `KEY_0`。节点编号会随驱动注册顺序变化。[R0.5 按键定义](../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/devicetree-srgncity.dts)

## 一次只做一个动作

要取得真实手势的对照样本，可先在板端控制台执行 `evtest /dev/input/eventN`，轻触一次、滑动一次，记录 ABS_X、BTN_TOUCH 和每个 SYN_REPORT 的顺序，用 Ctrl-C 结束。用查询得到的节点替换 eventN；省略 `--grab` 可让前台应用同时收到事件。应用的响应可以用[设备截图](screen-capture.md)留存。

以下示例假设查询得到触摸条在 event0、机身键在 event1，请换成本次查到的路径。先确认主界面当前页面，再滑动一项，观察高亮，最后决定是否轻触进入。

```sh
epntool usb exec epassctl ui get_screen
epntool usb exec input-gesture /dev/input/event0 next
epntool usb exec input-gesture /dev/input/event0 tap
```

- `next`、`prev` 从中点向正、负方向移动量程的五分之一。主界面将坐标归一到 0–1023，每移动 160 触发一格；开启反向设置会对调导航方向。
- `tap` 发送有效接触并在约 80 ms 后释放，在普通菜单相当于确认。`hold` 保持约 800 ms，适用于 600 ms 的普通长按；主界面某些页面另有 1200 ms 动作。工具在执行长按前等待一次真实驱动的空闲释放帧，以免下一次 1 秒空闲轮询截断手势；请松开触摸条，等待超时会返回错误。
- `epntool usb exec input-gesture /dev/input/event1 side` 发送机身键短按。主界面在 350 ms 双击窗口结束后处理单击。独立应用会自行解释机身键，例如副屏用它打开控制菜单，退出还要选中并确认相应菜单项。
- CH32 触摸条的一帧包含位置 `EV_ABS/ABS_X`、状态 `EV_ABS/ABS_MISC`、接触 `EV_KEY/BTN_TOUCH`，最后用 `EV_SYN/SYN_REPORT` 提交。有效单点状态为 1，释放时状态和接触清零。主程序把具备独立导航键的按键设备上的 `KEY_1/2/3/4` 分别映射为左、右、确认、返回；对 CH32 设备走触摸分支，应注入完整触摸帧。[主界面输入后端](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/driver/key_enc_evdev.c) · [手势阈值](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/driver/input_gestures.h) · [独立应用输入 HAL](https://github.com/rhodesepass/epass-applications/blob/522369ce2dc1a692a7bbb6ee767cbb5c3aaac053/hal/src/hal_input.c)

## 判断菜单切换是否成功

测试 USB 选单时先运行 `epntool usb exec usbaioctl status`。管理接口处在选择状态时可见 `state=ASKING func=epass`；再用 `epassctl ui get_screen` 或屏幕确认菜单已出现。选项随功能和连接状态生成，按当前高亮和列表逐项导航。[USB 选单](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/src/ui_screens/screens/screen_usbselect.c)

进入 USB 副屏会切换 gadget，原来的 USB 管理命令随即失去连接。要观察切换过程，可以提前打开 BMC 转发的 D1s UART 控制台，在那边核对 `cat /tmp/appstart`、`pidof epass-remote-disp`，直接运行 `input-gesture`。主机结束共享后副屏会回到等待页；从机身菜单退出副屏、回到管理功能并重新确认设备身份后，再执行 `epntool usb devinfo`。普通前台应用也应先查对应 PID 或屏幕；`epassctl ui get_screen` 需要主程序正在运行。[连接方式](connections.md) · [副屏操作](../packages/epass-remote-disp/README.md)
