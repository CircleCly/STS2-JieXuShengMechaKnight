# 机甲骑士动画资源初查

## 资源定位

当前安装包的动画源文件路径为 `res://animations/monsters/mecha_knight/`，该目录包含 Spine 的 `.atlas`、`.png`、`.skel` 及 Godot 导入描述文件；角色资源定义位于 `mecha_knight_skel_data.tres`。游戏 PCK 中也包含 `.godot/imported/` 下的 `.spatlas`、`.ctex`、`.spskel` 导入结果，以及 `res://scenes/creature_visuals/mecha_knight.tscn` 场景。

Godot/Spine 运行时会用骨架数据、图集和纹理渲染角色。后续应核对源数据和导入资源版本，并检查场景引用、动画名、混合时间及事件。

## 已确认信息

- 图集逻辑尺寸为 `1918 × 777`，Spine 图集记录的缩放值为 `0.3`。
- 图集中有身体分层、左右四肢、剑、斩击和喷火装置等 region；例如 `bod_front`、`l arm top`、`r leg bottom`、`sword`、`slash`。
- 角色资源定义设定默认动画混合时间为 `0.05` 秒；受击相关混合含 `hurt → hurt`、`hurt_wound → hurt_wound`，并将 idle 到 hurt 的混合设为 `0.02` 秒。
- The Spine binary contains 9 active animation names: `charge`, `attack_flame`, `wind_up`, `attack_cleave`, `idle_loop`, `idle_loop_wound`, `hurt`, `hurt_wound`, and `die`. Other clips under `_ignore/` appear to be legacy or discarded.
- The four combat clips match the enemy move cycle by name: `charge` (Charge) -> `attack_flame` (Flamethrower) -> `wind_up` (Windup) -> `attack_cleave` (Heavy Cleave), then repeat. This mapping is an inference from the names and published move order; the extracted scene sets `attack_flame` as its preview animation.
- `idle_loop_wound` and `hurt_wound` are wounded-state variants of idle and hurt; `die` is the death clip. No separate victory, spawn, or stun animation name was found in this skeleton.
- The Mecha Knight shield uses a separate skeleton with an `idle_loop` preview. `flame_start`, `flame_end`, `engine_start`, `engine_stop`, `activate_shield`, and `deactivate_shield` are event names, not animation clips.
- ?????????????????`charge`?Charge?? `attack_flame`?Flamethrower?? `wind_up`?Windup?? `attack_cleave`?Heavy Cleave????????????????????????????PCK ???? `attack_flame` ???????
- `idle_loop_wound`?`hurt_wound` ????/?????????????`die` ???????????????? victory?spawn ? stun ????
- ????? Mecha Knight shield ??????????? `idle_loop`?`flame_start`?`flame_end`?`engine_start`?`engine_stop`?`activate_shield`?`deactivate_shield` ????????????
- 角色场景还定义了火焰粒子、材质和 `NMechaKnightVfx` 节点脚本引用；替换外观时要留意这些附属效果和骨骼挂点。

## 文件格式边界

当前 PCK 保留的是 Godot 导入后的 Spine `.spskel`、`.spatlas` 和 `.ctex`，源 `.skel`/`.atlas`/`.png` 本身并未打包进 PCK。`.spatlas` 可读并包含图集 region 信息；`.spskel` 是运行时资源，不能直接当作 Spine 编辑器可读的原始 `.skel`。本机的 `SpineSkeletonDataConverter.exe` 尝试读取 `.spskel` 时因缺少运行时 DLL 启动失败，尚未用它确认骨骼树与动画元数据。

## 首轮提取清单

- `animations/monsters/mecha_knight/**`
- `animations/vfx/vfx_mecha_knight_shield/**`
- `.godot/imported/mecha_knight.*`
- `.godot/imported/mecha_knight_shield.*`
- `images/vfx/fire/mecha_knight_fire_particle.png.import`
- `scenes/creature_visuals/mecha_knight.tscn`

提取副本位于 `.local/mecha_knight_extract/` 并由 `.gitignore` 排除。只跟踪研究笔记、脚本和之后自己制作的素材。
