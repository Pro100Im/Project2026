using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>Coins spill out of the entity's spawn position (kill reward), see CoinBurstRenderSystem.</summary>
    [Serializable]
    public class CoinBurstProperty : EntityProperty
    {
        [field: SerializeField, Min(1)] public int Count { get; private set; } = 4;

        protected override void Add(GameEntity entity)
        {
            if (entity.hasCoinBurst)
                return;

            entity.AddCoinBurst(Count, UnityEngine.Random.Range(1, int.MaxValue));
            entity.AddCoinBurstAge(0f);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasCoinBurst)
                entity.RemoveCoinBurst();

            if (entity.hasCoinBurstAge)
                entity.RemoveCoinBurstAge();
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasCoinBurst)
                entity.ReplaceCoinBurst(Count, entity.coinBurst.Seed);
        }
    }
}
