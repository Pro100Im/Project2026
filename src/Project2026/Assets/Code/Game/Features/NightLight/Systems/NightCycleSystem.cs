using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using UnityEngine;

namespace Code.Game.Features.NightLight.Systems
{
    /// <summary>
    /// Night falls when a wave starts and the day returns when its last enemy is dead.
    /// WaveInProgress only covers the spawning, so living and pending enemies are counted too (as the wave HUD does).
    /// When the battle is over (ForcedPause: defeat or victory) the day returns in real time behind the end menu;
    /// a normal pause freezes the night. Runs outside GameplayFeature, which stops on any pause.
    /// </summary>
    public class NightCycleSystem : IExecuteSystem
    {
        private readonly NightLightConfig _config;
        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _sessions;
        private readonly IGroup<GameEntity> _activeWaves;
        private readonly IGroup<GameEntity> _pendingEnemySpawns;
        private readonly IGroup<GameEntity> _livingEnemyUnits;

        public NightCycleSystem(NightLightConfig config, ITimeService timeService)
        {
            _config = config;
            _timeService = timeService;

            var game = Contexts.sharedInstance.game;
            _sessions = game.GetGroup(GameMatcher.GameSession);
            _activeWaves = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.CurrentWaveNumber,
                    GameMatcher.WaveInProgress));
            _pendingEnemySpawns = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Enemy,
                    GameMatcher.SpawnRequsted));
            _livingEnemyUnits = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Enemy,
                    GameMatcher.Unit)
                .NoneOf(GameMatcher.Dead));
        }

        public void Execute()
        {
            var session = _sessions.GetSingleEntity();

            if (session == null || _config == null)
                return;

            if (!session.hasNightAmount)
                session.AddNightAmount(0f);

            var battleOver = session.isForcedPause;

            if (session.isPause && !battleOver)
                return;

            var waveRuns = !battleOver && (_activeWaves.count > 0 || _pendingEnemySpawns.count > 0 || _livingEnemyUnits.count > 0);
            var target = waveRuns ? 1f : 0f;
            var night = session.nightAmount;

            if (night.Value == target)
                return;

            // Game time stands still once the battle is over: the day comes back in real (unscaled) time.
            var deltaTime = battleOver ? _timeService.TownDeltaTime : _timeService.GameDeltaTime;
            var step = _config.FadeDuration > 0f ? deltaTime / _config.FadeDuration : 1f;

            night.Value = Mathf.MoveTowards(night.Value, target, step);
        }
    }
}
