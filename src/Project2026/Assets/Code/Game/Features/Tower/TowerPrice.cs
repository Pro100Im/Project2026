using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Tower
{
    public static class TowerPrice
    {
        // Battle gold price of a tower build or upgrade after the research discount.
        public static int Apply(int price, float discount) =>
            Mathf.Max(0, Mathf.RoundToInt(price * (1f - Mathf.Clamp01(discount))));

        public static float Discount(GameEntity option) =>
            option != null && option.hasTowerResearchBonus ? option.towerResearchBonus.Discount : 0f;

        // The TowerOption entity of a tower kind; it carries that kind's research bonus.
        public static GameEntity FindOption(TowerKind kind, List<GameEntity> options)
        {
            for (var i = 0; i < options.Count; i++)
            {
                if (options[i].towerKind.Value == kind)
                    return options[i];
            }

            return null;
        }

        public static GameEntity FindOption(GameEntity tower, List<GameEntity> options) =>
            tower != null && tower.hasTowerKind ? FindOption(tower.towerKind.Value, options) : null;

        // The research bonus of the tower's kind, or null when the tower has none.
        public static Code.Game.Features.Research.TowerResearchBonus Bonus(GameEntity tower, List<GameEntity> options)
        {
            var option = FindOption(tower, options);
            return option != null && option.hasTowerResearchBonus ? option.towerResearchBonus : null;
        }

        public static IGroup<GameEntity> Options(GameContext game) =>
            game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TowerOption,
                    GameMatcher.TowerKind));
    }
}
