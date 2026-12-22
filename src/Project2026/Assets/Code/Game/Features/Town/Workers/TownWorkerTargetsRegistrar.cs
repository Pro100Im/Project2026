using Code.Infrastructure.View.Registrars;
using System;
using UnityEngine;

namespace Code.Game.Features.Town.Workers
{
    /// <summary>What the workers of the building strike outside instead of its walls, like the trees near the sawmill.</summary>
    public class TownWorkerTargetsRegistrar : TownEntityComponentRegistrar
    {
        // In the order of TownWorkerConfig.WorkPlaces, whose offsets are then counted from the target.
        [SerializeField] private Transform[] _targets = Array.Empty<Transform>();

        public override void RegisterComponents()
        {
            var targets = new TownWorkerTarget[_targets.Length];

            for (var i = 0; i < targets.Length; i++)
            {
                if (_targets[i])
                    targets[i] = new TownWorkerTarget { View = _targets[i], Origin = _targets[i].position };
            }

            Entity.AddTownWorkerTargets(targets);
        }

        public override void UnregisterComponents()
        {
            if (Entity.hasTownWorkerTargets)
                Entity.RemoveTownWorkerTargets();
        }
    }
}
