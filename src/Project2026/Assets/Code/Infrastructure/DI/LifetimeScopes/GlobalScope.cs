using Code.Game.Common.Cameras;
using Code.Game.StaticData.Configs;
using Code.Game.Common.Random;
using Code.Game.Common.Time;
using Code.Game.Common.UI;
using Code.Game.Common.UI.Transition;
using Code.Game.Input.Service;
using Code.Infrastructure.AssetManagement;
using Code.Infrastructure.DI.EntryPoints;
using Code.Infrastructure.Helpers;
using Code.Infrastructure.Loading;
using Code.Infrastructure.Persistence;
using Code.Infrastructure.Systems;
using UnityEngine;
using VContainer;
using VContainer.Unity;

namespace Code.Infrastructure.DI.LifetimeScopes
{
    public class GlobalScope : LifetimeScope
    {
        [SerializeField] private CoroutineRunner _coroutineRunner;
        [SerializeField] private TransitionScreen _transitionScreen;
        [SerializeField] private CinemachineCameraService _cameraSirvice;
        [Space]
        [SerializeField] private GameObject _eventSystem;
        [SerializeField] private GameObject _audioListener;
        [SerializeField] private ResearchCatalog _researchCatalog;
        [SerializeField] private UnitRoster _unitRoster;
        [SerializeField] private TowerRoster _towerRoster;
        [SerializeField] private AbilityRoster _abilityRoster;
        [SerializeField] private LevelCatalog _levelCatalog;
        [SerializeField] private BestiaryCatalog _bestiaryCatalog;
        [SerializeField] private AudioConfig _audioConfig;
        [SerializeField] private StartingResourcesConfig _startingResources;

        protected override void Configure(IContainerBuilder builder)
        {
            BindCommonServices(builder);
            BindAssetManagementServices(builder);
            BindGameFactories(builder);

            builder.RegisterComponentInNewPrefab(_coroutineRunner, Lifetime.Singleton).DontDestroyOnLoad().AsImplementedInterfaces();
            builder.RegisterComponentInNewPrefab(_transitionScreen, Lifetime.Singleton).DontDestroyOnLoad().AsImplementedInterfaces().AsSelf();
            builder.RegisterComponentInNewPrefab(_cameraSirvice, Lifetime.Singleton).DontDestroyOnLoad().AsImplementedInterfaces().AsSelf();

            builder.RegisterEntryPoint<GlobalWorld>().WithParameter("eventSystem", _eventSystem).WithParameter("audioListener", _audioListener);
        }

        private void BindCommonServices(IContainerBuilder builder)
        {
            builder.Register<ITimeService, UnityTimeService>(Lifetime.Singleton);
            builder.Register<IRandomService, RandomService>(Lifetime.Singleton);
            builder.Register<ISceneLoader, SceneLoader>(Lifetime.Singleton);
            builder.Register<UIService>(Lifetime.Singleton);
            builder.Register<IInputService, InputService>(Lifetime.Singleton);
            builder.Register<IStorageService, JsonFileStorageService>(Lifetime.Singleton);
            builder.RegisterInstance(_startingResources != null
                ? _startingResources
                : ScriptableObject.CreateInstance<StartingResourcesConfig>()); // field defaults until assigned
            builder.RegisterEntryPoint<UserProgressService>().As<IUserService>().As<IUserProgressService>();

            if (_researchCatalog != null)
                builder.RegisterInstance(_researchCatalog);

            if (_unitRoster != null)
                builder.RegisterInstance(_unitRoster);

            if (_towerRoster != null)
                builder.RegisterInstance(_towerRoster);

            if (_abilityRoster != null)
                builder.RegisterInstance(_abilityRoster);

            if (_levelCatalog != null)
                builder.RegisterInstance(_levelCatalog);

            builder.RegisterInstance(_bestiaryCatalog != null
                ? _bestiaryCatalog
                : ScriptableObject.CreateInstance<BestiaryCatalog>()); // an empty book until assigned

            if (_audioConfig != null)
                builder.RegisterInstance(_audioConfig);
            else
                builder.RegisterInstance(ScriptableObject.CreateInstance<AudioConfig>()); // silent until assigned
        }

        private void BindAssetManagementServices(IContainerBuilder builder)
        {
            builder.Register<IAssetProvider, AssetProvider>(Lifetime.Singleton);
        }

        private void BindGameFactories(IContainerBuilder builder)
        {
            builder.Register<ISystemFactory, SystemFactory>(Lifetime.Singleton);
        }
    }
}
