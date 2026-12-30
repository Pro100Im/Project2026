using Code.Game.Common.Entity;
using Code.Game.Features.Ability;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// Turns the pig back when its time is over. One that died as a pig stays a pig until its body goes; then Cleanup
    /// gives the view its own look back, before GameDestructedViewSystem returns it to the pool.
    /// Runs before ApplyPolymorphEffectSystem: an effect that ends in the frame of a new hit must not take the new one with it.
    /// </summary>
    public class PolymorphEffectEndSystem : IExecuteSystem, ICleanupSystem
    {
        private readonly IGroup<GameEntity> _effects;
        private readonly IGroup<GameEntity> _leaving;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _buffer = new(16);

        public PolymorphEffectEndSystem()
        {
            var game = Contexts.sharedInstance.game;

            _effects = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.PolymorphDuration,
                    GameMatcher.Effect));

            _leaving = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.PolymorphOrigin,
                    GameMatcher.Destructed));

            _maps = game.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            var effects = _effects.GetEntities(_buffer);

            for (var i = 0; i < effects.Count; i++)
            {
                var effect = effects[i];

                if (effect.isDestructed)
                    continue;

                var target = GetGameEntityById.Get(effect.targetId.Value);
                var alive = target != null && !target.isDead;

                if (alive && effect.duration.Value > 0)
                    continue;

                if (target != null)
                    target.isPolymorphDebuff = false;

                if (alive)
                    TurnBack(effect, target);

                effect.isDestructed = true;
            }
        }

        public void Cleanup()
        {
            var leaving = _leaving.GetEntities(_buffer);

            for (var i = 0; i < leaving.Count; i++)
                PolymorphLookHelper.Restore(leaving[i], null);
        }

        private void TurnBack(GameEntity effect, GameEntity target)
        {
            PolymorphLookHelper.Restore(target, _maps.GetSingleEntity()?.arena.Value);

            if (effect.hasPolymorphLook && target.hasWoldPos)
                AbilityHitHelper.SpawnEffect(effect.polymorphLook.EndEffect, AbilityTargetHelper.GetBodyCenter(target), TargetService.CellSize);
        }
    }
}
