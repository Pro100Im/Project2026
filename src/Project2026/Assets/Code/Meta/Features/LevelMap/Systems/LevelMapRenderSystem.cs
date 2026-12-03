using Code.Game.StaticData.Configs;
using Code.Meta.UI.MainMenu;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Meta.Features.LevelMap.Systems
{
    /// <summary>
    /// Pushes the map to the view when the open map is dirty. Hidden nodes stay under the clouds; a road is shown from an open (available/completed) node to a visible one.
    /// </summary>
    public class LevelMapRenderSystem : IExecuteSystem
    {
        private readonly IGroup<MetaEntity> _menus;
        private readonly IGroup<MetaEntity> _nodes;
        private readonly List<MetaEntity> _buffer = new(64);
        private readonly List<LevelMapLink> _links = new(96);

        public LevelMapRenderSystem()
        {
            var meta = Contexts.sharedInstance.meta;
            _menus = meta.GetGroup(MetaMatcher.LevelMapMenu);
            _nodes = meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.LevelNode,
                    MetaMatcher.LevelNodeId,
                    MetaMatcher.LevelNodeRequires,
                    MetaMatcher.LevelNodeTitle,
                    MetaMatcher.LevelNodePosition,
                    MetaMatcher.LevelNodeStars,
                    MetaMatcher.LevelNodeState));
        }

        public void Execute()
        {
            var menu = _menus.GetSingleEntity();

            if (menu == null || !menu.isLevelMapMenuOpened || !menu.isLevelMapDirty)
                return;

            menu.isLevelMapDirty = false;

            var view = menu.levelMapMenu.Value;
            view.SetMap(
                menu.hasLevelMapSize ? menu.levelMapSize.Value : Vector2.zero,
                menu.hasLevelMapBackground ? menu.levelMapBackground.Value : null);
            view.SetVeil(menu.hasLevelMapVeil ? menu.levelMapVeil.Value : null);

            var nodes = _nodes.GetEntities(_buffer);
            var stars = 0;
            _links.Clear();

            for (var i = 0; i < nodes.Count; i++)
            {
                var node = nodes[i];
                var state = node.levelNodeState.Value;
                stars += node.levelNodeStars.Value;

                view.SetNode(
                    node.levelNodeId.Value,
                    node.levelNodeTitle.Value,
                    node.hasLevelNodeShape ? node.levelNodeShape.Value : LevelNodeShape.Circle,
                    state,
                    Seen(node),
                    node.levelNodeStars.Value,
                    node.levelNodePosition.Value);

                if (state == LevelNodeState.Hidden)
                    continue;

                AddRoads(node, nodes);
            }

            view.SetLinks(_links);
            view.SetStars(stars, nodes.Count * LevelConfig.MaxStars);
        }

        private void AddRoads(MetaEntity node, List<MetaEntity> nodes)
        {
            var requires = node.levelNodeRequires.Value;

            if (requires == null)
                return;

            for (var r = 0; r < requires.Length; r++)
            {
                var parent = Find(requires[r], nodes);

                if (parent == null || !IsOpen(parent.levelNodeState.Value))
                    continue;

                // The player has not seen this road yet: the view draws it in.
                var fresh = !IsOpen(Seen(parent)) || Seen(node) == LevelNodeState.Hidden;

                _links.Add(new LevelMapLink(
                    parent.levelNodePosition.Value,
                    node.levelNodePosition.Value,
                    parent.isLevelNodeCompleted,
                    fresh));
            }
        }

        // No seen record yet means the node was never shown: treat it as still under the clouds.
        private static LevelNodeState Seen(MetaEntity node) =>
            node.hasLevelNodeSeenState ? node.levelNodeSeenState.Value : LevelNodeState.Hidden;

        private static bool IsOpen(LevelNodeState state) =>
            state == LevelNodeState.Available || state == LevelNodeState.Completed;

        private static MetaEntity Find(string id, List<MetaEntity> nodes)
        {
            for (var i = 0; i < nodes.Count; i++)
            {
                if (nodes[i].levelNodeId.Value == id)
                    return nodes[i];
            }

            return null;
        }
    }
}
