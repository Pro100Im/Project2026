using Code.Game.Features.Enemy;
using Code.Game.StaticData.Configs;
using Code.Game.StaticData.Data;
using Code.Game.StaticData.Property;
using Code.Infrastructure.Persistence;
using Code.Meta.UI.MainMenu;
using Entitas;
using System;
using System.Collections.Generic;

namespace Code.Meta.Features.LevelMap.Systems
{
    /// <summary>
    /// Sums up the waves of the chosen node for the briefing. Built only when the choice changes.
    /// Enemies the player has not killed yet stay silhouettes, as in the bestiary.
    /// </summary>
    public class LevelBriefingRenderSystem : IExecuteSystem
    {
        private const int NotInBook = -1;

        private readonly IUserProgressService _progress;
        private readonly BestiaryCatalog _catalog;
        private readonly IGroup<MetaEntity> _menus;
        private readonly IGroup<MetaEntity> _nodes;
        private readonly List<MetaEntity> _buffer = new(64);
        private readonly List<int> _present = new(16);
        private readonly List<LevelBriefingView.Card> _cards = new(LevelBriefingView.MaxCards);
        private readonly int[] _counts; // by index in the bestiary

        private string _rendered;

        public LevelBriefingRenderSystem(IUserProgressService progress, BestiaryCatalog catalog)
        {
            _progress = progress;
            _catalog = catalog;
            _counts = new int[catalog.Count];

            var meta = Contexts.sharedInstance.meta;
            _menus = meta.GetGroup(MetaMatcher.LevelMapMenu);
            _nodes = meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.LevelNode,
                    MetaMatcher.LevelNodeId,
                    MetaMatcher.LevelNodeTitle));
        }

        public void Execute()
        {
            var menu = _menus.GetSingleEntity();

            if (menu == null)
                return;

            var id = menu.hasLevelBriefingNode ? menu.levelBriefingNode.Value : null;

            if (id == _rendered)
                return;

            _rendered = id;
            var view = menu.levelMapMenu.Value.Briefing;
            var node = id != null ? Find(id) : null;

            if (node == null)
            {
                view.Hide();
                return;
            }

            Render(view, node);
            view.Show();
        }

        private void Render(LevelBriefingView view, MetaEntity node)
        {
            var waves = node.hasLevelNodeWaves ? node.levelNodeWaves.Value.WaveDatas : Array.Empty<WaveData>();
            var outside = Count(waves, out var total);
            var hasUnknown = outside > 0;

            _present.Clear();
            _cards.Clear();

            for (var i = 0; i < _counts.Length; i++)
            {
                if (_counts[i] == 0)
                    continue;

                _present.Add(i);
                hasUnknown |= !IsDiscovered(i);
            }

            _present.Sort(CompareByCount);

            for (var i = 0; i < _present.Count && i < LevelBriefingView.MaxCards; i++)
            {
                var index = _present[i];
                var entry = _catalog.Get(index);
                var discovered = IsDiscovered(index);

                _cards.Add(new LevelBriefingView.Card(
                    entry.Portrait,
                    discovered ? entry.Title?.ToUpperInvariant() : LevelBriefingText.Unknown,
                    LevelBriefingText.Amount(_counts[index]),
                    discovered));
            }

            var topCount = outside;
            string topName = null;

            if (_present.Count > 0 && _counts[_present[0]] >= outside)
            {
                topCount = _counts[_present[0]];
                topName = IsDiscovered(_present[0]) ? _catalog.Get(_present[0]).Title : null;
            }

            view.Set(
                node.levelNodeId.Value,
                LevelBriefingText.Title(node.levelNodeTitle.Value),
                LevelBriefingText.Waves(waves.Length),
                LevelBriefingText.Description(waves, total, topCount, topName, hasUnknown, _present.Count > LevelBriefingView.MaxCards),
                _cards);
        }

        // Fills _counts. Returns how many enemies have no page in the bestiary.
        private int Count(WaveData[] waves, out int total)
        {
            Array.Clear(_counts, 0, _counts.Length);
            var outside = 0;
            total = 0;

            for (var i = 0; i < waves.Length; i++)
            {
                var configs = waves[i].EntityConfigs;

                for (var j = 0; j < configs.Length; j++)
                {
                    if (configs[j] == null)
                        continue;

                    var index = IndexOf(configs[j].GetProperty<EnemyKindProperty>()?.Kind ?? EnemyKind.None);
                    total++;

                    if (index == NotInBook)
                        outside++;
                    else
                        _counts[index]++;
                }
            }

            return outside;
        }

        private int IndexOf(EnemyKind kind)
        {
            if (kind == EnemyKind.None)
                return NotInBook;

            for (var i = 0; i < _catalog.Count; i++)
            {
                if (_catalog.Get(i).Kind == kind)
                    return i;
            }

            return NotInBook;
        }

        private bool IsDiscovered(int index) => _progress.IsEnemyDiscovered(_catalog.Get(index).Kind);

        // The biggest group first, equal groups in book order.
        private int CompareByCount(int a, int b)
        {
            var byCount = _counts[b].CompareTo(_counts[a]);
            return byCount != 0 ? byCount : a.CompareTo(b);
        }

        private MetaEntity Find(string id)
        {
            var nodes = _nodes.GetEntities(_buffer);

            for (var i = 0; i < nodes.Count; i++)
            {
                if (nodes[i].levelNodeId.Value == id)
                    return nodes[i];
            }

            return null;
        }
    }
}
