using Code.Game.StaticData.Configs;
using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    // Opens and closes the full-screen page of one enemy. An enemy that was never killed stays closed.
    public class TownBestiaryDetailsSystem : ReactiveSystem<InputEntity>
    {
        private readonly BestiaryCatalog _catalog;
        private readonly IUserProgressService _progress;
        private readonly IGroup<TownEntity> _menus;

        public TownBestiaryDetailsSystem(BestiaryCatalog catalog, IUserProgressService progress) : base(Contexts.sharedInstance.input)
        {
            _catalog = catalog;
            _progress = progress;
            _menus = Contexts.sharedInstance.town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBestiaryMenu,
                    TownMatcher.TownBestiaryMenuOpened));
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(
                InputMatcher.TownBestiaryDetailsRequested.Added(),
                InputMatcher.TownBestiaryDetailsCloseRequested.Added());

        protected override bool Filter(InputEntity entity) =>
            entity.hasTownBestiaryDetailsRequested || entity.isTownBestiaryDetailsCloseRequested;

        protected override void Execute(List<InputEntity> entities)
        {
            var menu = _menus.GetSingleEntity();

            for (var i = 0; i < entities.Count; i++)
            {
                var request = entities[i];

                if (menu != null)
                {
                    if (request.isTownBestiaryDetailsCloseRequested)
                    {
                        if (menu.hasTownBestiaryDetailsIndex)
                            menu.RemoveTownBestiaryDetailsIndex();
                    }
                    else if (CanOpen(request.townBestiaryDetailsRequested.Index))
                    {
                        menu.ReplaceTownBestiaryDetailsIndex(request.townBestiaryDetailsRequested.Index);
                    }
                }

                if (request.hasTownBestiaryDetailsRequested)
                    request.RemoveTownBestiaryDetailsRequested();

                request.isTownBestiaryDetailsCloseRequested = false;
                request.isDestructed = true;
            }
        }

        private bool CanOpen(int index)
        {
            if (index < 0 || index >= _catalog.Count)
                return false;

            var entry = _catalog.Get(index);
            return entry.Config != null && _progress.IsEnemyDiscovered(entry.Kind);
        }
    }
}
