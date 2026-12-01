# 界徐盛 Spine 4.2 动画

骨骼版按 Flipbook Study 的姿势和节拍重新摆了九个动作。打开 `res://SpinePreviewer.tscn`，左边是当前动作的整帧参考，右边是实际 Spine 渲染。Godot 默认场景为 `res://FlipbookStudy.tscn`。

## 动作对照

- 编辑 `poses.json` 中的参考点后，运行 `python scripts/build_cutout_spine.py`。也可以在 `SpinePoseEditor.tscn` 调整关键姿势后重建。
- `leg_lengths` 保存从 `RigStudy.tscn` 换算的大小腿长度。已启用 `fixed_legs` 的动作使用髋点、踝目标和指定的膝盖弯向求解，两段长度在帧间保持一致。目标超出腿的可达范围时，踝和脚尖会一起移到可达位置。
- `support_grip_at` 控制辅助握刀手贴到刀柄的时刻。死亡动作独立保存持刀手和离手后的刀，最后一姿势保持到结尾。
- 关闭「模拟游戏位移」可看脚的支撑和局部重心。冲刺和跳劈的游戏水平位移仍由外层处理。

```powershell
python scripts/render_spine_previews.py --clip charge --clip attack_cleave --clip die --no-lunge --no-speech --output .local/motion_study/aligned
```

## 查看

- [九段动画对照视频](previews/index.html)包含当前结果，以及冲刺和跳劈开启模拟游戏位移的版本。
- 运行 Godot 主场景：选择动作、暂停、拖时间轴，点击“关键姿势 01”等按钮定位概念帧。“显示关节”和“叠加原图”用于对照。
- 打开 `res://SpinePoseEditor.tscn`：选中根节点，在 Inspector 选择动作和姿势序号；在 Scene 面板选择 `ws`、`we`、`ww`、`lh`、`lk`、`la` 等 Marker2D，然后在 2D 视口拖动。点根节点 Inspector 的“保存关节点并重建 Spine”，再重新运行主场景。Python 依赖：numpy、scipy、opencv-python、Pillow。

## 文件

| 文件 | 用途 |
| --- | --- |
| `xusheng.json` | Spine 4.2 JSON 骨骼、插槽、附件、关键帧 |
| `xusheng.spjson` | 相同数据，使用 spine-godot 支持的 JSON 扩展名 |
| `xusheng.atlas` | 原生 Spine 图集，引用 `parts_sheet.png` 与 `drink_b.png` |
| `parts_sheet_limb_v2.png` | 在原分件表基础上重绘四肢的 20 个透明独立分件 |
| `parts_binding.json` | 分件起止点、绑定骨骼、横向比例，以及完整生成提示词 |
| `poses.json` | 九段动画的关键姿势、参考图区域、脚部目标和动作时间 |
| `build_report.json` | 25 根骨骼、41 个插槽、分件网格和关节衬层记录 |
| `runtime_audit.json` | 实际 Spine 运行时对关键姿势坐标的读写一致性检查 |
| [`arm_seam_check.json`](arm_seam_check.json) | 手臂关节周围的实际渲染透明度检查及修复前后对比 |

骨骼版含 `charge`、`attack_flame`、`wind_up`、`attack_cleave`、`idle_loop`、`hurt`、`die`、`hurt_wound` 和 `idle_loop_wound`。喝酒只显示酒杯。铁索动作已改为横斩，预览只显示角色和刀的表演。冲刺和跳劈保留原对白。游戏 Mod 源仍由整帧资源构建。

## 关节接缝与动作曲线（2026-11-09 修正）

肩部增加从胸甲内部连接上臂的袖料，上臂和前臂增加连续衬层，肘部增加重叠遮挡，腕部补齐皮肤连接。髋、膝、踝加入 8 个裤料和链甲纹理衬层，跟随大腿和小腿骨骼，放在原画分件下面。四肢分件重新绘制以统一上臂与前臂、大小腿的长度比例，并减少重复关节甲片；其余头身、披风、手和武器保持原稿。

