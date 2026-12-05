# 界徐盛 3D 九段动作

| 快捷键 | 动作 | 帧数 | Blender 时间线 | 视频 |
|---:|---|---:|---:|---|
| 1 | 待机 | 72 | 1–72 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/idle_loop.mp4) |
| 2 | 喝酒 | 92 | 101–192 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/wind_up.mp4) |
| 3 | 双手跳劈 | 87 | 221–307 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/attack_cleave.mp4) |
| 4 | 冲刺 | 43 | 341–383 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/charge.mp4) |
| 5 | 火攻 | 75 | 411–485 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/attack_flame.mp4) |
| 6 | 受伤 | 35 | 511–545 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/hurt.mp4) |
| 7 | 重创 | 41 | 571–611 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/hurt_wound.mp4) |
| 8 | 死亡 | 81 | 641–721 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/die.mp4) |
| 9 | 蓄力 | 72 | 751–822 | [MP4](../mvp/assets/flipbook/study_3d/pack/previews/idle_loop_wound.mp4) |

## 查看和编辑

在 Blender 4.5 LTS 打开本地的 `JieXusheng.blend`。NLA 编辑器将九段动作排在同一条时间线上。展开 `Pose controls` 骨骼集合查看刀、杯和脚的控制骨。展开 `Sockets and poles` 查看杯口、嘴部和两个刀柄握点。肩甲、护臂、胫甲、靴、刀、杯、披风和头巾均可单独选择。文件内嵌三张模型贴图和四张火焰贴图。

在 Godot 打开 `mvp/project.godot`。打开 `Flipbook3DStudy.tscn` 后按 F6 运行。按数字键 1–9 切换动作。按空格暂停或播放。按左右方向键逐帧查看。按 R 重播所选动作。短竖线标出脚底锚点。[Godot 预览场景](../mvp/Flipbook3DStudy.tscn)

按 9 循环蓄力。点「蓄力接跳劈」播放一轮蓄力后起跳。勾选「接回待机」后，喝酒和重创接入蓄力。跳劈、两段冲刺、火攻和普通受伤接入普通待机。死亡从蓄力姿势起步，在末帧保留倒地姿势。

按 0 查看 129 帧新版冲锋。角色先一大步向玩家标记直刺，然后继续向左。角色从画面左边完全离开，再从右边跑回站位。按 4 可查看原版冲刺。

以角色自身的左右为准。右手持剑，左手举杯和做辅助动作。双手跳劈时左手握住刀柄末端。待机时右臂下垂，剑柄保持稳定。左手放松，胸部、头部和布料保留轻微动作。

蓄力的火苗和火星跟随角色腾空。第 43 帧下砸落地时火势最强。第 68 帧起火苗和火星熄灭。蓄力沿用游戏动作名 `idle_loop_wound`。

Mod 将冲锋横移限制在 Spine 精灵。战斗代码仍控制父节点。冲锋脚本用当前视口宽度计算离场和回场位置。刀尖以视口左侧 15% 的玩家站位为参考点。

## 镜头与手部

正交镜头从人物正面向角色左侧转 62°，俯角约 6.6°。人物在画面中朝左。刀沿人物的斜向挥动平面转动。待机首帧的刀面法线与视线夹角为 49°，便于看出刀面与刀刃的厚度。

手掌在指根处加宽，并朝手腕收窄。拇指和四指按各自长度建模。前臂护甲靠近手腕处收窄，空手拇指朝人物前方。喝酒时，左手先把杯子举到身体前方，再送到嘴边。

Godot 预览读取裁切图集。Spine 4.2 资源使用单一角色插槽和逐帧附件时间轴。火攻复用已绘制的火焰贴图。Blender 先让火焰沿刀刃展开，再把火浪向画面左侧推出。对白气泡由游戏运行时创建。[火焰来源](../mvp/assets/flipbook/full_set_60fps/fire_attack/provenance.json)

## 重建

Mod 直接使用仓库内的逐帧图集。发布新的渲染版本时，先将 Blender 工程保存到本地的 `art/flipbook_3d_study/JieXusheng.blend`。使用包含 Pillow、NumPy、OpenCV 和 imageio-ffmpeg 的 Python 环境。将 `BLENDER_BIN` 指向 Blender 4.5 LTS 的可执行文件。在仓库根目录运行以下命令。

