using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Workers.Systems
{
    /// <summary>Draws workers: place, side and the frame of what they are doing.</summary>
    public class TownWorkerAnimationSystem : IExecuteSystem
    {
        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _workers;

        private readonly List<TownEntity> _buildingsBuffer = new(16);
        private readonly List<TownEntity> _workersBuffer = new(16);

        public TownWorkerAnimationSystem()
        {
            var town = Contexts.sharedInstance.town;
            _buildings = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingConfig));
            _workers = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownWorker,
                    TownMatcher.TownCitizenView));
        }

        public void Execute()
        {
            var buildings = _buildings.GetEntities(_buildingsBuffer);
            var workers = _workers.GetEntities(_workersBuffer);

            for (var i = 0; i < workers.Count; i++)
            {
                var worker = workers[i];
                var view = worker.townCitizenView.Value;

                view.SetPosition(worker.townCitizenPosition.Value);
                view.SetVisible(!worker.isTownWorkerInside || worker.townWorkerState.Value != TownWorkerState.Work);

                for (var b = 0; b < buildings.Count; b++)
                {
                    if (buildings[b].townBuildingType.Value != worker.townWorkerHome.Building)
                        continue;

                    SetFrame(worker, buildings[b].townBuildingConfig.Value.Worker);
                    break;
                }
            }
        }

        private static void SetFrame(TownEntity worker, TownWorkerConfig config)
        {
            var state = worker.townWorkerState.Value;
            var animation = config.GetAnimation(state);
            var frames = animation.GetFrames(worker.townCitizenLook.Value);

            if (frames.Length == 0)
                return;

            // Counted from the start of the state, so it opens with the first frame. The first work of a new worker
            // is longer than usual and makes this negative.
            var time = config.GetDuration(state) - worker.townWorkerTimer.Value;
            var index = Mathf.FloorToInt(time * animation.Fps) % frames.Length;

            if (index < 0)
                index += frames.Length;

            worker.townCitizenView.Value.SetFrame(frames[index], worker.isTownCitizenFacingLeft);
        }
    }
}
