using Code.Game.Features.Audio;
using Code.Game.Common.Entity;
using Code.Game.Features.Target.Services;
using Code.Game.StaticData.Data;
using Code.Game.StaticData.Property;
using UnityEngine;

namespace Code.Game.Features.Attack
{
    public static class AttackProjectileHelper
    {
        public static float GetArcHeight(float baseArcHeight, float distance) =>
            baseArcHeight * Mathf.Clamp01(distance / 10f);

        public static bool CanFire(GameEntity owner) =>
            owner.hasBeamAttack ? IsTargetInRange(owner) : TryGetShot(owner, out _, out _, out _);

        public static bool TryFire(GameEntity owner)
        {
            if (owner.hasBeamAttack)
            {
                if (!IsTargetInRange(owner))
                    return false;

                BeamHelper.Fire(owner);
                AudioRequests.Play(SoundId.MagicShot);

                return true;
            }

            if (!TryGetShot(owner, out var aimPoint, out var totalDistance, out var dynamicArcHeight))
                return false;

            var firePoint = GetFirePoint(owner);
            var projectile = CreateGameEntity.Empty();

            projectile.AddOwnerId(owner.id.Value);
            projectile.AddTargetId(owner.targetId.Value);
            projectile.AddSpawnPosition(firePoint);
            projectile.AddAttackerPoint(firePoint);
            projectile.AddTeam(owner.team.Value);
            projectile.isMovementAvailable = true;

            foreach (var property in owner.projectile.Value.Properties)
                property.Apply(projectile);

            projectile.AddTargetPoint(aimPoint);
            projectile.AddTotalDistance(totalDistance);
            projectile.ReplaceTrajectoryCurrentArcHeight(dynamicArcHeight);

            // Splash projectiles keep homing, but must never land outside the owner's range circle.
            if (projectile.hasAreaAttack)
                projectile.AddAimRangeLimit(GetRangeOrigin(owner), TargetService.GetPhysicalRange(owner.range.Value));

            AudioRequests.Play(projectile.hasFireDamage || projectile.hasFrostDamage ? SoundId.MagicShot : SoundId.ArrowShot);

            return true;
        }

        private static bool TryGetShot(
            GameEntity owner,
            out Vector3 aimPoint,
            out float totalDistance,
            out float dynamicArcHeight)
        {
            aimPoint = default;
            totalDistance = 0f;
            dynamicArcHeight = 0f;

            if (!owner.hasProjectile || !owner.hasFirePointOffset || !owner.hasWoldPos)
                return false;

            var projSpeed = 0f;
            var baseArcHeight = 0f;

            foreach (var property in owner.projectile.Value.Properties)
            {
                if (property is SpeedProperty speedProperty)
                    projSpeed = speedProperty.Speed;
                else if (property is TrajectoryProperty trajectoryProperty)
                    baseArcHeight = trajectoryProperty.ArcHeight;
            }

            if (projSpeed <= 0f)
                return false;

            var firePoint = GetFirePoint(owner);

            if (!IsTargetInRange(owner))
                return false;

            aimPoint = owner.targetPoint.Value;

            var dx = aimPoint.x - firePoint.x;
            var dy = aimPoint.y - firePoint.y;

            totalDistance = Mathf.Sqrt((dx * dx) + (dy * dy));
            dynamicArcHeight = GetArcHeight(baseArcHeight, totalDistance);

            return true;
        }

        private static bool IsTargetInRange(GameEntity owner)
        {
            if (!owner.hasWoldPos || !owner.hasTargetPoint || !owner.hasRange)
                return false;

            var origin = GetRangeOrigin(owner);
            var target = owner.targetPoint.Value;
            var dx = target.x - origin.x;
            var dy = target.y - origin.y;
            var range = TargetService.GetPhysicalRange(owner.range.Value);

            return (dx * dx) + (dy * dy) <= range * range;
        }

        private static Vector3 GetRangeOrigin(GameEntity owner)
        {
            if (owner.hasAttackerPoint)
                return owner.attackerPoint.Value;

            var origin = owner.woldPos.Value;

            if (owner.hasUnitAnchorPoint)
                origin += owner.unitAnchorPoint.Value;

            return origin;
        }

        private static Vector3 GetFirePoint(GameEntity owner) => owner.woldPos.Value + owner.firePointOffset.Value;
    }
}
