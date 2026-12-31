using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Assets.Code.Game.Features.Debaffs.Systems
{
    public class CombustionSystem : IExecuteSystem
    {
        // The last tick falls on the very end of the burn; the two timers may differ by a rounding error there.
        private const float SameTime = 0.001f;

        private readonly IGroup<GameEntity> _effects;

        private readonly List<GameEntity> _effectsBuffer = new(256);

        public CombustionSystem()
        {
            _effects = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Id,
                    GameMatcher.TargetId,
                    GameMatcher.Cooldown,
                    GameMatcher.CombustionCoolDown,
                    GameMatcher.Effect));
        }

        public void Execute()
        {
            var effects = _effects.GetEntities(_effectsBuffer);

            // To do stacking of slowing down effects.
            for (var i = 0; i < effects.Count; i++)
            {
                var effect = effects[i];

                var ending = effect.hasDuration && effect.duration.Value <= 0f;

                if (effect.cooldown.Value > (ending ? SameTime : 0f))
                    continue;

                var targetEntity = GetGameEntityById.Get(effect.targetId.Value);

                if (targetEntity != null && !targetEntity.isDead && targetEntity.isCombustionDebuff)
                {
                    var damage = CreateGameEntity.Empty();

                    damage.AddOwnerId(effect.id.Value);
                    damage.AddTargetId(effect.targetId.Value);
                    damage.AddTargetPoint(targetEntity.woldPos.Value);
                    damage.AddTotalDamage(0);
                    damage.isDamageRequest = true;

                    // The time the frame ran over counts towards the next tick, else the last one comes after the end of the burn.
                    effect.ReplaceCooldown(effect.cooldown.Value + effect.combustionCoolDown.Value);
                }
            }
        }
    }
}