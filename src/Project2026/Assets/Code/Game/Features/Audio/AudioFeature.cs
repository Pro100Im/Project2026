using Code.Game.Features.Audio.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Audio
{
    /// <summary>App-wide audio, ticked by GlobalWorld: plays sound requests from every scene and the background music.</summary>
    public class AudioFeature : Feature
    {
        public AudioFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<InitializeAudioSystem>());
            Add(systemFactory.Create<PlaySoundSystem>());
            Add(systemFactory.Create<MusicSystem>());
        }
    }
}
