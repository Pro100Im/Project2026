using Code.Game.Features.Audio;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Exchequer.Systems
{
    public class GameGoldExchequerSystem : ReactiveSystem<GameEntity>
    {
        private readonly IGroup<MetaEntity> _exchequer;

        public GameGoldExchequerSystem() : base(Contexts.sharedInstance.game)
        {
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerGoldCapacity));
        }

        protected override ICollector<GameEntity> GetTrigger(IContext<GameEntity> context) =>
           context.CreateCollector(GameMatcher.ExchequerGoldChangeRequest.Added());

        protected override bool Filter(GameEntity entity) => entity.hasExchequerGoldChangeRequest;

        protected override void Execute(List<GameEntity> entities)
        {
            var exchequer = _exchequer.GetSingleEntity();

            if (exchequer == null)
                return;

            var newValue = exchequer.exchequerGoldCapacity.Value;

            var gained = false;

            for (var i = 0; i < entities.Count; i++)
            {
                var change = entities[i].exchequerGoldChangeRequest.Value;
                newValue += change;
                gained |= change > 0;
            }

            if (gained)
                AudioRequests.Play(SoundId.Gold);

            exchequer.ReplaceExchequerGoldCapacity(newValue);
            exchequer.gameExchequer.Value.SetGold(newValue);
        }
    }
}