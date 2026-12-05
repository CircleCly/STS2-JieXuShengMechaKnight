"""Define the frame ranges and transitions for the Blender and Godot study."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Clip:
    label: str
    start: int
    count: int
    start_guard: str = "idle_loop"
    return_to: str | None = None
    loop: bool = False
    hold_from: int | None = None

    @property
    def end_guard(self):
        return self.start_guard if self.loop else self.return_to


CLIPS = {
    "idle_loop": Clip("待机", 1, 72, loop=True),
    "wind_up": Clip("喝酒", 101, 92, return_to="idle_loop_wound"),
    "attack_cleave": Clip("双手跳劈", 221, 87, start_guard="idle_loop_wound", return_to="idle_loop"),
    "charge": Clip("冲刺", 341, 43, return_to="idle_loop"),
    "attack_flame": Clip("火攻", 411, 75, return_to="idle_loop"),
    "hurt": Clip("受伤", 511, 35, return_to="idle_loop"),
    "hurt_wound": Clip("重创", 571, 41, return_to="idle_loop_wound"),
    "die": Clip("死亡", 641, 81, start_guard="idle_loop_wound", hold_from=65),
    "idle_loop_wound": Clip("蓄力", 751, 72, start_guard="idle_loop_wound", loop=True),
}
