using System;

namespace Code.Game.StaticData.Property
{
    /// <summary>The spell hits one unit in its radius, the closest to the point of the cast.</summary>
    [Serializable]
    public class AbilitySingleTargetProperty : EntityProperty
    {
        protected override void Add(GameEntity entity) => entity.isAbilitySingleTarget = true;

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity) => entity.isAbilitySingleTarget = false;
    }
}
