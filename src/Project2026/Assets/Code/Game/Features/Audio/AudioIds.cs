namespace Code.Game.Features.Audio
{
    /// <summary>Sound effects. The values index fixed-size arrays in the audio systems: append, never reorder.</summary>
    public enum SoundId
    {
        ArrowShot,
        MagicShot,
        Hit,
        Explosion,
        MeleeHit,
        EnemyDeath,
        CastleHit,
        TowerBuild,
        TowerUpgrade,
        Gold,
        WaveStart,
        AbilityCast,
        UiClick,
        Victory,
        Defeat,
        Meal,
        Mana,
    }

    public enum MusicId
    {
        None,
        Menu,
        Town,
        Battle,
    }

    public static class AudioIds
    {
        public static readonly int SoundCount = System.Enum.GetValues(typeof(SoundId)).Length;
        public static readonly int MusicCount = System.Enum.GetValues(typeof(MusicId)).Length;
    }
}
