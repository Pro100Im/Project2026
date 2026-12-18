using Code.Game.Common.Entity;

namespace Code.Game.Features.Audio
{
    /// <summary>Creates audio request entities; AudioFeature plays them.</summary>
    public static class AudioRequests
    {
        public static void Play(SoundId id) =>
            CreateInputEntity.Empty().AddSoundRequest(id);

        public static void Music(MusicId id) =>
            CreateInputEntity.Empty().AddMusicRequest(id);
    }
}
