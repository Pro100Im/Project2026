using System;

namespace Code.Game.StaticData.Research
{
    /// <summary>Owned node: <see cref="Value"/> (0..1) more chance per level that a paladin's blow stuns.</summary>
    [Serializable]
    public class PaladinStunResearchEffect : ResearchEffect
    {
        public float Value;

        public override void ApplyTown(TownEntity node) => node.AddResearchStunBonus(Value);

        public override void ApplyGame(GameEntity node) => node.AddResearchStunBonus(Value);
    }
}
