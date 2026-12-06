using System;

namespace Code.Game.StaticData.Property
{
    /// <summary>Lets a healer pick itself as a heal target.</summary>
    [Serializable]
    public class SelfHealProperty : EntityProperty
    {
        protected override void Add(GameEntity entity) => entity.isSelfHeal = true;

        protected override void Replace(GameEntity entity) => entity.isSelfHeal = true;

        protected override void Remove(GameEntity entity) => entity.isSelfHeal = false;
    }
}
