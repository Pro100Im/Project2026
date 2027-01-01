using Code.Game.Common.Look;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Animator.Systems
{
    // to do
    public class CharacterAnimatorSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _characters;

        private readonly List<GameEntity> _charactersBuffer = new(512);

        public CharacterAnimatorSystem()
        {
            _characters = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                GameMatcher.View,
                GameMatcher.Animator,
                GameMatcher.Unit));
        }

        public void Execute()
        {
            var characters = _characters.GetEntities(_charactersBuffer);

            for (var i = 0; i < characters.Count; i++)
            {
                var character = characters[i];
                var animator = character.animator.Value;
                var stateInfo = animator.GetCurrentAnimatorStateInfo(0);
                var look = (int)(character.hasUnitLook ? character.unitLook.Value : LookDirection.Side);

                if (character.isDead)
                {
                    if (stateInfo.shortNameHash != UnitAnimatorStates.Dead)
                        animator.Play(UnitAnimatorStates.Dead);

                    continue;
                }

                if (character.isBlocking)
                {
                    var blockState = UnitAnimatorStates.Block[look];

                    if (character.isBlockRequest || stateInfo.shortNameHash != blockState)
                        animator.Play(blockState, 0, 0f);

                    if (character.isBlockRequest)
                        character.isBlockRequest = false;

                    continue;
                }

                if (character.isAttacking)
                {
                    // A heal cast has its own state: the Attack* states leave to Idle on exit time.
                    var attackState = (character.isHealing ? UnitAnimatorStates.Heal : UnitAnimatorStates.Attack)[look];

                    if (!character.isAttackAnimStarted)
                    {
                        if (stateInfo.shortNameHash != attackState)
                            animator.Play(attackState, 0, 0f);

                        character.isAttackAnimStarted = true;
                    }

                    continue;
                }

                if (character.isMoving)
                {
                    Loop(animator, stateInfo, UnitAnimatorStates.Run, look);
                    continue;
                }

                if (character.isHitted)
                {
                    continue;
                }

                Loop(animator, stateInfo, UnitAnimatorStates.Idle, look);
            }
        }

        private static void Loop(
            UnityEngine.Animator animator, AnimatorStateInfo stateInfo, int[] states, int look)
        {
            if (stateInfo.shortNameHash == states[look])
                return;

            // A turn goes on with the same step; anything else starts from the first frame.
            if (UnitAnimatorStates.Contains(states, stateInfo.shortNameHash))
                animator.Play(states[look], 0, stateInfo.normalizedTime);
            else
                animator.Play(states[look]);
        }
    }
}