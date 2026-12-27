#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

namespace Code.Infrastructure.Editor
{
    /// <summary>
    /// Play with the home screen open starts from the boot scene. VContainer creates the global scope only after
    /// the first scene has loaded, and the menu needs its services already in Awake.
    /// The other scenes start by themselves, as usual.
    /// </summary>
    [InitializeOnLoad]
    public static class PlayFromBoot
    {
        private const string BootPath = "Assets/Scenes/Boot.unity";
        private const string HomeScreenPath = "Assets/Scenes/HomeScreen.unity";

        static PlayFromBoot()
        {
            EditorSceneManager.activeSceneChangedInEditMode += (_, scene) => Apply(scene);
            EditorApplication.delayCall += () => Apply(SceneManager.GetActiveScene());
        }

        private static void Apply(Scene scene)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                return;

            EditorSceneManager.playModeStartScene = scene.path == HomeScreenPath
                ? AssetDatabase.LoadAssetAtPath<SceneAsset>(BootPath)
                : null;
        }
    }
}
#endif
