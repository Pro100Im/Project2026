using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Research.Systems
{
    public class TownResearchAggregateSystem : IExecuteSystem
    {
        private readonly IGroup<TownEntity> _nodes;
        private readonly IGroup<TownEntity> _bonuses;
        private readonly List<TownEntity> _buffer = new(32);

        public TownResearchAggregateSystem()
        {
            var town = Contexts.sharedInstance.town;
            _nodes = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.ResearchNode,
                    TownMatcher.ResearchLevel));
            _bonuses = town.GetGroup(TownMatcher.ResearchBonus);
        }

        public void Execute()
        {
            var bonus = BonusEntity();
            var nodes = _nodes.GetEntities(_buffer);

            var fire = 0;
            var gold = 0f;
            var block = 0f;
            EntityConfig knight = null;
            var knightPriority = int.MinValue;

            for (var i = 0; i < nodes.Count; i++)
            {
                var node = nodes[i];

                var level = node.researchLevel.Value;

                if (level <= 0)
                    continue;

                if (node.hasResearchFireBonus)
                    fire += node.researchFireBonus.Value * level;

                if (node.hasResearchGoldBonus)
                    gold += node.researchGoldBonus.Value * level;

                if (node.hasResearchBlockBonus)
                    block += node.researchBlockBonus.Value * level;

                if (!node.hasResearchKnightUnlock || node.researchKnightUnlock.Priority <= knightPriority)
                    continue;

                knightPriority = node.researchKnightUnlock.Priority;
                knight = node.researchKnightUnlock.Config;
            }

            Set(bonus, fire, gold, block, knight);
        }

        private TownEntity BonusEntity()
        {
            var bonus = _bonuses.GetSingleEntity();

            if (bonus != null)
                return bonus;

            bonus = CreateTownEntity.Empty();
            bonus.isResearchBonus = true;
            return bonus;
        }

        private static void Set(TownEntity bonus, int fire, float gold, float block, EntityConfig knight)
        {
            // Called directly, not through delegates: this runs every frame and must not allocate.
            if (!bonus.hasFireDamageBonus)
                bonus.AddFireDamageBonus(fire);
            else if (bonus.fireDamageBonus.Value != fire)
                bonus.ReplaceFireDamageBonus(fire);

            if (!bonus.hasGoldIncomeBonus)
                bonus.AddGoldIncomeBonus(gold);
            else if (bonus.goldIncomeBonus.Value != gold)
                bonus.ReplaceGoldIncomeBonus(gold);

            if (!bonus.hasKnightBlockBonus)
                bonus.AddKnightBlockBonus(block);
            else if (bonus.knightBlockBonus.Value != block)
                bonus.ReplaceKnightBlockBonus(block);

            if (knight == null)
            {
                if (bonus.hasUnlockedKnight)
                    bonus.RemoveUnlockedKnight();

                return;
            }

            if (!bonus.hasUnlockedKnight || bonus.unlockedKnight.Value != knight)
            {
                if (bonus.hasUnlockedKnight)
                    bonus.ReplaceUnlockedKnight(knight);
                else
                    bonus.AddUnlockedKnight(knight);
            }
        }
    }
}
