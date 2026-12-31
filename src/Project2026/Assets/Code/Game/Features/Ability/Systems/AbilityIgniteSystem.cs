using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Ability.Systems
{
    /// <summary>
    /// Sets off the burns in the area of an igniting spell: all the ticks of a whole burn hit at once, multiplied,
    /// however long it has burned already, and the burn is over. The burn itself deals the damage, so the bonuses of its tower count. The cast is finished by
    /// AbilityCastSystem, which runs next.
    /// </summary>
    public class AbilityIgniteSystem : IExecuteSystem
    {
        private const float Rounding = 0.001f;

        private readonly IGroup<GameEntity> _casts;
        private readonly IGroup<GameEntity> _burns;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _castsBuffer = new(8);
        private readonly List<GameEntity> _burnsBuffer = new(124);
        private readonly List<GameEntity> _targetsBuffer = new(LevelBuffers.DefaultCapacity);

        public AbilityIgniteSystem()
        {
            var game = Contexts.sharedInstance.game;

            _casts = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilityCastRequest,
                    GameMatcher.AbilityIgnite,
                    GameMatcher.AbilityRadius,
                    GameMatcher.TargetPoint)
                .NoneOf(
                    GameMatcher.Destructed,
                    GameMatcher.AbilityDelay));

            _burns = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Id,
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.Cooldown,
                    GameMatcher.CombustionCoolDown,
                    GameMatcher.CombustionDuration,
                    GameMatcher.Effect)
                .NoneOf(GameMatcher.Destructed));

            _maps = game.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            if (_casts.count == 0)
                return;

            var map = _maps.GetSingleEntity();

            if (map == null)
                return;

            var arena = map.arena.Value;
            var casts = _casts.GetEntities(_castsBuffer);
            var burns = _burns.GetEntities(_burnsBuffer);
            var targets = LevelBuffers.Fit(_targetsBuffer, arena);

            for (var i = 0; i < casts.Count; i++)
            {
                var cast = casts[i];
                var radius = cast.abilityRadius.Value * TargetService.CellSize;

                AbilityTargetHelper.CollectTargets(cast, arena, cast.targetPoint.Value, radius, targets);

                for (var j = 0; j < targets.Count; j++)
                {
                    var burn = FindBurn(burns, targets[j].id.Value);

                    if (burn != null)
                        SetOff(cast.abilityIgnite, burn, targets[j]);
                }
            }
        }

        private static GameEntity FindBurn(List<GameEntity> burns, int targetId)
        {
            for (var i = 0; i < burns.Count; i++)
            {
                if (burns[i].targetId.Value == targetId && burns[i].duration.Value > 0f)
                    return burns[i];
            }

            return null;
        }

        // One at least.
        private static int TicksOfWholeBurn(float duration, float interval) =>
            interval > 0f ? Mathf.Max(1, Mathf.FloorToInt(duration / interval + Rounding)) : 1;

        private static void SetOff(AbilityIgnite ignite, GameEntity burn, GameEntity target)
        {
            var interval = burn.combustionCoolDown.Value;
            var ticks = TicksOfWholeBurn(burn.combustionDuration.Value, interval);
            var damage = CreateGameEntity.Empty();

            damage.AddOwnerId(burn.id.Value);
            damage.AddTargetId(target.id.Value);
            damage.AddTargetPoint(target.woldPos.Value);
            damage.AddTotalDamage(0);
            damage.AddDamageScale(ticks * ignite.Multiplier);
            damage.isDamageRequest = true;

            // CombustionEffectEndSystem puts the burn out after the damage is dealt; until then it must not tick.
            burn.ReplaceDuration(0f);
            burn.ReplaceCooldown(Mathf.Max(interval, 1f));

            AbilityHitHelper.SpawnEffect(ignite.HitEffect, AbilityTargetHelper.GetBodyCenter(target), TargetService.CellSize);
        }
    }
}
