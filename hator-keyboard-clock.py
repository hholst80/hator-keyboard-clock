#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Set the clock on a USB HATOR Skyfall HTK3880EU to Linux local time."""

import argparse
from datetime import datetime
from fcntl import ioctl
from pathlib import Path
import struct
import time

# Linux hidraw ioctls. The feature reports include a zero ID and 64 bytes.
GET_DESC_SIZE = 0x80044801
GET_DESC = 0x90044802
GET_INFO = 0x80084803
SET_FEATURE = 0xC0414806
GET_FEATURE = 0xC0414807
USB_ID = (3, 0x379A, 0x1803)
CONTROL = bytes.fromhex("06 ff ff 09 02 a1 01 09 02 15 80 25 7f 95 40 75 08 b1 02 c0")
MODEL_ID = 2858  # HTK3880EU


def find_keyboard():
    matches = []
    for node in Path("/sys/class/hidraw").glob("hidraw*"):
        device = node / "device"
        try:
            fields = (device / "uevent").read_bytes().splitlines()
            if b"HID_ID=0003:0000379A:00001803" not in fields:
                continue
            if (device / "report_descriptor").read_bytes() == CONTROL:
                matches.append(Path("/dev") / node.name)
        except FileNotFoundError:
            continue  # Device unplugged during enumeration.
    if len(matches) != 1:
        raise SystemExit(f"Expected one SKYFALL USB control interface, found {len(matches)}")
    return matches[0]


def check_interface(fd):
    # A hidraw number can be reused between enumeration and open.
    if struct.unpack("=IHH", ioctl(fd, GET_INFO, bytes(8))) != USB_ID:
        raise SystemExit("USB device changed during discovery")
    size, = struct.unpack("=I", ioctl(fd, GET_DESC_SIZE, bytes(4)))
    if size != len(CONTROL):
        raise SystemExit("Unexpected HID descriptor size")
    desc = bytearray(4 + 4096)  # struct hidraw_report_descriptor
    struct.pack_into("=I", desc, 0, size)
    ioctl(fd, GET_DESC, desc)
    if desc[4:4 + size] != CONTROL:
        raise SystemExit("Unexpected HID control interface")


def exchange(fd, command, data=b""):
    # SyncHUB's header checksum complements the sum of the first seven
    # payload bytes. Only the command is nonzero for these two requests.
    report = bytearray(65)
    report[1] = command
    report[8] = 0xFF - command
    report[9:9 + len(data)] = data
    if ioctl(fd, SET_FEATURE, report) != len(report):
        raise SystemExit("Incomplete HID feature transfer")
    time.sleep(0.025)
    reply = bytearray(65)
    if ioctl(fd, GET_FEATURE, reply) != len(reply):
        raise SystemExit(f"Incomplete HID reply for command {command:#04x}")
    return reply


def sync():
    path = find_keyboard()
    with path.open("r+b", buffering=0) as fd:
        check_interface(fd)
        if not exchange(fd, 0x8F).startswith(struct.pack("<BBI", 0, 0x8F, MODEL_ID)):
            raise SystemExit("Could not confirm HTK3880EU model 2858. Clock left unchanged.")

        # The display has one-second resolution.
        time.sleep(1 - time.time() % 1)
        now = datetime.now().astimezone()
        stamp = struct.pack(">H5B", *now.timetuple()[:6])
        reply = exchange(fd, 0x28, stamp)
        if reply[:2] != b"\x00\x28" or reply[9:16] != stamp:
            raise SystemExit("Clock command sent, but the keyboard did not echo the timestamp")
        print(f"HTK3880EU on {path} acknowledged {now:%Y-%m-%d %H:%M:%S %Z (%z)}")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        sync()
    except OSError as error:
        raise SystemExit(f"HATOR clock sync failed: {error}") from error
