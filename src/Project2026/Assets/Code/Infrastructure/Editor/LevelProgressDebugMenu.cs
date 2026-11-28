#if UNITY_EDITOR
using Code.Game.StaticData.Configs;
using Code.Infrastructure.DI.LifetimeScopes;
using Code.Infrastructure.Persistence;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using VContainer;

namespace Code.Infrastructure.Editor
{
    public static class LevelProgressDebugMenu
    {
        private static readonly List<MetaEntity> NodesBuffer = new(64);

        [MenuItem("Tools/Levels/Reset Level Progress", false, 20)]
        private static void ResetLevelProgress()
        {
            if (TryGetLiveProgress(out var progress))
            {
                progress.ResetLevels();

                var nodes = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.LevelNode).GetEntities(NodesBuffer);

                for (var i = 0; i < nodes.Count; i++)
                {
                    nodes[i].isLevelNodeCompleted = false;
                    nodes[i].ReplaceLevelNodeStars(0);
                }

                var menu = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.LevelMapMenu).GetSingleEntity();

                if (menu != null)
                    menu.isLevelMapDirty = true;

                return;
            }

            var storage = new JsonFileStorageService();

            if (!storage.TryLoad<UserSaveData>(UserProgressService.SaveKey, out var save) || save?.Campaign?.Levels == null)
                return;

            save.Campaign.Levels.Clear();
            save.Campaign.CompletedLevels = null;
            save.Campaign.Seen?.Clear();
            storage.Save(UserProgressService.SaveKey, save);
        }

        // Keeps completed levels; only the map reveal / unlock animations will play again.
        [MenuItem("Tools/Levels/Reset Seen Levels", false, 21)]
        private static void ResetSeenLevels()
        {
            if (TryGetLiveProgress(out var progress))
            {
                progress.ResetSeenLevels();

                // Re-read on the next render of the open map; it replays the reveal.
                var menu = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.LevelMapMenu).GetSingleEntity();

                if (menu != null)
                    menu.isLevelMapDirty = true;

                return;
            }

            var storage = new JsonFileStorageService();

            if (!storage.TryLoad<UserSaveData>(UserProgressService.SaveKey, out var save) || save?.Campaign?.Seen == null)
                return;

            save.Campaign.Seen.Clear();
            storage.Save(UserProgressService.SaveKey, save);
        }

        // Every map node completed with max stars: the whole map opens and any level can be picked.
        // In Play Mode it updates the live progress and the open map; otherwise it edits the save file.
        [MenuItem("Tools/Levels/Complete All Levels", false, 22)]
        private static void CompleteAllLevels()
        {
            var catalog = AssetDatabase.LoadAssetAtPath<LevelCatalog>(LevelCatalog.AssetPath);

            if (catalog == null || catalog.Count == 0)
            {
                Debug.LogError($"[LevelProgressDebugMenu] No level nodes in {LevelCatalog.AssetPath}.");
                return;
            }

            var stars = LevelConfig.MaxStars;

            if (TryGetLiveProgress(out var progress))
            {
                for (var i = 0; i < catalog.Count; i++)
                {
                    var node = catalog.Get(i);

                    if (node != null)
                        progress.CompleteLevel(node.Id, stars);
                }

                progress.Flush();

                var nodes = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.LevelNode).GetEntities(NodesBuffer);

                for (var i = 0; i < nodes.Count; i++)
                {
                    nodes[i].isLevelNodeCompleted = true;
                    nodes[i].ReplaceLevelNodeStars(stars);
                }

                var menu = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.LevelMapMenu).GetSingleEntity();

                if (menu != null)
                    menu.isLevelMapDirty = true;

                Debug.Log($"[LevelProgressDebugMenu] Completed {catalog.Count} levels (live).");
                return;
            }

            var storage = new JsonFileStorageService();

            if (!storage.TryLoad<UserSaveData>(UserProgressService.SaveKey, out var save) || save == null)
                save = new UserSaveData();

            save.Campaign ??= new CampaignProgressData();
            save.Campaign.Levels ??= new List<LevelProgressData>(catalog.Count);

            for (var i = 0; i < catalog.Count; i++)
            {
                var node = catalog.Get(i);

                if (node == null || string.IsNullOrEmpty(node.Id))
                    continue;

                var level = save.Campaign.Levels.Find(l => l.Id == node.Id);

                if (level == null)
                    save.Campaign.Levels.Add(new LevelProgressData { Id = node.Id, Stars = stars });
                else
                    level.Stars = Mathf.Max(level.Stars, stars);
            }

            storage.Save(UserProgressService.SaveKey, save);
            Debug.Log($"[LevelProgressDebugMenu] Completed {catalog.Count} levels in the save file.");
        }

        private static bool TryGetLiveProgress(out IUserProgressService progress)
        {
            progress = null;

            if (!Application.isPlaying)
                return false;

            var scopes = Object.FindObjectsByType<GlobalScope>(FindObjectsInactive.Include);

            for (var i = 0; i < scopes.Length; i++)
            {
                var container = scopes[i].Container;

                if (container != null && container.TryResolve(out progress) && progress != null)
                    return true;
            }

            return false;
        }
    }
}
#endif
