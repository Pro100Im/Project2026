using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Systems
{
    public class TownBestiaryPageSystem : ReactiveSystem<InputEntity>
    {
        private readonly BestiaryCatalog _catalog;
        private readonly IGroup<TownEntity> _menus;

        public TownBestiaryPageSystem(BestiaryCatalog catalog) : base(Contexts.sharedInstance.input)
        {
            _catalog = catalog;
            _menus = Contexts.sharedInstance.town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBestiaryMenu,
                    TownMatcher.TownBestiaryMenuOpened,
                    TownMatcher.TownBestiaryPage)
                .NoneOf(TownMatcher.TownBestiaryDetailsIndex));
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(InputMatcher.TownBestiaryPageRequested.Added());

        protected override bool Filter(InputEntity entity) => entity.hasTownBestiaryPageRequested;

        protected override void Execute(List<InputEntity> entities)
        {
            var menu = _menus.GetSingleEntity();

            for (var i = 0; i < entities.Count; i++)
            {
                var request = entities[i];

                if (menu != null)
                {
                    var page = Mathf.Clamp(menu.townBestiaryPage.Value + request.townBestiaryPageRequested.Direction, 0, _catalog.SpreadCount - 1);

                    if (page != menu.townBestiaryPage.Value)
                        menu.ReplaceTownBestiaryPage(page);
                }

                request.RemoveTownBestiaryPageRequested();
                request.isDestructed = true;
            }
        }
    }
}
