using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Wave.Systems
{
    public class WaveInitSystem : IInitializeSystem
    {
        private readonly IGroup<GameEntity> _sessions;

        private readonly List<GameEntity> _sessionBuffer = new(2);

        public WaveInitSystem()
        {
            _sessions = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(GameMatcher.GameSession, GameMatcher.ActiveLevel));
        }

        public void Initialize()
        {
            var sessions = _sessions.GetEntities(_sessionBuffer);

            if (sessions.Count == 0)
                return;

            var waves = sessions[0].activeLevel.Value.Waves;
            if (waves == null)
                return;

            var entity = CreateGameEntity.Empty();

            entity.AddCurrentWaveNumber(0);
            entity.AddWaveEnemiesAlive(0);
            entity.AddCooldown(0);
            entity.AddCurrentWaveEnemies(new(QueueCapacity(waves)));
            entity.AddWaveSchedule(waves);
            entity.AddWaveEarlyStartBonus(0);
            entity.AddBonusPigRolledWave(0);
            entity.isWaveInProgress = false;
        }

        // All waves called at once, each with its bonus pig: the queue never grows in battle.
        private static int QueueCapacity(WavesConfig waves)
        {
            var capacity = waves.WaveDatas.Length;

            for (var i = 0; i < waves.WaveDatas.Length; i++)
                capacity += waves.WaveDatas[i].EntityConfigs.Length;

            return capacity;
        }
    }
}
