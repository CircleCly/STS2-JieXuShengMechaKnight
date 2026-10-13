using HarmonyLib;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Localization;
using MegaCrit.Sts2.Core.Modding;
using MegaCrit.Sts2.Core.Models.Monsters;
using MegaCrit.Sts2.Core.Nodes.Vfx;

namespace JieXushengMechaKnight;

/// <summary>
/// Shows JieXusheng's lines through the game's native speech bubbles.
/// Loc keys are merged into the live "monsters" table on first use, then
/// fired from Harmony prefixes on MechaKnight's move methods (fire-and-
/// forget: TalkCmd.Play is synchronous, the move continues underneath).
/// </summary>
[ModInitializer("Initialize")]
public static class ModEntry
{
    private static bool _locMerged;

    public static void Initialize()
    {
        var harmony = new Harmony("jiexusheng.mechaknight");
        harmony.PatchAll(typeof(ModEntry).Assembly);
    }

    public static void EnsureLoc()
    {
        if (_locMerged)
        {
            return;
        }
        _locMerged = true;
        LocManager.Instance.GetTable("monsters").MergeWith(new Dictionary<string, string>
        {
            ["MECHA_KNIGHT.moves.CHARGE.speakLine1"] = "犯大吴疆土者，盛必击而破之！",
            ["MECHA_KNIGHT.moves.HEAVY_CLEAVE.speakLine1"] = "区区数百魏军，看我一击灭之！",
        });
    }

    public static void SayCharge(MechaKnight knight)
    {
        EnsureLoc();
        TalkCmd.Play(new LocString("monsters", "MECHA_KNIGHT.moves.CHARGE.speakLine1"), knight.Creature, VfxColor.Blue);
    }

    public static void SayHeavyCleave(MechaKnight knight)
    {
        EnsureLoc();
        TalkCmd.Play(new LocString("monsters", "MECHA_KNIGHT.moves.HEAVY_CLEAVE.speakLine1"), knight.Creature, VfxColor.Blue);
    }

    [HarmonyPatch(typeof(MechaKnight), "ChargeMove")]
    private static class ChargeMovePatch
    {
        private static void Prefix(MechaKnight __instance) => SayCharge(__instance);
    }

    [HarmonyPatch(typeof(MechaKnight), "HeavyCleaveMove")]
    private static class HeavyCleaveMovePatch
    {
        private static void Prefix(MechaKnight __instance) => SayHeavyCleave(__instance);
    }
}
