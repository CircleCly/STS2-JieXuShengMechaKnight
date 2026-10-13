# 界徐盛台词与语音映射

经典形象台词（来源：BWiki 移动版/OL 台词页；本地 FreeKill-release 只有标将包，没有界徐盛资源）。

| 游戏动作 | Spine 动画 | 台词（气泡） | 语音文件（定稿） |
| --- | --- | --- | --- |
| 冲刺第一刀 | `charge` | 犯大吴疆土者，盛必击而破之！ | `.local/xusheng_audio/dash_attack.mp3`（即破军1） |
| 跳劈强力一击 | `attack_cleave` | 区区数百魏军，看我一击灭之（整活，沿用） | `.local/xusheng_audio/heavy_attack.mp3`（5.2s 定稿） |
| 蓄力喝酒 | `wind_up` | 无（保留气泡位空） | `.local/xusheng_audio/wine_male.mp3`（军争包酒·男声） |
| 铁索 | `attack_flame` | 无 | `.local/xusheng_audio/chain_male.mp3`（军争包铁索连环·男声） |
| 受击 | `hurt` | 无 | 无 |
| 阵亡 | `die` | 盛只恨，不能再为主公，破敌制胜了。 | `.local/xusheng_audio/die.mp3` |
| 待机 | `idle_loop` | 无 | 无 |

音频来源：破军/阵亡三条来自 BWiki 试听直链（patchwiki mp3），已下载到 `.local/xusheng_audio/`（pojun1/pojun2/die，经校验为有效 MP3，`dash_attack.mp3` 与 pojun1 同文件、`die.mp3` 与阵亡同文件，以动作为名的三个文件为定稿）；酒与铁索连环男女声来自本地 `FreeKill-release/packages/maneuvering/audio/card/{male,female}/{analeptic,iron_chain}.mp3`（开源项目自带卡牌语音，本体男声用 male 版），已拷到 `.local/xusheng_audio/`（chain_male/wine_male，另存 female 版备用）。

## 接入状态与版权

- 预览器气泡：`charge` 显示破军1，`attack_cleave` 显示“一击灭之”，其余动作不显示。气泡保留。
- 游戏内语音：`mod/override/.../xusheng_voice.gd` 随场景实例化，监听 Spine `animation_event` 信号，按事件名播放 `voice/` 下对应 mp3（事件点由 `scripts/build_cutout_spine.py` 写入骨架：charge 0.05s / cleave 0.77s / flame 0.75s / wind_up 0.9s / die 0.1s）。双 PCK 验证确认 5 个事件全部触发、无报错；**游戏内是否出声待实机确认**（走 SFX 总线）。
- 游戏内台词气泡走原生意图系统（机甲骑士原有台词会照常触发）。
- 音频文件不进 git（官方配音有版权风险，要商用/发布先确认授权或改用自录/AI 配音），但打包时从 `.local/xusheng_audio/` 取、随 PCK 安装到游戏（`mod/tools/stage_mod.ps1 -Import` 会自动拷入并导入）。本地 FreeKill-release 里只有 `packages/test/audio/death/mouxusheng.mp3`（谋徐盛阵亡），没有界徐盛。注意：Spine 动画里不要写空 `events` 数组——4.2 运行时遇到会直接崩溃（有事件才写键，见 build_cutout_spine.py）。
