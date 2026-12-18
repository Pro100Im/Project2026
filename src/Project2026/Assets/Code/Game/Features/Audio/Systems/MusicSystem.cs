using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Audio.Systems
{
    /// <summary>
    /// Switches the background track on MusicRequest and crossfades between the two music channels.
    /// Runs on unscaled time, so pause and game speed do not affect the music.
    /// </summary>
    public class MusicSystem : IExecuteSystem
    {
        private readonly AudioConfig _config;
        private readonly IGroup<InputEntity> _requests;
        private readonly IGroup<InputEntity> _players;
        private readonly List<InputEntity> _buffer = new(4);

        private readonly AudioConfig.MusicEntry[] _entries;

        public MusicSystem(AudioConfig config)
        {
            _config = config;
            _requests = Contexts.sharedInstance.input.GetGroup(InputMatcher.MusicRequest);
            _players = Contexts.sharedInstance.input.GetGroup(InputMatcher.AllOf(
                InputMatcher.AudioPlayer,
                InputMatcher.MusicChannels,
                InputMatcher.MusicState));

            _entries = new AudioConfig.MusicEntry[AudioIds.MusicCount];

            if (config == null)
                return;

            foreach (var entry in config.Music)
            {
                var index = (int)entry.Id;

                if (index >= 0 && index < _entries.Length)
                    _entries[index] = entry;
            }
        }

        public void Execute()
        {
            var player = _players.GetSingleEntity();

            if (player == null)
                return;

            var channels = player.musicChannels.Value;
            var state = player.musicState;

            if (_requests.count > 0)
            {
                var requests = _requests.GetEntities(_buffer);
                var requested = requests[requests.Count - 1].musicRequest.Value; // the latest wins

                for (var i = 0; i < requests.Count; i++)
                    requests[i].Destroy();

                if (requested != state.Current)
                    Switch(state, channels, requested);
            }

            UpdateFade(state, channels);
        }

        private void Switch(MusicState state, AudioSource[] channels, MusicId id)
        {
            state.Current = id;
            state.ActiveChannel = 1 - state.ActiveChannel;
            state.Fade = 0f;

            var entry = Get(id);
            var incoming = channels[state.ActiveChannel];

            incoming.Stop();
            incoming.clip = entry != null ? entry.Clip : null;
            incoming.volume = 0f;

            if (incoming.clip != null)
                incoming.Play();
        }

        private void UpdateFade(MusicState state, AudioSource[] channels)
        {
            var fadeTime = _config != null ? _config.MusicFadeTime : 0f;

            if (state.Fade < 1f)
                state.Fade = fadeTime > 0f ? Mathf.Min(1f, state.Fade + Time.unscaledDeltaTime / fadeTime) : 1f;

            var entry = Get(state.Current);
            var target = entry != null && _config != null ? entry.Volume * _config.MusicVolume * _config.MasterVolume : 0f;

            var incoming = channels[state.ActiveChannel];
            var outgoing = channels[1 - state.ActiveChannel];

            incoming.volume = target * state.Fade;

            if (outgoing.isPlaying)
            {
                outgoing.volume *= 1f - state.Fade;

                if (state.Fade >= 1f || outgoing.volume <= 0.001f)
                    outgoing.Stop();
            }
        }

        private AudioConfig.MusicEntry Get(MusicId id)
        {
            var index = (int)id;
            return index >= 0 && index < _entries.Length ? _entries[index] : null;
        }
    }
}
