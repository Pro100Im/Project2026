using Entitas;

namespace Code.Game.Features.Enemy
{
    [Game] public class EnemyComponent : IComponent { }

    // A boss: spells that change what an enemy is (PolymorphEffect) do not work on it.
    [Game] public class Boss : IComponent { }

    // Which bestiary entry the enemy opens when it dies. Enemies without a kind are not in the book.
    [Game] public class EnemyKindComponent : IComponent { public EnemyKind Value; }

    // Saved in the player's profile by name: renaming a kind closes its page for existing players.
    public enum EnemyKind
    {
        None = 0,
        Gnome = 1,
        Thief = 2,
        Pig = 3,
        TorchGoblin = 4,
        SpearGoblin = 5,
        PigRider = 6,
        HexShaman = 7,
        Gnoll = 8,
        Skull = 9,
        Snake = 10,
        Spider = 11,
        Lizard = 12,
        Turtle = 13,
        Bear = 14,
        PaddleShark = 15,
        HarpoonShark = 16,
        BombFish = 17,
        Panda = 18,
        Minotaur = 19,
        Troll = 20
    }
}
