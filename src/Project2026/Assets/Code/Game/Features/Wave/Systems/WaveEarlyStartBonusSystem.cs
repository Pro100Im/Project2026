using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Wave.Systems
{
    // Prices the next wave's early call: gold per enemy of the running waves that is not killed yet.
    public class WaveEarlyStartBonusSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _waves;
        private readonly IGroup<GameEntity> _pendingEnemySpawns;
        private readonly IGroup<GameEntity> _livingEnemyUnits;

        private readonly List<GameEntity> _waveBuffer = new(2);

        public WaveEarlyStartBonusSystem()
        {
            var gameContext = Contexts.sharedInstance.game;

            _waves = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.CurrentWaveNumber,
                    GameMatcher.CurrentWaveEnemies,
                    GameMatcher.WaveSchedule,
                    GameMatcher.WaveEarlyStartBonus));

            _pendingEnemySpawns = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Enemy,
                    GameMatcher.SpawnRequsted));

            _livingEnemyUnits = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Enemy,
                    GameMatcher.Unit)
                .NoneOf(GameMatcher.Dead));
        }

        public void Execute()
        {
            var waves = _waves.GetEntities(_waveBuffer);

            for (var i = 0; i < waves.Count; i++)
            {
                var wave = waves[i];
                var waveDatas = wave.waveSchedule.Value.WaveDatas;
                var next = wave.currentWaveNumber.Value;
                var bonus = 0;

                if (next < waveDatas.Length)
                {
                    var remaining = wave.currentWaveEnemies.Value.Count
                        + _pendingEnemySpawns.count
                        + _livingEnemyUnits.count;

                    bonus = remaining * waveDatas[next].EarlyStartGoldPerEnemy;
                }

                if (wave.waveEarlyStartBonus.Value != bonus)
                    wave.ReplaceWaveEarlyStartBonus(bonus);
            }
        }
    }
}
