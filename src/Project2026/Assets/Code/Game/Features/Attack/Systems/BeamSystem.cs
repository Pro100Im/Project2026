using Code.Game.Common.Entity;
using Code.Game.Common.Time;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Attack.Systems
{
    /// <summary>
    /// Drives the beams of the towers: a beam follows its target and hits it every TickInterval, each hit in a row
    /// stronger than the last (x1 up to MaxScale). When the target dies or leaves the range the beam jumps to the
    /// closest enemy it can reach and builds up anew; with nobody to burn it goes out.
    /// </summary>
    public class BeamSystem : IExecuteSystem
    {
        // The edge of the range is a bit wider for a beam that already burns, so it does not flicker on the border.
        private const float HoldRangeScale = 1.1f;

        // A target that flashed white on every hit of the beam would stay white.
        private const int HitsPerReaction = 3;

        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _beams;
        private readonly IGroup<GameEntity> _maps;
        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public BeamSystem(ITimeService timeService)
        {
            _timeService = timeService;

            var game = Contexts.sharedInstance.game;

            _beams = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Beam,
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId));

            _maps = game.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            if (_beams.count == 0)
                return;

            var map = _maps.GetSingleEntity();

            if (map == null)
                return;

            var arena = map.arena.Value;
            var beams = _beams.GetEntities(_buffer);

            for (var i = 0; i < beams.Count; i++)
            {
                var beam = beams[i];

                if (!beam.isDestructed && !Burn(beam, arena))
                    beam.isDestructed = true;
            }
        }

        private bool Burn(GameEntity entity, LevelArena arena)
        {
            var tower = GetGameEntityById.Get(entity.ownerId.Value);

            if (tower == null || tower.isDead || !tower.hasBeamAttack || !tower.hasTeam || !tower.hasRange || !tower.hasWoldPos)
                return false;

            // Read from the tower every frame: an upgrade in the middle of the beam counts at once.
            var attack = tower.beamAttack;
            var beam = entity.beam;

            if (beam.Age >= attack.Duration || !TryAim(entity, tower, arena, out var hitPoint))
                return false;

            BeamHelper.FaceTarget(tower, hitPoint);

            beam.From = BeamHelper.GetOrigin(tower);
            beam.To = hitPoint;
            entity.ReplaceSpawnPosition(hitPoint);

            var interval = Mathf.Max(0.02f, attack.TickInterval);
            var maxTicks = Mathf.Max(1, Mathf.RoundToInt(attack.Duration / interval));

            beam.Age += _timeService.DeltaTime;

            // The first hit lands at once; a long frame makes up for the hits it skipped.
            while (beam.Hits < maxTicks && beam.Hits * interval <= beam.Age)
            {
                Hit(entity, tower, hitPoint, maxTicks);
                beam.Hits++;
            }

            return true;
        }

        private static bool TryAim(GameEntity entity, GameEntity tower, LevelArena arena, out Vector2 hitPoint)
        {
            var origin = TargetService.GetAttackOrigin(tower);
            var target = GetGameEntityById.Get(entity.targetId.Value);

            if (TargetService.IsValidCombatTarget(target, tower.team.Value))
            {
                hitPoint = TargetService.GetImpactPoint(target, arena, origin);

                var hold = TargetService.GetPhysicalRange(tower.range.Value) * HoldRangeScale;

                if ((hitPoint - (Vector2)origin).sqrMagnitude <= hold * hold)
                    return true;
            }

            hitPoint = default;

            var nextId = TargetService.FindClosestShootableTarget(tower, arena);

            if (nextId == -1)
                return false;

            entity.ReplaceTargetId(nextId);
            entity.beam.HitsInRow = 0;
            hitPoint = TargetService.GetImpactPoint(GetGameEntityById.Get(nextId), arena, origin);

            return true;
        }

        private static void Hit(GameEntity entity, GameEntity tower, Vector2 hitPoint, int maxTicks)
        {
            var beam = entity.beam;
            var growth = maxTicks > 1 ? Mathf.Clamp01(beam.HitsInRow / (maxTicks - 1f)) : 1f;
            var damage = CreateGameEntity.Empty();

            damage.AddOwnerId(tower.id.Value);
            damage.AddTargetId(entity.targetId.Value);
            damage.AddTargetPoint(hitPoint);
            damage.AddTotalDamage(0);
            damage.AddDamageScale(Mathf.Lerp(1f, tower.beamAttack.MaxScale, growth));
            damage.isDamageRequest = true;
            damage.isNoHitReaction = beam.HitsInRow % HitsPerReaction != 0;

            beam.HitsInRow++;
        }
    }
}
