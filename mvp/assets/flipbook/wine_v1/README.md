# 喝酒 B 逐帧原画样片

这是整图逐帧动画的首轮样片，也被用于扩展其它动作。它可沿用游戏侧的 Spine 播放接口，但不使用骨骼变形。

- [播放喝酒视频与查看三张源图](index.html)
- [Godot 九段动作预览](../full_set/README.md)
- [生成提示词](prompts.json)
- [逐帧定位与源图校验](frames.json)

喝酒第 1–4 帧已更新为取杯和举杯，不出现酒牌；第 5–12 帧沿用此前选中的 Drink B 续段。源图分别为 `sheet_a.png`、`sheet_b.png`、`sheet_c.png`，未改动原始像素。

`wine.spjson` 与 `wine.atlas` 使用一个静止根骨骼和一个人物插槽，按时间切换十二张完整图。它保留作单动作试验；Godot 默认场景现为 `res://FlipbookStudy.tscn`，展示完整九段整帧动作。

重建此单动作样片：

```powershell
python scripts/build_flipbook_study.py
```

此喝酒样片尚未通过游戏战斗测试。更多路线、限制和来源见仓库的[逐帧动画研究记录](../../../../docs/flipbook-animation-research.md)。
