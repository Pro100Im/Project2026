using Code.Game.Common.Entity;
using Code.Game.Common.Time;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Ability.Systems
{
    /// <summary>
    /// Moves the chains on: every JumpDelay the hit jumps from the last unit to the closest one within JumpRadius that
    /// this cast has not hit yet, weaker each time. The chain ends when there is nobody to jump to or it has hit MaxTargets.
    /// </summary>
    public class AbilityChainSystem : IExecuteSystem
    {
        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _chains;
        private readonly IGroup<GameEntity> _maps;
        private readonly List<GameEntity> _buffer = new(8);

        public AbilityChainSystem(ITimeService timeService)
        {
            _timeService = timeService;

            var game = Contexts.sharedInstance.game;

            _chains = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilityChain,
                    GameMatcher.AbilityChainState,
                    GameMatcher.Id)
                .NoneOf(GameMatcher.Destructed));

            _maps = game.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            if (_chains.count == 0)
                return;

            var map = _maps.GetSingleEntity();

            if (map == null)
                return;

            var arena = map.arena.Value;
            var chains = _chains.GetEntities(_buffer);

            for (var i = 0; i < chains.Count; i++)
            {
                if (!Advance(chains[i], arena))
                    chains[i].isDestructed = true;
            }
        }

        // False when the chain is over. One jump a frame at most: the damage of the last one is dealt later in the frame.
        private bool Advance(GameEntity cast, LevelArena arena)
        {
            var chain = cast.abilityChain;
            var state = cast.abilityChainState;

            if (state.HitIds.Length >= Mathf.Min(chain.MaxTargets, state.HitIds.Capacity))
                return false;

            // The tower of the chain is gone: there is nobody to deal the damage.
            if (cast.hasOwnerId && GetGameEntityById.Get(cast.ownerId.Value) == null)
                return false;

            // The chain goes on from where the last unit is now, or from where it was seen last.
            var last = GetGameEntityById.Get(state.LastTargetId);

            if (last != null && !last.isDead && last.hasWoldPos)
                state.LastPoint = AbilityTargetHelper.GetBodyCenter(last);

            state.Timer += _timeService.DeltaTime;

            if (state.Timer < chain.JumpDelay)
                return true;

            state.Timer -= chain.JumpDelay;

            var radius = chain.JumpRadius * TargetService.CellSize;
            var target = AbilityTargetHelper.FindNextInChain(cast, arena, state.LastPoint, radius, state.HitIds);

            if (target == null)
                return false;

            var point = AbilityTargetHelper.GetBodyCenter(target);
            var scale = Mathf.Pow(1f - chain.Falloff, state.HitIds.Length);

            CreateGameEntity.Empty().AddChainArc(state.LastPoint, point, 0f, target.id.Value);
            AbilityHitHelper.SpawnEffect(chain.HitEffect, point, TargetService.CellSize);
            AbilityHitHelper.Hit(cast, target, scale);

            state.HitIds.Add(target.id.Value);
            state.LastTargetId = target.id.Value;
            state.LastPoint = point;

            return true;
        }
    }
}
