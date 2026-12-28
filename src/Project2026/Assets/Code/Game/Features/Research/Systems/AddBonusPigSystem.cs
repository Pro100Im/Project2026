using Code.Game.Common.Random;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Research.Systems
{
    /// <summary>
    /// Rolls the researched chance once for every started wave and puts one extra pig among its enemies.
    /// Runs between WaveStartSystem and WaveProgressSystem: the new waves are queued whole, nothing is taken from them yet.
    /// </summary>
    public class AddBonusPigSystem : IExecuteSystem
    {
        private readonly ResearchCatalog _catalog;
        private readonly IRandomService _random;
        private readonly IGroup<GameEntity> _bonuses;
        private readonly IGroup<GameEntity> _waves;

        private readonly List<GameEntity> _waveBuffer = new(2);

        public AddBonusPigSystem(ResearchCatalog catalog, IRandomService random)
        {
            _catalog = catalog;
            _random = random;

            var game = Contexts.sharedInstance.game;
            _bonuses = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchBonus,
                    GameMatcher.BonusPigChance));
            _waves = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.CurrentWaveNumber,
                    GameMatcher.CurrentWaveEnemies,
                    GameMatcher.WaveSchedule,
                    GameMatcher.BonusPigRolledWave));
        }

        public void Execute()
        {
            var waves = _waves.GetEntities(_waveBuffer);

            for (var i = 0; i < waves.Count; i++)
            {
                var wave = waves[i];
                var current = wave.currentWaveNumber.Value;
                var rolled = wave.bonusPigRolledWave.Value;

                if (current <= rolled)
                    continue;

                Roll(wave, rolled, current);
                wave.ReplaceBonusPigRolledWave(current);
            }
        }

        private void Roll(GameEntity wave, int rolled, int current)
        {
            var bonus = _bonuses.GetSingleEntity();
            var chance = bonus != null ? bonus.bonusPigChance.Value : 0f;
            var pig = _catalog.BonusPig;

            if (chance <= 0f || pig == null)
                return;

            var queue = wave.currentWaveEnemies.Value;
            var waveDatas = wave.waveSchedule.Value.WaveDatas;
            var end = queue.Count;

            // From the last wave back: an insert does not move the enemies of the earlier ones.
            for (var number = current; number > rolled; number--)
            {
                var start = end - waveDatas[number - 1].EntityConfigs.Length;

                // Never the last of its wave: VictorySystem does not wait for a pig, so it would come right at the victory.
                if (start < end && _random.GetGlobalRandom(0f, 1f) < chance)
                    queue.Insert(_random.GetGlobalRandom(start, end), pig);

                end = start;
            }
        }
    }
}
