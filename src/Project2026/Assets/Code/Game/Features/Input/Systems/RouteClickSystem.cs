using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Input.Systems
{
    public class RouteClickSystem : IExecuteSystem
    {
        private readonly IGroup<InputEntity> _clicks;
        private readonly IGroup<GameEntity> _abilityTargeting;

        private readonly List<InputEntity> _clicksBuffer = new(4);

        public RouteClickSystem()
        {
            _clicks = Contexts.sharedInstance.input.GetGroup(InputMatcher
                .AllOf(InputMatcher.ClickInput)
                .NoneOf(InputMatcher.Destructed));

            _abilityTargeting = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(GameMatcher.AbilityTargeting)
                .NoneOf(GameMatcher.Destructed));
        }

        public void Execute()
        {
            var targetingActive = _abilityTargeting.count > 0;
            var clicks = _clicks.GetEntities(_clicksBuffer);

            for (var i = 0; i < clicks.Count; i++)
            {
                var click = clicks[i];

                if (click.isCancelClick && targetingActive)
                {
                    click.isCancelIntent = true;
                    continue;
                }

                if (!click.isPrimaryClick)
                    continue;

                if (click.isPointerOverUI)
                    continue;

                // While a spell is aimed the click is always the cast: towers and their places under it do not react.
                if (targetingActive)
                    click.isAbilityCastIntent = true;
                else
                    click.isEntityInteractIntent = true;
            }
        }
    }
}
