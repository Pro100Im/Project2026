using Code.Game.StaticData.Configs;
using Code.Infrastructure.DI.EntryPoints;
using Code.Infrastructure.Systems;
using Code.Infrastructure.View;
using Code.Infrastructure.View.Pool;
using UnityEngine;
using VContainer;
using VContainer.Unity;

namespace Code.Infrastructure.DI.LifetimeScopes
{
    public class TownScope : LifetimeScope
    {
        [SerializeField] private EntityBehaviour _floatingTextPrefab;
        [SerializeField] private TownCitizensConfig _citizensConfig;

        protected override void Configure(IContainerBuilder builder)
        {
            BindServices(builder);
            BindGameFactories(builder);

            builder.RegisterInstance(_floatingTextPrefab);
            builder.RegisterInstance(_citizensConfig);
            builder.RegisterEntryPoint<TownWorld>();
        }

        private void BindServices(IContainerBuilder builder)
        {
            builder.Register<IEntityViewPool, EntityViewPoolService>(Lifetime.Singleton);
            builder.RegisterComponentInHierarchy<TownScreen>();
        }

        private void BindGameFactories(IContainerBuilder builder)
        {
            builder.Register<ISystemFactory, SystemFactory>(Lifetime.Singleton);
        }
    }
}
