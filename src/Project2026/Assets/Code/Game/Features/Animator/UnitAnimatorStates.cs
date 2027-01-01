using Code.Game.Common.Look;

namespace Code.Game.Features.Animator
{
    /// <summary>States of BaseCharacterAnim.controller. Every action has one for each <see cref="LookDirection"/>.</summary>
    public static class UnitAnimatorStates
    {
        public static readonly int Dead = UnityEngine.Animator.StringToHash("Dead");

        public static readonly int[] Idle = Hashes("Idle", "IdleDown", "IdleUp");
        public static readonly int[] Run = Hashes("Run", "RunDown", "RunUp");
        public static readonly int[] Block = Hashes("Block", "BlockDown", "BlockUp");
        public static readonly int[] Attack = Hashes("AttackRight", "AttackDown", "AttackUp");
        public static readonly int[] Heal = Hashes("Heal", "HealDown", "HealUp");

        public static bool Contains(int[] states, int hash) =>
            states[0] == hash || states[1] == hash || states[2] == hash;

        private static int[] Hashes(string side, string down, string up) => new[]
        {
            UnityEngine.Animator.StringToHash(side),
            UnityEngine.Animator.StringToHash(down),
            UnityEngine.Animator.StringToHash(up)
        };
    }
}
