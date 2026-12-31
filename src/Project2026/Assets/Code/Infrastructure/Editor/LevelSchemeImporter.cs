#if UNITY_EDITOR
using Code.Game.Features.Player.Registrars;
using Code.Game.StaticData.Configs;
using Newtonsoft.Json;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Tilemaps;

namespace Code.Infrastructure.Editor
{
    /// <summary>
    /// Builds a level prefab from its cell scheme in levels.json (written by Docs/reference-analysis/build).
    /// A new level starts as a copy of the stub level without its art. Building an existing one again only
    /// refreshes the gameplay tilemaps, the tower places and the castle: decor, environment and waves stay.
    /// </summary>
    public static class LevelSchemeImporter
    {
        private const string SchemesPath = "Docs/reference-analysis/levels.json";
        private const string TemplatePath = "Assets/Prefabs/Level/Level1/Level_01.prefab";
        private const string TemplateConfigPath = "Assets/Configs/Game/Levels/Level1/LevelConfig.asset";
        private const string TowerPrefabPath = "Assets/Prefabs/Tower/Tower.prefab";
        private const string PrefabsRoot = "Assets/Prefabs/Level";
        private const string ConfigsRoot = "Assets/Configs/Game/Levels";

        private const int Width = 50;
        private const int Height = 28;
        private const int TowerSize = 2;
        private const int CastleWidth = 10;
        private const int CastleHeight = 4;

        // Sprites stand on their cells, so the objects sit above the center of the footprint.
        private const float TowerLift = 0.6f;
        // Right above a road the base would touch its edge, so a strip of grass is left under it.
        private const float TowerAboveRoadLift = 0.8f;
        private const float CastleLift = 0.81f;

        private static readonly Vector3Int[] Sides = { Vector3Int.right, Vector3Int.left, Vector3Int.up, Vector3Int.down };

        private class SchemeFile
        {
            public List<Scheme> levels;
        }

        private class Scheme
        {
            public string id;
            public string title;
            public int[][] slots;
            public string[] rows;
        }

        public static string PrefabPathOf(string id) => $"{PrefabsRoot}/{id}/{id}.prefab";
        public static string ConfigPathOf(string id) => $"{ConfigsRoot}/{id}/LevelConfig.asset";

        public static bool Build(int number)
        {
            var id = LevelCatalogDefaults.IdOf(number);
            var scheme = JsonConvert.DeserializeObject<SchemeFile>(File.ReadAllText(SchemesPath))
                .levels.Find(l => l.id == id);

            if (scheme == null)
            {
                Debug.LogError($"[LevelSchemeImporter] {id} is not in {SchemesPath}.");
                return false;
            }

            var walkable = Cells(scheme, "S#DPC");
            var spawn = Cells(scheme, "S");
            var castle = Cells(scheme, "C");
            var goals = walkable.Where(c => !castle.Contains(c) && Sides.Any(s => castle.Contains(c + s))).ToHashSet();
            var slots = scheme.slots.Select(s => ToCell(s[0], s[1] + TowerSize - 1)).ToList();
            var errors = Validate(walkable, spawn, castle, goals, slots);

            if (errors.Count > 0)
            {
                Debug.LogError($"[LevelSchemeImporter] {id} is not built:\n{string.Join("\n", errors)}");
                return false;
            }

            var prefabPath = PrefabPathOf(id);
            var isNew = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath) == null;

            EnsureFolder(prefabPath);

            var root = PrefabUtility.LoadPrefabContents(isNew ? TemplatePath : prefabPath);

            try
            {
                if (isNew)
                    ClearArt(root);

                root.name = id;

                var level = FindTilemap(root, "Level");

                Fill(level, walkable);
                Fill(FindTilemap(root, "EnemySpawn"), spawn);
                Fill(FindTilemap(root, "UnitDefZone"), Cells(scheme, "D"));
                Fill(FindTilemap(root, "PLayerSpawn"), Cells(scheme, "P"));
                Fill(FindTilemap(root, "EnemyAttackZone"), goals);

                PlaceTowers(root, level, slots, walkable);

                var castleCell = new Vector3Int(castle.Min(c => c.x), castle.Min(c => c.y));
                Place(root.transform.Find("Castle").gameObject, level, castleCell,
                    new Vector2Int(CastleWidth, CastleHeight), CastleLift);

                PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }

            var config = CreateOrUpdateConfig(id, $"Level {number}", prefabPath);

            AssignToCatalog(id, config);
            AssetDatabase.SaveAssets();

            Debug.Log($"[LevelSchemeImporter] {id} \"{scheme.title}\": {walkable.Count} walkable cells, " +
                $"{spawn.Count} spawn cells, {slots.Count} tower places.");

            return true;
        }

        // The scheme grid starts at the top-left, the tilemap one is centered under the battle camera.
        private static Vector3Int ToCell(int column, int row) => new(column - (Width / 2), 18 - row);

        private static HashSet<Vector3Int> Cells(Scheme scheme, string symbols)
        {
            var cells = new HashSet<Vector3Int>();

            for (var row = 0; row < Height; row++)
            {
                for (var column = 0; column < Width; column++)
                {
                    if (symbols.IndexOf(scheme.rows[row][column]) >= 0)
                        cells.Add(ToCell(column, row));
                }
            }

            return cells;
        }

        private static List<string> Validate(HashSet<Vector3Int> walkable, HashSet<Vector3Int> spawn,
            HashSet<Vector3Int> castle, HashSet<Vector3Int> goals, List<Vector3Int> slots)
        {
            var errors = new List<string>();

            if (castle.Count != CastleWidth * CastleHeight)
                errors.Add($"The castle takes {castle.Count} cells instead of {CastleWidth * CastleHeight}.");

            if (spawn.Count == 0)
                errors.Add("No enemy spawn cells.");

            foreach (var slot in slots)
            {
                for (var i = 0; i < TowerSize * TowerSize; i++)
                {
                    if (walkable.Contains(slot + new Vector3Int(i % TowerSize, i / TowerSize)))
                    {
                        errors.Add($"The tower place {slot} stands on the road.");
                        break;
                    }
                }
            }

            // A diagonal step needs both straight ones, so four neighbours are enough to check reachability.
            var reached = new HashSet<Vector3Int>(goals);
            var queue = new Queue<Vector3Int>(goals);

            while (queue.Count > 0)
            {
                var cell = queue.Dequeue();

                foreach (var side in Sides)
                {
                    var next = cell + side;

                    if (walkable.Contains(next) && !castle.Contains(next) && reached.Add(next))
                        queue.Enqueue(next);
                }
            }

            var lost = spawn.Count(c => !reached.Contains(c));

            if (lost > 0)
                errors.Add($"{lost} spawn cells have no path to the castle.");

            return errors;
        }

        private static void ClearArt(GameObject root)
        {
            foreach (var tilemap in root.transform.Find("LevelTileMap/Decor").GetComponentsInChildren<Tilemap>(true))
                tilemap.ClearAllTiles();

            var environment = root.transform.Find("Environment");

            for (var i = environment.childCount - 1; i >= 0; i--)
                UnityEngine.Object.DestroyImmediate(environment.GetChild(i).gameObject);
        }

        private static Tilemap FindTilemap(GameObject root, string name) =>
            root.transform.Find($"LevelTileMap/{name}").GetComponent<Tilemap>();

        // Gameplay tilemaps are hidden, each of them is marked with a single tile.
        private static void Fill(Tilemap tilemap, HashSet<Vector3Int> cells)
        {
            var used = new TileBase[1];
            var tile = tilemap.GetUsedTilesNonAlloc(used) > 0 ? used[0] : null;

            if (tile == null)
                throw new InvalidOperationException($"Tilemap {tilemap.name} has no tile to paint with.");

            tilemap.ClearAllTiles();

            foreach (var cell in cells)
                tilemap.SetTile(cell, tile);

            tilemap.CompressBounds();
        }

        private static void PlaceTowers(GameObject root, Tilemap level, List<Vector3Int> slots,
            HashSet<Vector3Int> walkable)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(TowerPrefabPath);
            var towers = new List<GameObject>();

            foreach (Transform child in root.transform)
            {
                if (PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(child.gameObject) == TowerPrefabPath)
                    towers.Add(child.gameObject);
            }