衬层参数位于 `parts_binding.json` 的 `arm_joint_fill` 与 `leg_joint_fill`。MVP 重建后为 25 根骨骼、41 个插槽，衬层随骨骼网格一起预览。

动作轨道仍按 60 Hz 采样。姿势之间改为受单调性约束的 Hermite 曲线：曲线会经过每个手工关键姿势，在连续运动方向上不再于每个关键姿势都减速到停；端点和运动反向处保持受控。跳劈顶点从 0.52 秒提前到 0.43 秒，命中姿势对齐 0.72 秒语音事件。预览里的冲刺位移缩短了命中后的停滞时间，并用较长的回收段呈现冲击后的回位。

`mvp/arm_seam_audit.gd` 在实际 Spine 渲染结果的透明度通道中检查肩、肘、腕和持刀掌心附近的采样点。7 个动作共检查 201 个采样帧、23,919 个位置，修复前有 1,368 次露背景，修复后为 0。这是对关节附近指定位置的采样检查，并不代表对所有帧的所有轮廓进行了逐像素证明；另外人工查看了冲刺、喝酒和跳劈的中间姿势。

可使用 Godot 的 `--script res://arm_seam_audit.gd -- <报告路径> [截图目录] [另一版Spine资源目录]` 重跑检查，资源目录默认为本目录。

## 位移说明

原版敌人向玩家位移不是 Spine 根骨骼的位移，而是父节点（如 `mecha_knight.tscn` 中 `MechaKnight/Visuals` 的父级 `MechaKnight` 节点，由 `NCreatureVisuals.cs` 驱动）在战斗代码里做的位置 tween；Spine 本体保持原地。预览器新增“模拟游戏位移”开关（默认开），用 `_game_offset_px()` 单独模拟这一层：charge 在打击时刻前移到 -380px 后返回，attack_cleave 小跳前移 -120px 后回位。`poses.json` 里的 `motion` 只是骨骼内重心起伏，不要和游戏位移混淆；做游戏内替换时保持 Spine 原地、位移写代码。

## 跳劈弧线（2026-10-13 修正）

之前 `attack_cleave` 的 f1/f2 关键帧剑尖指向身体右下方，刀是平着推出去的，没有过顶。已将两帧剑尖改到过顶位置（握把不动，只转刀身）：f0 +32° → f1 +70° 起手上扬 → f2 +100° 顶点持刀过顶 → f3/f4 -147° 落地劈砍，其中 f2→f3 走 +113° 过头顶弧线落地。`poses.json` 的 `calibration.sword_arc_fix` 记录了改动。

## 制作方法和边界

按分镜中的颈、肩、肘、腕、髋、膝、踝和握刀点记录坐标，转换为 Spine 的局部坐标。每个分件用独立骨骼驱动，避免完整角色网格被邻近关节拉裂。刀尖沿角度和长度插值，避免从后向前转刀时刀身缩成零长；其它轨道以 60 Hz 采样并使用受单调性约束的曲线经过关键姿势。

分件是根据原画重新生成的独立素材，因此轮廓、盔甲细节和遮挡关系不会与分镜像素级一致。关节坐标检查只验证运行时是否落到保存的标记位置，不证明标记的解剖判断正确，也不证明画面与概念图完全相同。主要姿势需通过左右对照继续审看。

当前是可被 Spine 4.2 运行时读取和播放的 JSON/atlas 预览资产。打包流程见仓库根目录 README。尚未制作或验证 `.spine` 编辑器工程。若在 Spine 编辑器中导入，需先将图集区域解包为对应附件图片。

格式依据：[Spine JSON 格式](https://esotericsoftware.com/spine-json-format)、[spine-godot 文档](https://esotericsoftware.com/spine-godot)，并核对本机 4.2 运行时解析实现。Godot 扩展 DLL 保存在本地，由仓库已有 `*.dll` 规则忽略；新机器可运行 `scripts/install_spine_runtime.ps1` 从已有工具目录安装。扩展许可文本在 `mvp/addons/spine_runtime/LICENSE`。

重建：`python scripts/build_cutout_spine.py`。

导出预览：`python scripts/render_spine_previews.py`。视频导出另需 imageio-ffmpeg。
