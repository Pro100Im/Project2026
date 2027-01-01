using Code.Game.Features.Unit;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Research.Systems
{
    /// <summary>Gives the researched stun chance to paladins; ApplyMicroStunEffectSystem rolls it at every blow.</summary>
    public class GrantPaladinStunSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _bonuses;
        private readonly IGroup<GameEntity> _units;
        private readonly List<GameEntity> _buffer = new(32);

        public GrantPaladinStunSystem()
        {
            var game = Contexts.sharedInstance.game;
            _bonuses = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchBonus,
                    GameMatcher.PaladinStunBonus));
            _units = game.GetGroup(GameMatcher.UnitKind);
        }

        public void Execute()
        {
            var bonus = _bonuses.GetSingleEntity();
            var chance = bonus == null ? 0f : bonus.paladinStunBonus.Value;
            var units = _units.GetEntities(_buffer);

            for (var i = 0; i < units.Count; i++)
            {
                var unit = units[i];

                if (!unit.isUnit || unit.unitKind.Value != UnitKind.Paladin)
                    continue;

                if (!unit.hasMicroStunChance)
                    unit.AddMicroStunChance(chance);
                else if (unit.microStunChance.Value != chance)
                    unit.ReplaceMicroStunChance(chance);
            }
        }
    }
}
