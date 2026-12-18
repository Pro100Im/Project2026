using Entitas;

namespace Code.Game.Features.Audio
{
    // Input context: it lives for the whole app (ticked by GlobalWorld), so requests from any scene reach AudioFeature.

    /// <summary>One-shot request to play a sound effect. Consumed and destroyed by PlaySoundSystem.</summary>
    [Input] public class SoundRequest : IComponent { public SoundId Value; }

    /// <summary>Request to switch the background track. Consumed and destroyed by MusicSystem.</summary>
    [Input] public class MusicRequest : IComponent { public MusicId Value; }
}

namespace Code.Game.Features.Audio
{
    /// <summary>The single audio player entity, created by InitializeAudioSystem.</summary>
    [Input] public class AudioPlayer : IComponent { }

    /// <summary>Pooled AudioSources for sound effects.</summary>
    [Input] public class AudioVoices : IComponent { public UnityEngine.AudioSource[] Value; }

    /// <summary>Two AudioSources the background music crossfades between.</summary>
    [Input] public class MusicChannels : IComponent { public UnityEngine.AudioSource[] Value; }

    /// <summary>Music playback state; mutated in place by MusicSystem (nothing reacts to it).</summary>
    [Input] public class MusicState : IComponent
    {
        public MusicId Current;
        public int ActiveChannel;
        public float Fade; // 0..1 progress of the crossfade towards ActiveChannel
    }
}
