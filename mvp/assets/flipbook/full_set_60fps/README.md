# 界徐盛 60 FPS 逐帧动画

打开[九段视频预览](pack/index.html)。每个视频以 60 FPS 编码。

在 Godot 中打开 `mvp/project.godot`，运行 `res://Flipbook60.tscn`。按空格暂停，按左右方向键逐帧，按 R 重播。按钮、数字键和时间轴也可以切换或检查动作。地面短竖线标出统一锚点。

## 动作与素材

| 动作 | 帧数 |
|---|---:|
| 待机 | 72 |
| 冲刺 B | 43 |
| 火攻 | 75 |
| 喝酒 B | 92 |
| 跳劈 A | 87 |
| 受伤 | 35 |
| 重创受伤 | 41 |
| 死亡 | 81 |
| 重创待机 | 72 |

全部 598 帧使用 896 × 640 画布和脚底锚点 `(448, 546)`。图集只保存有内容的区域。Spine 按每帧的裁切偏移恢复画布，附件尺寸和位置始终相同。

两种待机各以一张原画为底图。靴子和小腿底部的像素在各自的循环内完全一致。胸口、披风和头巾轻微运动。冲刺和跳劈的离地高度来自各段动作，所有动作共用同一套场景坐标。

大部分动作取自仓库现有的 ImageGen 关键姿势。RIFE 根据相邻原画的像素运动生成补间。冲刺收势先对齐头部，再补间。动作末尾按原时长保留定格。[原画提示词](../full_set/prompts.json)

火攻沿古锭刀点燃，向画面左侧推出火浪，再收刀归位。它沿用待机作为起止姿势。其余姿势和火焰素材由 Asset Lab 的 Muse Image 生成。构建脚本先对齐人物，再叠加火焰。Spine 动画名为 `attack_flame`。[火攻生成记录](fire_attack/provenance.json)

## 文件和重建

- `pack/pages/` 保存透明 PNG 图集。`pack/jie_xusheng.atlas` 和 `pack/jie_xusheng.spjson` 用于 Spine 4.2。
- `pack/frames.json` 记录每帧的时刻、图集区域和画布位置。它也记录原画的 SHA-256。
- `poses.json` 记录采用的原画、脚底定位和离地高度。火攻还记录每层火焰的位置、尺寸和透明度。

从仓库根目录创建并激活 Python 虚拟环境。安装 Pillow、NumPy、OpenCV、PyTorch 和 imageio-ffmpeg。

```sh
python3 -m venv .work/flipbook_60_study/venv
. .work/flipbook_60_study/venv/bin/activate
python -m pip install pillow numpy opencv-python-headless torch imageio-ffmpeg
```

在 Windows PowerShell 中，使用 `.\.work\flipbook_60_study\venv\Scripts\Activate.ps1` 激活环境。

将 `IFNet_HDv3_v4_25_lite.py`、`warplayer.py` 和 `flownet_v4.25.lite.pkl` 保存到 `.work/flipbook_60_study/rife/`。代码固定在 vs-rife 提交 `3488617`。[RIFE 代码](https://github.com/HolyWu/vs-rife/tree/3488617283db7c428a83ba4a19382285da698b6a/vsrife) · [RIFE 4.25 Lite 权重](https://github.com/HolyWu/vs-rife/releases/download/model/flownet_v4.25.lite.pkl)

运行构建脚本，把结果写到新的本地目录。

```sh
python scripts/build_flipbook_60fps.py --model-dir .work/flipbook_60_study/rife --output .work/flipbook_60_study/rebuild
```

Godot 预览使用 `GODOT_BIN` 的离屏模式。验证版本为 `4.7.1.stable.custom_build.feb9daa57`。游戏打包流程使用的 `4.5.1` 留作单独验证。
