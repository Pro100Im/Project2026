using Code.Game.Features.Bestiary;
using Code.Game.StaticData.Configs;
using Code.Meta.Features.Town;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    // Shows the enemy chosen in the book. Text is built only when the choice changes.
    public class TownBestiaryDetailsRenderSystem : IExecuteSystem
    {
        private const int Closed = -1;

        private readonly BestiaryCatalog _catalog;
        private readonly IGroup<TownEntity> _menus;
        private readonly string[] _stats = new string[TownBestiaryDetails.StatCount];
        private readonly string[] _defense = new string[TownBestiaryDetails.DefenseCount];
        private readonly List<BestiaryTrait> _traits = new(8);

        private int _rendered = Closed;

        public TownBestiaryDetailsRenderSystem(BestiaryCatalog catalog)
        {
            _catalog = catalog;
            _menus = Contexts.sharedInstance.town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBestiaryMenu,
                    TownMatcher.TownBestiaryDetails));
        }

        public void Execute()
        {
            var menu = _menus.GetSingleEntity();

            if (menu == null)
            {
                _rendered = Closed;
                return;
            }

            var index = menu.hasTownBestiaryDetailsIndex ? menu.townBestiaryDetailsIndex.Value : Closed;

            if (index == _rendered)
                return;

            _rendered = index;
            var view = menu.townBestiaryDetails.Value;

            if (index == Closed)
            {
                view.Hide();
                return;
            }

            var entry = _catalog.Get(index);
            var config = entry.Config;

            // Same order as the titles in TownBestiaryDetails.
            _stats[0] = BestiaryText.Health(config);
            _stats[1] = BestiaryText.Damage(config);
            _stats[2] = BestiaryText.AttackCooldown(config);
            _stats[3] = BestiaryText.Speed(config);
            _stats[4] = BestiaryText.Range(config);
            _stats[5] = BestiaryText.Reward(config);
            BestiaryText.Defense(config, _defense);
            BestiaryText.Traits(config, _traits);

            view.Set(entry.Portrait, entry.Title?.ToUpperInvariant(), _stats, _defense, _traits);
            view.Show();
        }
    }
}
