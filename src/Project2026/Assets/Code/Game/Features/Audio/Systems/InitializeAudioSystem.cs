using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Entitas;
using UnityEngine;

namespace Code.Game.Features.Audio.Systems
{
    /// <summary>Creates the audio player once for the whole app: a pool of SFX voices and two music channels.</summary>
    public class InitializeAudioSystem : IInitializeSystem, ITearDownSystem
    {
        private readonly AudioConfig _config;
        private GameObject _root;

        public InitializeAudioSystem(AudioConfig config)
        {
            _config = config;
        }

        public void Initialize()
        {
            _root = new GameObject("Audio");
            Object.DontDestroyOnLoad(_root);

            var voiceCount = _config != null ? Mathf.Max(1, _config.VoiceCount) : 1;
            var voices = new AudioSource[voiceCount];

            for (var i = 0; i < voices.Length; i++)
                voices[i] = CreateSource(loop: false);

            var music = new[] { CreateSource(loop: true), CreateSource(loop: true) };

            var player = CreateInputEntity.Empty();
            player.isAudioPlayer = true;
            player.AddAudioVoices(voices);
            player.AddMusicChannels(music);
            player.AddMusicState(MusicId.None, 0, 1f);
        }

        public void TearDown()
        {
            if (_root != null)
                Object.Destroy(_root);

            _root = null;
        }

        private AudioSource CreateSource(bool loop)
        {
            var source = _root.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = loop;
            source.spatialBlend = 0f;
            source.ignoreListenerPause = true;
            return source;
        }
    }
}
