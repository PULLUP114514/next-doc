# 参考文件

## 芯片与显示

- [全志 D1-H 用户手册 V1.0](D1-H_User%20Manual_V1.0.pdf)：查 C906 所在 SoC 系列的外设寄存器、时钟和总线。板上使用 D1s，实际启用的控制器、地址、引脚及内存以 [R0.5 板级设备树](../../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/devicetree-srgncity.dts) 和[公共配置](../../buildroot-next/board/rhodesisland/epass-next/devicetree/linux/base/epass-next.dtsi) 为准。
- [全志 DE2.0 显示引擎规格 V1.0](Allwinner_DE2.0_Spec_V1.0.pdf)：查 mixer、图层、像素格式和混合。工程里的 C8 调色板、启动图层交接、原生视频淡入等行为，结合[首级显示实现](../../packages/srgnboot/boot_logo.c)和[内核显示补丁](../../buildroot-next/board/rhodesisland/epass-next/patches/linux/)阅读。

核对板型、引脚和供电连接时，先读[硬件与固件](../hardware-and-firmware.md)。[硬件仓库](../../epass-next/README.md)中的 [R0.6 主板](../../epass-next/pcb/mainboard/pcb.kicad_sch)和 [R0.3 侧键板](../../epass-next/pcb/fr4_side_keys/fr4_side_keys.kicad_sch)各有自己的版本号。

## 构建、协议与验证

- **对照发布内容**：[产品配置](../../buildroot-next/configs/epass_next_defconfig)、[镜像拼装](../../buildroot-next/board/rhodesisland/epass-next/post-image.sh)、[镜像一致性校验](../../buildroot-next/board/rhodesisland/epass-next/scripts/image_identity.py)、[发布清单生成器](../../buildroot-next/board/rhodesisland/epass-next/scripts/release-manifest.py)。首级、外设固件和根文件系统由不同包生成。
- **核对协议两端**：[侧键寄存器协议](../../buildroot-next/board/rhodesisland/epass-next/src/touch_protocol.h)、[BMC 运行时 SPI](../../packages/bmc_fw/main/bmc_runtime.c)、[BLE 配对与统一齿轮救援协议](../../packages/bmc_fw/docs/ble-pairing.md)、[无线文件协议](../../packages/bmc_fw/docs/wifi-files.md)、[干员包接口](../../buildroot-next/package/epass-operators/README.md)。改消息结构时按链路找所有生产者、消费者及相应测试。
- **选择测试入口**：[首级测试](../../packages/srgnboot/tests/)、[恢复桥测试](https://github.com/rhodesepass/uopbridge/tree/d4c8144dab6c297c4c97230bb1e395eadf87a1b9/tests)、[BMC 主机测试](../../packages/bmc_fw/tests/)、[主机工具测试](../../buildroot-next/package/epntool/test_epntool.py)、[工位自检说明](../../buildroot-next/factory-qc/README.md)。需要核对实际面板、触摸或电源行为时，记录板号、镜像及观测结果。
- **复现界面问题**：[板端手势工具](../../buildroot-next/board/rhodesisland/epass-next/src/input-gesture.c)、[JPEG 截图和图层调试](../screen-capture.md)、[PC 回放菜单样图](sdl-menu-720.png)。记录测试画面时，注明来自 SDL 模拟器、板端 DRM 或相机实拍。
