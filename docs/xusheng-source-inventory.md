# 界徐盛素材来源盘点

## 本机 FreeKill 客户端

`E:\Games\FreeKill-v0.5.22\FreeKill-release` 是 FreeKill 客户端发行目录，不包含界徐盛武将包。`packages/` 下只有 `standard`、`maneuvering`、`standard_cards` 和 `test`；其中 `packages/test` 里有测试武将“谋徐盛”（ID `mouxusheng`）及其测试头像/死亡语音，和目标“界徐盛”不是同一份素材。

## 可用的界徐盛参考资源

在公开仓库 [DZDcyj/QSGS-v2-Lua](https://github.com/DZDcyj/QSGS-v2-Lua) 找到界徐盛。此仓库的角色内部 ID 是 `JieXusheng`，角色脚本定义在 `extensions/ExpansionPackage.lua`，中文名/称号见 `lang/zh_CN/Package/ExpansionPackage.lua`。角色列表把它列在“扩展武将包”下。仓库快照 commit：`fc965f7`。

我把该仓库浅克隆到项目忽略目录 `.local/ref_qsgs_v2/` 供本机查阅，下面列出本次匹配到的素材：

| 内容 | 路径（相对 `.local/ref_qsgs_v2/`） | 数量/规格 |
|---|---|---|
| 基础头像/卡图 | `image/generals/card/JieXusheng.jpg` | 1 张，80,648 B |
| 基础人物图 | `image/fullskin/generals/full/JieXusheng.png` | 1 张，250 × 292，139,589 B |
| 皮肤卡图 | `image/heroskin/generals/card/JieXusheng_1.jpg` 到 `_4.jpg` | 4 张，每张 200 × 290 |
| 皮肤人物图 | `image/heroskin/fullskin/generals/full/JieXusheng_1.png` 到 `_4.png` | 4 张，每张 250 × 292 |
| 基础技能语音 | `audio/skill/JieXusheng.ogg` | 1 个 OGG |
| 皮肤技能/阵亡语音 | `image/heroskin/audio/JieXusheng_1/` 到 `_4/` | 每款 2 条 `LuaPojun` 技能语音、1 条阵亡语音，共 12 个 OGG |
| 语音台词映射 | `image/heroskin/lang/zh_CN/Audio/StandardGeneralPackageLines.lua` | 皮肤 1–4 的技能与阵亡台词 |

基础人物图是标准红巾、金甲造型；皮肤 1 是挥刀战斗画面，皮肤 2 是微笑近景，皮肤 3 是暗色沉稳造型，皮肤 4 是火焰战斗画面。名称只编号为 `_1` 到 `_4`，源码没有提供对应的商城皮肤标题。

## 对 STS2 替换的适用性

这里找到的是静态栅格图和语音，没有 Spine 骨架、分层素材、动画或人物专属粒子/动态皮肤特效。低分辨率人物图适合作为构图/配色参考或占位测试，不适合直接切成部件来做顺滑骨骼动画；下一步可用它们定外观方向，再画/制作适配机甲骑士骨架的分层资产。

Gitee 上的官方 `Qsgs-Fans/standard_ex` 当前快照中没有界徐盛，所以这批文件是另一个公开三国杀 Lua 仓库的参考素材，并非本机 FreeKill 安装包内资源。该仓库没有发现 LICENSE 文件；不要把这些图像或语音直接提交进本 Mod 仓库或公开发布包，除非先确认相应素材的使用授权。
