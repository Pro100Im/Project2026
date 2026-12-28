using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Bestiary.Systems
{
    // The first kill of a kind opens its bestiary page, whatever the outcome of the battle.
    public class BestiaryDiscoverSystem : IExecuteSystem
    {
        private readonly IUserProgressService _progress;
        private readonly IGroup<GameEntity> _killed;

        private readonly List<GameEntity> _buffer = new(86);

        public BestiaryDiscoverSystem(IUserProgressService progress)
        {
            _progress = progress;
            _killed = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Enemy,
                    GameMatcher.EnemyKind,
                    GameMatcher.Dead)
                .NoneOf(GameMatcher.Destructed));
        }

        public void Execute()
        {
            var killed = _killed.GetEntities(_buffer);

            for (var i = 0; i < killed.Count; i++)
            {
                _progress.DiscoverEnemy(killed[i].enemyKind.Value);
                killed[i].RemoveEnemyKind(); // the body stays for a while: count it once
            }
        }
    }
}
