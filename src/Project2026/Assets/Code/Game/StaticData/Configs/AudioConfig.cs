using System;
using Code.Game.Features.Audio;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    [CreateAssetMenu(fileName = "AudioConfig", menuName = "Configs/Audio Config")]
    public class AudioConfig : ScriptableObject
    {
        [Range(0f, 1f)] public float MasterVolume = 1f;
        [Range(0f, 1f)] public float SfxVolume = 0.8f;
        [Range(0f, 1f)] public float MusicVolume = 0.45f;

        [Tooltip("Pooled AudioSources for sound effects, created once at startup.")]
        [Min(1)] public int VoiceCount = 24;

        [Min(0f)] public float MusicFadeTime = 1.2f;

        public SoundEntry[] Sounds = Array.Empty<SoundEntry>();
        public MusicEntry[] Music = Array.Empty<MusicEntry>();

        [Serializable]
        public class SoundEntry
        {
            public SoundId Id;
            public AudioClip[] Clips = Array.Empty<AudioClip>();
            [Range(0f, 1f)] public float Volume = 1f;
            [Range(0f, 0.5f)] public float PitchJitter = 0.05f;

            [Tooltip("Seconds before the same sound may play again (keeps mass combat from turning into noise).")]
            [Min(0f)] public float MinInterval = 0.03f;

            [Min(1)] public int MaxPerFrame = 2;
        }

        [Serializable]
        public class MusicEntry
        {
            public MusicId Id;
            public AudioClip Clip;
            [Range(0f, 1f)] public float Volume = 1f;
        }
    }
}
