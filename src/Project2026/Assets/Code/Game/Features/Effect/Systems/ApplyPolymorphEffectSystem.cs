using Code.Game.Common.Entity;
using Code.Game.Features.Ability;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// Turns the unit into a pig: it keeps its health, speed and reward, but looks like a pig and does not fight.
    /// The blow it was about to land is called off. A pig hit again stays a pig for the whole time anew.
    /// </summary>
    public class ApplyPolymorphEffectSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _requests;
        private readonly IGroup<GameEntity> _effects;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _requestsBuffer = new(124);
        private readonly List<GameEntity> _effectsBuffer = new(16);

        public ApplyPolymorphEffectSystem()
        {
            var game = Contexts.sharedInstance.game;

            _requests = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.EffectCheckRequest));

            _effects = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.PolymorphDuration,
                    GameMatcher.Effect));

            _maps = game.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            var requests = _requests.GetEntities(_requestsBuffer);

            for (var i = 0; i < requests.Count; i++)
            {
                var source = GetGameEntityById.Get(requests[i].ownerId.Value);
                var target = GetGameEntityById.Get(requests[i].targetId.Value);

                if (source == null || !source.hasPolymorphEffect
                    || target == null || target.isDead || !AbilityTargetHelper.CanPolymorph(target))
                    continue;

                var active = target.isPolymorphDebuff ? ActiveEffect(target.id.Value) : null;

                if (active != null)
                    active.ReplaceDuration(active.polymorphDuration.Value);
                else
                    Create(source, target);
            }
        }

        private void Create(GameEntity source, GameEntity target)
        {
            var effect = CreateGameEntity.Empty();

            effect.AddOwnerId(source.id.Value);
            effect.AddTargetId(target.id.Value);
            effect.isEffect = true;

            foreach (var property in source.polymorphEffect.Value.Properties)
                property.Apply(effect);

            effect.AddDuration(effect.polymorphDuration.Value);

            target.isPolymorphDebuff = true;
            target.isAttacking = false;
            target.isAttackAnimStarted = false;
            target.isHealing = false;

            if (effect.hasPolymorphLook)
                PolymorphLookHelper.Apply(target, effect.polymorphLook, _maps.GetSingleEntity()?.arena.Value);
        }

        private GameEntity ActiveEffect(int targetId)
        {
            // Read anew every time: an effect created for an earlier request of this frame must be found too.
            var effects = _effects.GetEntities(_effectsBuffer);

            for (var i = 0; i < effects.Count; i++)
            {
                if (effects[i].targetId.Value == targetId && !effects[i].isDestructed)
                    return effects[i];
            }

            return null;
        }
    }
}
