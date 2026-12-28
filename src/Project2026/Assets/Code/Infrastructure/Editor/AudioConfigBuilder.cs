using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Code.Game.Features.Audio;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.DI.LifetimeScopes;
using UnityEditor;
using UnityEngine;

namespace Code.Infrastructure.Editor
{
    /// <summary>
    /// Fills AudioConfig from the clips made by Tools/Audio/generate_audio.py: a SoundId maps to files named
    /// after it in snake_case (ArrowShot -> arrow_shot.wav, arrow_shot_1.wav, ...). Existing per-sound tuning is kept.
    /// Also applies import settings and assigns the config to the GlobalLifetimeScope prefab.
    /// </summary>
    [InitializeOnLoad]
    public static class AudioConfigBuilder
    {
        // First import of the generated clips: build the config once, so nothing has to be wired by hand.
        static AudioConfigBuilder()
        {
            EditorApplication.delayCall += () =>
            {
                if (!EditorApplication.isPlayingOrWillChangePlaymode
                    && AssetDatabase.IsValidFolder(SfxFolder)
                    && AssetDatabase.LoadAssetAtPath<AudioConfig>(ConfigPath) == null)
                    Rebuild();
            };
        }

        private const string SfxFolder = "Assets/Sources/My/Audio/Sfx";
        private const string MusicFolder = "Assets/Sources/My/Audio/Music";
        private const string ConfigPath = "Assets/Configs/Audio/AudioConfig.asset";
        private const string GlobalScopePrefab = "Assets/Settings/DI/GlobalLifetimeScope.prefab";

        // Volume, pitch jitter, min interval (s), max per frame. Used when a sound gets its entry for the first time.
        private static readonly Dictionary<SoundId, (float vol, float jitter, float interval, int perFrame)> Defaults = new()
        {
            [SoundId.ArrowShot] = (0.45f, 0.08f, 0.06f, 2),
            [SoundId.MagicShot] = (0.45f, 0.06f, 0.08f, 2),
            [SoundId.Hit] = (0.5f, 0.1f, 0.05f, 2),
            [SoundId.Explosion] = (0.6f, 0.06f, 0.1f, 1),
            [SoundId.MeleeHit] = (0.3f, 0.12f, 0.12f, 1),
            [SoundId.EnemyDeath] = (0.5f, 0.08f, 0.06f, 2),
            [SoundId.CastleHit] = (0.8f, 0.05f, 0.25f, 1),
            [SoundId.TowerBuild] = (0.8f, 0f, 0f, 1),
            [SoundId.TowerUpgrade] = (0.8f, 0f, 0f, 1),
            [SoundId.Gold] = (0.5f, 0.06f, 0.09f, 1),
            [SoundId.WaveStart] = (0.8f, 0f, 0.5f, 1),
            [SoundId.AbilityCast] = (0.8f, 0.03f, 0.1f, 1),
            [SoundId.UiClick] = (0.6f, 0.04f, 0.03f, 1),
            [SoundId.Victory] = (1f, 0f, 1f, 1),
            [SoundId.Defeat] = (1f, 0f, 1f, 1),
            [SoundId.Meal] = (0.5f, 0.06f, 0.09f, 1),
            [SoundId.Mana] = (0.5f, 0.06f, 0.09f, 1),
        };

        [MenuItem("Tools/Audio/Rebuild Audio Config")]
        public static void Rebuild()
        {
            ApplyImportSettings();

            var config = LoadOrCreateConfig();
            var sfx = LoadClips(SfxFolder);
            var music = LoadClips(MusicFolder);

            config.Sounds = BuildSounds(config.Sounds, sfx);
            config.Music = BuildMusic(config.Music, music);

            EditorUtility.SetDirty(config);
            AssignToGlobalScope(config);
            AssetDatabase.SaveAssets();

            Debug.Log($"[Audio] AudioConfig rebuilt: {config.Sounds.Count(s => s.Clips.Length > 0)}/{config.Sounds.Length} sounds, " +
                      $"{config.Music.Count(m => m.Clip != null)}/{config.Music.Length} music tracks.", config);
        }

