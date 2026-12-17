"""通过 APP 管理 USB 抓取 srgncity 当前 DRM 图层，在主机重建 PNG。"""

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
HOST_BIN = ROOT / "buildroot-next/output/host/bin"
SPINE = ROOT / "drm_app_neo/tools/spine"
USB_DEVICES = Path("/sys/bus/usb/devices")


def build(binary):
    flags = subprocess.check_output(
        [HOST_BIN / "pkg-config", "--cflags", "--libs", "libdrm"], text=True
    )
    subprocess.run(
        [HOST_BIN / "riscv64-linux-gcc", "-O2", "-Wall", "-Wextra",
         SPINE / "drm_snapshot.c", "-o", binary, *shlex.split(flags)],
        check=True,
    )


def usb_selector(port):
    if not re.fullmatch(r"[0-9]+-[0-9]+(?:\.[0-9]+)*", port):
        raise ValueError("请输入 lsusb -t 对应的物理端口，如 1-2.3")
    candidates = [dev for dev in USB_DEVICES.iterdir()
                  if (dev / "idVendor").is_file()
                  and (dev / "idVendor").read_text().strip() == "1d6b"
                  and (dev / "idProduct").read_text().strip() == "0203"]
    device = USB_DEVICES / port
    if device not in candidates:
        raise ValueError(f"{port} 未枚举 APP 管理接口 1d6b:0203")
    if len(candidates) == 1:
        return []
    def serial(path):
        value = path / "serial"
        return value.read_text().strip() if value.is_file() else ""
    number = serial(device)
    if not number or sum(serial(d) == number for d in candidates) != 1:
        raise ValueError("多台设备共用 USB 标识，需使目标成为唯一 APP 管理设备")
    return ["--serial", number]


def capture(port, output, binary):
    selector = usb_selector(port)
    env = {**os.environ, "PATH": str(HOST_BIN) + os.pathsep + os.environ["PATH"]}

    def usb(*args):
        return subprocess.check_output(
            [HOST_BIN / "epntool", "usb", *selector, *args], text=True, env=env
        )

    info = usb("devinfo")
    if not {"platform=srgncity", "arch=riscv64"}.issubset(info.splitlines()):
        raise ValueError(f"设备平台或架构不匹配：{info}")
    output.mkdir()
    remote = usb("exec", "mktemp -d /tmp/epass-screen.XXXXXX").strip()
    if not re.fullmatch(r"/tmp/epass-screen\.[a-zA-Z0-9]{6}", remote):
        raise ValueError(f"设备临时目录返回异常：{remote!r}")
    try:
        usb("put", "--perm", "0755", binary, remote + "/grab")
        usb("exec", f"cd {remote} && set -- /sys/class/drm/card*-DSI-1 && "
            'test "$#" -eq 1 && test -e "$1" && card=${1##*/} && '
            './grab /dev/dri/${card%-DSI-1} screen > screen.json && '
            'p=/sys/devices/platform/soc/5100000.mixer/palette && '
            'if test -r "$p"; then cat "$p" > screen.palette; fi')
        meta = output / "screen.json"
        usb("get", remote + "/screen.json", meta)
        planes = json.loads(meta.read_text())
        if not planes:
            raise ValueError("当前没有活动的 DRM 图层")
        if any(p["format"] == int.from_bytes(b"C8  ", "little") for p in planes):
            usb("get", remote + "/screen.palette", output / "screen.palette")
        for plane in planes:
            name = f"screen-{int(plane['plane'])}.raw"
            usb("get", f"{remote}/{name}", output / name)
    finally:
        usb("exec", f"rm -rf {remote}")
    subprocess.run([sys.executable, SPINE / "decode_snapshot.py", output / "screen"], check=True)
    print(output / "screen.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="APP 管理设备的 USB 物理端口")
    parser.add_argument("output", type=Path, help="存放 PNG 与原始数据的新目录")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        binary = Path(work) / "drm_snapshot"
        build(binary)
        capture(args.port, args.output, binary)


if __name__ == "__main__":
    main()
