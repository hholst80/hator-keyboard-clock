# hator-keyboard-clock

Set the small screen on a HATOR Skyfall 80 MAG Ultima 8K Wireless keyboard to your computer's local date and time. The script runs once and exits. It uses Python 3 and Linux hidraw, with no extra packages or browser required.

## Usage

Connect the keyboard by USB cable, select wired mode, and run the following command on the connected computer.

```sh
python3 hator-keyboard-clock.py
```

If you get a permission error, run `sudo python3 hator-keyboard-clock.py` or use an account with read and write access to the keyboard's hidraw control interface. Run it again whenever the clock needs syncing.

## Compatibility

Tested on Linux x86-64 with the HTK3880EU (USB `379a:1803`, model ID `2858`). The script checks the control interface and model ID before setting the clock. It stops if it finds multiple matching keyboards. Bluetooth and wireless receiver modes are unsupported.

The script uses the clock command from [HATOR Web SyncHUB](https://hator.io/). A successful run confirms that the keyboard echoed the timestamp. The screen itself was verified on the tested unit.

[MIT license](LICENSE)
