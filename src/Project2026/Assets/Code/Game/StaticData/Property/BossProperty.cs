using System;

namespace Code.Game.StaticData.Property
{
    /// <summary>Marks an enemy as a boss: the Polymorph spell does not work on it.</summary>
    [Serializable]
    public class BossProperty : EntityProperty
    {
        protected override void Add(GameEntity entity) => entity.isBoss = true;

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity) => entity.isBoss = false;
    }
}
