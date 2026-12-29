using System;

namespace Code.Game.StaticData.Property
{
    /// <summary>Health is the number of hits it takes: every hit removes one point (CountsHitsDamageSystem).</summary>
    [Serializable]
    public class CountsHitsProperty : EntityProperty
    {
        protected override void Add(GameEntity entity) => entity.isCountsHits = true;

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity) => entity.isCountsHits = false;
    }
}
