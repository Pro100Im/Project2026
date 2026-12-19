using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// Sprite animation of a tower, driven by its attack (TowerAnimationSystem):
    /// Idle loops while there is nothing to shoot, Windup plays over the attack duration and ends on the shot,
    /// Shot plays right after it, Recharge is spread over the rest of the cooldown (burnt out → ready again).
    /// An empty clip is skipped. A tower without art yet lists its one sprite in every clip.
    /// </summary>
    [Serializable]
    public class TowerAnimationProperty : EntityProperty
    {
        [field: SerializeField] public Sprite[] Idle { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public Sprite[] Windup { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public Sprite[] Shot { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public Sprite[] Recharge { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public float IdleFps { get; private set; } = 8f;
        [field: SerializeField] public float ShotFps { get; private set; } = 14f;

        protected override void Add(GameEntity entity) =>
            entity.ReplaceTowerAnim(Idle, Windup, Shot, Recharge, IdleFps, ShotFps);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasTowerAnim)
                entity.RemoveTowerAnim();
        }
    }
}
