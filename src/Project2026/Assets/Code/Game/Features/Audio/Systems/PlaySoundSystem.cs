using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Audio.Systems
{
    /// <summary>
    /// Plays SoundRequest entities on the pooled voices. Every SoundId has a minimum interval and a per-frame cap,
    /// so a hundred archers firing at once give a few shots instead of noise. No allocation after construction.
    /// </summary>
    public class PlaySoundSystem : IExecuteSystem
    {
        private readonly AudioConfig _config;
        private readonly IGroup<InputEntity> _requests;
        private readonly IGroup<InputEntity> _players;
        private readonly List<InputEntity> _buffer = new(64);

        private readonly AudioConfig.SoundEntry[] _entries;
        private readonly float[] _lastPlayed;
        private readonly int[] _playedThisFrame;

        private float[] _voiceStartTimes;

        public PlaySoundSystem(AudioConfig config)
        {
            _config = config;
            _requests = Contexts.sharedInstance.input.GetGroup(InputMatcher.SoundRequest);
            _players = Contexts.sharedInstance.input.GetGroup(InputMatcher.AllOf(InputMatcher.AudioPlayer, InputMatcher.AudioVoices));

            _entries = new AudioConfig.SoundEntry[AudioIds.SoundCount];
            _lastPlayed = new float[AudioIds.SoundCount];
            _playedThisFrame = new int[AudioIds.SoundCount];

            for (var i = 0; i < _lastPlayed.Length; i++)
                _lastPlayed[i] = float.NegativeInfinity;

            if (config == null)
                return;

            foreach (var entry in config.Sounds)
            {
                var index = (int)entry.Id;

                if (index >= 0 && index < _entries.Length)
                    _entries[index] = entry;
            }
        }

        public void Execute()
        {
            if (_requests.count == 0)
                return;

            var requests = _requests.GetEntities(_buffer);
            var player = _players.GetSingleEntity();

            System.Array.Clear(_playedThisFrame, 0, _playedThisFrame.Length);

            for (var i = 0; i < requests.Count; i++)
            {
                var request = requests[i];

                if (player != null)
                    TryPlay(request.soundRequest.Value, player.audioVoices.Value);

                request.Destroy();
            }
        }

        private void TryPlay(SoundId id, AudioSource[] voices)
        {
            var index = (int)id;

            if (_config == null || index < 0 || index >= _entries.Length)
                return;

            var entry = _entries[index];

            if (entry == null || entry.Clips == null || entry.Clips.Length == 0)
                return;

            var now = Time.unscaledTime;

            if (_playedThisFrame[index] >= entry.MaxPerFrame)
                return;

            if (_playedThisFrame[index] == 0 && now - _lastPlayed[index] < entry.MinInterval)
                return;

            var clip = entry.Clips[Random.Range(0, entry.Clips.Length)];

            if (clip == null)
                return;

            _playedThisFrame[index]++;
            _lastPlayed[index] = now;

            var voice = PickVoice(voices, now);
            voice.clip = clip;
            voice.volume = entry.Volume * _config.SfxVolume * _config.MasterVolume;
            voice.pitch = 1f + Random.Range(-entry.PitchJitter, entry.PitchJitter);
            voice.Play();
        }

        private AudioSource PickVoice(AudioSource[] voices, float now)
        {
            if (_voiceStartTimes == null || _voiceStartTimes.Length != voices.Length)
                _voiceStartTimes = new float[voices.Length]; // once, when the pool is first seen

            var oldest = 0;

            for (var i = 0; i < voices.Length; i++)
            {
                if (!voices[i].isPlaying)
                {
                    oldest = i;
                    break;
                }

                if (_voiceStartTimes[i] < _voiceStartTimes[oldest])
                    oldest = i;
            }

            _voiceStartTimes[oldest] = now;
            return voices[oldest];
        }
    }
}
