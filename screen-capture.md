# 从 R0.5 真机抓取当前画面

要看设备此刻显示的菜单、干员或弹窗，直接在板端运行 `epass-screenshot` 生成 JPEG。需要分析某层的裁切、顺序、透明度或调色板时，再抓取原始 DRM 图层。两种方法都适合在画面停稳后抓一帧。检查背光亮度、面板闪烁、扫描撕裂或上电初期的画面，仍需观察或拍摄面板。

## 在板端直接保存 JPEG

`epass-screenshot` 由 Buildroot 的 `epass-tools` 包安装到 `/usr/bin/`。开发板仍运行旧 rootfs 时，可以单独部署这个程序。先在 `buildroot-next/` 执行 `make -j8 epass-tools-rebuild`，载入 `output/host/environment-setup` 并确认 APP USB 设备身份，然后运行：

```sh
epntool usb put --perm 0755 output/target/usr/bin/epass-screenshot /usr/bin/epass-screenshot
```

这个增量部署示例适用于已包含 libdrm 和 libjpeg 运行库的 R0.5 系统。正式镜像随 rootfs 构建时自动包含命令和所需库。[包定义](../buildroot-next/package/epass-tools/epass-tools.mk)

在设备 shell 里执行，输出路径可按需指定：

```sh
/usr/bin/epass-screenshot /tmp/menu-check.jpg
```

从开发机操作时，先用 `lsusb -t` 和 `epntool usb devinfo` 核对物理端口和 R0.5 型号。若同时接着多台 APP 管理设备，请在每条 `epntool usb` 命令后、子命令前加 `--serial 序列号` 选中目标。以下命令通过 APP 管理接口触发同一次板端抓图，再把 JPEG 取回主机当前目录：

```sh
cd buildroot-next
. output/host/environment-setup
epntool usb exec /usr/bin/epass-screenshot /tmp/menu-check.jpg
epntool usb get /tmp/menu-check.jpg ./menu-check.jpg
```

命令读取活动 DSI 面板的分辨率，按图层顺序逐行合成，以质量 92 编码 JPEG。板端程序写完临时文件、结束 DMA 读取后才替换目标。命令失败时原文件可能仍在，请先核对退出状态，再取回本次截图。验证合成效果时，可在静止画面下对照原始图层的解码结果，检查调色板、透明度和图层顺序。[板端程序源码](../buildroot-next/board/rhodesisland/epass-next/src/epass-screenshot.c)

## 调试用：保存原始图层和属性

1. 在通行证选择「设置 → 连接与设备 → USB 模式 → 管理 APP」，打开要检查的界面。在主机运行 `lsusb -t` 与 `lsusb`，确认目标的物理端口及 APP 管理接口 `1d6b:0203`。USB 屏幕扩展等会占用此接口的模式需另选抓取通道。
2. 脚本从工作区根目录下的 `drm_app_neo/tools/spine/` 读取抓取和解码源码。先按[仓库与目录](workspace.md#仓库与目录)检出主 UI。主机需装 NumPy 和 Pillow，`buildroot-next/output/` 需包含交叉工具链、libdrm 和 USB 主机工具。回到工作区根目录，把 `1-2.3` 换成本次接线的端口。输出目录须为新目录，其父目录须已存在。

   ```sh
   python3 next-doc/tools/capture-screen.py 1-2.3 ./menu-capture
   ```

3. 打开 `menu-capture/screen.png`。想查单层时打开同目录的 `screen.json`，用 `plane` 对应到 `screen-<plane>.raw`。宽高是缓冲尺寸，`pitch` 是每行字节数。屏幕上的位置和大小看 `CRTC_X/Y/W/H`，被选中的源区域看 16.16 定点数 `SRC_X/Y/W/H`。

脚本先把抓取工具交叉编译为 RISC-V 可执行文件，检查 USB 目标型号，再上传到设备新建的 `/tmp/epass-screen.*`。它按 DSI 连接器找 DRM card，读取活动图层、属性与调色板，取回文件后清理本次临时目录。应用继续运行。传输中拔线可能留下该临时目录。[主机脚本](tools/capture-screen.py) · [板端抓取源码](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/tools/spine/drm_snapshot.c)

## 合成时实际读了什么

- **RGB565、XRGB8888、ARGB8888** 直接取 framebuffer 色值。DRM FourCC 在 JSON 中存为整数，按小端拆成四个字符分别为 `RG16`、`XR24`、`AR24`。只导出 RGB565 会漏掉其他图层上的弹窗、文字或状态栏。
- **C8** 的每个字节是调色板索引。工具同时读取 `/sys/devices/platform/soc/5100000.mixer/palette` 的 1024 字节驱动影子副本，主机用 256 项小端 ARGB 展开为 RGBA。应保留同次抓取的 `screen.palette`，界面切换可能更换调色板。[内核调色板接口实现](../buildroot-next/board/rhodesisland/epass-next/patches/linux/0010-drm-sun4i-support-indexed-C8-layers-on-the-D1-T113-D.patch)
- **NV12** 读取同一线性缓冲内的 Y 平面与交错 UV 平面，主机按源裁切、目标大小、`zpos` 和图层透明度合成 720×1280 画面。当前解码器按有限范围 BT.601/709 转色，用双线性插值模拟缩放。其他色彩范围、显示硬件的缩放细节和像素混合规则可能造成色差。图层和调色板逐个读取，动画或翻页期间可能合成到不同时刻的内容。[电脑端解码器](https://github.com/rhodesepass/drm_app_neo/blob/ee8212f421651078d7d1785ec319628ac3000bed/tools/spine/decode_snapshot.py)

## 只在电脑上验证或重新出图

抓取目录中有原始数据时，在项目根执行：

```sh
python3 drm_app_neo/tools/spine/decode_snapshot.py ./menu-capture/screen
```
