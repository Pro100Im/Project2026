// Front and back views of the units (Tools/Repaint/views.py): clips, animator states, controllers, prefabs, town.
// Every new clip is a copy of the side clip with other pictures, so its length, loop and events are the same.
//
//   unity command script run --file Tools/Repaint/unity/ViewClips.cs --entry ViewClips.States
//   unity command script run --file Tools/Repaint/unity/ViewClips.cs --entry ViewClips.Units                 all of the table, or some:
//   unity command script run --file Tools/Repaint/unity/ViewClips.cs --entry ViewClips.Unit --args '["Warrior"]'
//   unity command script run --file Tools/Repaint/unity/ViewClips.cs --entry ViewClips.Town
// A unit that the pack has not got (figures.py draws its side view too) first gets a body after the example of another one:
//   unity command script run --file Tools/Repaint/unity/ViewClips.cs --entry ViewClips.Body --args '["Paladin", "Warrior"]'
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

    // Look, its controller and prefab.
    private static readonly (string look, string path)[] Prefabs =
    {
        ("Warrior", "Defenders/Knights/DefaultKnight/DefaultKnight"), ("Paladin", "Defenders/Paladins/DefaultPaladin/DefaultPaladin"), ("Archer", "Defenders/Atchers/DefaultArcher/DefaultArcher"),
        ("Monk", "Defenders/Monks/DefaultMonk/DefaultMonk"), ("Pawn Knife", "Defenders/Pawns/DefaultPawn/DefaultPawn"),
        ("Torch Goblin", "Enemies/Goblins/Torch/TorchGoblin"), ("Bear", "Enemies/Bear/Bear"), ("Skull", "Enemies/Skull/Skull"),
        ("Thief", "Enemies/Thief/Thief"), ("Gnome", "Enemies/Gnome/Gnome"), ("Spear Goblin", "Enemies/SpearGoblin/SpearGoblin"),
        ("Gnoll", "Enemies/Gnoll/Gnoll"), ("Hex Shaman", "Enemies/HexShaman/HexShaman"), ("Minotaur", "Enemies/Minotaur/Minotaur"),
        ("Panda", "Enemies/Panda/Panda"), ("Troll", "Enemies/Troll/Troll"), ("Harpoon Shark", "Enemies/HarpoonShark/HarpoonShark"),
        ("Paddle Shark", "Enemies/PaddleShark/PaddleShark"), ("Bomb Fish", "Enemies/BombFish/BombFish"), ("Pig", "Enemies/Pig/Pig"),
        ("Pig Rider Spear Goblin", "Enemies/PigRider/PigRider"), ("Turtle", "Enemies/Turtle/Turtle"), ("Snake", "Enemies/Snake/Snake"),
        ("Lizard", "Enemies/Lizard/Lizard"), ("Spider", "Enemies/Spider/Spider")
    };

    public static string Units() => string.Join("\n", Prefabs.Select(p => Unit(p.look)));

    public static string Unit(string look)
    {
        var path = "Assets/Prefabs/" + Prefabs.Single(p => p.look == look).path;
        return $"{look}: {Clips(look, path + ".overrideController")}; {Registrar(path + ".prefab")}";
    }

    /// <summary>Copies the prefab, the controller and the side clips of a unit and puts the pictures of the look in. The views are for Unit().</summary>
    public static string Body(string look, string like)
    {
        string from = "Assets/Prefabs/" + Prefabs.Single(p => p.look == like).path, to = "Assets/Prefabs/" + Prefabs.Single(p => p.look == look).path;
        var art = Load(look);
        var sprites = Sprites(art);
        Directory.CreateDirectory(Path.GetDirectoryName(to));
        AssetDatabase.Refresh();
        foreach (var file in new[] { ".overrideController", ".prefab" })
            if (!File.Exists(to + file) && !AssetDatabase.CopyAsset(from + file, to + file))
                throw new InvalidOperationException($"{to}{file}: not copied");

        var controller = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(to + ".overrideController");
        var model = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(from + ".overrideController");
        var pairs = new List<KeyValuePair<AnimationClip, AnimationClip>>();
        model.GetOverrides(pairs);
        var log = new List<string>();
        for (var i = 0; i < pairs.Count; i++)
        {
            var side = pairs[i].Value != null ? pairs[i].Value : pairs[i].Key;     // the base controller plays the knight's own block
            var path = AssetDatabase.GetAssetPath(side);
            var clip = path.StartsWith(from) ? art.clips.FirstOrDefault(c => from + c.state + ".anim" == path) : null;
            if (clip == null || Views.Any(clip.state.EndsWith))
                continue;
            var made = Copy(side, clip.sprites.Select(s => sprites[s]).ToArray(), $"{to}{clip.state}.anim");
            pairs[i] = new KeyValuePair<AnimationClip, AnimationClip>(pairs[i].Key, made);
            log.Add($"{clip.state} {made.length:0.###}/{side.length:0.###}");
        }

        controller.ApplyOverrides(pairs);
        EditorUtility.SetDirty(controller);
        AssetDatabase.SaveAssets();

        var root = PrefabUtility.LoadPrefabContents(to + ".prefab");
        try
        {
            var animator = root.GetComponentInChildren<Animator>(true);
            animator.runtimeAnimatorController = controller;
            animator.GetComponent<SpriteRenderer>().sprite = sprites[art.clips.Single(c => c.state == "Idle").sprites[0]];
            PrefabUtility.SaveAsPrefabAsset(root, to + ".prefab");
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(root);
        }

        return $"{look} like {like}: {string.Join(", ", log)}";
    }

    private static string Clips(string look, string overridePath)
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
        {
            var made = new Dictionary<AnimationClip, AnimationClip>();
            var actions = Actions.Append("Attack").ToDictionary(a => a, a => Shown(a == "Attack" ? "AttackRight" : a));
            foreach (var (action, side) in actions)
            {
                var clip = art.clips.FirstOrDefault(c => c.state == action + view);
                if (clip == null)
                    continue;
                var path = $"{Path.GetDirectoryName(overridePath)}/{Path.GetFileNameWithoutExtension(overridePath)}{action}{view}.anim".Replace('\\', '/');
                made[side] = Copy(side, clip.sprites.Select(s => sprites[s]).ToArray(), path);
                log.Add($"{action}{view} {made[side].length:0.###}/{side.length:0.###}");
            }

            // An action without pictures of its own shows at the side what another one does (a monk strikes as he heals), or stays sideways.
            foreach (var (action, side) in actions)
                map[(AnimationClip)Find(machine, action + view).motion] = made.TryGetValue(side, out var clip) ? clip : side;
        }

        controller.ApplyOverrides(map.Select(p => new KeyValuePair<AnimationClip, AnimationClip>(p.Key, p.Value)).ToList());
        EditorUtility.SetDirty(controller);
        AssetDatabase.SaveAssets();
        return string.Join(", ", log);
    }

    /// <summary>Lets a prefab turn. It needs a controller that went through Clips().</summary>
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

    // Config, its animation, clip of the worker. At work they stand beside the place and look at it from the side.
    private static readonly (string config, string field, string action)[] Walks =
    {
        ("TownCitizensConfig", "Idle", "Idle"), ("TownCitizensConfig", "Walk", "Run"), ("TownCitizensConfig", "WalkToRepair", "RunHammer"),
        ("GoldWorkerConfig", "Carry", "RunGold"), ("GoldWorkerConfig", "Return", "RunPickaxe"),
        ("CrystalWorkerConfig", "Carry", "RunCrystal"), ("CrystalWorkerConfig", "Return", "RunPickaxe"),
        ("StoneWorkerConfig", "Carry", "RunStone"), ("StoneWorkerConfig", "Return", "RunPickaxe"),
        ("WoodWorkerConfig", "Carry", "RunWood"), ("WoodWorkerConfig", "Return", "RunAxe"),
        ("ChurchWorkerConfig", "Carry", "RunBooks"), ("ChurchWorkerConfig", "Return", "Run")
    };

    public static string Town()
    {
        var art = Load("Pawn");
        var sprites = Sprites(art);
        foreach (var walk in Walks)
        {
            var config = new SerializedObject(AssetDatabase.LoadAssetAtPath<ScriptableObject>($"Assets/Configs/Town/{walk.config}.asset"));
            var animation = config.FindProperty($"<{walk.field}>k__BackingField");
            foreach (var view in Views)
            {
                var frames = animation.FindPropertyRelative($"<Frames{view}>k__BackingField");
                var names = art.clips.Single(c => c.state == walk.action + view).sprites;
                if (names.Length != animation.FindPropertyRelative("<Frames>k__BackingField").arraySize)
                    throw new InvalidOperationException($"{walk.config}.{walk.field}: other number of frames at the side");
                frames.arraySize = names.Length;
                for (var i = 0; i < names.Length; i++)
                    frames.GetArrayElementAtIndex(i).objectReferenceValue = sprites[names[i]];
            }

            config.ApplyModifiedPropertiesWithoutUndo();
        }

        AssetDatabase.SaveAssets();
        return $"{Walks.Length} walks turn";
    }

    private static AnimationClip Copy(AnimationClip side, Sprite[] frames, string path)
    {
        var clip = UnityEngine.Object.Instantiate(side);
        clip.name = Path.GetFileNameWithoutExtension(path);
        clip.hideFlags = HideFlags.None;
        var binding = AnimationUtility.GetObjectReferenceCurveBindings(clip).Single(b => b.propertyName == "m_Sprite");
        var keys = AnimationUtility.GetObjectReferenceCurve(clip, binding);
        var known = keys.Select(k => k.value).Distinct().ToList();
        var oneEach = keys.Length == frames.Length || keys.Length == frames.Length + 1;     // the importer merges equal pictures of the side
        if (known.Count != frames.Length && !oneEach)
            throw new InvalidOperationException($"{path}: the side shows {known.Count} pictures in {keys.Length} keys, the view has {frames.Length}");
        for (var i = 0; i < keys.Length; i++)
            keys[i].value = frames[known.Count == frames.Length ? known.IndexOf(keys[i].value) : Math.Min(i, frames.Length - 1)];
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
