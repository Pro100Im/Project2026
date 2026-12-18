using Code.Game.Common.Entity;
using Code.Game.Common.Time;
using Code.Game.Features.Audio;
using Code.Game.Common.UI.Transition;
using Code.Game.Features;
using Code.Game.Features.Speed;
using Code.Infrastructure.Identifiers;
using Code.Infrastructure.Systems;
using Code.Infrastructure.View;
using Code.Infrastructure.View.Pool;
using Cysharp.Threading.Tasks;
using System;
using System.Collections.Generic;
using UnityEngine;
using VContainer.Unity;

namespace Code.Infrastructure.DI.EntryPoints
{
    public class GameWorld : ITickable, IInitializable, IDisposable
    {
        private readonly ISystemFactory _systems;
        private readonly TransitionScreen _transitionScreen;
        private readonly IEntityViewPool _viewPool;
        private readonly ITimeService _timeService;

        private GameTickFeature _gameTickFeature;
        private readonly List<GameEntity> _viewReleaseBuffer = new(Code.Game.Features.Level.LevelBuffers.DefaultCapacity);

        public GameWorld(
            TransitionScreen transitionScreen,
            ISystemFactory systems,
            IEntityViewPool viewPool,
            ITimeService timeService)
        {
            _systems = systems;
            _transitionScreen = transitionScreen;
            _viewPool = viewPool;
            _timeService = timeService;
        }

        public void Initialize()
        {
            _timeService.StartTime();
            _timeService.TimeScale = GameSpeedValues.Normal;
            CreateGameSession();
        }

        private void CreateGameSession()
        {
            var entity = CreateGameEntity.Empty();
            entity.isGameSession = true;
            entity.AddBattleTownGold(0);
            entity.AddGameSpeed(GameSpeedValues.Normal);

            _gameTickFeature = _systems.Create<GameTickFeature>();
            _gameTickFeature.ActivateReactiveSystems();

            _gameTickFeature.Initialize();

            AudioRequests.Music(MusicId.Battle);

            _transitionScreen.Hide().Forget();
        }

        public void Tick()
        {
            _gameTickFeature?.Execute();
            _gameTickFeature?.Cleanup();
        }

        public void Dispose()
        {
            if (_gameTickFeature == null)
                return;

            _gameTickFeature.DeactivateReactiveSystems();

            ReleaseAllBoundViews();

            _gameTickFeature.ClearReactiveSystems();
            _gameTickFeature.TearDown();

            DisposeLevelArena();

            Contexts.sharedInstance.game.Reset();
            Contexts.sharedInstance.meta.Reset();

            // Removed components wait in Entitas pools with their last values (spawn maps, entity configs...):
            // drop them so nothing from the finished level stays reachable.
            Contexts.sharedInstance.game.ClearComponentPools();

            EntityIdentifier.Reset();
            _timeService.StartTime();
            _timeService.TimeScale = GameSpeedValues.Normal;
            _viewPool.Clear();

            _gameTickFeature = null;
        }

        // Safety net: the level map frees its arena when its view unbinds; this covers a map that never unbound.
        private static void DisposeLevelArena()
        {
            var map = Contexts.sharedInstance.game.GetGroup(GameMatcher.Arena).GetSingleEntity();

            if (map == null)
                return;

            map.arena.Value?.Dispose();
            map.arena.Value = null;
        }

        private void ReleaseAllBoundViews()
        {
            var entities = Contexts.sharedInstance.game.GetGroup(GameMatcher.View).GetEntities(_viewReleaseBuffer);

            for (var i = 0; i < entities.Count; i++)
            {
                var entity = entities[i];
                if (!entity.hasView)
                    continue;

                entity.view.Value.ReleaseEntity();
            }

            var metaViews = UnityEngine.Object.FindObjectsByType<MetaEntityBehaviour>(FindObjectsInactive.Include);

            for (var i = 0; i < metaViews.Length; i++)
            {
                if (metaViews[i].Entity != null)
                    metaViews[i].ReleaseEntity();
            }
        }
    }
}