        private static AudioConfig.SoundEntry[] BuildSounds(AudioConfig.SoundEntry[] existing, List<AudioClip> clips)
        {
            var result = new List<AudioConfig.SoundEntry>();

            foreach (SoundId id in Enum.GetValues(typeof(SoundId)))
            {
                var entry = existing?.FirstOrDefault(e => e != null && e.Id == id);

                if (entry == null)
                {
                    var d = Defaults.TryGetValue(id, out var v) ? v : (1f, 0.05f, 0.03f, 2);
                    entry = new AudioConfig.SoundEntry { Id = id, Volume = d.Item1, PitchJitter = d.Item2, MinInterval = d.Item3, MaxPerFrame = d.Item4 };
                }

                var name = ToSnakeCase(id.ToString());
                entry.Clips = clips
                    .Where(c => c.name == name || (c.name.StartsWith(name + "_") && int.TryParse(c.name.Substring(name.Length + 1), out _)))
                    .OrderBy(c => c.name)
                    .ToArray();

                if (entry.Clips.Length == 0)
                    Debug.LogWarning($"[Audio] No clip for {id} (expected {SfxFolder}/{name}.wav or {name}_N.wav).");

                result.Add(entry);
            }

            return result.ToArray();
        }

        private static AudioConfig.MusicEntry[] BuildMusic(AudioConfig.MusicEntry[] existing, List<AudioClip> clips)
        {
            var result = new List<AudioConfig.MusicEntry>();

            foreach (MusicId id in Enum.GetValues(typeof(MusicId)))
            {
                if (id == MusicId.None)
                    continue;

                var entry = existing?.FirstOrDefault(e => e != null && e.Id == id) ?? new AudioConfig.MusicEntry { Id = id };
                var name = ToSnakeCase(id.ToString()) + "_theme";
                entry.Clip = clips.FirstOrDefault(c => c.name == name);

                if (entry.Clip == null)
                    Debug.LogWarning($"[Audio] No music for {id} (expected {MusicFolder}/{name}.wav).");

                result.Add(entry);
            }

            return result.ToArray();
        }

        private static void ApplyImportSettings()
        {
            foreach (var path in FindClipPaths(SfxFolder))
            {
                var importer = (AudioImporter)AssetImporter.GetAtPath(path);
                importer.forceToMono = true;
                importer.loadInBackground = false;
                importer.defaultSampleSettings = new AudioImporterSampleSettings
                {
                    loadType = AudioClipLoadType.DecompressOnLoad,
                    compressionFormat = AudioCompressionFormat.ADPCM,
                    quality = 1f,
                    sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate,
                };
                importer.SaveAndReimport();
            }

            foreach (var path in FindClipPaths(MusicFolder))
            {
                var importer = (AudioImporter)AssetImporter.GetAtPath(path);
                importer.forceToMono = true;
                importer.loadInBackground = true;
                importer.defaultSampleSettings = new AudioImporterSampleSettings
                {
                    loadType = AudioClipLoadType.CompressedInMemory,
                    compressionFormat = AudioCompressionFormat.Vorbis,
                    quality = 0.6f,
                    sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate,
                };
                importer.SaveAndReimport();
            }
        }

        private static AudioConfig LoadOrCreateConfig()
        {
            var config = AssetDatabase.LoadAssetAtPath<AudioConfig>(ConfigPath);

            if (config != null)
                return config;

            Directory.CreateDirectory(Path.GetDirectoryName(ConfigPath)!);
            config = ScriptableObject.CreateInstance<AudioConfig>();
            AssetDatabase.CreateAsset(config, ConfigPath);
            return config;
        }

        private static void AssignToGlobalScope(AudioConfig config)
        {
            var scope = AssetDatabase.LoadAssetAtPath<GlobalScope>(GlobalScopePrefab);

            if (scope == null)
            {
                Debug.LogWarning($"[Audio] {GlobalScopePrefab} not found: assign AudioConfig to GlobalScope by hand.");
                return;
            }

            var so = new SerializedObject(scope);
            var property = so.FindProperty("_audioConfig");

            if (property.objectReferenceValue == config)
                return;

            property.objectReferenceValue = config;
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(scope);
        }

        private static List<AudioClip> LoadClips(string folder) =>
            FindClipPaths(folder).Select(AssetDatabase.LoadAssetAtPath<AudioClip>).Where(c => c != null).ToList();

        private static IEnumerable<string> FindClipPaths(string folder) =>
            AssetDatabase.IsValidFolder(folder)
                ? AssetDatabase.FindAssets("t:AudioClip", new[] { folder }).Select(AssetDatabase.GUIDToAssetPath)
                : Enumerable.Empty<string>();

        private static string ToSnakeCase(string pascal)
        {
            var sb = new StringBuilder();

            for (var i = 0; i < pascal.Length; i++)
            {
                if (char.IsUpper(pascal[i]) && i > 0)
                    sb.Append('_');

                sb.Append(char.ToLowerInvariant(pascal[i]));
            }

            return sb.ToString();
        }
    }
}
