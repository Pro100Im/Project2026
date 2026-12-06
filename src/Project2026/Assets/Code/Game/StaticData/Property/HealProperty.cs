using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class HealProperty : EntityProperty
    {
        [field: SerializeField] public int Amount { get; private set; }
        [field: SerializeField] public float Range { get; private set; }
        [field: SerializeField] public float DetectionRange { get; private set; }
        [field: SerializeField] public float Cooldown { get; private set; } = 2f;
        [field: SerializeField] public float Duration { get; private set; }
        [field: SerializeField] public EntityConfig Effect { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (entity.isHealer)
                return;

            entity.isHealer = true;
            entity.AddHealAmount(Amount);
            entity.AddHealRange(Range);
            entity.AddHealDetectionRange(DetectionRange > 0f ? DetectionRange : Range);
            entity.AddHealCooldown(Cooldown);
            entity.AddHealDuration(Duration);

            if (Effect != null)
                entity.AddHealEffect(Effect);

            entity.isHealAvailable = true;
        }

        protected override void Remove(GameEntity entity)
        {
            if (!entity.isHealer)
                return;

            entity.isHealer = false;
            entity.RemoveHealAmount();
            entity.RemoveHealRange();
            entity.RemoveHealDetectionRange();
            entity.RemoveHealCooldown();
            entity.RemoveHealDuration();

            if (entity.hasHealEffect)
                entity.RemoveHealEffect();

            entity.isHealAvailable = false;
        }

        protected override void Replace(GameEntity entity)
        {
            if (!entity.isHealer)
                return;

            entity.ReplaceHealAmount(Amount);
            entity.ReplaceHealRange(Range);
            entity.ReplaceHealDetectionRange(DetectionRange > 0f ? DetectionRange : Range);
            entity.ReplaceHealCooldown(Cooldown);
            entity.ReplaceHealDuration(Duration);

            if (Effect != null)
                entity.ReplaceHealEffect(Effect);
        }
    }
}
