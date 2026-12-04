# 界徐盛替换机甲骑士

研究如何将《杀戮尖塔 2》的机甲骑士替换为界徐盛，并制作流畅的角色动作。

## 当前进度

- [x] 确认机甲骑士使用 Spine 动画资源。
- [x] 从本机游戏 PCK 中提取机甲骑士动画资源到本地忽略目录。
- [x] 记录机甲骑士资源格式、场景结构和动画名称线索。
- [x] 制作透明分件和 Godot 骨骼挂点 MVP，验证静态组装。
- [x] 搭建 Godot 动作预览器 MVP，按机甲骑士四招循环制作界徐盛动作草案，并将武器换为古锭刀。
- [x] 按选定的冲刺 B、喝酒 B、跳劈 A 制作 Spine 4.2 JSON/atlas 和 Godot 原画对照预览。
- [x] 补齐 9 个游戏动画名、挂点骨骼/槽位和事件，打包 mod PCK 并通过双 PCK 运行时验证。
- [x] 新建整帧原画动画集：9 段、44 张全身绘画，并将游戏 Spine 源切换到逐帧整身绘制。
- [ ] 进游戏实机验证站位缩放、气泡位置和四招循环表现。

## 当前 MVP

Godot 默认场景现为 `mvp/FlipbookStudy.tscn`，可用按钮、数字键、时间轴和速度滑块检查九段整帧原画动画；[九段预览页](mvp/assets/flipbook/full_set/index.html)和[整帧动画说明](mvp/assets/flipbook/full_set/README.md)列出了资源与限制。游戏 Mod 的 Spine 源由 `scripts/build_mod_skeleton.py` 从这套全身帧生成，保留游戏动画名、头部气泡锚点、特效挂点和语音事件；原拼接骨骼预览仍可从 `mvp/SpinePreviewer.tscn` 打开，作为对照。[Spine 资产和关节点编辑说明](mvp/assets/spine/xusheng/README.md)与[骨骼版视频](mvp/assets/spine/xusheng/previews/index.html)也继续保留。游戏内效果需重新导入并打包后才会改变。

60 FPS 版另有九段动作和 598 帧。火攻沿古锭刀点燃，再向左推出火浪。克隆仓库后，在浏览器打开预览页，或在 Godot 中运行 `res://Flipbook60.tscn` 逐帧检查。[60 FPS 预览页](mvp/assets/flipbook/full_set_60fps/pack/index.html) · [资源说明](mvp/assets/flipbook/full_set_60fps/README.md)

## Mod 安装包

`mod/` 目录按本机已验证的 Spine 纯视觉 mod 流程组织：`mod/source/` 为包含 9 个动画、游戏挂点和事件的整帧 Spine 源，由 `scripts/build_mod_skeleton.py` 从 MVP 全身原画生成；`mod/override/` 为同 uid 场景与骨架覆盖，`mod/tools/stage_mod.ps1` 负责导入、打包与安装。

```powershell
# 打包 + 自检（_stage_ 与双 PCK 运行时验证）
powershell -NoProfile -ExecutionPolicy Bypass -File mod/tools/stage_mod.ps1
# 安装到游戏 mods 目录（需先完全退出游戏）
powershell -NoProfile -ExecutionPolicy Bypass -File mod/tools/stage_mod.ps1 -Install
```

切换整帧源后首次打包，或新增图集页后，需要用带 Spine 编辑器 DLL 的流程导入新源（仓库默认只带游戏运行时 DLL，见 `scripts/install_spine_runtime.ps1`）：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File mod/tools/stage_mod.ps1 -Import
```

## SkinChanger 兼容说明

不要把 `mod/JieXushengMechaKnight.json` 的 `has_dll` 改回 false。SkinChanger 会把纯视觉 PCK 识别为皮肤提供者：`has_dll:false` 且包 <64MB 时只走按资源重建覆盖包的通道，实测机甲骑士的图鉴展示会在 `MegaSkeleton.GetData()` 空引用（本包的逐资源重建链不断）；`has_dll:true`（即使不附带 DLL 文件，只会多一条找不到程序集的 WARN）会让提供者进入 FullRuntime，直接复用整个 PCK（与 daniao 等 mod 相同的待遇），走原生挂载，本地双 PCK 验证过的行为原样生效。切到 SkinChanger 侧选中本皮肤时才生效，未选中时显示原版。

## 本地解包

解包内容属于游戏资源，只保存在 `.local/`，不会提交到 Git。默认路径适用于当前工作机；其他机器可通过参数传入游戏 PCK 路径。

```powershell
./scripts/extract_mecha_knight.ps1
# 或
./scripts/extract_mecha_knight.ps1 -GamePck 'D:/Games/Slay the Spire 2/SlayTheSpire2.pck'
```

脚本使用本机 GDRE Tools（Godot RE Tools）并只提取机甲骑士动画、Spine 导入数据和角色场景。工具路径可用 `-GdreExe` 指定。

## 目录约定

- `docs/`：资源格式、动画状态和实验记录。
- `scripts/`：可复现的本地工作脚本。
- `.local/`：游戏提取内容和其他不应提交的临时文件。

请勿提交游戏原始资源、其他 Mod 的完整素材或 Godot `.godot/` 导入缓存。提交前运行 `git status --short` 检查变更。