```sh
"$BLENDER_BIN" --background art/flipbook_3d_study/JieXusheng.blend --python-exit-code 1 \
  --python scripts/flipbook_3d/render_study.py -- .work/flipbook_3d_side/rebuild/frames
python scripts/build_flipbook_3d.py .work/flipbook_3d_side/rebuild/frames \
  .work/flipbook_3d_side/rebuild/pack
```

固定镜头以 60 FPS 渲染 896 × 640 的透明 PNG。脚底锚点为 `(448, 546)`。渲染脚本核对起止姿势，再复用对应的待机基准帧。死亡动作从第 65 帧起保留同一张倒地帧。图集构建器输出透明图集、Spine 4.2 文件和九个 MP4。

运行 `scripts/flipbook_3d/author_charge.py` 生成独立的冲锋 Blender 文件和 `motion.json`。用 `render_study.py --clip` 渲染 `charge_study` 的第 2–128 帧。用普通待机首帧补齐第 1 和第 129 帧。运行下列命令构建冲锋图集。

```sh
"$BLENDER_BIN" --background art/flipbook_3d_study/JieXusheng.blend --python-exit-code 1 \
  --python scripts/flipbook_3d/author_charge.py -- .work/charge_study
python scripts/build_charge_study.py .work/charge_study/frames/charge_study \
  .work/charge_study/motion.json .work/charge_study/pack
```

如需从 Asset Lab 底模重建 Blender 文件，将已下载的 `assetgen.glb` 路径作为第一个参数。第二个参数指定新建的 Blender 文件。

```sh
"$BLENDER_BIN" --background --factory-startup --python-exit-code 1 \
  --python scripts/flipbook_3d/build_study.py -- /path/to/assetgen.glb .work/flipbook_3d_side/rebuilt.blend
```

## 验收

- 用 Blender 4.5.17 LTS 输出九段共 598 帧。九个 MP4 均为 60 FPS。每个图集区域与对应的透明帧裁切区域逐像素一致。最窄透明边距为 13 像素。
- 喝酒第 23–38 帧的左肘低于手腕。第 30 帧的左肘比杯口低约 42 像素。第 54 帧的杯口和嘴部定位点重合。
- 双手跳劈第 24–43 帧的双手握点偏差小于 0.0001 个场景单位。角色比上一版跳高约 0.39 个场景单位。落地时刀尖比上一版低约 52 像素。
- 两种待机首尾和六次接回均逐像素一致。死亡第 65–81 帧保留同一倒地帧。
- `GODOT_BIN` 的实际版本为 `4.7.1.stable.custom_build.feb9daa57`。离屏检查覆盖 598 帧逐帧切换、Spine 附件、暂停、时间轴、重播和死亡末帧。固定 60 FPS 播放时，六段动作均在规定帧数后接回对应待机的首帧。
- 用 `4.5.1.stable.official.f62fdbde1` 导入 39 张 Mod 图集页并打包视觉 PCK。挂载后验证了 684 个帧附件、六个骨骼、两个槽位和五个语音事件。
- 用 `GODOT_BIN` 离屏渲染包内九段动作。用两种视口尺寸检查冲锋直刺、出画、回场和受击中断后的归位。

游戏内的场景、语音播放和原生对白验证需要 Steam 游戏 PCK、本地语音和 C# 程序集。

资源导入使用 `GODOT_BIN` 的无头模式。场景、输入和图像检查使用同一个可执行文件的默认离屏模式。如果首次导入时 Spine 图集提示缺少 PNG，请等 PNG 导入完成后重新导入 `jie_xusheng.atlas`。

```sh
test -x "$GODOT_BIN" && "$GODOT_BIN" --version &&
  "$GODOT_BIN" --path mvp res://Flipbook3DStudy.tscn
```

## 文件位置

- `scripts/flipbook_3d/` 保存 Blender 建模、绑骨和渲染脚本。`scripts/build_flipbook_3d.py` 构建图集和视频。
- `mvp/Flipbook3DStudy.tscn` 和 `mvp/flipbook_3d_study.gd` 提供独立预览。九段动作位于 `mvp/assets/flipbook/study_3d/pack/`。新版冲锋位于 `mvp/assets/flipbook/charge_study/`。
- `scripts/build_mod_skeleton.py` 将图集、挂点、槽位和语音事件组合到 `build/mod_source/`。

游戏打包使用独立的 Godot 4.5.1 流程。[打包步骤](../README.md#mod-安装包)
