// Writes what the game sees of every sprite: id, world size, pivot, clips, and every broken sprite reference.
// Take one snapshot before the repaint and one after it: Tools/Repaint/check.py compares the two files.
//
//   unity command script run --file Tools/Repaint/unity/SpriteSnapshot.cs --entry SpriteSnapshot.Save --args '["out.tsv"]'
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class SpriteSnapshot
{
    public static string Save(string path)
    {
        var text = new StringBuilder();
        int sprites = 0, clips = 0;

        foreach (var assetPath in Sources())
        {
            foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(assetPath).Where(a => a != null)
                         .OrderBy(Id))
            {
                if (asset is Sprite sprite)
                {
                    sprites++;
                    var bounds = sprite.bounds;
                    var pivot = sprite.pivot / sprite.pixelsPerUnit;
                    var rect = sprite.rect.size / sprite.pixelsPerUnit;
                    Line(text, "sprite", assetPath, sprite.name, Id(sprite).ToString(), F(rect.x), F(rect.y), F(pivot.x),
                        F(pivot.y), F(bounds.size.x), F(bounds.size.y), F(bounds.center.x), F(bounds.center.y));
                }
                else if (asset is AnimationClip clip)
                {
                    clips++;
                    Line(text, "clip", assetPath, clip.name, Id(clip).ToString(), F(clip.length), F(clip.frameRate),
                        SpriteKeys(clip));
                }
                else if (asset is Texture2D texture)
                {
                    Line(text, "texture", assetPath, texture.name, Id(texture).ToString(), texture.width.ToString(),
                        texture.height.ToString(), SourceSize(assetPath), texture.mipmapCount.ToString(),
                        texture.format.ToString());
                }
            }
        }

        var broken = 0;
        foreach (var (owner, property) in BrokenReferences())
        {
            broken++;
            Line(text, "broken", owner, property);
        }

        File.WriteAllText(path, text.ToString());
        return $"{sprites} sprites, {clips} clips, {broken} broken references -> {path}";
    }

    private static IEnumerable<string> Sources() =>
        AssetDatabase.GetAllAssetPaths()
            .Where(p => p.StartsWith("Assets/Sources/"))
            .Where(p => p.EndsWith(".png") || p.EndsWith(".aseprite"))
            .OrderBy(p => p, System.StringComparer.Ordinal);

    private static string SpriteKeys(AnimationClip clip)
    {
        var binding = AnimationUtility.GetObjectReferenceCurveBindings(clip).FirstOrDefault();
        var keys = binding.propertyName == null ? null : AnimationUtility.GetObjectReferenceCurve(clip, binding);
        return keys == null ? "" : string.Join(" ", keys.Select(k => F(k.time) + ":" + (k.value ? k.value.name : "NULL")));
    }

    private static string SourceSize(string path)
    {
        if (AssetImporter.GetAtPath(path) is not TextureImporter importer)
            return "";
        importer.GetSourceTextureWidthAndHeight(out var width, out var height);
        return width + "x" + height;
    }

    // Prefabs, configs and clips: a sprite slot that holds an id but no sprite is a lost reference.
    private static IEnumerable<(string, string)> BrokenReferences()
    {
        var paths = AssetDatabase.GetAllAssetPaths().Where(p => p.StartsWith("Assets/"))
            .Where(p => p.EndsWith(".prefab") || p.EndsWith(".asset") || p.EndsWith(".anim") || p.EndsWith(".overrideController"));
        foreach (var path in paths.OrderBy(p => p, System.StringComparer.Ordinal))
        {
            foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(path).Where(a => a != null))
            {
                using var serialized = new SerializedObject(asset);
                var property = serialized.GetIterator();
                while (property.Next(true))
                {
                    if (property.propertyType != SerializedPropertyType.ObjectReference)
                        continue;
                    if (property.objectReferenceValue == null && property.objectReferenceEntityIdValue != default)
                        yield return (path, asset.name + "." + property.propertyPath + " " + property.type);
                }
            }
        }
    }

    private static long Id(Object asset) =>
        AssetDatabase.TryGetGUIDAndLocalFileIdentifier(asset, out _, out long id) ? id : 0;

    private static string F(float value) => value.ToString("0.#####", CultureInfo.InvariantCulture);

    private static void Line(StringBuilder text, params string[] cells) => text.Append(string.Join("\t", cells)).Append('\n');
}
