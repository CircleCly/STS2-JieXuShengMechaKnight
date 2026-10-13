# 界徐盛替换机甲骑士

研究如何将《杀戮尖塔 2》的机甲骑士替换为界徐盛，并制作流畅的角色动作。

## 当前进度

- [x] 确认机甲骑士使用 Spine 动画资源。
- [x] 从本机游戏 PCK 中提取机甲骑士动画资源到本地忽略目录。
- [x] 记录机甲骑士资源格式、场景结构和动画名称线索。
- [x] 制作透明分件和 Godot 骨骼挂点 MVP，验证静态组装。
- [x] 搭建 Godot 动作预览器 MVP，按机甲骑士四招循环制作界徐盛动作草案，并将武器换为古锭刀。
- [x] 按选定的冲刺 B、喝酒 B、跳劈 A 制作 Spine 4.2 JSON/atlas 和 Godot 原画对照预览。
- [ ] 补齐游戏所需动画、事件和挂点，完成游戏内替换验证。

## 当前 MVP

Godot 默认场景为 `mvp/SpinePreviewer.tscn`，播放实际 Spine 4.2 骨骼，并与选定概念图并排显示。[Spine 资产和关节点编辑说明](mvp/assets/spine/xusheng/README.md)、[三招预览视频](mvp/assets/spine/xusheng/previews/index.html)。已通过运行时关键姿势坐标检查，尚未进行游戏内替换验证。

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
