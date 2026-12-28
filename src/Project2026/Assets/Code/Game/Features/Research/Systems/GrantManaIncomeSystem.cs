using Code.Game.Common.Entity;
using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using UnityEngine;

namespace Code.Game.Features.Research.Systems
{
    /// <summary>
    /// Pays the researched mana income. The timer runs only while enemies are coming or alive: the break between waves
    /// has no time limit, so mana must not pile up there.
    /// </summary>
    public class GrantManaIncomeSystem : IExecuteSystem
    {
        private const float MinInterval = 0.1f;

        private readonly ResearchCatalog _catalog;
        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _bonuses;
        private readonly IGroup<GameEntity> _spawningWaves;
        private readonly IGroup<GameEntity> _pendingEnemySpawns;
        private readonly IGroup<GameEntity> _livingEnemyUnits;

        public GrantManaIncomeSystem(ResearchCatalog catalog, ITimeService timeService)
        {
            _catalog = catalog;
            _timeService = timeService;

            var game = Contexts.sharedInstance.game;
            _bonuses = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchBonus,
                    GameMatcher.ManaIncomeBonus));
            // The flag goes off with the last spawn, the enemies fight on after that.
            _spawningWaves = game.GetGroup(GameMatcher.WaveInProgress);
            _pendingEnemySpawns = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Enemy,
                    GameMatcher.SpawnRequsted));
            // Range, as in VictorySystem: a harmless bonus pig left alive does not keep the mana coming.
            _livingEnemyUnits = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Enemy,
                    GameMatcher.Unit,
                    GameMatcher.Range)
                .NoneOf(GameMatcher.Dead));
        }

        public void Execute()
        {
            var bonus = _bonuses.GetSingleEntity();

            if (bonus == null || bonus.manaIncomeBonus.Value <= 0 || !IsWaveOn())
                return;

            var interval = Mathf.Max(MinInterval, _catalog.ManaIncomeInterval);
            var time = (bonus.hasManaIncomeTimer ? bonus.manaIncomeTimer.Value : 0f) + _timeService.DeltaTime;
            var mana = 0;

            while (time >= interval)
            {
                time -= interval;
                mana += bonus.manaIncomeBonus.Value;
            }

            if (bonus.hasManaIncomeTimer)
                bonus.ReplaceManaIncomeTimer(time);
            else
                bonus.AddManaIncomeTimer(time);

            if (mana <= 0)
                return;

            var income = CreateGameEntity.Empty();
            income.AddExchequerManaChangeRequest(mana);
            income.isExchequerChangeSilent = true;
            income.isDestructed = true;
        }

        private bool IsWaveOn() =>
            _spawningWaves.count > 0 || _pendingEnemySpawns.count > 0 || _livingEnemyUnits.count > 0;
    }
}
