using Code.Game.Common.Entity;
using Code.Game.Common.Time;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Code.Game.Features.Tower;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Attack.Systems
{
    /// <summary>
    /// Drives the beams of the towers: a beam follows its target and hits it every TickInterval, each hit in a row
    /// stronger than the last (x1 up to MaxScale). When the target dies or leaves the range the beam jumps to the
    /// closest enemy it can reach and builds up anew; with nobody to burn it goes out.
    /// A beam with AreaAttack hits everyone in that radius around its target, one with ChillEffect also chills them.
    /// A ray (BeamAttack.Pierce) hits everyone on its line once and then burns out in place.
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
        private readonly IGroup<GameEntity> _options;
        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);
        private readonly List<GameEntity> _optionsBuffer = new(8);
        private readonly List<AreaHit> _hits = new(LevelBuffers.DefaultCapacity);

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
            _options = TowerPrice.Options(game);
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

            _options.GetEntities(_optionsBuffer);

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

            if (attack.Pierce > 0f)
                return BurnRay(entity, tower, arena);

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
                Hit(entity, tower, arena, hitPoint, maxTicks);
                beam.Hits++;
            }

            return true;
        }

        private bool BurnRay(GameEntity entity, GameEntity tower, LevelArena arena)
        {
            var attack = tower.beamAttack;
            var beam = entity.beam;

            if (beam.Age >= attack.Duration)
                return false;

            if (beam.Hits == 0)
            {
                var rangeCenter = (Vector2)TargetService.GetAttackOrigin(tower);
                var range = TargetService.GetPhysicalRange(tower.range.Value);

                beam.To = BeamHelper.GetRayEnd(beam.From, AimRay(entity, tower, rangeCenter, range), rangeCenter, range);

                AreaHitHelper.CollectLine(arena, tower.team.Value, tower.id.Value, beam.From, beam.To, attack.Pierce, LevelBuffers.Fit(_hits, arena));

                for (var i = 0; i < _hits.Count; i++)
                    HitUnit(entity, tower, _hits[i].UnitId, _hits[i].Point, 1f, false);

                beam.Hits = 1;
            }

            beam.Age += _timeService.DeltaTime;

            return true;
        }

        // Through the middle of the target: the edge of a body right beside the tower would turn the ray away from it.
        private static Vector2 AimRay(GameEntity entity, GameEntity tower, Vector2 rangeCenter, float range)
        {
            var target = GetGameEntityById.Get(entity.targetId.Value);

            if (!TargetService.IsValidCombatTarget(target, tower.team.Value))
                return entity.beam.To;

            var center = TargetService.GetBodyCenter(target);

            return (center - rangeCenter).sqrMagnitude <= range * range ? center : entity.beam.To;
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

        private void Hit(GameEntity entity, GameEntity tower, LevelArena arena, Vector2 hitPoint, int maxTicks)
        {
            var beam = entity.beam;
            var growth = maxTicks > 1 ? Mathf.Clamp01(beam.HitsInRow / (maxTicks - 1f)) : 1f;
            var scale = Mathf.Lerp(1f, tower.beamAttack.MaxScale, growth);
            var silent = beam.HitsInRow % HitsPerReaction != 0;

            if (entity.hasAreaAttack)
                HitArea(entity, tower, arena, hitPoint, scale, silent);
            else
                HitUnit(entity, tower, entity.targetId.Value, hitPoint, scale, silent);

            beam.HitsInRow++;
        }

        private void HitArea(GameEntity entity, GameEntity tower, LevelArena arena, Vector2 center, float scale, bool silent)
        {
            // AreaAttack is configured in cells, like that of a projectile.
            var radius = entity.areaAttack.Value * AreaHitHelper.RadiusScale(tower, _optionsBuffer) * arena.CellSize;

            // One burst per target: it shows the area the beam reaches.
            if (entity.beam.HitsInRow == 0)
                AreaHitHelper.CreateImpactEffect(tower.id.Value, center, radius);

            AreaHitHelper.Collect(arena, tower.team.Value, tower.id.Value, center, radius, LevelBuffers.Fit(_hits, arena));

            for (var i = 0; i < _hits.Count; i++)
                HitUnit(entity, tower, _hits[i].UnitId, _hits[i].Point, scale, silent);
        }

        private static void HitUnit(GameEntity entity, GameEntity tower, int targetId, Vector2 point, float scale, bool silent)
        {
            var damage = CreateGameEntity.Empty();

            damage.AddOwnerId(tower.id.Value);
            damage.AddTargetId(targetId);
            damage.AddTargetPoint(point);
            damage.AddTotalDamage(0);
            damage.AddDamageScale(scale);
            damage.isDamageRequest = true;
            damage.isNoHitReaction = silent;
            damage.isAreaDamage = entity.hasAreaAttack || tower.beamAttack.Pierce > 0f;
            damage.isDamageEffectRequest = tower.beamAttack.Pierce > 0f; // a ray marks everyone it went through

            if (entity.hasChillEffect || entity.hasBlindEffect)
                AreaHitHelper.CreateEffectCheck(entity.id.Value, targetId, point);
        }
    }
}
