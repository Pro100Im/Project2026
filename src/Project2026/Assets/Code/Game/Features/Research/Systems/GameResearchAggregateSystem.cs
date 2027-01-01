using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Research.Systems
{
    public class GameResearchAggregateSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _nodes;
        private readonly IGroup<GameEntity> _bonuses;
        private readonly List<GameEntity> _buffer = new(32);

        public GameResearchAggregateSystem()
        {
            var game = Contexts.sharedInstance.game;
            _nodes = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchNode,
                    GameMatcher.ResearchLevel));
            _bonuses = game.GetGroup(GameMatcher.ResearchBonus);
        }

        public void Execute()
        {
            var bonus = BonusEntity();
            var nodes = _nodes.GetEntities(_buffer);

            var fire = 0;
            var resistance = 0;
            var gold = 0f;
            var block = 0f;
            var stun = 0f;
            var mana = 0;
            var pig = 0f;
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

                if (node.hasResearchResistanceBonus)
                    resistance += node.researchResistanceBonus.Value * level;

                if (node.hasResearchGoldBonus)
                    gold += node.researchGoldBonus.Value * level;

                if (node.hasResearchBlockBonus)
                    block += node.researchBlockBonus.Value * level;

                if (node.hasResearchStunBonus)
                    stun += node.researchStunBonus.Value * level;

                if (node.hasResearchManaBonus)
                    mana += node.researchManaBonus.Value * level;

                if (node.hasResearchPigBonus)
                    pig += node.researchPigBonus.Value * level;

                if (!node.hasResearchKnightUnlock || node.researchKnightUnlock.Priority <= knightPriority)
                    continue;

                knightPriority = node.researchKnightUnlock.Priority;
                knight = node.researchKnightUnlock.Config;
            }

            // Called directly, not through delegates: this runs every frame and must not allocate.
            if (!bonus.hasFireDamageBonus)
                bonus.AddFireDamageBonus(fire);
            else if (bonus.fireDamageBonus.Value != fire)
                bonus.ReplaceFireDamageBonus(fire);

            if (!bonus.hasResistanceBonus)
                bonus.AddResistanceBonus(resistance);
            else if (bonus.resistanceBonus.Value != resistance)
                bonus.ReplaceResistanceBonus(resistance);

            if (!bonus.hasGoldIncomeBonus)
                bonus.AddGoldIncomeBonus(gold);
            else if (bonus.goldIncomeBonus.Value != gold)
                bonus.ReplaceGoldIncomeBonus(gold);

            if (!bonus.hasKnightBlockBonus)
                bonus.AddKnightBlockBonus(block);
            else if (bonus.knightBlockBonus.Value != block)
                bonus.ReplaceKnightBlockBonus(block);

            if (!bonus.hasPaladinStunBonus)
                bonus.AddPaladinStunBonus(stun);
            else if (bonus.paladinStunBonus.Value != stun)
                bonus.ReplacePaladinStunBonus(stun);

            if (!bonus.hasManaIncomeBonus)
                bonus.AddManaIncomeBonus(mana);
            else if (bonus.manaIncomeBonus.Value != mana)
                bonus.ReplaceManaIncomeBonus(mana);

            if (!bonus.hasBonusPigChance)
                bonus.AddBonusPigChance(pig);
            else if (bonus.bonusPigChance.Value != pig)
                bonus.ReplaceBonusPigChance(pig);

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

        private GameEntity BonusEntity()
        {
            var bonus = _bonuses.GetSingleEntity();

            if (bonus != null)
                return bonus;

            bonus = CreateGameEntity.Empty();
            bonus.isResearchBonus = true;
            return bonus;
        }
    }
}
