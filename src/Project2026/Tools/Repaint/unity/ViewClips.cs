// Front and back views of the units (Tools/Repaint/views.py): clips, animator states, controllers, prefabs, town.
// Every new clip is a copy of the side clip with other pictures, so its length, loop and events are the same.
//
//   unity command script run --file Tools/Repaint/unity/ViewClips.cs --entry ViewClips.States
//   unity command script run --file Tools/Repaint/unity/ViewClips.cs --entry ViewClips.Unit
//       --args '["Warrior", "Assets/Prefabs/.../DefaultKnight.overrideController", "Assets/Prefabs/.../DefaultKnight.prefab"]'
//   unity command script run --file Tools/Repaint/unity/ViewClips.cs --entry ViewClips.Town
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Code.Game.Features.Animator.Registrars;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

public static class ViewClips
{
    private const string Controller = "Assets/Prefabs/BaseAnim/BaseCharacterAnim.controller";
    private static readonly string[] Actions = { "Idle", "Run", "Block", "Heal" };
    private static readonly string[] Views = { "Down", "Up" };

    private class Book { public Look[] looks; }
    private class Look { public string name; public string sheet; public Clip[] clips; }
    private class Clip { public string state; public string[] sprites; }

    /// <summary>Adds the states of the views, each with a base clip of its own: an override controller finds them by clip.</summary>
    public static string States()
    {
        var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controller);
        var machine = controller.layers[0].stateMachine;
        var log = new List<string>();
        for (var v = 0; v < Views.Length; v++)
        for (var a = 0; a < Actions.Length; a++)
        {
            var name = Actions[a] + Views[v];
            if (Find(machine, name) != null)
                continue;
            var side = (AnimationClip)Find(machine, Actions[a]).motion;
            var clip = UnityEngine.Object.Instantiate(side);
            clip.name = "Base" + name;
            clip.hideFlags = HideFlags.None;
            AssetDatabase.CreateAsset(clip, $"Assets/Prefabs/BaseAnim/Base{name}.anim");
            machine.AddState(name, new Vector3(600 + 230 * v, 100 + 70 * a, 0)).motion = clip;
            log.Add(name);
        }

        foreach (var view in Views)                                     // after a blow the unit stands as it struck
            Find(machine, "Attack" + view).transitions.Single().destinationState = Find(machine, "Idle" + view);
        EditorUtility.SetDirty(controller);
        AssetDatabase.SaveAssets();
        return "added: " + string.Join(", ", log);
    }

    public static string Unit(string look, string overridePath, string prefabPath)
    {
        var art = Load(look);
        var sprites = Sprites(art);
        var controller = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(overridePath);
        var machine = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controller).layers[0].stateMachine;
        var pairs = new List<KeyValuePair<AnimationClip, AnimationClip>>();
        controller.GetOverrides(pairs);
        var map = pairs.ToDictionary(p => p.Key, p => p.Value);
        AnimationClip Shown(string state)
        {
            var original = (AnimationClip)Find(machine, state).motion;
            return map.TryGetValue(original, out var other) && other != null ? other : original;
        }

        var log = new List<string>();
        foreach (var view in Views)
        foreach (var action in Actions.Append("Attack"))
        {
            var side = Shown(action == "Attack" ? "AttackRight" : action);
            var clip = art.clips.FirstOrDefault(c => c.state == action + view);
            var key = (AnimationClip)Find(machine, action + view).motion;
            if (clip == null)                                           // the unit never does this: the side as before
            {
                map[key] = side;
                continue;
            }

            var path = $"{Path.GetDirectoryName(overridePath)}/{Path.GetFileNameWithoutExtension(overridePath)}{action}{view}.anim".Replace('\\', '/');
            map[key] = Copy(side, clip.sprites.Select(s => sprites[s]).ToArray(), path);
            log.Add($"{action}{view} {map[key].length:0.###}/{side.length:0.###}");
        }

        controller.ApplyOverrides(map.Select(p => new KeyValuePair<AnimationClip, AnimationClip>(p.Key, p.Value)).ToList());
        EditorUtility.SetDirty(controller);
        AssetDatabase.SaveAssets();
        return string.Join(", ", log) + "; " + Registrar(prefabPath);
    }

    /// <summary>Lets a prefab turn. It needs a controller that went through Unit().</summary>
    public static string Registrar(string prefabPath)
    {
        var root = PrefabUtility.LoadPrefabContents(prefabPath);
        try
        {
            if (root.GetComponentInChildren<UnitLookRegistrar>(true) != null)
                return "registrar was there";
            root.AddComponent<UnitLookRegistrar>();
            PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
            return "registrar added";
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(root);
        }
    }

    public static string Town()
    {
        var art = Load("Pawn");
        var sprites = Sprites(art);
        var config = new SerializedObject(AssetDatabase.LoadAssetAtPath<ScriptableObject>("Assets/Configs/Town/TownCitizensConfig.asset"));
        foreach (var (field, action) in new[] { ("Idle", "Idle"), ("Walk", "Run") })
        foreach (var view in Views)
        {
            var frames = config.FindProperty($"<{field}>k__BackingField").FindPropertyRelative($"<Frames{view}>k__BackingField");
            var names = art.clips.Single(c => c.state == action + view).sprites;
            frames.arraySize = names.Length;
            for (var i = 0; i < names.Length; i++)
                frames.GetArrayElementAtIndex(i).objectReferenceValue = sprites[names[i]];
        }

        config.ApplyModifiedPropertiesWithoutUndo();
        AssetDatabase.SaveAssets();
        return "town citizens turn";
    }

    private static AnimationClip Copy(AnimationClip side, Sprite[] frames, string path)
    {
        var clip = UnityEngine.Object.Instantiate(side);
        clip.name = Path.GetFileNameWithoutExtension(path);
        clip.hideFlags = HideFlags.None;
        var binding = AnimationUtility.GetObjectReferenceCurveBindings(clip).Single(b => b.propertyName == "m_Sprite");
        var keys = AnimationUtility.GetObjectReferenceCurve(clip, binding);
        var known = keys.Select(k => k.value).Distinct().ToList();
        if (known.Count != frames.Length)
            throw new InvalidOperationException($"{path}: the side shows {known.Count} pictures, the view has {frames.Length}");
        for (var i = 0; i < keys.Length; i++)
            keys[i].value = frames[known.IndexOf(keys[i].value)];
        AnimationUtility.SetObjectReferenceCurve(clip, binding, keys);

        var old = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
        if (old == null)
        {
            AssetDatabase.CreateAsset(clip, path);
            return clip;
        }

        EditorUtility.CopySerialized(clip, old);                        // keeps the guid
        EditorUtility.SetDirty(old);
        return old;
    }

    private static AnimatorState Find(AnimatorStateMachine machine, string name) =>
        machine.states.Select(s => s.state).FirstOrDefault(s => s.name == name);

    private static Look Load(string name) =>
        Newtonsoft.Json.JsonConvert.DeserializeObject<Book>(File.ReadAllText("Tools/Repaint/views_clips.json")).looks.Single(l => l.name == name);

    private static Dictionary<string, Sprite> Sprites(Look look) =>
        AssetDatabase.LoadAllAssetsAtPath(look.sheet).OfType<Sprite>().ToDictionary(s => s.name);
}