            while (towers.Count < slots.Count)
                towers.Add((GameObject)PrefabUtility.InstantiatePrefab(prefab, root.transform));

            for (var i = towers.Count - 1; i >= slots.Count; i--)
                UnityEngine.Object.DestroyImmediate(towers[i]);

            for (var i = 0; i < slots.Count; i++)
            {
                towers[i].name = $"Tower ({i + 1})";

                var slot = slots[i];
                var aboveRoad = Enumerable.Range(0, TowerSize).Any(x => walkable.Contains(slot + new Vector3Int(x, -1)));

                Place(towers[i], level, slot, new Vector2Int(TowerSize, TowerSize),
                    aboveRoad ? TowerAboveRoadLift : TowerLift);
            }
        }

        private static void Place(GameObject target, Tilemap level, Vector3Int cell, Vector2Int size, float lift)
        {
            var cellSize = level.layoutGrid.cellSize;

            target.transform.localPosition = new Vector3(
                (cell.x + (size.x * 0.5f)) * cellSize.x,
                ((cell.y + (size.y * 0.5f)) * cellSize.y) + lift,
                0f);

            var so = new SerializedObject(target.GetComponent<CurrentCellRegistrar>());
            so.FindProperty("_tilemap").objectReferenceValue = level;
            so.FindProperty("_cell").vector3IntValue = cell;
            so.FindProperty("_size").vector2IntValue = size;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static LevelConfig CreateOrUpdateConfig(string id, string title, string prefabPath)
        {
            var path = ConfigPathOf(id);
            var config = AssetDatabase.LoadAssetAtPath<LevelConfig>(path);

            if (config == null)
            {
                EnsureFolder(path);
                config = ScriptableObject.CreateInstance<LevelConfig>();
                AssetDatabase.CreateAsset(config, path);
            }

            var so = new SerializedObject(config);
            so.FindProperty("<Id>k__BackingField").stringValue = id;
            so.FindProperty("<LevelPrefab>k__BackingField").objectReferenceValue =
                AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);

            // The scheme title is a Russian working name, the game UI is in English.
            var titleProperty = so.FindProperty("<Title>k__BackingField");
            if (string.IsNullOrEmpty(titleProperty.stringValue))
                titleProperty.stringValue = title;

            // Stub waves keep a new level playable until it gets its own.
            var waves = so.FindProperty("<Waves>k__BackingField");
            if (waves.objectReferenceValue == null)
                waves.objectReferenceValue = AssetDatabase.LoadAssetAtPath<LevelConfig>(TemplateConfigPath).Waves;

            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(config);

            return config;
        }

        private static void AssignToCatalog(string id, LevelConfig config)
        {
            var catalog = AssetDatabase.LoadAssetAtPath<LevelCatalog>(LevelCatalog.AssetPath);
            var so = new SerializedObject(catalog);
            var nodes = so.FindProperty("_nodes");

            for (var i = 0; i < nodes.arraySize; i++)
            {
                var node = nodes.GetArrayElementAtIndex(i);

                if (node.FindPropertyRelative("<Id>k__BackingField").stringValue != id)
                    continue;

                node.FindPropertyRelative("<Level>k__BackingField").objectReferenceValue = config;
                so.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(catalog);
                return;
            }

            Debug.LogError($"[LevelSchemeImporter] The level map has no node {id}.");
        }

        private static void EnsureFolder(string assetPath)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(assetPath));
            AssetDatabase.Refresh();
        }
    }

    public class LevelSchemeImporterWindow : EditorWindow
    {
        private int _number = 1;

        [MenuItem("Tools/Levels/Build Level From Scheme")]
        public static void Open() => GetWindow<LevelSchemeImporterWindow>(true, "Build Level From Scheme");

        private void OnGUI()
        {
            _number = EditorGUILayout.IntSlider("Level", _number, 1, LevelCatalogDefaults.NodeCount);

            EditorGUILayout.HelpBox(
                "Rebuilds the gameplay cells, tower places and castle. Decor, environment and waves of an existing level stay.",
                MessageType.Info);

            if (GUILayout.Button("Build"))
                LevelSchemeImporter.Build(_number);
        }
    }
}
#endif
