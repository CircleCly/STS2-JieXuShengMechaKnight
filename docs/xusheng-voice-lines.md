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
- 游戏内：台词气泡走游戏原生意图系统（机甲骑士原有台词会照常触发）；自定义语音播放入游戏需要代码侧（DLL）支持，当前纯视觉 PCK 不含音频逻辑，语音文件暂不进包、不进 git（官方配音有版权风险，要商用/发布先确认授权或改用自录/AI 配音）。
- 本地 FreeKill-release 里只有 `packages/test/audio/death/mouxusheng.mp3`（谋徐盛阵亡），没有界徐盛，不要在那棵树里找了。
