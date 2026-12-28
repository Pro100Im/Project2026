using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    public class TownBestiaryMenuOpenSystem : ReactiveSystem<TownEntity>
    {
        public TownBestiaryMenuOpenSystem() : base(Contexts.sharedInstance.town) { }

        protected override ICollector<TownEntity> GetTrigger(IContext<TownEntity> context) =>
            context.CreateCollector(TownMatcher.TownBestiaryMenuOpened.AddedOrRemoved());

        protected override bool Filter(TownEntity entity) => entity.hasTownBestiaryMenu;

        protected override void Execute(List<TownEntity> entities)
        {
            for (var i = 0; i < entities.Count; i++)
            {
                var menu = entities[i];

                if (menu.isTownBestiaryMenuOpened)
                {
                    menu.townBestiaryMenu.Value.Show();
                    continue;
                }

                // However the book was closed, the details close with it.
                if (menu.hasTownBestiaryDetailsIndex)
                    menu.RemoveTownBestiaryDetailsIndex();

                menu.townBestiaryMenu.Value.Hide();
            }
        }
    }
}
