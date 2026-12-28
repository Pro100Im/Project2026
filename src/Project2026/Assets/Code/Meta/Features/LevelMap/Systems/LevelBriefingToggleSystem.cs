using Entitas;
using System.Collections.Generic;

namespace Code.Meta.Features.LevelMap.Systems
{
    /// <summary>
    /// Opens the briefing of a playable node over the open map, or closes it.
    /// Reacts only to the input context, see <see cref="LevelMapMenuToggleSystem"/>.
    /// </summary>
    public class LevelBriefingToggleSystem : ReactiveSystem<InputEntity>
    {
        private readonly IGroup<MetaEntity> _menus;
        private readonly IGroup<MetaEntity> _nodes;
        private readonly List<MetaEntity> _buffer = new(64);

        public LevelBriefingToggleSystem() : base(Contexts.sharedInstance.input)
        {
            var meta = Contexts.sharedInstance.meta;
            _menus = meta.GetGroup(MetaMatcher.LevelMapMenu);
            _nodes = meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.LevelNode,
                    MetaMatcher.LevelNodeId,
                    MetaMatcher.LevelNodeState));
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(
                InputMatcher.LevelBriefingOpenRequested.Added(),
                InputMatcher.LevelBriefingCloseRequested.Added());

        protected override bool Filter(InputEntity entity) =>
            entity.hasLevelBriefingOpenRequested || entity.isLevelBriefingCloseRequested;

        protected override void Execute(List<InputEntity> entities)
        {
            var menu = _menus.GetSingleEntity();

            for (var i = 0; i < entities.Count; i++)
            {
                var request = entities[i];

                if (menu != null && request.hasLevelBriefingOpenRequested)
                    TryOpen(menu, request.levelBriefingOpenRequested.Value);
                else if (menu != null && menu.hasLevelBriefingNode)
                    menu.RemoveLevelBriefingNode();

                request.Destroy();
            }
        }

        private void TryOpen(MetaEntity menu, string id)
        {
            if (menu.isLevelMapMenuOpened && IsPlayable(id))
                menu.ReplaceLevelBriefingNode(id);
        }

        private bool IsPlayable(string id)
        {
            var nodes = _nodes.GetEntities(_buffer);

            for (var i = 0; i < nodes.Count; i++)
            {
                if (nodes[i].levelNodeId.Value != id)
                    continue;

                var state = nodes[i].levelNodeState.Value;
                return state == LevelNodeState.Available || state == LevelNodeState.Completed;
            }

            return false;
        }
    }
}
