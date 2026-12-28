using Code.Game.StaticData.Configs;
using Entitas;

namespace Code.Game.Features.Rewards
{
    [Game] [Meta] public struct Reward : IComponent { public EntityConfig Value; }
    [Game] public class TownGoldReward : IComponent { public int Value; }
    [Game] public class BattleTownGold : IComponent { public int Value; }
    [Game] public class BattleTownRewardsApplied : IComponent { }

    /// <summary>
    /// Coins (Count), pieces of meat (MealCount) and mana potions (ManaCount) spilling out at SpawnPosition. They have no state of their own:
    /// CoinBurstRenderSystem works out where each one is from Seed, its index and CoinBurstAge.
    /// </summary>
    [Game] public class CoinBurst : IComponent { public int Count; public int MealCount; public int ManaCount; public int Seed; }

    /// <summary>Seconds since the coins spilled. Render data, mutated in place.</summary>
    [Game] public class CoinBurstAge : IComponent { public float Value; }
}
