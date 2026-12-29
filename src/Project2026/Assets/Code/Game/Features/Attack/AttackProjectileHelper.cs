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
            owner.hasBeamAttack || owner.hasChainAttack ? IsTargetInRange(owner) : TryGetShot(owner, out _);

        public static bool TryFire(GameEntity owner)
        {
            if (owner.hasBeamAttack || owner.hasChainAttack)
            {
                if (!IsTargetInRange(owner))
                    return false;

                if (owner.hasBeamAttack)
                    BeamHelper.Fire(owner);
                else
                    ChainAttackHelper.Fire(owner);

                AudioRequests.Play(SoundId.MagicShot);

                return true;
            }

            if (!TryGetShot(owner, out var aimPoint))
                return false;

            var projectile = CreateProjectile(owner, owner.targetId.Value, aimPoint, 0f);

            AudioRequests.Play(projectile.hasFireDamage || projectile.hasFrostDamage ? SoundId.MagicShot : SoundId.ArrowShot);

            return true;
        }

        /// <summary>
        /// One more projectile of the shot <see cref="TryFire"/> just made, at a target already known to be in range.
        /// It leaves <paramref name="sideOffset"/> world units aside of the fire point and makes no sound.
        /// </summary>
        public static void FireExtra(GameEntity owner, int targetId, Vector2 aimPoint, float sideOffset) =>
            CreateProjectile(owner, targetId, aimPoint, sideOffset);

        private static GameEntity CreateProjectile(GameEntity owner, int targetId, Vector3 aimPoint, float sideOffset)
        {
            var firePoint = GetFirePoint(owner);
            firePoint.x += sideOffset;

            GetPath(owner, firePoint, aimPoint, out var totalDistance, out var dynamicArcHeight);

            var projectile = CreateGameEntity.Empty();

            projectile.AddOwnerId(owner.id.Value);
            projectile.AddTargetId(targetId);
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

            return projectile;
        }

        private static bool TryGetShot(GameEntity owner, out Vector3 aimPoint)
        {
            aimPoint = default;

            if (!owner.hasProjectile || !owner.hasFirePointOffset || !owner.hasWoldPos)
                return false;

            var projSpeed = 0f;

            foreach (var property in owner.projectile.Value.Properties)
            {
                if (property is SpeedProperty speedProperty)
                    projSpeed = speedProperty.Speed;
            }

            if (projSpeed <= 0f)
                return false;

            if (!IsTargetInRange(owner))
                return false;

            aimPoint = owner.targetPoint.Value;

            return true;
        }

        private static void GetPath(
            GameEntity owner,
            Vector3 firePoint,
            Vector3 aimPoint,
            out float totalDistance,
            out float dynamicArcHeight)
        {
            var baseArcHeight = 0f;

            foreach (var property in owner.projectile.Value.Properties)
            {
                if (property is TrajectoryProperty trajectoryProperty)
                    baseArcHeight = trajectoryProperty.ArcHeight;
            }

            var dx = aimPoint.x - firePoint.x;
            var dy = aimPoint.y - firePoint.y;

            totalDistance = Mathf.Sqrt((dx * dx) + (dy * dy));
            dynamicArcHeight = GetArcHeight(baseArcHeight, totalDistance);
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
