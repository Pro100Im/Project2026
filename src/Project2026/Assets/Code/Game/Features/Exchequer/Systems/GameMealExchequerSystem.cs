using Code.Game.Features.Audio;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Exchequer.Systems
{
    public class GameMealExchequerSystem : ReactiveSystem<GameEntity>
    {
        private readonly IGroup<MetaEntity> _exchequer;

        public GameMealExchequerSystem() : base(Contexts.sharedInstance.game)
        {
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerMealCapacity));
        }

        protected override ICollector<GameEntity> GetTrigger(IContext<GameEntity> context) =>
           context.CreateCollector(GameMatcher.ExchequerMealChangeRequest.Added());

        protected override bool Filter(GameEntity entity) => entity.hasExchequerMealChangeRequest;

        protected override void Execute(List<GameEntity> entities)
        {
            var exchequer = _exchequer.GetSingleEntity();

            if (exchequer == null)
                return;

            var newValue = exchequer.exchequerMealCapacity.Value;

            var gained = false;

            for (var i = 0; i < entities.Count; i++)
            {
                var change = entities[i].exchequerMealChangeRequest.Value;
                newValue += change;
                gained |= change > 0;
            }

            if (gained)
                AudioRequests.Play(SoundId.Meal);

            exchequer.ReplaceExchequerMealCapacity(newValue);
            exchequer.gameExchequer.Value.SetMeal(newValue);
        }
    }
}