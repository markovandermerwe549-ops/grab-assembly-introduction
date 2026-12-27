# grab-assembly-introduction

A working touch-screen phone for GRAB, built with GRAB Assembly code blocks.

## [⬇ Download phone.level](https://github.com/markovandermerwe549-ops/grab-assembly-introduction/raw/main/phone.level)

![The phone's screens](preview.png)

## Install

Copy `phone.level` into GRAB's `levels/user` folder, then open **Working Phone** from your own levels in the editor.

- **Quest:** inside `Android/data/com.slindev.grab`
- **PC:** inside `Documents/GRAB`

The level has been tested in a simulator, but not yet in GRAB itself.

## Apps

Phone, Calculator, Messages, Music, Stopwatch, Tap Game, Dice and Settings. Calls and messages are pretend.

## Change it

Edit `build.py`, then rebuild and test (needs Python with `protobuf`):

```bash
python3 build.py && python3 test_phone.py
```
