# 界徐盛动作替换 MVP

这是用于研究角色拆件和关节动作的 Godot 2D 项目。当前包含可播放的 Spine 4.2 JSON/atlas，以及早期 Node2D 原型；尚未制作可安装 Mod。

当前默认打开 [`SpinePreviewer.tscn`](SpinePreviewer.tscn)，播放选定的冲刺 B、喝酒 B、跳劈 A，并与概念图左右对照。点关键姿势按钮、拖动时间轴、显示关节点或叠加原图检查位置。打开 [`SpinePoseEditor.tscn`](SpinePoseEditor.tscn) 可在 2D 视口拖动关节点，保存后重建 Spine。完整使用方式、生成素材、检查范围和限制见 [Spine 资产说明](assets/spine/xusheng/README.md)。

`AnimationPreviewer.tscn` 保留早期四招 Node2D 草案；`Main.tscn` 保留早期拼装样例；`RigStudy.tscn` 显示旧版全身比例稿和可编辑标记。下文有关旧版动作曲线和快捷键的说明适用于 `AnimationPreviewer.tscn`。`preview.png` 是旧版本截图。

## 旧版 Node2D 原型的运行与编辑

使用 Godot 4.5.1 打开 `mvp/project.godot`，打开 `AnimationPreviewer.tscn` 并按 F6 运行该场景。右侧面板可逐个播放 Idle、Charge、Flamethrower、Windup、Heavy Cleave、Hurt、Hurt (Wounded) 和 Death；“Play enemy 4-move cycle” 按游戏顺序连续循环四个战斗动作。时间轴可拖动检查姿势，Speed 滑块调速，Show rig pivots 显示关节点。

键盘快捷键：`1` Idle、`2` Charge、`3` Flamethrower、`4` Windup、`5` Heavy Cleave、`6` Hurt、`7` Hurt (Wounded)、`8` Death、`C` 播放四招循环、`Space` 暂停/继续、`R` 重播当前动作。

本预览器使用普通 Godot 2D 关节节点和手工关键帧来近似机甲骑士的动作节奏，不是从游戏 Spine 数据直接重放，也不是最终替换骨架。可在 `AnimationPreviewer.tscn` 里拖动角色零件、武器和关节点继续调姿。

动作演绎按三国杀梗做了标注：Charge 配“犯大吴疆土者，盛必击而破之”和古锭刀冲锋；Flamethrower 映射“铁索连环”；Windup 映射“酒”；Heavy Cleave 配“区区数百魏军，看我一击灭之”。预览中会在“铁索连环”和“酒”阶段短暂显示对应卡牌，铁索连环阶段另有链条连线效果。卡面取自本机 FreeKill `packages/maneuvering/image/card/`：`iron_chain.png`、`analeptic.png`。

Charge 和 Heavy Cleave 的对白气泡参考游戏原生 `NSpeechBubbleVfx` 与 `scenes/vfx/vfx_speech_bubble.tscn`：复用 `speech_bubble3` 气泡贴图和 HSV 着色，按敌方语音方向镜像，带阴影、逐字飞入、淡入淡出、弹性缩放、轻微旋正与上下浮动；每句约显示 1.9 秒。尺寸按本预览器视口缩放。气泡贴图从本机游戏 PCK 提取到 `assets/ui/speech_bubble3.png`；逐字效果在 `speech_bubble_fly_in.gd` 中按原版 `fly_in` 标签的偏移和时序实现。

预览场景的颈、胸、肩、肘、腕、骨盆、髋、膝和踝位置现在按 `RigStudy.tscn` 的标记坐标换算；关节线使用独立高图层覆盖，避免被角色零件遮住。上臂素材去掉了与躯干重复的肩甲。动作曲线仍是初始近似稿，需在这些关节点对齐后逐招重新摆姿，不能把当前曲线当作最终动作。

在 `RigStudy.tscn` 的 Scene 面板展开 `JointOverlay`，选中 `NeckPivot`、`HipLeft`、`KneeRight` 等 `Marker2D`，用 2D 视口移动工具直接拖动；也可以在 Inspector 修改 `Position`。青色骨骼线会跟随标记实时更新。它们是独立的关节定位点，便于摆位研究。原拼装场景中则可选中 `HeadArt`、`TorsoArt`、`SwordArt` 等 `Sprite2D` 调整素材。

2D 编辑器顶部的 **比例缩放** 按钮会打开项目自带的视口工具。选中单个 `Sprite2D` 后，拖动青色角点即可按同一倍率缩放横纵轴；拖动结束后可用 `Ctrl+Z` 撤销。关闭按钮后恢复 Godot 默认的视口工具。此工具会保留当前 Scale 的 X:Y 比例；若素材已经被拉伸，先在 Inspector 中恢复想要的初始比例再使用。

## 角色比例与关节规划

`assets/concepts/jie_xusheng_anatomy_pose_v1.png` 是当前认可的视觉基准；`jie_xusheng_rig_landmarks.png` 标出颈、肩、肘、腕、骨盆、髋、膝和踝的初始位置。关节点是根据概念图估算的，髋关节被腰甲遮挡，后续需在 Godot 视口中旋转检查并微调。

## 当前素材

- 头、躯干、腰胯、披风、持剑手臂、空手手臂、双腿和武器均已按 `ref_img.png` 重新生成，并替换在 `assets/parts/` 下。
- 原始成对腿素材保留在 `assets/parts/`；当前场景改用 `assets/parts/legs_v2/` 中独立的大腿、小腿靴和腰胯图。近侧与远侧腿分别挂在髋、膝枢轴下，方便逐段拖动和调整动作。它们仍是概念分件，旋转时的遮挡补画和接缝需要继续修整。
- 当前预览的大腿使用绿色布料版本，以贴近认可概念图；四肢素材整体等比放大以改善相对躯干的粗细，关节点位置保持不变，后续可在预览中继续微调。
- 旧版素材备份在仓库忽略目录 `.local/xusheng_images/before_ref_img_redo/`。
- `assets/parts/guding_blade.png` 是为该预览器生成的透明底古锭刀分件。造型参考 FreeKill 安装资源 `packages/maneuvering/image/card/guding_blade.png`，并检索了[古锭刀卡图资料](https://m.baike.com/wikiid/7931501980514788530)；此 PNG 是面向 2D 关节动画重新绘制的独立素材，不是原卡图抠图。
- `assets/parts/sword_upper_arm_clean.png` 与 `assets/parts/free_upper_arm_clean.png` 是移除重复肩甲后的新上臂分件；旧上臂图仍保留作对照。
- Flamethrower 动作以“铁索连环”卡牌提示呈现，不显示喷火图层。

## 限制

Godot 场景使用普通 `Node2D` / `Sprite2D` 骨骼挂点，只用于预览造型、层级和动作方向。机甲骑士使用 Spine 骨骼与图集资源；正式替换需要在兼容的 Spine 工具链中重建骨骼、槽位、网格/权重和动画，再导出游戏可读的资源。当前 Godot 场景已通过 4.5.1 headless 项目启动检查；动作细节仍需在编辑器里逐个检查和调整。
