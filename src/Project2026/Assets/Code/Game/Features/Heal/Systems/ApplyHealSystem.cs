using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Heal.Systems
{
    /// <summary>
    /// Restores health from heal requests (never above MaxHealth), shows the healed amount as a floating number
    /// and spawns the healer's heal effect on the target. The HP bar follows CurrentHealth on its own.
    /// </summary>
    public class ApplyHealSystem : IExecuteSystem
    {
        private readonly FloatingTextConfig _config;
        private readonly IGroup<GameEntity> _requests;
        private readonly List<GameEntity> _buffer = new(86);

        public ApplyHealSystem(FloatingTextConfig config)
        {
            _config = config;
            _requests = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.HealRequest,
                    GameMatcher.HealTargetId,
                    GameMatcher.HealAmount));
        }

        public void Execute()
        {
            var requests = _requests.GetEntities(_buffer);

            for (var i = 0; i < requests.Count; i++)
            {
                var request = requests[i];

                if (request.isDestructed)
                    continue;

                request.isDestructed = true;

                var target = GetGameEntityById.Get(request.healTargetId.Value);

                if (target == null || target.isDead || !target.hasCurrentHealth || !target.hasMaxHealth)
                    continue;

                var current = target.currentHealth.Value;

                if (current <= 0)
                    continue;

                var healed = Mathf.Min(target.maxHealth.Value, current + request.healAmount.Value) - current;

                if (healed <= 0)
                    continue;

                target.ReplaceCurrentHealth(current + healed);

                if (!target.hasWoldPos)
                    continue;

                CreateFloatingText(target, healed);
                CreateEffect(request, target);
            }
        }

        private void CreateFloatingText(GameEntity target, int healed)
        {
            if (_config == null || _config.Text == null || _config.Text.Properties == null)
                return;

            var pos = target.woldPos.Value + _config.SpawnOffset;
            pos.x += Random.Range(-_config.SpawnOffsetRangeX, _config.SpawnOffsetRangeX);

            var text = CreateGameEntity.Empty();

            text.AddFloatingText(healed);
            text.AddFloatingTextColor(_config.HealColor);
            text.isHealFloatingText = true;
            text.AddSpawnPosition(pos);
            text.AddFloatingTextAge(0f); // drawn by FloatingTextRenderSystem (batched), no view

            for (var i = 0; i < _config.Text.Properties.Length; i++)
                _config.Text.Properties[i].Apply(text);
        }

        private static void CreateEffect(GameEntity request, GameEntity target)
        {
            var owner = request.hasOwnerId ? GetGameEntityById.Get(request.ownerId.Value) : null;

            if (owner == null || !owner.hasHealEffect || owner.healEffect.Value == null)
                return;

            var effect = CreateGameEntity.Empty();

            effect.AddSpawnPosition(target.woldPos.Value);

            var properties = owner.healEffect.Value.Properties;

            for (var i = 0; i < properties.Length; i++)
                properties[i].Apply(effect);
        }
    }
}
