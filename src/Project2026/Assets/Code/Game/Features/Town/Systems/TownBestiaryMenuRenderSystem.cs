using Code.Game.Features.Bestiary;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.Persistence;
using Code.Meta.Features.Town;
using Entitas;

namespace Code.Game.Features.Town.Systems
{
    // Fills the open spread. Text is built only when the spread or the progress changes.
    public class TownBestiaryMenuRenderSystem : IExecuteSystem
    {
        private const int NotRendered = -1;
        private const string Unknown = "???";

        private readonly IUserProgressService _progress;
        private readonly BestiaryCatalog _catalog;
        private readonly IGroup<TownEntity> _menus;
        private readonly TownBestiaryMenu.Card[] _cards = new TownBestiaryMenu.Card[BestiaryCatalog.EntriesPerSpread];

        private int _renderedPage = NotRendered;
        private int _renderedDiscovered;

        public TownBestiaryMenuRenderSystem(IUserProgressService progress, BestiaryCatalog catalog)
        {
            _progress = progress;
            _catalog = catalog;
            _menus = Contexts.sharedInstance.town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBestiaryMenu,
                    TownMatcher.TownBestiaryMenuOpened,
                    TownMatcher.TownBestiaryPage));
        }

        public void Execute()
        {
            var menu = _menus.GetSingleEntity();

            if (menu == null)
            {
                _renderedPage = NotRendered;
                return;
            }

            var page = menu.townBestiaryPage.Value;
            var discovered = _progress.DiscoveredEnemyCount;

            if (page == _renderedPage && discovered == _renderedDiscovered)
                return;

            var view = menu.townBestiaryMenu.Value;

            for (var i = 0; i < _cards.Length; i++)
            {
                var index = page * BestiaryCatalog.EntriesPerSpread + i;
                _cards[i] = index < _catalog.Count ? CreateCard(index) : default;
            }

            view.SetCounters($"{page + 1} / {_catalog.SpreadCount}", $"{CountDiscovered()} / {_catalog.Count}");
            view.SetNavigation(page > 0, page < _catalog.SpreadCount - 1);

            // A book that has just been opened shows its spread at once, without turning a page.
            var direction = _renderedPage == NotRendered ? 0 : page.CompareTo(_renderedPage);
            view.SetSpread(_cards, direction);

            _renderedPage = page;
            _renderedDiscovered = discovered;
        }

        private int CountDiscovered()
        {
            var count = 0;

            for (var i = 0; i < _catalog.Count; i++)
            {
                if (_progress.IsEnemyDiscovered(_catalog.Get(i).Kind))
                    count++;
            }

            return count;
        }

        private TownBestiaryMenu.Card CreateCard(int index)
        {
            var entry = _catalog.Get(index);
            var values = new string[TownBestiaryMenu.StatCount];

            if (entry.Config == null || !_progress.IsEnemyDiscovered(entry.Kind))
            {
                for (var i = 0; i < values.Length; i++)
                    values[i] = Unknown;

                return new TownBestiaryMenu.Card(index, entry.Portrait, Unknown, false, values);
            }

            // Same order as TownBestiaryMenu.StatTitles.
            values[0] = BestiaryText.Health(entry.Config);
            values[1] = BestiaryText.Damage(entry.Config);
            values[2] = BestiaryText.Speed(entry.Config);
            values[3] = BestiaryText.Range(entry.Config);

            return new TownBestiaryMenu.Card(index, entry.Portrait, entry.Title?.ToUpperInvariant(), true, values);
        }
    }
}
