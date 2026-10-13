# 界徐盛 Spine 4.2 动画

当前选定：冲刺 B、喝酒 B、跳劈 A。Godot 主场景现在为 `res://SpinePreviewer.tscn`。

## 查看

- [三招预览视频](previews/index.html)：左侧为最近的概念关键姿势，右侧为 Spine 运行时动画。
- 运行 Godot 主场景：选择动作、暂停、拖时间轴，点击“关键姿势 01”等按钮定位概念帧。“显示关节”和“叠加原图”用于对照。
- 打开 `res://SpinePoseEditor.tscn`：选中根节点，在 Inspector 选择动作和姿势序号；在 Scene 面板选择 `ws`、`we`、`ww`、`lh`、`lk`、`la` 等 Marker2D，然后在 2D 视口拖动。点根节点 Inspector 的“保存关节点并重建 Spine”，再重新运行主场景。Python 依赖：numpy、scipy、opencv-python、Pillow。

## 文件

| 文件 | 用途 |
| --- | --- |
| `xusheng.json` | Spine 4.2 JSON 骨骼、插槽、附件、关键帧 |
| `xusheng.spjson` | 相同数据，使用 spine-godot 支持的 JSON 扩展名 |
| `xusheng.atlas` | 原生 Spine 图集，引用 `parts_sheet.png` 与 `drink_b.png` |
| `parts_sheet.png` | 内置 imagegen 按选定分镜生成的 20 个透明独立分件 |
| `parts_binding.json` | 分件起止点、绑定骨骼、横向比例，以及完整生成提示词 |
| `poses.json` | 分镜的原始像素坐标、13 组手工校准的关键姿势、时间和动作参数 |
| `build_report.json` | 22 根骨骼、20 个插槽和分件网格记录 |
| `runtime_audit.json` | 实际 Spine 运行时对关键姿势坐标的读写一致性检查 |

动作名为 `charge`、`wind_up`、`attack_cleave`，另有静态 `idle_loop`。`wind_up` 中酒牌切换为酒杯；Charge 和 Heavy Cleave 的对白沿用之前依据游戏原生贴图制作的气泡。此场景不显示火焰或圆环特效。

## 位移说明

原版敌人向玩家位移不是 Spine 根骨骼的位移，而是父节点（如 `mecha_knight.tscn` 中 `MechaKnight/Visuals` 的父级 `MechaKnight` 节点，由 `NCreatureVisuals.cs` 驱动）在战斗代码里做的位置 tween；Spine 本体保持原地。预览器新增“模拟游戏位移”开关（默认开），用 `_game_offset_px()` 单独模拟这一层：charge 在打击时刻前移到 -380px 后返回，attack_cleave 小跳前移 -120px 后回位。`poses.json` 里的 `motion` 只是骨骼内重心起伏，不要和游戏位移混淆；做游戏内替换时保持 Spine 原地、位移写代码。

## 跳劈弧线（2026-10-13 修正）

之前 `attack_cleave` 的 f1/f2 关键帧剑尖指向身体右下方，刀是平着推出去的，没有过顶。已将两帧剑尖改到过顶位置（握把不动，只转刀身）：f0 +32° → f1 +70° 起手上扬 → f2 +100° 顶点持刀过顶 → f3/f4 -147° 落地劈砍，其中 f2→f3 走 +113° 过头顶弧线落地。`poses.json` 的 `calibration.sword_arc_fix` 记录了改动。

## 制作方法和边界

按分镜中的颈、肩、肘、腕、髋、膝、踝和握刀点记录坐标，转换为 Spine 的局部坐标。每个分件用独立骨骼驱动，避免完整角色网格被邻近关节拉裂。刀尖使用角度和长度插值，避免从后向前转刀时刀身缩成零长；其它轨道以 60 Hz 采样平滑过渡，不使用会越过关键姿势的无约束三次曲线。

分件是根据原画重新生成的独立素材，因此轮廓、盔甲细节和遮挡关系不会与分镜像素级一致。关节坐标检查只验证运行时是否落到保存的标记位置，不证明标记的解剖判断正确，也不证明画面与概念图完全相同。主要姿势需通过左右对照继续审看。

当前是可被 Spine 4.2 运行时读取和播放的 JSON/atlas 资产。尚未制作或验证 `.spine` 编辑器工程，未替换游戏资源；完整机甲骑士动画集合、事件、游戏挂点和游戏内加载仍需后续接入。若在 Spine 编辑器中导入，需先将图集区域解包为对应附件图片；本机未安装 Spine 编辑器，未验证该导入步骤。

格式依据：[Spine JSON 格式](https://esotericsoftware.com/spine-json-format)、[spine-godot 文档](https://esotericsoftware.com/spine-godot)，并核对本机 4.2 运行时解析实现。Godot 扩展 DLL 保存在本地，由仓库已有 `*.dll` 规则忽略；新机器可运行 `scripts/install_spine_runtime.ps1` 从已有工具目录安装。扩展许可文本在 `mvp/addons/spine_runtime/LICENSE`。

重建：`python scripts/build_cutout_spine.py`。

导出预览：`python scripts/render_spine_previews.py`。视频导出另需 imageio-ffmpeg。
