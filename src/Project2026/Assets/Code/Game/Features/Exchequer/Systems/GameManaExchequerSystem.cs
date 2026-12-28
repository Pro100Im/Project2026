using Code.Game.Features.Audio;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Exchequer.Systems
{
    public class GameManaExchequerSystem : ReactiveSystem<GameEntity>
    {
        private readonly IGroup<MetaEntity> _exchequer;

        public GameManaExchequerSystem() : base(Contexts.sharedInstance.game)
        {
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerManaCapacity));
        }

        protected override ICollector<GameEntity> GetTrigger(IContext<GameEntity> context) =>
           context.CreateCollector(GameMatcher.ExchequerManaChangeRequest.Added());

        protected override bool Filter(GameEntity entity) => entity.hasExchequerManaChangeRequest;

        protected override void Execute(List<GameEntity> entities)
        {
            var exchequer = _exchequer.GetSingleEntity();

            if (exchequer == null)
                return;

            var newValue = exchequer.exchequerManaCapacity.Value;

            var gained = false;

            for (var i = 0; i < entities.Count; i++)
            {
                var change = entities[i].exchequerManaChangeRequest.Value;
                newValue += change;
                gained |= change > 0 && !entities[i].isExchequerChangeSilent;
            }

            if (gained)
                AudioRequests.Play(SoundId.Mana);

            exchequer.ReplaceExchequerManaCapacity(newValue);
            exchequer.gameExchequer.Value.SetMana(newValue);
        }
    }
}