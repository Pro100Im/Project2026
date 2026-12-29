using Code.Game.Common.Entity;
using Code.Game.Features.Ability;
using Code.Game.Features.Target.Services;
using Code.Infrastructure.Identifiers;
using Unity.Collections;
using UnityEngine;

namespace Code.Game.Features.Attack
{
    public static class ChainAttackHelper
    {
        /// <summary>Hits the tower's current target; the rest of the chain is led by AbilityChainSystem.</summary>
        public static void Fire(GameEntity owner)
        {
            var attack = owner.chainAttack;
            var target = GetGameEntityById.Get(owner.targetId.Value);
            var from = (Vector2)owner.woldPos.Value + attack.Offset;
            var point = AbilityTargetHelper.GetBodyCenter(target);
            var hitIds = new FixedList64Bytes<int>();

            hitIds.Add(target.id.Value);

            var chain = CreateGameEntity.Empty();

            chain.AddId(EntityIdentifier.Next()); // the source of effect requests is looked up by id
            chain.AddOwnerId(owner.id.Value);
            chain.AddTeam(owner.team.Value);
            chain.AddAbilityTargetFilter(AbilityTargetType.Enemies);
            chain.AddAbilityChain(attack.MaxTargets, attack.JumpRadius, attack.JumpDelay, attack.Falloff, attack.HitEffect);
            chain.AddAbilityChainState(0f, target.id.Value, point, hitIds);

            // The chain is the source of the debuff, like a projectile.
            if (owner.hasShockEffect)
                chain.AddShockEffect(owner.shockEffect.Value);

            CreateGameEntity.Empty().AddChainArc(from, point, 0f, target.id.Value);
            AbilityHitHelper.SpawnEffect(attack.HitEffect, point, TargetService.CellSize);
            AbilityHitHelper.Hit(chain, target);
        }
    }
}
