using System;

namespace Code.Game.StaticData.Research
{
    /// <summary>Owned node: <see cref="Value"/> (0..1) more chance that a wave brings one extra pig.</summary>
    [Serializable]
    public class BonusPigResearchEffect : ResearchEffect
    {
        public float Value;

        public override void ApplyTown(TownEntity node) => node.AddResearchPigBonus(Value);

        public override void ApplyGame(GameEntity node) => node.AddResearchPigBonus(Value);
    }
}
