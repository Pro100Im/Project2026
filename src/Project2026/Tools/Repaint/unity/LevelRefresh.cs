// A tilemap stores the picture of every cell. After the tile assets became PatternTile the cells of a level have to ask
// their tiles again. Only pictures change: the script stops when a cell would get another tile.
//
//   unity command script run --file Tools/Repaint/unity/LevelRefresh.cs --entry LevelRefresh.Prefab --args '["Assets/Prefabs/Level/lvl_01/lvl_01.prefab"]'
//   ... --entry LevelRefresh.Scene --args '["Assets/Scenes/Town.unity"]'
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Tilemaps;

public static class LevelRefresh
{
    public static string Prefab(string path)
    {
        var root = PrefabUtility.LoadPrefabContents(path);
        try
        {
            var result = Refresh(root.GetComponentsInChildren<Tilemap>(true));
            if (!result.StartsWith("STOP"))
                PrefabUtility.SaveAsPrefabAsset(root, path);
            return result;
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(root);
        }
    }

    public static string Scene(string path)
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode)
            return "STOP: the game is running";
        if (SceneManager.GetSceneByPath(path).isLoaded)
            return "STOP: the scene is open in the editor";

        var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Additive);
        try
        {
            var result = Refresh(scene.GetRootGameObjects().SelectMany(r => r.GetComponentsInChildren<Tilemap>(true)).ToArray());
            if (!result.StartsWith("STOP"))
                EditorSceneManager.SaveScene(scene);
            return result;
        }
        finally
        {
            EditorSceneManager.CloseScene(scene, true);
        }
    }

    private static string Refresh(IReadOnlyCollection<Tilemap> maps)
    {
        int cells = 0, changed = 0, empty = 0;
        foreach (var map in maps)
        {
            var bounds = map.cellBounds;
            var tiles = map.GetTilesBlock(bounds);
            var sprites = Cells(bounds).Select(map.GetSprite).ToArray();
            map.RefreshAllTiles();
            if (map.cellBounds != bounds || !map.GetTilesBlock(bounds).SequenceEqual(tiles))
                return $"STOP: {map.name} has other tiles after the refresh";
            int i = 0;
            foreach (var cell in Cells(bounds))
            {
                var sprite = map.GetSprite(cell);
                cells += tiles[i] != null ? 1 : 0;
                changed += sprite != sprites[i] ? 1 : 0;
                empty += tiles[i] != null && sprite == null ? 1 : 0;
                i++;
            }
        }
        return $"{maps.Count} tilemaps, {cells} cells, {changed} got another picture, {empty} without a picture";
    }

    private static IEnumerable<Vector3Int> Cells(BoundsInt bounds)
    {
        for (int z = bounds.zMin; z < bounds.zMax; z++)
        for (int y = bounds.yMin; y < bounds.yMax; y++)
        for (int x = bounds.xMin; x < bounds.xMax; x++)
            yield return new Vector3Int(x, y, z);
    }
}
